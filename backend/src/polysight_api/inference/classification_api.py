"""Cliente del servicio HTTP de clasificación publicado por `polysight`."""

from __future__ import annotations

import io

import httpx
from PIL import Image, UnidentifiedImageError

from polysight_api.inference.classification import (
    ClassificationPrediction,
    ClassificationServiceError,
)

CONTENT_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png"}


class ClassificationApiService:
    """Adapta `/v1/classifications` a la interfaz interna del gateway."""

    def __init__(self, *, base_url: str, token: str | None, timeout_seconds: float) -> None:
        self._base_url = base_url.rstrip("/")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self._client = httpx.Client(headers=headers, timeout=timeout_seconds)

    @property
    def is_loaded(self) -> bool:
        return True

    def close(self) -> None:
        self._client.close()

    @staticmethod
    def _content_type(image_bytes: bytes) -> str:
        try:
            with Image.open(io.BytesIO(image_bytes)) as image:
                content_type = CONTENT_TYPES.get(image.format or "")
        except (UnidentifiedImageError, OSError) as exc:
            raise ClassificationServiceError("La imagen no pudo decodificarse.") from exc
        if content_type is None:
            raise ClassificationServiceError("La API de clasificación solo acepta JPEG o PNG.")
        return content_type

    def predict(self, image_bytes: bytes, *, top_k: int = 3) -> list[ClassificationPrediction]:
        content_type = self._content_type(image_bytes)
        extension = "jpg" if content_type == "image/jpeg" else "png"
        try:
            response = self._client.post(
                f"{self._base_url}/v1/classifications",
                files={"image": (f"image.{extension}", image_bytes, content_type)},
            )
            response.raise_for_status()
            body = response.json()
        except httpx.TimeoutException as exc:
            raise ClassificationServiceError(
                "La API de clasificación agotó el tiempo de respuesta."
            ) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise ClassificationServiceError(
                "La API de clasificación no devolvió una respuesta válida."
            ) from exc

        predictions = body.get("predictions") if isinstance(body, dict) else None
        if not isinstance(predictions, list) or len(predictions) < top_k:
            raise ClassificationServiceError(
                "La API de clasificación devolvió un top-3 incompatible."
            )

        try:
            values = [
                ClassificationPrediction(
                    rank=int(item["rank"]),
                    class_id=str(item["class_id"]),
                    probability=float(item["probability"]),
                )
                for item in predictions[:top_k]
            ]
        except (KeyError, TypeError, ValueError) as exc:
            raise ClassificationServiceError(
                "La API de clasificación devolvió predicciones incompatibles."
            ) from exc

        if [item.rank for item in values] != list(range(1, top_k + 1)):
            raise ClassificationServiceError("La API de clasificación devolvió rangos inválidos.")
        if len({item.class_id for item in values}) != top_k:
            raise ClassificationServiceError("La API de clasificación repitió clases en el top-3.")
        if any(not 0.0 <= item.probability <= 1.0 for item in values):
            raise ClassificationServiceError(
                "La API de clasificación devolvió probabilidades inválidas."
            )
        if values != sorted(values, key=lambda item: item.probability, reverse=True):
            raise ClassificationServiceError(
                "La API de clasificación devolvió probabilidades desordenadas."
            )
        return values
