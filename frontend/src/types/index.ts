/**
 * Core TypeScript definitions matching backend API-001 specification.
 */

export type DiagnosticVerdict = 'HEALTHY' | 'INFECTED';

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
  infection_subtype: string;
  confidence_score: number;
  confidence_percentage: string;
  is_uncertain: boolean;
  probability_breakdown: ProbabilityBreakdown;
  clinical_summary: string;
  execution_metadata: ExecutionMetadata;
}

export interface UserDTO {
  id: string;
  email: string;
  full_name?: string | null;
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
  token: AuthTokenDTO;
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
