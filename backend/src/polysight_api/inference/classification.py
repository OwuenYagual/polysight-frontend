"""Fase 2 — servicio de inferencia real de clasificación.

Espejo fiel de la lógica ya verificada en `predict()` de
`polysight/src/polysight/predict.py`, `polysight/src/polysight/model.py`
(`build_model`) y `polysight/src/polysight/data/dataset.py` (`build_transforms`).
Cualquier diferencia de comportamiento respecto a `polysight-predict` para la misma
imagen y el mismo checkpoint es un defecto de este módulo, no una decisión de diseño.

Convertido de un script de una sola llamada a un servicio de vida larga: el checkpoint,
el modelo y la transformación se cargan una sola vez en `ClassificationService.load()`
(llamado desde el `lifespan` de la app — ver `polysight_api/app.py`), siguiendo el
ciclo de vida descrito en `polysight/docs/fastapi-api-handoff.md`.

Estado: implementado y probado con un checkpoint sintético de arquitectura idéntica
(ver `tests/test_remote_inference.py`), pero **nunca ejecutado contra el checkpoint
real** `main16-baseline-seed42` — eso requiere que el archivo `best.pt` exista en el
entorno de ejecución. Antes de confiar en esta ruta para la entrega final, hay que
correr la prueba de paridad descrita en `polysight/docs/fastapi-local-poc.md` contra
`polysight-predict`.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

import torch
from PIL import Image
from torch import nn
from torchvision import transforms
from torchvision.models import efficientnet_b0


class ClassificationServiceError(RuntimeError):
    """Error de arranque o de inferencia del servicio de clasificación."""


def _sha256_of_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _build_model(num_classes: int, dropout: float) -> nn.Module:
    # Mismo patrón que polysight/src/polysight/model.py::build_model, pero siempre con
    # pretrained=False: los pesos los trae el checkpoint, nunca se descargan de
    # Internet (ver docs/fastapi-api-handoff.md, sección "Dependencias iniciales").
    model = efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(p=dropout), nn.Linear(in_features, num_classes))
    return model


def _build_test_transform(image_size: int) -> transforms.Compose:
    # Idéntico a build_transforms(image_size)["test"] en
    # polysight/src/polysight/data/dataset.py.
    normalization = transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225))
    return transforms.Compose(
        [
            transforms.Resize(256),
            transforms.CenterCrop(image_size),
            transforms.ToTensor(),
            normalization,
        ]
    )


@dataclass(frozen=True)
class ClassificationPrediction:
    rank: int
    class_id: str
    probability: float


class ClassificationService:
    """Carga única del checkpoint; predicción reutilizable por solicitud."""

    def __init__(self) -> None:
        self._device: torch.device | None = None
        self._model: nn.Module | None = None
        self._transform: transforms.Compose | None = None
        self._classes: list[str] | None = None
        self._model_id: str | None = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def load(self, *, checkpoint_path: str, expected_sha256: str | None, model_id: str) -> None:
        path = Path(checkpoint_path)
        if not path.is_file():
            raise ClassificationServiceError(f"No existe el checkpoint de clasificación: {path}")

        if expected_sha256:
            actual = _sha256_of_file(path)
            if actual != expected_sha256:
                raise ClassificationServiceError(
                    f"SHA-256 inválido para {path}: {actual} != {expected_sha256}"
                )

        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        checkpoint = torch.load(path, map_location=self._device, weights_only=False)

        try:
            classes: list[str] = checkpoint["classes"]
            config = checkpoint["config"]
            model_state = checkpoint["model_state"]
        except KeyError as exc:
            raise ClassificationServiceError(
                f"El checkpoint no tiene el formato esperado (falta la clave {exc})."
            ) from exc

        dropout = float(config["model"].get("dropout", 0.2))
        image_size = int(config["data"]["image_size"])

        model = _build_model(len(classes), dropout)
        model.load_state_dict(model_state)
        model.to(self._device).eval()

        self._model = model
        self._transform = _build_test_transform(image_size)
        self._classes = classes
        self._model_id = model_id

    def predict(self, image_bytes: bytes, *, top_k: int = 3) -> list[ClassificationPrediction]:
        if self._model is None or self._transform is None or self._classes is None:
            raise ClassificationServiceError("El servicio de clasificación no está cargado.")

        k = min(top_k, len(self._classes))
        with Image.open(io.BytesIO(image_bytes)) as image:
            tensor = self._transform(image.convert("RGB")).unsqueeze(0).to(self._device)

        with torch.inference_mode():
            probabilities = torch.softmax(self._model(tensor), dim=1)[0]
            values, indices = probabilities.topk(k)

        return [
            ClassificationPrediction(rank=rank, class_id=self._classes[index], probability=float(value))
            for rank, (value, index) in enumerate(
                zip(values.cpu().tolist(), indices.cpu().tolist(), strict=True), start=1
            )
        ]
