import type {components} from './api/schema';

export type AnalysisResponse = components['schemas']['AnalysisResponse'];
export type GatewayHealth = components['schemas']['GatewayHealth'];
export type ModelsResponse = components['schemas']['ModelsResponse'];
export type ModelInfo = components['schemas']['ModelInfo'];
export type ClassificationResult = components['schemas']['ClassificationResult'];
export type SegmentationResult = components['schemas']['SegmentationResult'];

export type RequestState =
  | {status: 'idle'}
  | {status: 'loading'}
  | {status: 'success'; data: AnalysisResponse}
  | {status: 'error'; message: string; code: string; retryable: boolean};
