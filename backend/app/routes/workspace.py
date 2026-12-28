from collections import defaultdict
from io import BytesIO
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, func
from reportlab.pdfgen.canvas import Canvas
from openpyxl import Workbook

from app.registry import accounts, patients, events, exams, connection
from app.routes.registry import clinical, current, audit, scoped, unseal
from app.routes.referrals import directory
from app.routes.screening import read_image
from app.services.quality import retake_reason
from fastapi import UploadFile

router = APIRouter(prefix="/api/v1", tags=["website"])


@router.post("/quality")
def quality(image: UploadFile, user=Depends(clinical)):
    reason = retake_reason(read_image(image))
    return {
        "retake": reason,
        "message": reason
        or "Technical checks passed. Retinal suitability still requires review.",
    }


@router.get("/patients")
def listing(db=Depends(connection), user=Depends(clinical)):
    rows = db.execute(
        select(patients)
        .where(patients.c.facility == user.facility)
        .order_by(patients.c.consent_at.desc())
    ).all()
    audit(db, user, "PATIENT_LIST", user.id)
    return [unseal(row.details) for row in rows]


@router.get("/queue")
def queue(db=Depends(connection), user=Depends(clinical)):
    rows = db.execute(
        select(
            exams.c.id,
            exams.c.patient,
            exams.c.state,
            exams.c.created,
            patients.c.details,
        )
        .join(patients)
        .where(exams.c.facility == user.facility, patients.c.facility == user.facility)
        .order_by(exams.c.created.desc())
    ).all()
    actions = defaultdict(list)
    for event in db.execute(
        select(events)
        .where(events.c.facility == user.facility, events.c.notes.is_not(None))
        .order_by(events.c.created)
    ):
        actions[event.target].append(unseal(event.notes))
    audit(db, user, "QUEUE", user.id)
    return [
        dict(
            id=r.id,
            patient=r.patient,
            alias=unseal(r.details)["alias"],
            state=r.state,
            created=r.created,
            decisions=actions[r.id],
        )
        for r in rows
    ]


@router.get("/hospitals")
def hospitals(user=Depends(clinical)):
    return list(directory().values())


def pdf(lines):
    buf = BytesIO()
    doc = Canvas(buf, pagesize=(595, 842))
    doc.setTitle("DrishtiSetu screening")
    for i, line in enumerate(lines):
        if i and i % 30 == 0:
            doc.showPage()
        doc.drawString(36, 790 - (i % 30) * 24, line)
    doc.save()
    return Response(buf.getvalue(), media_type="application/pdf")


@router.get("/exams/{exam_id}/report.pdf")
def report(exam_id: UUID, db=Depends(connection), user=Depends(clinical)):
    row = scoped(db, exams, exam_id, user)
    data = unseal(row.report)
    audit(db, user, "PDF", row.id)
    lines = [
        "DrishtiSetu  /  Research screening record",
        "For specialist review. No diagnostic approval.",
        "Patient ID  " + row.patient,
        "Exam  " + row.id,
        data["screened_at"],
        "Model  " + data["model_version"],
        "Review  " + row.state,
    ]
    for eye in data["eyes"]:
        ai = eye["aiResult"]
        grade = (
            f"grade {ai['predictedLevel']}   score {ai['confidence']:.1%}"
            if ai
            else "No grade"
        )
        lines.append(f"{eye['eye']}   {eye['quality']['status']}   {grade}")
    for event in db.execute(
        select(events)
        .where(
            events.c.target == row.id,
            events.c.facility == user.facility,
            events.c.notes.is_not(None),
        )
        .order_by(events.c.created)
    ):
        decision = unseal(event.notes)
        lines.append("Clinician decision  " + decision["action"])
        if decision["hospital_id"]:
            lines.append("Hospital ID  " + decision["hospital_id"][:55])
        if decision["follow_up"]:
            lines.append("Follow-up  " + decision["follow_up"])
        for side in ("left", "right"):
            grade = decision[side + "_grade"]
            if grade is not None:
                lines.append(f"{side} clinician grade  {grade}")
    return pdf(lines)


@router.get("/admin")
def admin(db=Depends(connection), user=Depends(current)):
    if user.role != "admin":
        raise HTTPException(403, "Administrator required")
    audit(db, user, "ADMIN", user.id)
    return {
        "accounts": [
            dict(username=r.username, role=r.role, active=r.active)
            for r in db.execute(
                select(accounts).where(accounts.c.facility == user.facility)
            )
        ],
        "events": db.scalar(
            select(func.count())
            .select_from(events)
            .where(events.c.facility == user.facility)
        ),
    }


@router.get("/analytics")
def analytics(export: str = "", db=Depends(connection), user=Depends(current)):
    if user.role != "district":
        raise HTTPException(403, "District role required")
    groups = defaultdict(set)
    for row in db.execute(
        select(exams.c.patient, exams.c.created, exams.c.state, exams.c.report).where(
            exams.c.facility == user.facility
        )
    ):
        groups["Screened"].add(row.patient)
        groups[row.created.strftime("%Y-%m")].add(row.patient)
        groups[row.state].add(row.patient)
        levels = [
            e["aiResult"]["predictedLevel"]
            for e in unseal(row.report)["eyes"]
            if e["aiResult"]
        ]
        if levels:
            groups["Maximum eye grade " + str(max(levels))].add(row.patient)
    # Suppress small cells and small complements. Patients may occur in several groups.
    total = len(groups["Screened"])
    result = {
        k: len(v)
        for k, v in groups.items()
        if len(v) >= 10 and (k == "Screened" or total - len(v) >= 10)
    }
    audit(db, user, "AGGREGATE", user.id)
    if export == "pdf":
        return pdf(
            [
                "DrishtiSetu / Screened patients by group, not population prevalence",
                "Small cells suppressed. Groups may overlap.",
            ]
            + [f"{k}   {v}" for k, v in result.items()]
        )
    if export == "xlsx":
        book = Workbook()
        book.active.append(
            ["Group (overlapping, suppressed below 10)", "Screened patients"]
        )
        for item in result.items():
            book.active.append(list(item))
        buf = BytesIO()
        book.save(buf)
        return Response(
            buf.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    return result
