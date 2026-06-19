import demoAnalysisResults from "./demo-analysis-result.json";

export type AnalysisShellState = "not_started" | "queued" | "ready";

export type ApiGetRequestPreview = {
  method: "GET";
  endpoint: string;
  headers: Record<string, string>;
};

export type AnalysisJobMetadata = {
  analysis_job_id: string;
  job_id: string;
  experiment_id: string;
  dataset_id: string;
  status: string;
  parameters: Record<string, unknown>;
  results_artifact_id: string | null;
  chart_artifact_ids: string[];
  diagnostics_artifact_id: string | null;
  created_at: string;
  completed_at: string | null;
};

export type JobMetadata = {
  job_id: string;
  job_type: string;
  status: string;
  experiment_id: string;
  dataset_id: string | null;
  requested_by: string;
  input_json: Record<string, unknown>;
  output_artifact_ids: string[];
  error: Record<string, unknown> | null;
  idempotency_key: string | null;
  attempt_count: number;
  max_attempts: number;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  canceled_at: string | null;
};

export type ArtifactMetadata = {
  artifact_id: string;
  artifact_type: string;
  status: string;
  experiment_id: string;
  dataset_id: string | null;
  job_id: string | null;
  created_by: string;
  storage_uri: string | null;
  filename: string | null;
  content_type: string;
  byte_size: number | null;
  checksum_sha256: string | null;
  schema_version: string | null;
  template_version: string | null;
  source_artifact_ids: string[];
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type HistogramPayload = {
  schema_version: string;
  source_format: string;
  bin_width_us: number;
  bin_count: number;
  total_counts: number;
  bin_starts_us: number[];
  bin_ends_us: number[];
  bin_centers_us: number[];
  counts: number[];
};

export type FitParameter = {
  value: number;
  standard_error: number;
  unit: string;
  confidence_interval?: number[];
  confidence_interval_95?: number[];
  fixed?: boolean;
};

export type FitPayload = {
  schema_version: string;
  fit_engine_version: string;
  model: string;
  background_enabled: boolean;
  parameter_order: string[];
  fit_range: {
    min: number;
    max: number;
    unit: string;
  };
  bin_count: number;
  total_counts: number;
  amplitude: FitParameter;
  lifetime: FitParameter;
  background: FitParameter;
  covariance_matrix: number[][];
};

export type FitQualityPayload = {
  chi_square: number;
  reduced_chi_square: number;
  degrees_of_freedom: number;
  diagnostic_codes: string[];
  fit_quality_label: string;
};

export type AnalysisResultJson = {
  schema_version: string;
  analysis_job_id: string;
  job_id: string;
  experiment_id: string;
  dataset_id: string;
  status: string;
  histogram: HistogramPayload;
  fit: FitPayload;
  fit_quality: FitQualityPayload;
  residuals: number[];
  normalized_residuals: number[];
  fitted_counts: number[];
  diagnostic_codes: string[];
  chart_artifact_ids: string[];
  charts: Array<Record<string, unknown>>;
  [key: string]: unknown;
};

export type AnalysisResultReviewResponse = {
  schema_version: string;
  analysis_job: AnalysisJobMetadata;
  job: JobMetadata;
  result_artifact: ArtifactMetadata;
  analysis_result_json: AnalysisResultJson;
  chart_artifacts: ArtifactMetadata[];
};

type DemoAnalysisResultFile = {
  analysis_results: AnalysisResultReviewResponse[];
};

export const analysisResultReviews = (demoAnalysisResults as DemoAnalysisResultFile).analysis_results;

export function getAnalysisResultReviewForExperiment(
  experimentId: string
): AnalysisResultReviewResponse | null {
  return (
    analysisResultReviews.find(
      (review) => review.analysis_job.experiment_id === experimentId
    ) ?? null
  );
}

export function buildAnalysisResultRequest(analysisJobId: string): ApiGetRequestPreview {
  return {
    method: "GET",
    endpoint: `/api/v1/analysis-jobs/${analysisJobId}/result`,
    headers: {}
  };
}

export function formatAnalysisNumber(value: number | null | undefined, fractionDigits = 3): string {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return "--";
  }

  return new Intl.NumberFormat("en", {
    maximumFractionDigits: fractionDigits,
    minimumFractionDigits: 0
  }).format(value);
}
