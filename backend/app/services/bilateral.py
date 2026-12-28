from datetime import datetime, timezone
from fastapi import HTTPException
from app.routes.screening import analyze


def bilateral(left: bytes, right: bytes, version: str):
    if left == right:
        raise HTTPException(422, "Select separate images for the left and right eyes.")
    eyes = []
    for side, image in (("LEFT", left), ("RIGHT", right)):
        result = analyze(image)
        result.eye = side
        eyes.append(result.model_dump(mode="json"))
    return {
        "screened_at": datetime.now(timezone.utc).isoformat(),
        "model_version": version,
        "eyes": eyes,
        "review_status": "PENDING",
        "retake": [eye["eye"] for eye in eyes if eye["status"] == "UNGRADABLE"],
        "referral": "AWAITING_CLINICIAN_DECISION",
    }
