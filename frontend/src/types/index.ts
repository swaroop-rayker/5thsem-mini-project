/**
 * Core TypeScript definitions matching backend API-001 specification.
 */

export type DiagnosticVerdict = 'HEALTHY' | 'INFECTED' | 'NON_FUNGAL' | 'NON_SKIN' | 'NEEDS_CLOSEUP';

export type SkinDetailLevel = 'NONE' | 'LOW_DETAIL' | 'CLOSE_UP_DETAILED';

export interface SkinAnalysisDTO {
  skin_detected: boolean;
  detail_level: SkinDetailLevel;
  detail_label: string;
  closeness_score: number;
  closeness_percentage: string;
  skin_coverage_percentage: string;
  assessment_message: string;
}

export interface CureStepDTO {
  step_number: number;
  phase: string;
  action: string;
  duration: string;
}

export interface CurePlanDTO {
  condition_name: string;
  summary: string;
  topical_ointments: string[];
  oral_pills: string[];
  home_remedies_and_hygiene: string[];
  total_duration: string;
  treatment_sequence: CureStepDTO[];
  medical_disclaimer: string;
  /** Live MedlinePlus attribution; null/absent when the service was unreachable. */
  icd10_code?: string | null;
  source_name?: string | null;
  source_title?: string | null;
  source_url?: string | null;
  source_summary?: string | null;
  retrieved_at?: string | null;
  patient_notes?: PatientNotes | null;
  patient_highlights?: PlanHighlight[];
  /** Official MedlinePlus drug pages for medicines the plan names (doses stay curated). */
  drug_links?: DrugInfoLink[];
}

export interface DrugInfoLink {
  drug: string;
  rxcui: string;
  routes: ('topical' | 'oral')[];
  title: string;
  url: string;
  retrieved_at: string;
}

export interface PatientNotes {
  pregnant_or_breastfeeding: boolean;
  liver_disease: boolean;
  diabetes: boolean;
  child_under_12: boolean;
  other_medication: boolean;
}

export type PlanSection =
  | 'summary'
  | 'topical_ointments'
  | 'oral_pills'
  | 'home_remedies_and_hygiene'
  | 'treatment_sequence'
  | 'medical_disclaimer';

/** A curated cure-plan line relevant to one patient note (text is verbatim from the plan). */
export interface PlanHighlight {
  factor: keyof PatientNotes;
  factor_label: string;
  section: PlanSection;
  index: number;
  text: string;
}

export interface ProbabilityBreakdown {
  [className: string]: number;
}

export interface ExecutionMetadata {
  latency_ms: number;
  device: string;
  model_version: string;
}

export interface DiagnosticResultDTO {
  diagnosis_id: string;
  verdict: DiagnosticVerdict;
  diagnosis_performed: boolean;
  infection_subtype: string;
  confidence_score: number;
  confidence_percentage: string;
  is_uncertain: boolean;
  skin_analysis: SkinAnalysisDTO;
  probability_breakdown: ProbabilityBreakdown;
  clinical_summary: string;
  cure_plan?: CurePlanDTO | null;
  execution_metadata: ExecutionMetadata;
  /** For NON_FUNGAL: the closer non-fungal match named by the models. */
  possible_condition?: string | null;
  /** Body site recognised with high confidence, e.g. "chest / back / abdomen". */
  body_site?: string | null;
  /** Location-defined subtypes down-weighted because they don't occur at body_site. */
  site_adjusted_subtypes?: string[];
  /** Photo-quality warnings the user chose to override (screened anyway). */
  quality_warnings?: string[];
}

export interface UserDTO {
  id: string;
  email: string;
  full_name?: string | null;
  is_verified?: boolean;
  total_diagnoses?: number;
  created_at: string;
}

export interface AuthTokenDTO {
  access_token: string;
  token_type: string;
  expires_in_seconds: number;
}

export interface AuthResponseData {
  user: UserDTO;
  /** Null when the account must confirm its email before a session starts. */
  token: AuthTokenDTO | null;
  verification_required?: boolean;
  verification_email_sent?: boolean;
  dev_verification_token?: string | null;
}

export interface ResendVerificationResponseData {
  message: string;
  dev_verification_token?: string | null;
}

export interface ForgotPasswordResponseData {
  message: string;
  dev_reset_token?: string | null;
}

export interface UserPreferenceDTO {
  theme: string;
  updated_at: string;
}

export interface DiagnosisHistoryItemDTO {
  id: string;
  verdict: DiagnosticVerdict;
  infection_subtype: string | null;
  confidence_score: number;
  created_at: string;
}

export interface DiagnosisHistoryResponseData {
  total_records: number;
  items: DiagnosisHistoryItemDTO[];
}

export interface HardwareTelemetry {
  cuda_available: boolean;
  device_name: string;
  vram_total_mb?: number | null;
}

export interface SubsystemStatus {
  database: string;
  model_engine: string;
  hardware_acceleration: HardwareTelemetry;
}

export interface HealthStatusDTO {
  status: string;
  subsystems: SubsystemStatus;
  version: string;
  timestamp: string;
}

export interface AppErrorPayload {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  timestamp: string;
}

export interface ApiErrorResponse {
  success: false;
  error: AppErrorPayload;
}

export interface ApiSuccessResponse<T> {
  success: true;
  data: T;
  metadata?: {
    timestamp: string;
  };
}
