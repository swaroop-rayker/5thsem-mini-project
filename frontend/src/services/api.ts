import {
  HealthStatusDTO,
  ApiErrorResponse,
  ApiSuccessResponse,
  AuthResponseData,
  UserDTO,
  ForgotPasswordResponseData,
  UserPreferenceDTO,
  DiagnosticResultDTO,
  PatientNotes,
  ResendVerificationResponseData,
  DiagnosisHistoryResponseData,
} from '../types';

const RAW_API_ROOT = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');
const API_BASE = RAW_API_ROOT
  ? RAW_API_ROOT.endsWith('/api/v1')
    ? RAW_API_ROOT
    : `${RAW_API_ROOT}/api/v1`
  : '/api/v1';
const TOKEN_KEY = 'dermascan_auth_token';

export class ApiServiceError extends Error {
  public readonly code: string;
  public readonly details?: Record<string, unknown>;

  constructor(code: string, message: string, details?: Record<string, unknown>) {
    super(message);
    this.name = 'ApiServiceError';
    this.code = code;
    this.details = details;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearStoredToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    try {
      const errData: ApiErrorResponse = await response.json();
      throw new ApiServiceError(
        errData.error?.code || 'UNKNOWN_ERROR',
        errData.error?.message || 'An unexpected error occurred.',
        errData.error?.details
      );
    } catch (e) {
      if (e instanceof ApiServiceError) throw e;
      throw new ApiServiceError(
        'HTTP_ERROR',
        `Request failed with status ${response.status}: ${response.statusText}`
      );
    }
  }

  const payload: ApiSuccessResponse<T> = await response.json();
  return payload.data;
}

export async function fetchHealthStatus(): Promise<HealthStatusDTO> {
  const response = await fetch(`${API_BASE}/health`, {
    headers: { Accept: 'application/json' },
  });
  if (!response.ok) {
    throw new ApiServiceError('HEALTHCHECK_FAILED', 'Backend healthcheck service unavailable.');
  }
  return response.json() as Promise<HealthStatusDTO>;
}

export async function registerAccount(payload: {
  email: string;
  password: string;
  full_name?: string;
}): Promise<AuthResponseData> {
  const response = await fetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await handleResponse<AuthResponseData>(response);
  if (data.token) setStoredToken(data.token.access_token);
  return data;
}

export async function verifyEmail(token: string): Promise<AuthResponseData> {
  const response = await fetch(`${API_BASE}/auth/verify-email`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ token }),
  });
  const data = await handleResponse<AuthResponseData>(response);
  if (data.token) setStoredToken(data.token.access_token);
  return data;
}

export async function resendVerification(email: string): Promise<ResendVerificationResponseData> {
  const response = await fetch(`${API_BASE}/auth/resend-verification`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ email }),
  });
  return handleResponse<ResendVerificationResponseData>(response);
}

export async function loginAccount(payload: {
  email: string;
  password: string;
}): Promise<AuthResponseData> {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await handleResponse<AuthResponseData>(response);
  if (data.token) setStoredToken(data.token.access_token);
  return data;
}

export async function requestPasswordReset(email: string): Promise<ForgotPasswordResponseData> {
  const response = await fetch(`${API_BASE}/auth/forgot-password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ email }),
  });
  return handleResponse<ForgotPasswordResponseData>(response);
}

export async function submitPasswordReset(payload: {
  token: string;
  new_password: string;
}): Promise<{ message: string }> {
  const response = await fetch(`${API_BASE}/auth/reset-password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleResponse<{ message: string }>(response);
}

export async function fetchMyProfile(): Promise<UserDTO> {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE}/users/me`, {
    headers: {
      Accept: 'application/json',
      Authorization: `Bearer ${token || ''}`,
    },
  });
  return handleResponse<UserDTO>(response);
}

export async function changeMyPassword(payload: {
  current_password: string;
  new_password: string;
}): Promise<{ message: string }> {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE}/users/me/password`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      Authorization: `Bearer ${token || ''}`,
    },
    body: JSON.stringify(payload),
  });
  return handleResponse<{ message: string }>(response);
}

export async function fetchMyPreferences(): Promise<UserPreferenceDTO> {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE}/users/me/preferences`, {
    headers: {
      Accept: 'application/json',
      Authorization: `Bearer ${token || ''}`,
    },
  });
  return handleResponse<UserPreferenceDTO>(response);
}

export async function updateMyPreferences(theme: string): Promise<UserPreferenceDTO> {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE}/users/me/preferences`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      Authorization: `Bearer ${token || ''}`,
    },
    body: JSON.stringify({ theme }),
  });
  return handleResponse<UserPreferenceDTO>(response);
}

export async function diagnoseSkinImage(
  file: File,
  notes?: PatientNotes,
  overrideQuality = false
): Promise<DiagnosticResultDTO> {
  const token = getStoredToken();
  const formData = new FormData();
  formData.append('image', file);
  if (overrideQuality) formData.append('override_quality', 'true');
  if (notes) {
    (Object.keys(notes) as (keyof PatientNotes)[]).forEach((key) => {
      if (notes[key]) formData.append(key, 'true');
    });
  }

  const headers: HeadersInit = {
    Accept: 'application/json',
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}/diagnose`, {
    method: 'POST',
    headers,
    body: formData,
  });
  return handleResponse<DiagnosticResultDTO>(response);
}

/** Permanently deletes every audit-log record of the signed-in user. */
export async function clearDiagnosisHistory(): Promise<{ deleted_records: number }> {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE}/diagnose/history`, {
    method: 'DELETE',
    headers: {
      Accept: 'application/json',
      Authorization: `Bearer ${token || ''}`,
    },
  });
  return handleResponse<{ deleted_records: number }>(response);
}

export async function fetchDiagnosisHistory(limit = 20, offset = 0): Promise<DiagnosisHistoryResponseData> {
  const token = getStoredToken();
  const response = await fetch(`${API_BASE}/diagnose/history?limit=${limit}&offset=${offset}`, {
    headers: {
      Accept: 'application/json',
      Authorization: `Bearer ${token || ''}`,
    },
  });
  return handleResponse<DiagnosisHistoryResponseData>(response);
}

