import json
from datetime import timedelta
from secrets import token_urlsafe
from typing import Literal
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import select, update

from app.config import settings
from app.registry import accounts, connection, events, exams, now, patients
from app.routes.screening import read_image
from app.services.bilateral import bilateral, processing, snapshot

router = APIRouter(prefix="/api/v1", tags=["registry"])
bearer = HTTPBearer()
hasher = PasswordHasher()


DUMMY_HASH = hasher.hash(token_urlsafe())


def cipher():
    if (
        len(settings.jwt_secret) < 32
        or not settings.record_key
        or settings.record_key == settings.jwt_secret
    ):
        raise HTTPException(503, "Registry keys unavailable")
    return Fernet(settings.record_key.encode())


def seal(data):
    return cipher().encrypt(json.dumps(data).encode())


def unseal(data):
    return json.loads(cipher().decrypt(data))


def audit(db, user, action, target, notes=None):
    db.execute(
        events.insert().values(
            actor=user.id,
            facility=user.facility,
            action=action,
            target=target,
            created=now(),
            notes=seal(notes) if notes else None,
        )
    )


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: SecretStr = Field(max_length=256)


@router.post("/login")
def login(credentials: Credentials, db=Depends(connection)):
    cipher()
    user = db.execute(
        select(accounts).where(accounts.c.username == credentials.username)
    ).first()
    try:
        valid = hasher.verify(
            user.password_hash if user else DUMMY_HASH,
            credentials.password.get_secret_value(),
        )
        if not user or not user.active or not valid:
            raise HTTPException(401, "Invalid credentials")
    except VerificationError:
        raise HTTPException(401, "Invalid credentials") from None
    audit(db, user, "LOGIN", user.id)
    token = jwt.encode(
        {"sub": user.id, "exp": now() + timedelta(minutes=15), "aud": "drishtisetu"},
        settings.jwt_secret,
        algorithm="HS256",
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "account": user.id,
        "facility": user.facility,
    }


def current(auth=Depends(bearer), db=Depends(connection)):
    cipher()
    try:
        data = jwt.decode(
            auth.credentials,
            settings.jwt_secret,
            algorithms=["HS256"],
            audience="drishtisetu",
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired session") from None
    user = db.execute(
        select(accounts).where(accounts.c.id == data["sub"], accounts.c.active)
    ).first()
    if not user:
        raise HTTPException(401, "Inactive account")
    return user


def clinical(user=Depends(current)):
    if user.role not in ("worker", "ophthalmologist"):
        raise HTTPException(403, "Clinical role required")
    return user


def scoped(db, table, key, user, lock=False):
    query = select(table).where(
        table.c.id == str(key), table.c.facility == user.facility
    )
    row = db.execute(query.with_for_update() if lock else query).first()
    if not row:
        raise HTTPException(404, "Record unavailable")
    return row


class Patient(BaseModel):
    id: UUID
    alias: str = Field(min_length=1, max_length=80, pattern=r"\S")
    consent: Literal[True]


@router.post("/patients")
def register(patient: Patient, db=Depends(connection), user=Depends(clinical)):
    key = str(patient.id)
    data = patient.model_dump(mode="json")
    prior = db.execute(select(patients).where(patients.c.id == key)).first()
    if prior:
        if prior.facility != user.facility or unseal(prior.details) != data:
            raise HTTPException(409, "Registration conflict")
        return {"id": key}
    db.execute(
        patients.insert().values(
            id=key, facility=user.facility, details=seal(data), consent_at=now()
        )
    )
    audit(db, user, "REGISTER", key)
    return {"id": key}


@router.get("/patients/{patient_id}")
def history(patient_id: UUID, db=Depends(connection), user=Depends(clinical)):
    patient = scoped(db, patients, patient_id, user)
    rows = db.execute(
        select(exams.c.id, exams.c.state, exams.c.report)
        .where(exams.c.patient == patient.id, exams.c.facility == user.facility)
        .order_by(exams.c.created.desc())
    ).all()
    audit(db, user, "HISTORY", patient.id)
    return {
        "patient": unseal(patient.details),
        "exams": [
            dict(id=r.id, **{**snapshot(unseal(r.report)), "review_status": r.state})
            for r in rows
        ],
    }


@router.put("/patients/{patient_id}/exams/{exam_id}")
def record(
    patient_id: UUID,
    exam_id: UUID,
    left: UploadFile,
    right: UploadFile,
    db=Depends(connection),
    user=Depends(clinical),
):
    patient = scoped(db, patients, patient_id, user, lock=True)
    key = str(exam_id)
    a, b = read_image(left), read_image(right)
    prior = db.execute(select(exams).where(exams.c.id == key)).first()
    if prior:
        if (
            prior.patient != patient.id
            or prior.facility != user.facility
            or cipher().decrypt(prior.left_image) != a
            or cipher().decrypt(prior.right_image) != b
        ):
            raise HTTPException(409, "Exam conflict")
        audit(db, user, "REPLAY", key)
        return {**snapshot(unseal(prior.report)), "review_status": prior.state}
    report = processing(a, b)
    claim = seal(report)
    db.execute(
        exams.insert().values(
            id=key,
            patient=patient.id,
            facility=user.facility,
            created=now(),
            state="PENDING",
            report=claim,
            left_image=cipher().encrypt(a),
            right_image=cipher().encrypt(b),
        )
    )
    audit(db, user, "SCREEN", key)
    return finish(db, key, user, a, b, report, claim)


def replace_report(db, key, user, old, new):
    changed = db.execute(
        update(exams)
        .where(
            exams.c.id == key,
            exams.c.facility == user.facility,
            exams.c.state == "PENDING",
            exams.c.report == old,
        )
        .values(report=new)
    )
    if changed.rowcount != 1:
        raise HTTPException(409, "Screening changed. Refresh the record.")


def finish(db, key, user, left, right, report, claim):
    # Release locks before expensive model work. The encrypted claim prevents
    # a late result from overwriting a newer attempt.
    db.commit()
    result = bilateral(left, right, pending=report)
    replace_report(db, key, user, claim, seal(result))
    audit(db, user, "INFERENCE_" + result["inference_status"], key)
    return result


@router.post("/exams/{exam_id}/retry")
def retry(exam_id: UUID, db=Depends(connection), user=Depends(clinical)):
    row = scoped(db, exams, exam_id, user, lock=True)
    previous = snapshot(unseal(row.report))
    if row.state != "PENDING" or previous["inference_status"] not in {
        "FAILED",
        "MANUAL_REVIEW",
    }:
        raise HTTPException(
            409, "Retry requires an unreviewed failed or manual screening."
        )
    from app.services import engine

    if not engine.version:
        raise HTTPException(503, engine.reason)
    left, right = cipher().decrypt(row.left_image), cipher().decrypt(row.right_image)
    report = processing(left, right, previous)
    claim = seal(report)
    replace_report(db, row.id, user, row.report, claim)
    audit(db, user, "RETRY", row.id)
    return finish(db, row.id, user, left, right, report, claim)


@router.get("/exams/{exam_id}/images/{side}")
def original(
    exam_id: UUID,
    side: Literal["LEFT", "RIGHT"],
    db=Depends(connection),
    user=Depends(clinical),
):
    row = scoped(db, exams, exam_id, user)
    audit(db, user, "VIEW_" + side, row.id)
    return Response(
        cipher().decrypt(row.left_image if side == "LEFT" else row.right_image),
        media_type="application/octet-stream",
        headers={"Cache-Control": "no-store"},
    )
