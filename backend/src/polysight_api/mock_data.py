"""Datos y utilidades del modo mock.

Las 16 clases y sus conteos vienen de ``polysight/docs/draft-notes.md`` (desglose por
clase del perfil ``main16``, verificado contra ``experiments/summary.csv``). Las
etiquetas en español son solo para presentación en el gateway mock; el modelo real
identifica cada clase por su ``class_id`` en inglés, igual que en HyperKvasir.
"""

from __future__ import annotations

import base64
import io
import math
from dataclasses import dataclass

from PIL import Image, ImageDraw

MAIN16_LABELS_ES: dict[str, str] = {
    "bbps-2-3": "Preparación intestinal buena (BBPS 2-3)",
    "polyps": "Pólipo",
    "cecum": "Ciego",
    "dyed-lifted-polyps": "Pólipo teñido (elevado)",
    "pylorus": "Píloro",
    "dyed-resection-margins": "Márgenes de resección teñidos",
    "z-line": "Línea Z",
    "retroflex-stomach": "Retroflexión gástrica",
    "bbps-0-1": "Preparación intestinal deficiente (BBPS 0-1)",
    "retroflex-rectum": "Retroflexión rectal",
    "esophagitis-a": "Esofagitis grado A",
    "ulcerative-colitis-grade-2": "Colitis ulcerativa grado 2",
    "esophagitis-b-d": "Esofagitis grado B-D",
    "ulcerative-colitis-grade-1": "Colitis ulcerativa grado 1",
    "ulcerative-colitis-grade-3": "Colitis ulcerativa grado 3",
    "impacted-stool": "Materia fecal impactada",
}

CLASSIFICATION_MODEL_ID = "main16-baseline-seed42"
SEGMENTATION_MODEL_ID = "unet-resnet34-baseline"


@dataclass(frozen=True)
class MockPrediction:
    class_id: str
    probability: float


# Top-3 mock determinista: tres clases distintas por construcción (nunca se repite una
# clase, igual que garantiza torch.topk sobre el vector de probabilidades real — ver
# polysight/src/polysight/predict.py).
DEFAULT_TOP3: tuple[MockPrediction, ...] = (
    MockPrediction("dyed-lifted-polyps", 0.92),
    MockPrediction("cecum", 0.05),
    MockPrediction("pylorus", 0.01),
)


def build_mock_predictions() -> list[dict[str, object]]:
    return [
        {
            "rank": index + 1,
            "class_id": item.class_id,
            "label": MAIN16_LABELS_ES[item.class_id],
            "probability": item.probability,
        }
        for index, item in enumerate(DEFAULT_TOP3)
    ]


def build_mock_mask_png_base64(width: int = 256, height: int = 256) -> tuple[str, float]:
    """Genera una máscara sintética (círculo centrado) y devuelve (base64, coverage_ratio).

    Es solo una demostración visual para el modo mock; no representa una predicción
    real de segmentación.
    """
    image = Image.new("L", (width, height), color=0)
    draw = ImageDraw.Draw(image)
    radius = min(width, height) * 0.28
    cx, cy = width / 2, height / 2
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=255)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")

    covered_pixels = math.pi * radius * radius
    coverage_ratio = round(covered_pixels / (width * height), 4)
    return encoded, coverage_ratio
