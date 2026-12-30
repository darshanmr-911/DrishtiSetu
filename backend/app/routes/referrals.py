from datetime import date
from math import radians, cos, sin, asin, sqrt
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl, TypeAdapter
from sqlalchemy import update

from app.config import settings
from app.registry import exams, connection
from app.routes.registry import clinical, audit, scoped, unseal
from app.services.bilateral import status

router = APIRouter(prefix="/api/v1", tags=["referrals"])


class Hospital(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    phone: str = Field(min_length=6)
    hours: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    ophthalmology: bool
    urgent_eye_care: bool
    schemes: list[str]
    source: HttpUrl
    verified_on: date
    valid_until: date


def directory():
    if not settings.hospital_directory:
        return {}
    try:
        rows = TypeAdapter(list[Hospital]).validate_json(
            Path(settings.hospital_directory).read_bytes()
        )
    except (ValueError, OSError):
        raise HTTPException(503, "Hospital directory unavailable") from None
    if len({h.id for h in rows}) != len(rows):
        raise HTTPException(503, "Ambiguous hospital directory")
    return {
        h.id: h
        for h in rows
        if h.ophthalmology and h.verified_on <= date.today() <= h.valid_until
    }


@router.post("/hospitals/search")
def search(location: tuple[float, float], urgent: bool = False, user=Depends(clinical)):
    lat, lon = location
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(422, "Invalid location")
    matches = []
    for h in directory().values():
        if urgent and not h.urgent_eye_care:
            continue
        a = (
            sin(radians(lat - h.latitude) / 2) ** 2
            + cos(radians(lat))
            * cos(radians(h.latitude))
            * sin(radians(lon - h.longitude) / 2) ** 2
        )
        matches.append(
            dict(hospital=h, distance_km=round(12742 * asin(sqrt(min(1, a))), 2))
        )
    return {
        "matches": sorted(matches, key=lambda m: m["distance_km"]),
        "notice": "Straight-line distance. Confirm opening times and scheme eligibility directly.",
    }


class Decision(BaseModel):
    action: Literal["REFER", "RECAPTURE", "CLOSE", "VISITED"]
    notes: str = Field(min_length=1, max_length=3000, pattern=r"\S")
    hospital_id: str | None = None
    urgent: bool = False
    follow_up: date | None = None
    left_grade: int | None = Field(default=None, ge=0, le=4)
    right_grade: int | None = Field(default=None, ge=0, le=4)


@router.post("/exams/{exam_id}/decision")
def decide(
    exam_id: UUID, decision: Decision, db=Depends(connection), user=Depends(clinical)
):
    if user.role != "ophthalmologist":
        raise HTTPException(403, "Ophthalmologist required")
    row = scoped(db, exams, exam_id, user, lock=True)
    if status(unseal(row.report)) == "PROCESSING":
        raise HTTPException(409, "Wait for screening to finish.")
    expected = "REFER" if decision.action == "VISITED" else "PENDING"
    if row.state != expected:
        raise HTTPException(409, "Review state changed")
    if decision.action == "REFER":
        hospital = directory().get(decision.hospital_id)
        if not hospital or (decision.urgent and not hospital.urgent_eye_care):
            raise HTTPException(
                422, "Select a verified hospital with suitable services"
            )
    changed = db.execute(
        update(exams)
        .where(
            exams.c.id == row.id,
            exams.c.state == expected,
            exams.c.facility == user.facility,
        )
        .values(state=decision.action)
    )
    if changed.rowcount != 1:
        raise HTTPException(409, "Review state changed")
    audit(db, user, decision.action, row.id, decision.model_dump(mode="json"))
    return {"review_status": decision.action}
