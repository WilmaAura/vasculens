"""Contract synchronization tests across CONTRACTS.md, Pydantic, and TypeScript."""

import re
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.common import (
    MEDICAL_DISCLAIMER_CODE,
    AssetType,
    ConditionCode,
    ConditionLabel,
    ConditionStatus,
    ConfidenceLevel,
    ErrorCode,
    InferenceModality,
    ModalityCode,
    RiskLevel,
    ScreeningMode,
)
from app.schemas.screening import TabularScreeningInput

REPO_ROOT = Path(__file__).resolve().parents[2]
TS_CONTRACTS_PATH = REPO_ROOT / "frontend" / "src" / "types" / "contracts.ts"
CONTRACTS_MD_PATH = REPO_ROOT / "CONTRACTS.md"


def _extract_ts_const_array(ts_source: str, const_name: str) -> list[str]:
    pattern = rf"export const {const_name} = \[(.*?)\] as const;"
    match = re.search(pattern, ts_source, flags=re.DOTALL)
    assert match is not None, f"Missing {const_name} in {TS_CONTRACTS_PATH}"
    return re.findall(r'"([^"]+)"', match.group(1))


def test_enums_match_between_pydantic_and_typescript() -> None:
    """All canonical enums in backend Pydantic schemas must match frontend TypeScript types."""
    ts_source = TS_CONTRACTS_PATH.read_text(encoding="utf-8")
    contracts_md = CONTRACTS_MD_PATH.read_text(encoding="utf-8")

    assert MEDICAL_DISCLAIMER_CODE in contracts_md
    assert f'MEDICAL_DISCLAIMER_CODE = "{MEDICAL_DISCLAIMER_CODE}"' in ts_source

    enum_pairs = [
        (ConditionCode, "CONDITION_CODES"),
        (ModalityCode, "MODALITY_CODES"),
        (InferenceModality, "INFERENCE_MODALITIES"),
        (ScreeningMode, "SCREENING_MODES"),
        (ConditionStatus, "CONDITION_STATUSES"),
        (ConditionLabel, "CONDITION_LABELS"),
        (RiskLevel, "RISK_LEVELS"),
        (ConfidenceLevel, "CONFIDENCE_LEVELS"),
        (AssetType, "ASSET_TYPES"),
        (ErrorCode, "ERROR_CODES"),
    ]

    for py_enum, ts_const in enum_pairs:
        py_values = [member.value for member in py_enum]
        ts_values = _extract_ts_const_array(ts_source, ts_const)
        assert py_values == ts_values, f"Mismatch for {py_enum.__name__} vs {ts_const}"
        for value in py_values:
            assert value in contracts_md, f"{value!r} missing from CONTRACTS.md"


def test_tabular_input_camel_case_and_cross_field_validation() -> None:
    """TabularScreeningInput must enforce camelCase, auto-BMI, BP order, and preserve nulls."""
    payload = TabularScreeningInput.model_validate(
        {
            "demographics": {
                "age": 48,
                "biologicalSex": "male",
                "heightCm": 170.0,
                "weightKg": 75.0,
            },
            "vitals": {
                "systolicBp": 135,
                "diastolicBp": 85,
            },
        }
    )

    assert payload.demographics.bmi == pytest.approx(25.95, abs=0.01)
    assert payload.labs.fasting_blood_glucose is None

    dumped = payload.model_dump(mode="json", by_alias=True)
    assert "biologicalSex" in dumped["demographics"]
    assert dumped["labs"]["fastingBloodGlucose"] is None

    with pytest.raises(ValidationError):
        TabularScreeningInput.model_validate(
            {
                "demographics": {"age": 45, "biologicalSex": "female"},
                "vitals": {"systolicBp": 80, "diastolicBp": 90},
            }
        )


def test_screening_response_example_validates_against_schema() -> None:
    """A full CONTRACTS.md 6.3 response payload must validate cleanly with camelCase keys."""
    from app.schemas.screening import ScreeningResponse

    sample = {
        "screeningId": str(uuid4()),
        "createdAt": datetime.now(UTC).isoformat(),
        "screeningMode": "multimodal",
        "activeModalities": ["tabular", "fundus_image"],
        "cardioRiskScore": 64.85,
        "riskLevel": "HIGH",
        "confidenceScore": 0.842,
        "confidenceLevel": "HIGH",
        "dataCompletenessScore": 0.88,
        "clinicalRedFlags": [],
        "conditions": [
            {
                "condition": "diabetes",
                "status": "EXECUTED",
                "probability": 0.662,
                "label": "HIGH",
                "inferenceModality": "fused",
                "modalityScores": {"tabular": 0.684, "fundusImage": 0.615},
            }
        ],
        "explainability": {
            "tabularTopFactors": [],
            "visualOverlays": [],
        },
        "assets": {"fundusSanitizedUrl": None},
    }

    parsed = ScreeningResponse.model_validate(sample)
    dumped = parsed.model_dump(mode="json", by_alias=True)
    assert dumped["medicalDisclaimer"]["code"] == MEDICAL_DISCLAIMER_CODE
    assert dumped["riskLevel"] == "HIGH"
