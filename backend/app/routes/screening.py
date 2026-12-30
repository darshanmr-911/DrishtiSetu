from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.schemas import ScreeningResponse, ExplanationRequest, ExplanationResponse
from app.services.matlab_service import MatlabScreeningService
from app.services.explanation_service import ExplanationService
from typing import Literal
from uuid import uuid4
from app.schemas import QualityDetail
from app.services.quality import retake_reason
from app.config import settings
from app.utils.image_utils import validate_image_format

router = APIRouter()
matlab_service = MatlabScreeningService(mode=settings.matlab_mode)
explanation_service = ExplanationService()

@router.post("/api/v1/screenings", response_model=ScreeningResponse)
def create_screening(
    image: UploadFile = File(...),
    patient_id: str = Form(None),
    eye: Literal["LEFT", "RIGHT"] | None = Form(None)
):
    result = analyze(read_image(image), patient_id)
    return result.model_copy(update={"eye": eye})


def read_image(image: UploadFile) -> bytes:
    limit = 12 * 1024 * 1024
    contents = image.file.read(limit + 1)
    if len(contents) > limit:
        raise HTTPException(413, "Image exceeds 12 MiB.")
    
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")
    
    if not validate_image_format(contents):
        raise HTTPException(status_code=400, detail="Unsupported image format or corrupted file. Use a single JPEG, PNG or WebP up to 20 megapixels.")

    return contents


def analyze(contents: bytes, patient_id=None) -> ScreeningResponse:
    reason = retake_reason(contents)
    if reason:
        return ScreeningResponse(
            screeningId=str(uuid4()), status="UNGRADABLE",
            quality=QualityDetail(status="UNGRADABLE", action="RECAPTURE", message=reason)
        )

    try:
        response = matlab_service.screen_image(contents, patient_id)
        return response
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal screening processing failure.")

@router.post("/api/v1/explain", response_model=ExplanationResponse)
def explain_result(request: ExplanationRequest):
    return explanation_service.explain(request)
