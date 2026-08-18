"""Construye AnalysisResponse en modo mock, respetando el parámetro `scenario`.

`scenario` indica qué servicio debe simular una falla:
- "none"           -> ambos disponibles (comportamiento por defecto)
- "classification" -> falla la clasificación, la segmentación responde normal
- "segmentation"   -> falla la segmentación, la clasificación responde normal
- "both"           -> ambos fallan

Los textos de error son exactos a propósito: los tests e2e de polysight-frontend
(`e2e/analysis.spec.ts`) buscan literalmente estas cadenas en pantalla.
"""

from __future__ import annotations

from PIL import Image

from polysight_api.mock_data import build_mock_mask_png_base64, build_mock_predictions
from polysight_api.models_info import CLASSIFICATION_MODEL_INFO, SEGMENTATION_MODEL_INFO
from polysight_api.schemas import (
    ClassificationResult,
    ImageInfo,
    Mask,
    Prediction,
    SegmentationResult,
    ServiceError,
    ServiceErrorCode,
    ServiceState,
)

CLASSIFICATION_UNAVAILABLE_MESSAGE = "El servicio de clasificación simulado no está disponible."
SEGMENTATION_UNAVAILABLE_MESSAGE = "El servicio de segmentación simulado no está disponible."

EXPERIMENTAL_WARNING = "Resultado experimental; no está validado para uso clínico."


def build_image_info(filename: str, content_type: str, image: Image.Image, size_bytes: int) -> ImageInfo:
    width, height = image.size
    return ImageInfo(
        filename=filename,
        content_type=content_type,
        width=width,
        height=height,
        size_bytes=size_bytes,
    )


def build_classification_result(*, fail: bool) -> ClassificationResult:
    if fail:
        return ClassificationResult(
            status=ServiceState.unavailable,
            error=ServiceError(
                code=ServiceErrorCode.service_unavailable,
                message=CLASSIFICATION_UNAVAILABLE_MESSAGE,
                retryable=True,
            ),
        )

    predictions = [Prediction(**item) for item in build_mock_predictions()]
    return ClassificationResult(
        status=ServiceState.available,
        model=CLASSIFICATION_MODEL_INFO,
        predictions=predictions,
        duration_ms=84.3,
        warning=EXPERIMENTAL_WARNING,
    )


def build_segmentation_result(*, fail: bool) -> SegmentationResult:
    if fail:
        return SegmentationResult(
            status=ServiceState.unavailable,
            error=ServiceError(
                code=ServiceErrorCode.service_unavailable,
                message=SEGMENTATION_UNAVAILABLE_MESSAGE,
                retryable=True,
            ),
        )

    data, coverage_ratio = build_mock_mask_png_base64()
    mask = Mask(data=data, width=256, height=256, threshold=0.5)
    return SegmentationResult(
        status=ServiceState.available,
        model=SEGMENTATION_MODEL_INFO,
        mask=mask,
        coverage_ratio=coverage_ratio,
        duration_ms=132.7,
        warning=EXPERIMENTAL_WARNING,
    )


def resolve_failures(scenario: str) -> tuple[bool, bool]:
    """Devuelve (falla_clasificacion, falla_segmentacion) según el scenario."""
    fail_classification = scenario in ("classification", "both")
    fail_segmentation = scenario in ("segmentation", "both")
    return fail_classification, fail_segmentation
