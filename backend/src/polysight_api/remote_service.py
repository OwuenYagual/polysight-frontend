"""Arma AnalysisResponse en modo remote, a partir de los servicios reales de
`inference/classification.py` e `inference/segmentation.py` (Fase 4: orquestación).

Ejecuta ambos modelos en paralelo (recomendación explícita de
`polysight/docs/classification-segmentation-video-app.md`, sección "Ejecución paralela
o independiente") y captura errores por servicio sin que uno tumbe al otro — mismo
contrato de `status` que ya implementa `mock_service.py`, para que el conmutador
mock/remote no cambie la forma de la respuesta que ve el frontend.
"""

from __future__ import annotations

import asyncio
import base64
import time

from polysight_api.inference.classification import (
    ClassificationService,
    ClassificationServiceError,
)
from polysight_api.inference.segmentation import (
    SegmentationService,
    SegmentationServiceError,
)
from polysight_api.mock_data import MAIN16_LABELS_ES
from polysight_api.mock_service import EXPERIMENTAL_WARNING
from polysight_api.models_info import CLASSIFICATION_MODEL_INFO, SEGMENTATION_MODEL_INFO
from polysight_api.schemas import (
    ClassificationResult,
    Mask,
    Prediction,
    SegmentationResult,
    ServiceError,
    ServiceErrorCode,
    ServiceState,
)


def _run_classification(service: ClassificationService, image_bytes: bytes) -> ClassificationResult:
    start = time.perf_counter()
    try:
        predictions = service.predict(image_bytes)
    except ClassificationServiceError as exc:
        return ClassificationResult(
            status=ServiceState.unavailable,
            error=ServiceError(
                code=ServiceErrorCode.service_unavailable,
                message=f"El servicio de clasificación real no está disponible: {exc}",
                retryable=True,
            ),
        )
    except Exception as exc:  # noqa: BLE001 — cualquier fallo de PyTorch se reporta, no se propaga
        return ClassificationResult(
            status=ServiceState.invalid_response,
            error=ServiceError(
                code=ServiceErrorCode.invalid_model_response,
                message=f"El modelo de clasificación devolvió un resultado inválido: {exc}",
                retryable=False,
            ),
        )

    duration_ms = (time.perf_counter() - start) * 1000
    return ClassificationResult(
        status=ServiceState.available,
        model=CLASSIFICATION_MODEL_INFO,
        predictions=[
            Prediction(
                rank=item.rank,
                class_id=item.class_id,
                label=MAIN16_LABELS_ES.get(item.class_id, item.class_id),
                probability=item.probability,
            )
            for item in predictions
        ],
        duration_ms=round(duration_ms, 2),
        warning=EXPERIMENTAL_WARNING,
    )


def _run_segmentation(service: SegmentationService, image_bytes: bytes) -> SegmentationResult:
    start = time.perf_counter()
    try:
        result = service.predict(image_bytes)
    except SegmentationServiceError as exc:
        return SegmentationResult(
            status=ServiceState.unavailable,
            error=ServiceError(
                code=ServiceErrorCode.service_unavailable,
                message=f"El servicio de segmentación real no está disponible: {exc}",
                retryable=True,
            ),
        )
    except Exception as exc:  # noqa: BLE001
        return SegmentationResult(
            status=ServiceState.invalid_response,
            error=ServiceError(
                code=ServiceErrorCode.invalid_model_response,
                message=f"El modelo de segmentación devolvió un resultado inválido: {exc}",
                retryable=False,
            ),
        )

    duration_ms = (time.perf_counter() - start) * 1000
    encoded = base64.b64encode(result.mask_png_bytes).decode("ascii")
    return SegmentationResult(
        status=ServiceState.available,
        model=SEGMENTATION_MODEL_INFO,
        mask=Mask(data=encoded, width=result.width, height=result.height, threshold=result.threshold),
        coverage_ratio=result.coverage_ratio,
        duration_ms=round(duration_ms, 2),
        warning=EXPERIMENTAL_WARNING,
    )


async def build_remote_results(
    classification_service: ClassificationService,
    segmentation_service: SegmentationService,
    image_bytes: bytes,
) -> tuple[ClassificationResult, SegmentationResult]:
    classification_task = asyncio.to_thread(_run_classification, classification_service, image_bytes)
    segmentation_task = asyncio.to_thread(_run_segmentation, segmentation_service, image_bytes)
    classification_result, segmentation_result = await asyncio.gather(classification_task, segmentation_task)
    return classification_result, segmentation_result
