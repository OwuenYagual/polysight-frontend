import type {AnalysisResponse, GatewayHealth, ModelsResponse} from '../types';

export class AppApiError extends Error {
  constructor(
    message: string,
    public readonly code: string,
    public readonly retryable = false,
  ) {
    super(message);
  }
}

async function decodeError(response: Response): Promise<AppApiError> {
  try {
    const body = await response.json();
    return new AppApiError(
      body.error?.message ?? 'No fue posible completar la solicitud.',
      body.error?.code ?? 'ANALYSIS_FAILED',
      body.error?.retryable ?? false,
    );
  } catch {
    return new AppApiError('El gateway devolvió una respuesta inesperada.', 'ANALYSIS_FAILED');
  }
}

export async function analyzeImage(file: File, signal?: AbortSignal): Promise<AnalysisResponse> {
  const body = new FormData();
  body.append('image', file);
  const response = await fetch('/api/v1/analyses', {method: 'POST', body, signal});
  if (!response.ok) throw await decodeError(response);
  return response.json();
}

export async function getHealth(signal?: AbortSignal): Promise<GatewayHealth> {
  const response = await fetch('/api/v1/health', {signal});
  if (!response.ok) throw await decodeError(response);
  return response.json();
}

export async function getModels(signal?: AbortSignal): Promise<ModelsResponse> {
  const response = await fetch('/api/v1/models', {signal});
  if (!response.ok) throw await decodeError(response);
  return response.json();
}
