"""Endpoints HTTP. La orquestación de inferencia real vive en `remote_service.py`
(Fase 4); este módulo solo valida la solicitud y elige entre mock y remote según
`settings.mode` — nunca contiene lógica de PyTorch directamente.
"""

from __future__ import annotations

import io
import uuid

from fastapi import APIRouter, Form, Request, UploadFile
from PIL import Image, UnidentifiedImageError

from polysight_api import errors, mock_service, remote_service
from polysight_api.models_info import CLASSIFICATION_MODEL_INFO, SEGMENTATION_MODEL_INFO
from polysight_api.schemas import (
    AnalysisResponse,
    AnalysisScenario,
    GatewayHealth,
    GatewayServices,
    ModelsResponse,
    ServiceState,
)

router = APIRouter(prefix="/api/v1")

SUPPORTED_CONTENT_TYPES = {"image/png", "image/jpeg"}


@router.get("/health", response_model=GatewayHealth)
def get_health(request: Request) -> GatewayHealth:
    settings = request.app.state.settings
    if settings.mode == "remote":
        classification_state = (
            ServiceState.available
            if request.app.state.classification_service.is_loaded
            else ServiceState.unavailable
        )
        segmentation_state = (
            ServiceState.available
            if request.app.state.segmentation_service.is_loaded
            else ServiceState.unavailable
        )
    else:
        # En modo mock ambos servicios se reportan disponibles por construcción.
        classification_state = ServiceState.available
        segmentation_state = ServiceState.available

    overall = (
        "available"
        if classification_state == ServiceState.available and segmentation_state == ServiceState.available
        else "degraded"
    )
    return GatewayHealth(
        status=overall,  # type: ignore[arg-type]
        mode=settings.mode,  # type: ignore[arg-type]
        services=GatewayServices(classification=classification_state, segmentation=segmentation_state),
    )


@router.get("/models", response_model=ModelsResponse)
def get_models(request: Request) -> ModelsResponse:
    settings = request.app.state.settings
    return ModelsResponse(
        mode=settings.mode,  # type: ignore[arg-type]
        mock=settings.mode == "mock",
        classification=CLASSIFICATION_MODEL_INFO,
        segmentation=SEGMENTATION_MODEL_INFO,
    )


@router.post("/analyses", response_model=AnalysisResponse)
async def analyze_image(
    request: Request,
    image: UploadFile,
    scenario: AnalysisScenario = Form(default="none"),  # noqa: B008 (patrón estándar de FastAPI)
) -> AnalysisResponse:
    settings = request.app.state.settings

    content_type = image.content_type or ""
    if content_type not in SUPPORTED_CONTENT_TYPES:
        raise errors.unsupported_media_type(
            f"Tipo de imagen no soportado: '{content_type}'. Use JPEG o PNG."
        )

    raw_bytes = await image.read()
    size_bytes = len(raw_bytes)
    max_bytes = int(settings.max_image_mb * 1024 * 1024)
    if size_bytes > max_bytes:
        raise errors.image_too_large(
            f"La imagen pesa {size_bytes} bytes; el límite es {max_bytes} bytes."
        )

    try:
        pil_image = Image.open(io.BytesIO(raw_bytes))
        pil_image.verify()
        # Pillow exige reabrir el buffer después de verify() para leer tamaño real.
        pil_image = Image.open(io.BytesIO(raw_bytes))
        pil_image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise errors.invalid_image(f"No fue posible decodificar la imagen: {exc}") from exc

    image_info = mock_service.build_image_info(
        filename=image.filename or "imagen", content_type=content_type,
        image=pil_image, size_bytes=size_bytes,
    )

    if settings.mode == "remote":
        classification_result, segmentation_result = await remote_service.build_remote_results(
            request.app.state.classification_service,
            request.app.state.segmentation_service,
            raw_bytes,
        )
        return AnalysisResponse(
            request_id=str(uuid.uuid4()),
            mock=False,
            image=image_info,
            classification=classification_result,
            segmentation=segmentation_result,
        )

    fail_classification, fail_segmentation = mock_service.resolve_failures(scenario)
    return AnalysisResponse(
        request_id=str(uuid.uuid4()),
        mock=True,
        image=image_info,
        classification=mock_service.build_classification_result(fail=fail_classification),
        segmentation=mock_service.build_segmentation_result(fail=fail_segmentation),
    )
