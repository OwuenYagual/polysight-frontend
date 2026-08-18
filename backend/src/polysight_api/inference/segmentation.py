"""Fase 3 — servicio de inferencia real de segmentación.

A diferencia de clasificación, `polysight-seg` no tiene un script de inferencia
equivalente a `predict.py`. Este módulo se construyó a partir de tres fuentes, citadas
explícitamente para que cualquier revisor pueda verificar la fidelidad:

- Arquitectura: `polysight-seg/src/polysight_seg/models/factory.py::build_model` —
  `segmentation_models_pytorch.Unet(encoder_name="resnet34", encoder_weights=...,
  in_channels=3, classes=1, activation=None)`.
- Postprocesamiento y forma de entrada/salida:
  `polysight-seg/configs/models/unet-resnet34.yaml` — entrada `[3, 256, 256]`, salida
  `[1, 256, 256]` en logits, `postprocessing: sigmoid_then_threshold`,
  `initial_threshold: 0.5`.
- Transformación de imagen (sin augmentación, caso test):
  `polysight-seg/configs/data/kvasir-seg.yaml` +
  `polysight-seg/src/polysight_seg/data/transforms.py::build_transforms` — resize a
  256×256, normalización ImageNet (mean/std estándar).
- Formato y verificación del checkpoint:
  `polysight-seg/src/polysight_seg/training/checkpointing.py`
  (`verify_checkpoint_hash` + `load_training_checkpoint`) — requiere un archivo sidecar
  `<checkpoint>.sha256` con el formato `"<hash>  <nombre_de_archivo>\\n"`,
  `schema_version == 1`, `kind == "polysight-training-checkpoint"` y clave
  `model_state`. Este módulo reimplementa esa verificación en vez de importar
  `polysight_seg` como dependencia, para no acoplar este repo a otro fuera del
  monorepo (ver NOTES.md).

**Advertencia importante:** esta ruta de código nunca se ha ejecutado contra el
checkpoint real. No existe ningún script previo en `polysight-seg` con el cual hacer
una prueba de paridad — por eso el propio equipo tampoco ha evaluado ese checkpoint
sobre test todavía (ver `polysight-seg/PHASE_CURRENT.md`, Fase 6). Solo se validó con
un checkpoint sintético de arquitectura idéntica pero pesos aleatorios
(`tests/test_remote_inference.py`), que confirma que el código carga, ejecuta un
forward pass y postprocesa una máscara sin errores — no que la máscara resultante sea
correcta. Antes de usar esto en la entrega final, alguien del equipo debe validar
manualmente al menos una predicción contra una máscara conocida de Kvasir-SEG.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn

CHECKPOINT_SCHEMA_VERSION = 1
CHECKPOINT_KIND = "polysight-training-checkpoint"

INPUT_SIZE = 256
NORMALIZATION_MEAN = (0.485, 0.456, 0.406)
NORMALIZATION_STD = (0.229, 0.224, 0.225)
DEFAULT_THRESHOLD = 0.5


class SegmentationServiceError(RuntimeError):
    """Error de arranque o de inferencia del servicio de segmentación."""


def _sha256_of_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_checkpoint_sidecar(path: Path) -> None:
    """Reimplementación fiel de
    polysight_seg.training.checkpointing.verify_checkpoint_hash."""
    sidecar = path.with_suffix(f"{path.suffix}.sha256")
    if not sidecar.is_file():
        raise SegmentationServiceError(f"Falta el hash del checkpoint: {sidecar}")
    fields = sidecar.read_text(encoding="utf-8").strip().split()
    if len(fields) != 2 or fields[1] != path.name:
        raise SegmentationServiceError(f"Formato SHA-256 inválido: {sidecar}")
    expected_digest = fields[0]
    actual_digest = _sha256_of_file(path)
    if actual_digest != expected_digest:
        raise SegmentationServiceError(
            f"SHA-256 inválido para {path}: {actual_digest} != {expected_digest}"
        )


def _build_model() -> nn.Module:
    import segmentation_models_pytorch as smp

    # encoder_weights=None a propósito: los pesos entrenados los trae el checkpoint;
    # no se descarga nada de Internet al arrancar (mismo principio que
    # classification.py y docs/fastapi-api-handoff.md).
    return smp.Unet(encoder_name="resnet34", encoder_weights=None, in_channels=3, classes=1, activation=None)


def _preprocess(image_bytes: bytes) -> tuple[torch.Tensor, tuple[int, int]]:
    with Image.open(io.BytesIO(image_bytes)) as image:
        rgb = image.convert("RGB")
        original_size = rgb.size  # (width, height)
        resized = rgb.resize((INPUT_SIZE, INPUT_SIZE), Image.BILINEAR)

    array = np.asarray(resized, dtype=np.float32) / 255.0
    mean = np.array(NORMALIZATION_MEAN, dtype=np.float32)
    std = np.array(NORMALIZATION_STD, dtype=np.float32)
    array = (array - mean) / std
    tensor = torch.from_numpy(array.transpose(2, 0, 1)).unsqueeze(0).float()
    return tensor, original_size


@dataclass(frozen=True)
class SegmentationPrediction:
    mask_png_bytes: bytes
    width: int
    height: int
    threshold: float
    coverage_ratio: float


class SegmentationService:
    """Carga única del checkpoint; predicción reutilizable por solicitud."""

    def __init__(self) -> None:
        self._device: torch.device | None = None
        self._model: nn.Module | None = None
        self._model_id: str | None = None
        self._threshold: float = DEFAULT_THRESHOLD

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def load(
        self,
        *,
        checkpoint_path: str,
        expected_sha256: str | None,
        model_id: str,
        threshold: float = DEFAULT_THRESHOLD,
    ) -> None:
        path = Path(checkpoint_path)
        if not path.is_file():
            raise SegmentationServiceError(f"No existe el checkpoint de segmentación: {path}")

        _verify_checkpoint_sidecar(path)
        if expected_sha256:
            actual = _sha256_of_file(path)
            if actual != expected_sha256:
                raise SegmentationServiceError(
                    f"SHA-256 inválido para {path}: {actual} != {expected_sha256}"
                )

        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        payload = torch.load(path, map_location=self._device, weights_only=True)
        if not isinstance(payload, dict):
            raise SegmentationServiceError("El checkpoint no contiene un diccionario.")
        if payload.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
            raise SegmentationServiceError("Versión de checkpoint de segmentación no soportada.")
        if payload.get("kind") != CHECKPOINT_KIND:
            raise SegmentationServiceError(
                "El archivo no es un checkpoint de entrenamiento de polysight-seg."
            )

        try:
            model_state = payload["model_state"]
        except KeyError as exc:
            raise SegmentationServiceError(
                f"El checkpoint no tiene el formato esperado (falta la clave {exc})."
            ) from exc

        model = _build_model()
        model.load_state_dict(model_state)
        model.to(self._device).eval()

        self._model = model
        self._model_id = model_id
        self._threshold = threshold

    def predict(self, image_bytes: bytes) -> SegmentationPrediction:
        if self._model is None:
            raise SegmentationServiceError("El servicio de segmentación no está cargado.")

        tensor, (_original_width, _original_height) = _preprocess(image_bytes)
        tensor = tensor.to(self._device)

        with torch.inference_mode():
            logits = self._model(tensor)
            probabilities = torch.sigmoid(logits)[0, 0]

        probability_map = probabilities.cpu().numpy()
        binary_mask = (probability_map >= self._threshold).astype(np.uint8) * 255

        mask_image = Image.fromarray(binary_mask, mode="L")
        # La máscara se codifica en la resolución nativa del modelo (256x256, ver
        # docs/api-contract.md); redimensionarla al tamaño original de la imagen es
        # responsabilidad de quien la consuma, igual que documenta
        # polysight/docs/classification-segmentation-video-app.md.
        buffer = io.BytesIO()
        mask_image.save(buffer, format="PNG")

        coverage_ratio = float((binary_mask > 0).sum()) / float(binary_mask.size)

        return SegmentationPrediction(
            mask_png_bytes=buffer.getvalue(),
            width=INPUT_SIZE,
            height=INPUT_SIZE,
            threshold=self._threshold,
            coverage_ratio=round(coverage_ratio, 4),
        )
