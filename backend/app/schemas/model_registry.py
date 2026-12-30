"""Model registry, manifest, and ConditionModuleOutput schemas (CONTRACTS.md 4)."""

from datetime import datetime

from pydantic import Field

from app.schemas.common import (
    ArtifactFormat,
    BaseCamelModel,
    ConditionCode,
    ConditionLabel,
    ConditionStatus,
    ExplanationMethod,
    FactorDirection,
    ModalityCode,
)


class ConditionFactorContribution(BaseCamelModel):
    """Single SHAP feature contribution inside ConditionExplanation."""

    feature: str
    display_name: str
    value: float | str | bool | None = None
    impact: float
    direction: FactorDirection


class ConditionExplanation(BaseCamelModel):
    """Explanation block returned by a condition module (CONTRACTS.md 4.1)."""

    method: ExplanationMethod
    summary_text: str
    top_factors: list[ConditionFactorContribution] = Field(default_factory=list)
    gradcam_asset_key: str | None = None


class ConditionModuleOutput(BaseCamelModel):
    """Uniform output contract for all condition modules (CONTRACTS.md 4.1)."""

    condition: ConditionCode
    modality: ModalityCode
    status: ConditionStatus
    probability: float | None = Field(default=None, ge=0.0, le=1.0)
    label: ConditionLabel | None = None
    feature_coverage: float | None = Field(default=None, ge=0.0, le=1.0)
    model_id: str
    model_version: str
    explanation: ConditionExplanation


class ModelInputSpec(BaseCamelModel):
    """Input specification declared in manifest.json (CONTRACTS.md 4.3)."""

    required_features: list[str] = Field(default_factory=list)
    optional_features: list[str] = Field(default_factory=list)
    min_feature_coverage: float = Field(default=0.35, ge=0.0, le=1.0)
    apply_clahe: bool = False
    image_size: int | None = None


class ModelCalibrationInfo(BaseCamelModel):
    """Calibration metrics declared in manifest.json (CONTRACTS.md 4.3)."""

    method: str
    brier_score: float = Field(..., ge=0.0, le=1.0)
    ece: float = Field(..., ge=0.0, le=1.0)


class ModelMetrics(BaseCamelModel):
    """Evaluation metrics declared in manifest.json (CONTRACTS.md 4.3)."""

    auroc: float = Field(..., ge=0.0, le=1.0)
    sensitivity_at_screening_threshold: float = Field(..., ge=0.0, le=1.0)
    specificity_at_screening_threshold: float = Field(..., ge=0.0, le=1.0)
    f1_score: float = Field(..., ge=0.0, le=1.0)


class ModelThresholds(BaseCamelModel):
    """Probability thresholds declared in manifest.json (CONTRACTS.md 4.3)."""

    screening_positive: float = 0.35
    high_risk: float = 0.60
    very_high_risk: float = 0.80


class ModelManifest(BaseCamelModel):
    """Model registry manifest schema (CONTRACTS.md 4.3)."""

    model_id: str
    version: str
    condition: str
    modality: str
    artifact_format: ArtifactFormat
    artifact_path: str
    sha256: str = Field(..., min_length=64, max_length=64, pattern=r"^[a-f0-9]{64}$")
    training_dataset: str
    random_seed: int = 42
    input_spec: ModelInputSpec
    calibration: ModelCalibrationInfo
    metrics: ModelMetrics
    thresholds: ModelThresholds
    is_active: bool = False
    created_at: datetime


class ModelListResponse(BaseCamelModel):
    """Response schema for GET /api/v1/models."""

    models: list[ModelManifest]
