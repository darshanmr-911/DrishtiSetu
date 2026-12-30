from pydantic import BaseModel, Field
from typing import Optional, Literal

class QualityDetail(BaseModel):
    status: Literal['GOOD', 'BORDERLINE', 'UNGRADABLE']
    score: float = 0.0
    focusScore: float = 0.0
    illuminationScore: float = 0.0
    fovScore: float = 0.0
    fovFraction: float = 0.0
    action: Literal['PROCEED', 'ENHANCE', 'RECAPTURE']
    message: str = ""

class AiResult(BaseModel):
    predictedLevel: int = Field(ge=0, le=4)
    predictedClass: str = Field(min_length=1, max_length=80)
    confidence: float = Field(ge=0, le=1)
    referable: bool | None
    referralStatus: Literal['REFERABLE', 'NON-REFERABLE'] | None
    recommendation: str

class Explainability(BaseModel):
    type: str = "GRAD_CAM"
    image: str

class ScreeningResponse(BaseModel):
    eye: Literal["LEFT", "RIGHT"] | None = None
    screeningId: str
    status: Literal['COMPLETED', 'UNGRADABLE', 'ERROR']
    quality: QualityDetail
    processedImage: Optional[str] = None
    aiResult: Optional[AiResult] = None
    explainability: Optional[Explainability] = None

class ExplanationRequest(BaseModel):
    screeningId: str
    status: Literal['COMPLETED', 'UNGRADABLE', 'ERROR']
    quality: QualityDetail
    aiResult: Optional[AiResult] = None
    explainability: Optional[Explainability] = None

class ExplanationResponse(BaseModel):
    success: bool
    explanation: Optional[str] = None
    model: str = "gemini-2.5-flash-lite"
    disclaimer: str = "This explanation is generated from the AI screening output and model-attention visualization. It does not replace professional clinical evaluation."
    error: Optional[str] = None
