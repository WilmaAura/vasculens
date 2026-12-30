"""Screening input and output DTO schemas synchronized with CONTRACTS.md."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from app.schemas.common import (
    BaseCamelModel,
    BiologicalSex,
    ChestPainLevel,
    ConditionCode,
    ConditionLabel,
    ConditionStatus,
    ConfidenceLevel,
    FactorDirection,
    InferenceModality,
    MedicalDisclaimer,
    ModalityCode,
    PhysicalActivity,
    RiskLevel,
    ScreeningMode,
    ShortnessOfBreathLevel,
    SmokingStatus,
)


class DemographicsInput(BaseCamelModel):
    """Demographics and anthropometry fields (CONTRACTS.md 2.1)."""

    age: int = Field(..., ge=18, le=110)
    biological_sex: BiologicalSex
    height_cm: float | None = Field(default=None, ge=100.0, le=250.0)
    weight_kg: float | None = Field(default=None, ge=25.0, le=300.0)
    bmi: float | None = Field(default=None, ge=10.0, le=80.0)

    @model_validator(mode="after")
    def _compute_bmi_if_missing(self) -> "DemographicsInput":
        if self.bmi is None and self.height_cm is not None and self.weight_kg is not None:
            computed = round(self.weight_kg / ((self.height_cm / 100.0) ** 2), 2)
            if not (10.0 <= computed <= 80.0):
                raise ValueError("Computed BMI must be between 10.0 and 80.0 kg/m^2.")
            self.bmi = computed
        return self


class VitalsInput(BaseCamelModel):
    """Vital signs fields (CONTRACTS.md 2.1)."""

    systolic_bp: int | None = Field(default=None, ge=60, le=280)
    diastolic_bp: int | None = Field(default=None, ge=30, le=180)
    resting_heart_rate: int | None = Field(default=None, ge=30, le=220)

    @model_validator(mode="after")
    def _validate_bp_order(self) -> "VitalsInput":
        if (
            self.systolic_bp is not None
            and self.diastolic_bp is not None
            and self.systolic_bp <= self.diastolic_bp
        ):
            raise ValueError("systolicBp must be strictly greater than diastolicBp.")
        return self


class LabsInput(BaseCamelModel):
    """Laboratory measurements (CONTRACTS.md 2.1)."""

    fasting_blood_glucose: float | None = Field(default=None, ge=30.0, le=800.0)
    random_blood_glucose: float | None = Field(default=None, ge=30.0, le=1000.0)
    hba1c: float | None = Field(default=None, ge=3.0, le=20.0)
    total_cholesterol: float | None = Field(default=None, ge=50.0, le=600.0)
    ldl_cholesterol: float | None = Field(default=None, ge=20.0, le=450.0)
    hdl_cholesterol: float | None = Field(default=None, ge=10.0, le=150.0)
    triglycerides: float | None = Field(default=None, ge=20.0, le=1500.0)


class LifestyleAndHistoryInput(BaseCamelModel):
    """Lifestyle and medical history fields (CONTRACTS.md 2.1)."""

    smoking_status: SmokingStatus | None = None
    physical_activity: PhysicalActivity | None = None
    family_history_diabetes: bool | None = None
    family_history_heart_disease: bool | None = None
    known_hypertension: bool | None = None
    known_diabetes: bool | None = None


class SymptomsInput(BaseCamelModel):
    """Subjective symptoms fields (CONTRACTS.md 2.1)."""

    chest_pain: ChestPainLevel = ChestPainLevel.NONE
    shortness_of_breath: ShortnessOfBreathLevel = ShortnessOfBreathLevel.NONE
    fatigue: bool = False
    palpitations: bool = False
    dizziness: bool = False
    blurred_vision: bool = False
    excessive_thirst_or_urination: bool = False


class TabularScreeningInput(BaseCamelModel):
    """Full tabular screening payload (CONTRACTS.md 2)."""

    session_token: str | None = Field(
        default=None, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$"
    )
    demographics: DemographicsInput
    vitals: VitalsInput = Field(default_factory=VitalsInput)
    labs: LabsInput = Field(default_factory=LabsInput)
    lifestyle_and_history: LifestyleAndHistoryInput = Field(
        default_factory=LifestyleAndHistoryInput
    )
    symptoms: SymptomsInput = Field(default_factory=SymptomsInput)


class ClinicalRedFlag(BaseCamelModel):
    """Triggered clinical red-flag alert (CONTRACTS.md 5.3)."""

    code: Literal[
        "HYPERTENSIVE_CRISIS",
        "ACUTE_CARDIOPULMONARY_SYMPTOMS",
        "SEVERE_HYPERGLYCEMIA",
    ]
    message: str


class ModalityScores(BaseCamelModel):
    """Per-modality raw probabilities recorded on a condition."""

    tabular: float | None = Field(default=None, ge=0.0, le=1.0)
    fundus_image: float | None = Field(default=None, ge=0.0, le=1.0)


class ScreeningConditionSummary(BaseCamelModel):
    """Condition-level summary inside ScreeningResponse (CONTRACTS.md 6.3)."""

    condition: ConditionCode
    status: ConditionStatus
    probability: float | None = Field(default=None, ge=0.0, le=1.0)
    label: ConditionLabel | None = None
    inference_modality: InferenceModality
    modality_scores: ModalityScores = Field(default_factory=ModalityScores)


class TabularFactorExplanation(BaseCamelModel):
    """SHAP factor contribution for tabular explainability (CONTRACTS.md 6.3)."""

    condition: ConditionCode
    feature: str
    display_name: str
    value: float | str | bool | None = None
    impact: float
    direction: FactorDirection


class VisualOverlayExplanation(BaseCamelModel):
    """Grad-CAM overlay reference for fundus explainability (CONTRACTS.md 6.3)."""

    condition: ConditionCode
    asset_key: str
    asset_url: str
    description: str


class ScreeningExplainability(BaseCamelModel):
    """Combined SHAP and Grad-CAM explainability payload."""

    tabular_top_factors: list[TabularFactorExplanation] = Field(default_factory=list)
    visual_overlays: list[VisualOverlayExplanation] = Field(default_factory=list)


class ScreeningAssets(BaseCamelModel):
    """Sanitized media asset URLs for a screening."""

    fundus_sanitized_url: str | None = None


class ScreeningResponse(BaseCamelModel):
    """Response schema for POST /api/v1/screenings and GET /api/v1/screenings/{id}."""

    screening_id: UUID
    created_at: datetime
    screening_mode: ScreeningMode
    active_modalities: list[ModalityCode]
    cardio_risk_score: float = Field(..., ge=0.0, le=100.0)
    risk_level: RiskLevel
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    confidence_level: ConfidenceLevel
    data_completeness_score: float = Field(..., ge=0.0, le=1.0)
    clinical_red_flags: list[ClinicalRedFlag] = Field(default_factory=list)
    conditions: list[ScreeningConditionSummary]
    explainability: ScreeningExplainability
    assets: ScreeningAssets = Field(default_factory=ScreeningAssets)
    medical_disclaimer: MedicalDisclaimer = Field(default_factory=MedicalDisclaimer)


class ScreeningListItem(BaseCamelModel):
    """Summary item in GET /api/v1/screenings (CONTRACTS.md 6.4)."""

    screening_id: UUID
    created_at: datetime
    screening_mode: ScreeningMode
    active_modalities: list[ModalityCode]
    cardio_risk_score: float = Field(..., ge=0.0, le=100.0)
    risk_level: RiskLevel
    confidence_level: ConfidenceLevel


class PaginationMeta(BaseCamelModel):
    """Pagination metadata for list endpoints."""

    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1, le=100)
    total_items: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)


class ScreeningListResponse(BaseCamelModel):
    """Response schema for GET /api/v1/screenings (CONTRACTS.md 6.4)."""

    items: list[ScreeningListItem]
    pagination: PaginationMeta
    medical_disclaimer: MedicalDisclaimer = Field(default_factory=MedicalDisclaimer)
