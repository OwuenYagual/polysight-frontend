"""Modelos Pydantic que replican, campo por campo, el contrato de
``polysight-frontend/src/api/schema.d.ts``. Ver docs/api-contract.md.

Cualquier cambio aquí debe reflejarse primero en ``schema.d.ts`` (fuente de verdad) y
luego en ``docs/api-contract.md`` de este repo. Nunca al revés.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class ServiceState(str, Enum):
    available = "available"
    unavailable = "unavailable"
    timeout = "timeout"
    invalid_response = "invalid_response"


class GatewayServices(BaseModel):
    classification: ServiceState
    segmentation: ServiceState


class GatewayHealth(BaseModel):
    status: Literal["available", "degraded"]
    mode: Literal["mock", "remote"]
    services: GatewayServices


class ModelInfo(BaseModel):
    id: str
    version: str
    task: Literal["classification", "segmentation"]
    display_name: str
    metrics: dict[str, float] | None = None
    limitations: list[str] = Field(default_factory=list)


class ModelsResponse(BaseModel):
    mode: Literal["mock", "remote"]
    mock: bool
    classification: ModelInfo
    segmentation: ModelInfo


class Prediction(BaseModel):
    rank: int
    class_id: str
    label: str
    probability: float = Field(ge=0.0, le=1.0)


class ServiceErrorCode(str, Enum):
    service_unavailable = "SERVICE_UNAVAILABLE"
    service_timeout = "SERVICE_TIMEOUT"
    invalid_model_response = "INVALID_MODEL_RESPONSE"


class ServiceError(BaseModel):
    code: ServiceErrorCode
    message: str
    retryable: bool


class ClassificationResult(BaseModel):
    status: ServiceState
    model: ModelInfo | None = None
    predictions: list[Prediction] | None = None
    duration_ms: float | None = None
    warning: str | None = None
    error: ServiceError | None = None


class Mask(BaseModel):
    encoding: Literal["png_base64"] = "png_base64"
    data: str
    width: int
    height: int
    threshold: float


class SegmentationResult(BaseModel):
    status: ServiceState
    model: ModelInfo | None = None
    mask: Mask | None = None
    coverage_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    duration_ms: float | None = None
    warning: str | None = None
    error: ServiceError | None = None


class ImageInfo(BaseModel):
    filename: str
    content_type: str
    width: int
    height: int
    size_bytes: int


class AnalysisResponse(BaseModel):
    request_id: str
    mock: bool
    image: ImageInfo
    classification: ClassificationResult
    segmentation: SegmentationResult


class ErrorCode(str, Enum):
    unsupported_media_type = "UNSUPPORTED_MEDIA_TYPE"
    image_too_large = "IMAGE_TOO_LARGE"
    invalid_image = "INVALID_IMAGE"
    analysis_failed = "ANALYSIS_FAILED"


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str
    retryable: bool


class ErrorEnvelope(BaseModel):
    error: ErrorDetail


AnalysisScenario = Literal["none", "classification", "segmentation", "both"]
