"""Metadatos de los modelos, para GET /api/v1/models y para poblar ClassificationResult
/ SegmentationResult.model en cada análisis.

Las métricas son las oficiales, verificadas contra el repositorio correspondiente (ver
polysight/docs/results.md y polysight-seg/docs/results/unet-resnet34-baseline-history.csv).
"""

from __future__ import annotations

from polysight_api.mock_data import CLASSIFICATION_MODEL_ID, SEGMENTATION_MODEL_ID
from polysight_api.schemas import ModelInfo

CLASSIFICATION_MODEL_INFO = ModelInfo(
    id=CLASSIFICATION_MODEL_ID,
    version="1",
    task="classification",
    display_name="PolySight Clasificación (main16)",
    metrics={
        "macro_f1_test": 0.8521002634453307,
        "accuracy_test": 0.9191597708465945,
        "top3_accuracy_test": 0.996817,
    },
    limitations=[
        "Uso académico — no constituye diagnóstico ni recomendación clínica.",
        "Entrenado únicamente sobre HyperKvasir; sin validación externa.",
    ],
)

SEGMENTATION_MODEL_INFO = ModelInfo(
    id=SEGMENTATION_MODEL_ID,
    version="1",
    task="segmentation",
    display_name="PolySight Segmentación (U-Net/ResNet-34)",
    metrics={
        "dice_validation": 0.8977634135250631,
    },
    limitations=[
        "Uso académico — no constituye diagnóstico ni recomendación clínica.",
        "El conjunto de test de segmentación aún no ha sido evaluado.",
    ],
)
