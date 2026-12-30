"""Facility-scoped screening export using the exam's saved results."""

from datetime import datetime, timedelta, timezone
from io import BytesIO

from PIL import Image, ImageOps
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen.canvas import Canvas

INK = "#123449"
TEAL = "#08756C"
MUTED = "#455F70"
IST = timezone(timedelta(hours=5, minutes=30))


def screening_pdf(row, alias, data, images, decisions):
    output = BytesIO()
    doc = Canvas(output, pagesize=(595, 842))
    doc.setTitle("DrishtiSetu | Retinal screening record")

    def text(x, y, value, size=10, color=INK, bold=False, width=510):
        font = "Helvetica-Bold" if bold else "Helvetica"
        value = " ".join(str(value).split())
        if doc.stringWidth(value, font, size) > width:
            while value and doc.stringWidth(value + "...", font, size) > width:
                value = value[:-1]
            value += "..."
        doc.setFillColor(color)
        doc.setFont(font, size)
        doc.drawString(x, y, value)

    def page():
        doc.setFillColor("#FFFFFF")
        doc.rect(0, 0, 595, 842, fill=1, stroke=0)
        doc.setFillColor(INK)
        doc.rect(0, 760, 595, 82, fill=1, stroke=0)
        text(36, 807, "DrishtiSetu", 19, "#FFFFFF", True)
        text(36, 783, "Retinal screening record", 12, "#ACE5DD")
        text(425, 807, "RESEARCH ONLY", 10, "#ACE5DD", True)
        text(425, 783, f"Page {doc.getPageNumber()}", 10, "#FFFFFF")
        text(36, 734, "Exam ID", 10, MUTED)
        text(111, 734, row.id)
        doc.setStrokeColor("#CCDDE1")
        doc.line(36, 59, 559, 59)
        text(
            36,
            36,
            "For specialist review only. AI scores are research outputs, not confirmed diagnoses.",
            10,
            MUTED,
        )

    page()
    stamp = datetime.fromisoformat(data["screened_at"]).astimezone(IST)
    text(362, 734, stamp.strftime("%d %b %Y  /  %H:%M IST"), 10, MUTED)
    text(36, 714, "Patient ID", 10, MUTED)
    text(111, 714, row.patient)
    text(36, 694, "Alias", 10, MUTED)
    text(111, 694, alias, 10, INK, True, 440)
    doc.setFillColor("#E5F5F1")
    doc.roundRect(36, 620, 523, 56, 8, fill=1, stroke=0)
    text(49, 654, "Review status", 10, TEAL, True)
    text(151, 654, row.state.replace("_", " ").title(), 11, INK, True)
    text(
        320,
        654,
        "Inference: " + data["inference_status"].replace("_", " ").title(),
        10,
        TEAL,
        True,
    )
    text(49, 633, "AI model", 10, TEAL, True)
    text(151, 633, data["model_version"], width=392)

    for eye in data["eyes"]:
        side = eye["eye"]
        x = 36 if side == "LEFT" else 305
        text(x, 589, side.title() + " eye", 15, INK, True)
        doc.setFillColor("#102333")
        doc.roundRect(x, 353, 254, 222, 7, fill=1, stroke=0)
        with Image.open(BytesIO(images[side])) as source:
            preview = ImageOps.exif_transpose(source)
            preview.thumbnail((900, 800))
            doc.drawImage(
                ImageReader(preview.convert("RGB")),
                x + 4,
                357,
                246,
                214,
                preserveAspectRatio=True,
                anchor="c",
            )
        ai = eye["aiResult"]
        retake = eye["status"] == "UNGRADABLE"
        quality = eye["quality"]
        label = (
            eye["status"].replace("_", " ").title()
            if eye["status"] in {"MANUAL_REVIEW", "FAILED", "PROCESSING"}
            else "Retake requested"
            if retake
            else "Quality: " + quality["status"]
        )
        text(x, 330, label, 11, "#98460C" if retake else TEAL, True, 250)
        result = (
            f"AI grade {ai['predictedLevel']}  /  Confidence {ai['confidence']:.1%}"
            if ai
            else "No AI grade recorded"
        )
        text(x, 310, result, 11, INK, True)
        message = ai["predictedClass"] if ai else quality["message"]

        for i, line in enumerate(simpleSplit(message, "Helvetica", 10, 245)[:4]):
            text(x, 290 - i * 13, line, 10, MUTED, width=245)

    text(36, 218, "Clinician review", 15, INK, True)
    y = 192
    if not decisions:
        text(36, y, "No clinician decision recorded for this exam.", 11, MUTED)
    for decision in decisions:
        if y < 138:
            doc.showPage()
            page()
            text(36, 695, "Clinician review continued", 15, INK, True)
            y = 670
        text(36, y, decision["action"].title(), 11, TEAL, True)
        for x, side in ((175, "left"), (360, "right")):
            grade = decision[side + "_grade"]
            text(
                x,
                y,
                f"{side.title()} grade: {grade if grade is not None else 'Unrecorded'}",
            )
        y -= 18
        for key, label in (("hospital_id", "Hospital ID"), ("follow_up", "Follow-up")):
            if decision.get(key):
                text(36, y, f"{label}: {decision[key]}", 10, MUTED)
                y -= 16
        y -= 12
    doc.save()
    return output.getvalue()
