"""Canonical enums, base DTO model, medical disclaimer, and standard error schemas."""

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

MEDICAL_DISCLAIMER_CODE = "SCREENING_NOT_DIAGNOSIS_V1"
MEDICAL_DISCLAIMER_TEXT = (
    "Hasil VascuLens merupakan estimasi skrining awal berbasis Machine Learning "
    "untuk tujuan edukasi, bukan diagnosis medis dan bukan pengganti konsultasi dokter."
)


class BaseCamelModel(BaseModel):
    """Base Pydantic model enforcing camelCase JSON serialization."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        str_strip_whitespace=True,
    )


class ConditionCode(StrEnum):
    """Supported precursor conditions (CONTRACTS.md 1.3)."""

    DIABETES = "diabetes"
    HYPERTENSION = "hypertension"
    CARDIO_RISK_FACTORS = "cardio_risk_factors"


class ModalityCode(StrEnum):
    """Supported input modalities (CONTRACTS.md 1.3)."""

    TABULAR = "tabular"
    FUNDUS_IMAGE = "fundus_image"


class InferenceModality(StrEnum):
    """Inference modality recorded per condition row (CONTRACTS.md 1.3)."""

    TABULAR = "tabular"
    FUNDUS_IMAGE = "fundus_image"
    FUSED = "fused"


class ScreeningMode(StrEnum):
    """Overall screening execution mode (CONTRACTS.md 1.3)."""

    TABULAR_ONLY = "tabular_only"
    IMAGE_ONLY = "image_only"
    MULTIMODAL = "multimodal"


class ConditionStatus(StrEnum):
    """Execution status of a condition module (CONTRACTS.md 1.3)."""

    EXECUTED = "EXECUTED"
    SKIPPED_NO_MODALITY = "SKIPPED_NO_MODALITY"
    SKIPPED_INSUFFICIENT_DATA = "SKIPPED_INSUFFICIENT_DATA"
    FAILED = "FAILED"


class ConditionLabel(StrEnum):
    """Condition-level risk category (CONTRACTS.md 1.3 & 4.2)."""

    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


class RiskLevel(StrEnum):
    """Overall cardiovascular risk level (CONTRACTS.md 1.3 & 5.4)."""

    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ConfidenceLevel(StrEnum):
    """Overall prediction confidence level (CONTRACTS.md 1.3 & 5.5)."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class AssetType(StrEnum):
    """Stored media asset types (CONTRACTS.md 1.3)."""

    FUNDUS_RAW_SANITIZED = "FUNDUS_RAW_SANITIZED"
    GRADCAM_OVERLAY = "GRADCAM_OVERLAY"


class BiologicalSex(StrEnum):
    """Biological sex enum (CONTRACTS.md 2.1)."""

    MALE = "male"
    FEMALE = "female"


class SmokingStatus(StrEnum):
    """Smoking status enum (CONTRACTS.md 2.1)."""

    NEVER = "never"
    FORMER = "former"
    CURRENT = "current"


class PhysicalActivity(StrEnum):
    """Weekly physical activity level (CONTRACTS.md 2.1)."""

    SEDENTARY = "sedentary"
    MODERATE = "moderate"
    ACTIVE = "active"


class ChestPainLevel(StrEnum):
    """Chest pain severity enum (CONTRACTS.md 2.1)."""

    NONE = "none"
    MILD_EXERTION = "mild_exertion"
    MODERATE = "moderate"
    SEVERE_ACUTE = "severe_acute"


class ShortnessOfBreathLevel(StrEnum):
    """Shortness of breath enum (CONTRACTS.md 2.1)."""

    NONE = "none"
    ON_EXERTION = "on_exertion"
    AT_REST = "at_rest"


class ExplanationMethod(StrEnum):
    """Explainability method enum (CONTRACTS.md 4.1)."""

    SHAP = "SHAP"
    GRADCAM = "GRADCAM"


class FactorDirection(StrEnum):
    """SHAP contribution direction (CONTRACTS.md 4.1)."""

    INCREASE_RISK = "INCREASE_RISK"
    DECREASE_RISK = "DECREASE_RISK"


class ArtifactFormat(StrEnum):
    """Model artifact format (CONTRACTS.md 7)."""

    ONNX = "onnx"
    JOBLIB = "joblib"


class StorageBackendType(StrEnum):
    """Storage backend type (CONTRACTS.md 7)."""

    LOCAL = "local"
    S3 = "s3"


class ErrorCode(StrEnum):
    """Canonical API error codes (CONTRACTS.md 6.7)."""

    VALIDATION_ERROR = "VALIDATION_ERROR"
    MISSING_INPUT_MODALITIES = "MISSING_INPUT_MODALITIES"
    INVALID_IMAGE_FORMAT = "INVALID_IMAGE_FORMAT"
    IMAGE_TOO_LARGE = "IMAGE_TOO_LARGE"
    IMAGE_RESOLUTION_TOO_LOW = "IMAGE_RESOLUTION_TOO_LOW"
    IMAGE_RESOLUTION_TOO_HIGH = "IMAGE_RESOLUTION_TOO_HIGH"
    INVALID_IMAGE_ASPECT_RATIO = "INVALID_IMAGE_ASPECT_RATIO"
    IMAGE_QUALITY_BLURRY = "IMAGE_QUALITY_BLURRY"
    IMAGE_QUALITY_EXPOSURE = "IMAGE_QUALITY_EXPOSURE"
    IMAGE_OOD_NOT_FUNDUS = "IMAGE_OOD_NOT_FUNDUS"
    SCREENING_NOT_FOUND = "SCREENING_NOT_FOUND"
    INVALID_ASSET_KEY = "INVALID_ASSET_KEY"
    ASSET_NOT_FOUND = "ASSET_NOT_FOUND"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"
    INTERNAL_SERVER_ERROR = "INTERNAL_SERVER_ERROR"


class MedicalDisclaimer(BaseCamelModel):
    """Mandatory non-diagnostic medical disclaimer."""

    code: str = MEDICAL_DISCLAIMER_CODE
    text: str = MEDICAL_DISCLAIMER_TEXT


class ErrorDetail(BaseCamelModel):
    """Structured error detail payload."""

    code: ErrorCode
    message: str
    details: dict[str, Any] = {}
    request_id: str
    timestamp: datetime


class ErrorEnvelope(BaseCamelModel):
    """Standard 4xx/5xx error response envelope (CONTRACTS.md 6.7)."""

    error: ErrorDetail
    medical_disclaimer: MedicalDisclaimer = MedicalDisclaimer()


class HealthResponse(BaseCamelModel):
    """Response schema for GET /api/v1/health (CONTRACTS.md 6.1)."""

    status: Literal["ok", "degraded"]
    service: str = "vasculens-api"
    version: str
    database: Literal["connected", "disconnected"]
    storage: StorageBackendType
    active_models_count: int
    timestamp: datetime
