"""Punto de entrada de FastAPI. `uvicorn polysight_api.app:app --port 8000`."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from polysight_api import routes
from polysight_api.errors import AnalysisRequestError
from polysight_api.inference.classification import (
    ClassificationService,
)
from polysight_api.inference.classification_api import ClassificationApiService
from polysight_api.inference.segmentation import (
    SegmentationService,
)
from polysight_api.mock_data import CLASSIFICATION_MODEL_ID, SEGMENTATION_MODEL_ID
from polysight_api.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.settings = settings
    app.state.classification_service = ClassificationService()
    app.state.segmentation_service = SegmentationService()

    if settings.mode == "remote":
        if settings.classification_api_url:
            app.state.classification_service = ClassificationApiService(
                base_url=settings.classification_api_url,
                token=settings.classification_api_token,
                timeout_seconds=settings.classification_api_timeout_seconds,
            )
        elif settings.classification_checkpoint_path:
            app.state.classification_service.load(
                checkpoint_path=settings.classification_checkpoint_path,
                expected_sha256=settings.classification_checkpoint_sha256,
                model_id=CLASSIFICATION_MODEL_ID,
            )
        if settings.segmentation_checkpoint_path:
            app.state.segmentation_service.load(
                checkpoint_path=settings.segmentation_checkpoint_path,
                expected_sha256=settings.segmentation_checkpoint_sha256,
                model_id=SEGMENTATION_MODEL_ID,
                threshold=settings.segmentation_threshold,
            )

    try:
        yield
    finally:
        close = getattr(app.state.classification_service, "close", None)
        if close is not None:
            close()


app = FastAPI(
    title="PolySight API Gateway",
    description=(
        "Gateway que combina clasificación y segmentación de PolySight para "
        "polysight-frontend. Uso académico — no constituye diagnóstico clínico."
    ),
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(routes.router)


@app.exception_handler(AnalysisRequestError)
async def handle_analysis_request_error(request: Request, exc: AnalysisRequestError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code.value,
                "message": exc.message,
                "retryable": exc.retryable,
            }
        },
    )
