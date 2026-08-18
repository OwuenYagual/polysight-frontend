"""Cubre los 4 escenarios de POST /api/v1/analyses en modo mock, y los errores de
validación de imagen. Replica exactamente lo que espera
polysight-frontend/e2e/analysis.spec.ts (mensajes de error incluidos)."""

from __future__ import annotations


def _post_analysis(client, image_bytes: bytes, *, scenario: str | None = None, filename: str = "fixture.png"):
    data = {}
    if scenario is not None:
        data["scenario"] = scenario
    files = {"image": (filename, image_bytes, "image/png")}
    return client.post("/api/v1/analyses", data=data, files=files)


def test_scenario_none_both_available(client, sample_png_bytes) -> None:
    response = _post_analysis(client, sample_png_bytes, scenario="none")
    assert response.status_code == 200
    body = response.json()
    assert body["mock"] is True
    assert body["classification"]["status"] == "available"
    assert body["segmentation"]["status"] == "available"
    predictions = body["classification"]["predictions"]
    assert len(predictions) == 3
    class_ids = {item["class_id"] for item in predictions}
    assert len(class_ids) == 3, "el top-3 nunca debe repetir la misma clase"
    assert predictions == sorted(predictions, key=lambda item: item["probability"], reverse=True)
    assert body["segmentation"]["mask"]["encoding"] == "png_base64"


def test_scenario_classification_fails(client, sample_png_bytes) -> None:
    response = _post_analysis(client, sample_png_bytes, scenario="classification")
    assert response.status_code == 200
    body = response.json()
    assert body["classification"]["status"] == "unavailable"
    assert body["classification"]["error"]["message"] == (
        "El servicio de clasificación simulado no está disponible."
    )
    assert body["segmentation"]["status"] == "available"


def test_scenario_segmentation_fails(client, sample_png_bytes) -> None:
    response = _post_analysis(client, sample_png_bytes, scenario="segmentation")
    assert response.status_code == 200
    body = response.json()
    assert body["segmentation"]["status"] == "unavailable"
    assert body["segmentation"]["error"]["message"] == (
        "El servicio de segmentación simulado no está disponible."
    )
    assert body["classification"]["status"] == "available"


def test_scenario_both_fail(client, sample_png_bytes) -> None:
    response = _post_analysis(client, sample_png_bytes, scenario="both")
    assert response.status_code == 200
    body = response.json()
    assert body["classification"]["status"] == "unavailable"
    assert body["segmentation"]["status"] == "unavailable"


def test_default_scenario_is_none(client, sample_png_bytes) -> None:
    response = _post_analysis(client, sample_png_bytes)
    assert response.status_code == 200
    body = response.json()
    assert body["classification"]["status"] == "available"
    assert body["segmentation"]["status"] == "available"


def test_rejects_unsupported_media_type(client) -> None:
    files = {"image": ("archivo.txt", b"no soy una imagen", "text/plain")}
    response = client.post("/api/v1/analyses", files=files)
    assert response.status_code == 415
    body = response.json()
    assert body["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert body["error"]["retryable"] is False


def test_rejects_corrupted_image(client) -> None:
    files = {"image": ("roto.png", b"\x89PNGnoesunaimagenvalida", "image/png")}
    response = client.post("/api/v1/analyses", files=files)
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "INVALID_IMAGE"


def test_rejects_oversized_image(client, sample_png_bytes, monkeypatch) -> None:
    from polysight_api.app import app

    app.state.settings.max_image_mb = len(sample_png_bytes) / (1024 * 1024) / 2
    try:
        response = _post_analysis(client, sample_png_bytes)
        assert response.status_code == 413
        body = response.json()
        assert body["error"]["code"] == "IMAGE_TOO_LARGE"
    finally:
        app.state.settings.max_image_mb = 10.0
