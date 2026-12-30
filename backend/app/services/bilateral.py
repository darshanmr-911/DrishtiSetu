from datetime import datetime, timezone, timedelta
from fastapi import HTTPException
from app.routes.screening import analyze
from app.services import engine


def ungraded(side, state, message):
    return dict(
        eye=side,
        status=state,
        aiResult=None,
        quality=dict(status="UNVERIFIED", action="REVIEW", message=message),
    )


def status(report):
    states = {eye["status"] for eye in report["eyes"]}
    if "PROCESSING" in states:
        started = datetime.fromisoformat(report["started_at"])
        if datetime.now(timezone.utc) - started < timedelta(minutes=3):
            return "PROCESSING"
        return "FAILED"
    if states == {"COMPLETED"}:
        return "COMPLETED"
    if "FAILED" in states or "ERROR" in states:
        return "FAILED"
    if "UNGRADABLE" in states:
        return "RETAKE"
    return "MANUAL_REVIEW"


def snapshot(report):
    state = status(report)
    if state == "FAILED":
        report["eyes"] = [
            ungraded(e["eye"], "FAILED", "Processing interrupted. Retry screening.")
            if e["status"] == "PROCESSING"
            else e
            for e in report["eyes"]
        ]
    return {**report, "inference_status": state}


def processing(left, right, previous=None):
    if left == right:
        raise HTTPException(422, "Select separate images for the left and right eyes.")
    previous = previous or {}
    saved = {e["eye"]: e for e in previous.get("eyes", []) if e.get("aiResult")}
    if saved and previous["model_version"] != engine.version:
        raise HTTPException(
            409, "Model changed. Start a new screening to preserve previous grades."
        )
    timestamp = datetime.now(timezone.utc).isoformat()
    return dict(
        screened_at=previous.get("screened_at", timestamp),
        started_at=timestamp,
        attempt=previous.get("attempt", 0) + 1,
        model_version=engine.version or "Unavailable",
        eyes=[
            saved.get(side) or ungraded(side, "PROCESSING", "Processing image.")
            for side in ("LEFT", "RIGHT")
        ],
        inference_status="PROCESSING",
        review_status="PENDING",
        retake=[],
        referral="AWAITING_CLINICIAN_DECISION",
    )


def bilateral(left: bytes, right: bytes, version=None, *, pending=None):
    report = pending or processing(left, right)
    for i, image in enumerate((left, right)):
        eye = report["eyes"][i]
        if eye.get("aiResult"):
            continue
        side = eye["eye"]
        try:
            result = analyze(image)
            if result.status != "UNGRADABLE" and (
                result.status != "COMPLETED" or not result.aiResult
            ):
                raise ValueError("Missing grade")
            result.eye = side
            report["eyes"][i] = result.model_dump(mode="json")
        except HTTPException as exc:
            if exc.status_code == 503 and not engine.version:
                report["eyes"][i] = ungraded(side, "MANUAL_REVIEW", engine.reason)
            else:
                report["eyes"][i] = ungraded(
                    side,
                    "FAILED",
                    "Inference failed. Retry or request specialist review.",
                )
        except Exception as exc:
            engine.log.error("Processing failed (%s)", type(exc).__name__)
            report["eyes"][i] = ungraded(
                side, "FAILED", "Image processing failed. Retry or replace the image."
            )
    report["retake"] = [e["eye"] for e in report["eyes"] if e["status"] == "UNGRADABLE"]
    return snapshot(report)
