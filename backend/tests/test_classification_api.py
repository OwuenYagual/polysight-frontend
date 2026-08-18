from __future__ import annotations

import io

import respx
from fastapi.testclient import TestClient
from httpx import Response
from PIL import Image

from polysight_api.app import app


def _png() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (80, 60), (100, 50, 25)).save(output, format="PNG")
    return output.getvalue()


@respx.mock
def test_remote_mode_uses_external_classification_api(monkeypatch) -> None:
    monkeypatch.setenv("POLYSIGHT_API_MODE", "remote")
    monkeypatch.setenv("POLYSIGHT_API_CLASSIFICATION_API_URL", "http://127.0.0.1:8101")
    monkeypatch.delenv("POLYSIGHT_API_CLASSIFICATION_CHECKPOINT_PATH", raising=False)
    monkeypatch.delenv("POLYSIGHT_API_SEGMENTATION_CHECKPOINT_PATH", raising=False)
    classification = respx.post("http://127.0.0.1:8101/v1/classifications").mock(
        return_value=Response(
            200,
            json={
                "predictions": [
                    {"rank": 1, "class_id": "cecum", "probability": 0.7},
                    {"rank": 2, "class_id": "pylorus", "probability": 0.2},
                    {"rank": 3, "class_id": "polyps", "probability": 0.1},
                ]
            },
        )
    )

    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        response = client.post(
            "/api/v1/analyses",
            files={"image": ("fixture.png", _png(), "image/png")},
        )

    assert health.json()["services"] == {
        "classification": "available",
        "segmentation": "unavailable",
    }
    assert response.status_code == 200
    body = response.json()
    assert body["mock"] is False
    assert body["classification"]["status"] == "available"
    assert [item["class_id"] for item in body["classification"]["predictions"]] == [
        "cecum",
        "pylorus",
        "polyps",
    ]
    assert body["segmentation"]["status"] == "unavailable"
    assert classification.called
