/**
 * VascuLens TypeScript Contracts — Single Source of Truth Mirror (CONTRACTS.md v1.0.0)
 * Seluruh properti JSON menggunakan camelCase sesuai CONTRACTS.md Bagian 1.1.
 */

export const MEDICAL_DISCLAIMER_CODE = "SCREENING_NOT_DIAGNOSIS_V1" as const;
export const MEDICAL_DISCLAIMER_TEXT =
  "Hasil VascuLens merupakan estimasi skrining awal berbasis Machine Learning untuk tujuan edukasi, bukan diagnosis medis dan bukan pengganti konsultasi dokter." as const;

export const CONDITION_CODES = [
  "diabetes",
  "hypertension",
  "cardio_risk_factors",
] as const;
export type ConditionCode = (typeof CONDITION_CODES)[number];

export const MODALITY_CODES = ["tabular", "fundus_image"] as const;
export type ModalityCode = (typeof MODALITY_CODES)[number];

export const INFERENCE_MODALITIES = [
  "tabular",
  "fundus_image",
  "fused",
] as const;
export type InferenceModality = (typeof INFERENCE_MODALITIES)[number];

export const SCREENING_MODES = [
  "tabular_only",
  "image_only",
  "multimodal",
] as const;
export type ScreeningMode = (typeof SCREENING_MODES)[number];

export const CONDITION_STATUSES = [
  "EXECUTED",
  "SKIPPED_NO_MODALITY",
  "SKIPPED_INSUFFICIENT_DATA",
  "FAILED",
] as const;
export type ConditionStatus = (typeof CONDITION_STATUSES)[number];

export const CONDITION_LABELS = [
  "LOW",
  "MODERATE",
  "HIGH",
  "VERY_HIGH",
] as const;
export type ConditionLabel = (typeof CONDITION_LABELS)[number];

export const RISK_LEVELS = ["LOW", "MODERATE", "HIGH", "CRITICAL"] as const;
export type RiskLevel = (typeof RISK_LEVELS)[number];

export const CONFIDENCE_LEVELS = ["LOW", "MEDIUM", "HIGH"] as const;
export type ConfidenceLevel = (typeof CONFIDENCE_LEVELS)[number];

export const ASSET_TYPES = [
  "FUNDUS_RAW_SANITIZED",
  "GRADCAM_OVERLAY",
] as const;
export type AssetType = (typeof ASSET_TYPES)[number];

export const ERROR_CODES = [
  "VALIDATION_ERROR",
  "MISSING_INPUT_MODALITIES",
  "INVALID_IMAGE_FORMAT",
  "IMAGE_TOO_LARGE",
  "IMAGE_RESOLUTION_TOO_LOW",
  "IMAGE_RESOLUTION_TOO_HIGH",
  "INVALID_IMAGE_ASPECT_RATIO",
  "IMAGE_QUALITY_BLURRY",
  "IMAGE_QUALITY_EXPOSURE",
  "IMAGE_OOD_NOT_FUNDUS",
  "SCREENING_NOT_FOUND",
  "INVALID_ASSET_KEY",
  "ASSET_NOT_FOUND",
  "MODEL_UNAVAILABLE",
  "INTERNAL_SERVER_ERROR",
] as const;
export type ErrorCode = (typeof ERROR_CODES)[number];

export type BiologicalSex = "male" | "female";
export type SmokingStatus = "never" | "former" | "current";
export type PhysicalActivity = "sedentary" | "moderate" | "active";
export type ChestPainLevel = "none" | "mild_exertion" | "moderate" | "severe_acute";
export type ShortnessOfBreathLevel = "none" | "on_exertion" | "at_rest";
export type ExplanationMethod = "SHAP" | "GRADCAM";
export type FactorDirection = "INCREASE_RISK" | "DECREASE_RISK";
export type ArtifactFormat = "onnx" | "joblib";
export type StorageBackendType = "local" | "s3";

export interface MedicalDisclaimer {
  code: typeof MEDICAL_DISCLAIMER_CODE;
  text: string;
}

export interface DemographicsInput {
  age: number;
  biologicalSex: BiologicalSex;
  heightCm?: number | null;
  weightKg?: number | null;
  bmi?: number | null;
}

export interface VitalsInput {
  systolicBp?: number | null;
  diastolicBp?: number | null;
  restingHeartRate?: number | null;
}

export interface LabsInput {
  fastingBloodGlucose?: number | null;
  randomBloodGlucose?: number | null;
  hba1c?: number | null;
  totalCholesterol?: number | null;
  ldlCholesterol?: number | null;
  hdlCholesterol?: number | null;
  triglycerides?: number | null;
}

export interface LifestyleAndHistoryInput {
  smokingStatus?: SmokingStatus | null;
  physicalActivity?: PhysicalActivity | null;
  familyHistoryDiabetes?: boolean | null;
  familyHistoryHeartDisease?: boolean | null;
  knownHypertension?: boolean | null;
  knownDiabetes?: boolean | null;
}

export interface SymptomsInput {
  chestPain?: ChestPainLevel;
  shortnessOfBreath?: ShortnessOfBreathLevel;
  fatigue?: boolean;
  palpitations?: boolean;
  dizziness?: boolean;
  blurredVision?: boolean;
  excessiveThirstOrUrination?: boolean;
}

export interface TabularScreeningInput {
  sessionToken?: string | null;
  demographics: DemographicsInput;
  vitals?: VitalsInput;
  labs?: LabsInput;
  lifestyleAndHistory?: LifestyleAndHistoryInput;
  symptoms?: SymptomsInput;
}

export interface ClinicalRedFlag {
  code:
    | "HYPERTENSIVE_CRISIS"
    | "ACUTE_CARDIOPULMONARY_SYMPTOMS"
    | "SEVERE_HYPERGLYCEMIA";
  message: string;
}

export interface ModalityScores {
  tabular?: number | null;
  fundusImage?: number | null;
}

export interface ScreeningConditionSummary {
  condition: ConditionCode;
  status: ConditionStatus;
  probability: number | null;
  label: ConditionLabel | null;
  inferenceModality: InferenceModality;
  modalityScores: ModalityScores;
}

export interface TabularFactorExplanation {
  condition: ConditionCode;
  feature: string;
  displayName: string;
  value: number | string | boolean | null;
  impact: number;
  direction: FactorDirection;
}

export interface VisualOverlayExplanation {
  condition: ConditionCode;
  assetKey: string;
  assetUrl: string;
  description: string;
}

export interface ScreeningExplainability {
  tabularTopFactors: TabularFactorExplanation[];
  visualOverlays: VisualOverlayExplanation[];
}

export interface ScreeningAssets {
  fundusSanitizedUrl: string | null;
}

export interface ScreeningResponse {
  screeningId: string;
  createdAt: string;
  screeningMode: ScreeningMode;
  activeModalities: ModalityCode[];
  cardioRiskScore: number;
  riskLevel: RiskLevel;
  confidenceScore: number;
  confidenceLevel: ConfidenceLevel;
  dataCompletenessScore: number;
  clinicalRedFlags: ClinicalRedFlag[];
  conditions: ScreeningConditionSummary[];
  explainability: ScreeningExplainability;
  assets: ScreeningAssets;
  medicalDisclaimer: MedicalDisclaimer;
}

export interface ScreeningListItem {
  screeningId: string;
  createdAt: string;
  screeningMode: ScreeningMode;
  activeModalities: ModalityCode[];
  cardioRiskScore: number;
  riskLevel: RiskLevel;
  confidenceLevel: ConfidenceLevel;
}

export interface PaginationMeta {
  page: number;
  pageSize: number;
  totalItems: number;
  totalPages: number;
}

export interface ScreeningListResponse {
  items: ScreeningListItem[];
  pagination: PaginationMeta;
  medicalDisclaimer: MedicalDisclaimer;
}

export interface ConditionFactorContribution {
  feature: string;
  displayName: string;
  value: number | string | boolean | null;
  impact: number;
  direction: FactorDirection;
}

export interface ConditionExplanation {
  method: ExplanationMethod;
  summaryText: string;
  topFactors: ConditionFactorContribution[];
  gradcamAssetKey: string | null;
}

export interface ConditionModuleOutput {
  condition: ConditionCode;
  modality: ModalityCode;
  status: ConditionStatus;
  probability: number | null;
  label: ConditionLabel | null;
  featureCoverage: number | null;
  modelId: string;
  modelVersion: string;
  explanation: ConditionExplanation;
}

export interface ModelManifest {
  modelId: string;
  version: string;
  condition: string;
  modality: string;
  artifactFormat: ArtifactFormat;
  artifactPath: string;
  sha256: string;
  trainingDataset: string;
  randomSeed: number;
  inputSpec: {
    requiredFeatures: string[];
    optionalFeatures: string[];
    minFeatureCoverage: number;
    applyClahe: boolean;
    imageSize: number | null;
  };
  calibration: {
    method: string;
    brierScore: number;
    ece: number;
  };
  metrics: {
    auroc: number;
    sensitivityAtScreeningThreshold: number;
    specificityAtScreeningThreshold: number;
    f1Score: number;
  };
  thresholds: {
    screeningPositive: number;
    highRisk: number;
    veryHighRisk: number;
  };
  isActive: boolean;
  createdAt: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  version: string;
  database: "connected" | "disconnected";
  storage: StorageBackendType;
  activeModelsCount: number;
  timestamp: string;
}

export interface ErrorEnvelope {
  error: {
    code: ErrorCode;
    message: string;
    details: Record<string, unknown>;
    requestId: string;
    timestamp: string;
  };
  medicalDisclaimer: MedicalDisclaimer;
}
