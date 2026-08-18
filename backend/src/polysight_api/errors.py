"""Excepciones tipadas que mapean 1:1 a ``ErrorEnvelope`` (ver schemas.py)."""

from __future__ import annotations

from polysight_api.schemas import ErrorCode


class AnalysisRequestError(Exception):
    """Error de la solicitud (imagen inválida, demasiado grande, tipo no soportado)."""

    def __init__(self, code: ErrorCode, message: str, *, status_code: int, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.retryable = retryable


def unsupported_media_type(message: str) -> AnalysisRequestError:
    return AnalysisRequestError(
        ErrorCode.unsupported_media_type, message, status_code=415, retryable=False
    )


def image_too_large(message: str) -> AnalysisRequestError:
    return AnalysisRequestError(ErrorCode.image_too_large, message, status_code=413, retryable=False)


def invalid_image(message: str) -> AnalysisRequestError:
    return AnalysisRequestError(ErrorCode.invalid_image, message, status_code=422, retryable=False)


def analysis_failed(message: str) -> AnalysisRequestError:
    return AnalysisRequestError(ErrorCode.analysis_failed, message, status_code=422, retryable=True)
