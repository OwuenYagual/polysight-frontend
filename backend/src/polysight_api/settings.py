"""Configuración tipada del gateway.

Sigue el patrón de variables de entorno ya usado por
``polysight/docs/fastapi-api-handoff.md`` (prefijo ``POLYSIGHT_``), adaptado con el
prefijo ``POLYSIGHT_API_`` para distinguir claramente este repo de los otros dos.
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="POLYSIGHT_API_", env_file=".env")

    # "mock": no requiere checkpoints, usado en desarrollo y en los tests e2e del
    # frontend. "remote": inferencia real (Fases 2-3, implementadas en
    # src/polysight_api/inference/, pero nunca ejecutadas contra los checkpoints
    # reales — ver NOTES.md). Si se activa "remote" sin que los checkpoints existan
    # o sean válidos, la aplicación falla explícitamente al arrancar, nunca simula
    # resultados reales.
    mode: str = "mock"

    max_image_mb: float = 10.0

    # Rutas y hashes de checkpoints. Vacíos por defecto porque, a la fecha de este
    # repo, ningún checkpoint está disponible en el entorno de desarrollo (ver
    # NOTES.md). Son la única pieza que falta para activar el modo remote.
    classification_checkpoint_path: str | None = None
    classification_checkpoint_sha256: str | None = None
    classification_api_url: str | None = None
    classification_api_token: str | None = None
    classification_api_timeout_seconds: float = Field(default=12.0, gt=0, le=60)
    segmentation_checkpoint_path: str | None = None
    segmentation_checkpoint_sha256: str | None = None
    segmentation_threshold: float = 0.5


def get_settings() -> Settings:
    return Settings()
