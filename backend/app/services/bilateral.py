from datetime import datetime, timezone
from fastapi import HTTPException
from app.routes.screening import analyze
from app.services.quality import retake_reason
from app.config import settings


def bilateral(left: bytes, right: bytes, version: str):
    if left == right:
        raise HTTPException(422, "Select separate images for the left and right eyes.")
    eyes = []
    for side, image in (("LEFT", left), ("RIGHT", right)):
        if settings.matlab_mode == "disabled" and not retake_reason(image):
            eyes.append(
                {
                    "eye": side,
                    "status": "MANUAL_REVIEW",
                    "aiResult": None,
                    "quality": {
                        "status": "UNVERIFIED",
                        "action": "REVIEW",
                        "message": "Technical checks passed. AI unavailable. Specialist assessment required.",
                    },
                }
            )
            continue
        result = analyze(image)
        result.eye = side
        eyes.append(result.model_dump(mode="json"))
    return {
        "screened_at": datetime.now(timezone.utc).isoformat(),
        "model_version": "Unavailable (manual review)"
        if settings.matlab_mode == "disabled"
        else version,
        "eyes": eyes,
        "review_status": "PENDING",
        "retake": [eye["eye"] for eye in eyes if eye["status"] == "UNGRADABLE"],
        "referral": "AWAITING_CLINICIAN_DECISION",
    }
