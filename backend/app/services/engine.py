"""One model per process. Unavailable engines never produce scores."""

import logging
from uuid import uuid4
from fastapi import HTTPException
from app.config import settings
from app.schemas import AiResult, Explainability, QualityDetail, ScreeningResponse
from app.services.matlab_service import MatlabScreeningService, array_to_base64

log = logging.getLogger("uvicorn.error")
matlab_service = MatlabScreeningService("disabled")
classifier = None
version = None
reason = "AI grading is disabled. Specialist review required."

try:
    if settings.research_model_dir and settings.matlab_mode != "disabled":
        reason = "Conflicting model settings. Configure a single engine."
    elif settings.research_model_dir:
        from research.inference import Classifier

        classifier = Classifier(settings.research_model_dir)
        version = classifier.version
    elif settings.matlab_mode == "compiled" and settings.model_version.strip():
        matlab_service = MatlabScreeningService("compiled")
        version = settings.model_version.strip()
    elif settings.matlab_mode != "disabled":
        reason = "Check MATLAB_MODE and the compiled MODEL_VERSION."
except FileNotFoundError:
    reason = (
        "Model files missing. Install the matching checkpoint and calibration files."
    )
except ImportError:
    reason = "Model dependencies missing. Check the research installation."
except Exception as exc:
    log.error("Model initialization failed (%s)", type(exc).__name__)
    reason = "Model initialization failed. Check the runtime, weights and calibration."
log.info("Screening engine: %s", version or reason)


def infer(content, patient_id=None):
    if not version:
        raise HTTPException(503, reason)
    if classifier is None:
        return matlab_service.screen_image(content, patient_id)

    from research.inference import LABELS

    level, score, processed, image = classifier.predict(content)
    response = ScreeningResponse(
        screeningId=str(uuid4()),
        status="COMPLETED",
        quality=QualityDetail(
            status="GOOD",
            action="PROCEED",
            message="Technical checks passed. Specialist assessment required.",
        ),
        aiResult=AiResult(
            predictedLevel=level,
            predictedClass=LABELS[level],
            confidence=score,
            referable=None,
            referralStatus=None,
            recommendation="Specialist review required.",
        ),
    )
    try:
        heatmap = classifier.heatmap(image)
        if heatmap is not None:
            base = array_to_base64(processed)
            overlay = array_to_base64(heatmap)
            if base and overlay:
                response.processedImage = base
                response.explainability = Explainability(type="GRAD_CAM", image=overlay)
    except Exception as exc:
        log.warning("Grad-CAM unavailable (%s)", type(exc).__name__)
    return response
