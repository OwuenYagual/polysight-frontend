"""Prueba end-to-end del modo `remote` con checkpoints SINTÉTICOS de arquitectura
idéntica a los reales, pero con pesos aleatorios (sin entrenar).

Esto NO es una prueba de que las predicciones sean correctas — es una prueba de que
el código de carga, inferencia y postprocesamiento (Fases 2-4) funciona de punta a
punta sin errores: mismas claves de checkpoint, misma arquitectura, mismo
preprocesamiento, misma forma de respuesta HTTP. Cuando lleguen los checkpoints reales
(`best.pt` de clasificación y el checkpoint de segmentación), sustituir estos archivos
sintéticos por los reales debería funcionar sin cambiar una sola línea de código — eso
es exactamente lo que este archivo verifica.

Ver NOTES.md: "esta ruta de código nunca se ha ejecutado contra el checkpoint real".
"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image
from torch import nn
from torchvision.models import efficientnet_b0

from polysight_api.app import app
from polysight_api.mock_data import MAIN16_LABELS_ES

MAIN16_CLASSES = list(MAIN16_LABELS_ES.keys())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


@pytest.fixture()
def fake_classification_checkpoint(tmp_path: Path) -> Path:
    model = efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(p=0.2), nn.Linear(in_features, len(MAIN16_CLASSES)))

    checkpoint = {
        "classes": MAIN16_CLASSES,
        "config": {"model": {"dropout": 0.2}, "data": {"image_size": 224}},
        "model_state": model.state_dict(),
    }
    path = tmp_path / "fake-classification.pt"
    torch.save(checkpoint, path)
    return path


@pytest.fixture()
def fake_segmentation_checkpoint(tmp_path: Path) -> Path:
    import segmentation_models_pytorch as smp

    model = smp.Unet(encoder_name="resnet34", encoder_weights=None, in_channels=3, classes=1, activation=None)
    checkpoint = {
        "schema_version": 1,
        "kind": "polysight-training-checkpoint",
        "model_state": model.state_dict(),
    }
    path = tmp_path / "fake-segmentation.pt"
    torch.save(checkpoint, path)
    digest = _sha256(path)
    sidecar = path.with_suffix(f"{path.suffix}.sha256")
    sidecar.write_text(f"{digest}  {path.name}\n", encoding="utf-8")
    return path


@pytest.fixture()
def sample_image_bytes() -> bytes:
    image = Image.new("RGB", (300, 200), color=(180, 90, 90))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_remote_mode_runs_end_to_end_with_synthetic_checkpoints(
    monkeypatch, fake_classification_checkpoint, fake_segmentation_checkpoint, sample_image_bytes
) -> None:
    monkeypatch.setenv("POLYSIGHT_API_MODE", "remote")
    monkeypatch.setenv("POLYSIGHT_API_CLASSIFICATION_CHECKPOINT_PATH", str(fake_classification_checkpoint))
    monkeypatch.setenv("POLYSIGHT_API_CLASSIFICATION_CHECKPOINT_SHA256", "")
    monkeypatch.setenv("POLYSIGHT_API_SEGMENTATION_CHECKPOINT_PATH", str(fake_segmentation_checkpoint))
    monkeypatch.setenv("POLYSIGHT_API_SEGMENTATION_CHECKPOINT_SHA256", "")

    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        health_body = health.json()
        assert health_body["mode"] == "remote"
        assert health_body["status"] == "available"
        assert health_body["services"]["classification"] == "available"
        assert health_body["services"]["segmentation"] == "available"

        response = client.post(
            "/api/v1/analyses",
            files={"image": ("fixture.png", sample_image_bytes, "image/png")},
        )
        assert response.status_code == 200
        body = response.json()

        assert body["mock"] is False

        classification = body["classification"]
        assert classification["status"] == "available"
        predictions = classification["predictions"]
        assert len(predictions) == 3
        class_ids = {item["class_id"] for item in predictions}
        assert len(class_ids) == 3, "el top-3 real tampoco debe repetir clase (torch.topk)"
        for item in predictions:
            assert 0.0 <= item["probability"] <= 1.0
        assert predictions == sorted(predictions, key=lambda item: item["probability"], reverse=True)

        segmentation = body["segmentation"]
        assert segmentation["status"] == "available"
        assert segmentation["mask"]["encoding"] == "png_base64"
        assert segmentation["mask"]["width"] == 256
        assert segmentation["mask"]["height"] == 256
        assert 0.0 <= segmentation["coverage_ratio"] <= 1.0


def test_remote_mode_starts_degraded_without_checkpoint_paths(monkeypatch) -> None:
    monkeypatch.setenv("POLYSIGHT_API_MODE", "remote")
    monkeypatch.delenv("POLYSIGHT_API_CLASSIFICATION_CHECKPOINT_PATH", raising=False)
    monkeypatch.delenv("POLYSIGHT_API_CLASSIFICATION_API_URL", raising=False)
    monkeypatch.delenv("POLYSIGHT_API_SEGMENTATION_CHECKPOINT_PATH", raising=False)

    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["services"] == {
        "classification": "unavailable",
        "segmentation": "unavailable",
    }


def test_remote_mode_fails_fast_with_wrong_sha256(
    monkeypatch, fake_classification_checkpoint, fake_segmentation_checkpoint
) -> None:
    monkeypatch.setenv("POLYSIGHT_API_MODE", "remote")
    monkeypatch.setenv("POLYSIGHT_API_CLASSIFICATION_CHECKPOINT_PATH", str(fake_classification_checkpoint))
    monkeypatch.setenv("POLYSIGHT_API_CLASSIFICATION_CHECKPOINT_SHA256", "0" * 64)
    monkeypatch.setenv("POLYSIGHT_API_SEGMENTATION_CHECKPOINT_PATH", str(fake_segmentation_checkpoint))
    monkeypatch.setenv("POLYSIGHT_API_SEGMENTATION_CHECKPOINT_SHA256", "")

    with pytest.raises(Exception, match="SHA-256 inválido"), TestClient(app):
        pass
