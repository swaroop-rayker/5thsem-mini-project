import { HealthStatusDTO, ApiErrorResponse } from '../types';

const API_BASE = '/api/v1';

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

/**
 * Handles JSON error extraction conforming to API-001 error envelopes.
 */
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

  return response.json() as Promise<T>;
}

export async function fetchHealthStatus(): Promise<HealthStatusDTO> {
  const response = await fetch(`${API_BASE}/health`, {
    headers: { 'Accept': 'application/json' },
  });
  return handleResponse<HealthStatusDTO>(response);
}
