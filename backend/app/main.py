from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.services import engine
from app.routes import referrals, registry, screening, workspace

app = FastAPI(title="DrishtiSetu API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.allowed_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def private_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
    return response


app.include_router(screening.router)
app.include_router(registry.router)
app.include_router(referrals.router)
app.include_router(workspace.router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "drishtisetu-backend",
        "matlab": "compiled" if engine.matlab_service.pkg is not None else "not_connected",
        "model_version": engine.version,
        "model_status": "ready" if engine.version else engine.reason,
    }


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Pydantic error objects may contain passwords or clinical form inputs.
    return JSONResponse(
        {"detail": "Invalid or missing request fields"}, status_code=422
    )


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse({"detail": "Record conflict"}, status_code=409)
