from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from polysight_api.app import app


@pytest.fixture()
def client():
    # TestClient como context manager dispara el `lifespan` de la app (ver app.py),
    # que es donde se inicializan app.state.settings y los servicios de inferencia.
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def sample_png_bytes() -> bytes:
    image = Image.new("RGB", (64, 64), color=(200, 120, 120))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
