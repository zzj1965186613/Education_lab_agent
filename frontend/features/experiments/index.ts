import demoProjects from "./demo-projects.json";

export type ExperimentWorkspaceSection = "design" | "datasets" | "analysis" | "reports" | "ppt";

export type ExperimentStatus =
  | "draft"
  | "generating_design"
  | "design_ready"
  | "dataset_uploaded"
  | "analysis_running"
  | "analysis_ready"
  | "report_ready"
  | "ppt_ready"
  | "archived"
  | "failed";

export type ExperimentType = "muon_lifetime";

export type KnowledgeReviewStatus = "approved" | "draft_review_required";

export const REQUIRED_EXPERIMENT_DESIGN_SECTIONS = [
  "objectives",
  "principles",
  "equipment",
  "procedures",
  "precautions",
  "data_processing_plan",
  "error_analysis_guidance",
  "report_outline",
  "ppt_outline"
] as const;

export type ExperimentDesignSectionKey = (typeof REQUIRED_EXPERIMENT_DESIGN_SECTIONS)[number];

export const EXPERIMENT_DESIGN_SECTION_LABELS: Record<ExperimentDesignSectionKey, string> = {
  objectives: "Objectives",
  principles: "Principles",
  equipment: "Equipment",
  procedures: "Procedures",
  precautions: "Precautions",
  data_processing_plan: "Data-processing plan",
  error_analysis_guidance: "Error-analysis guidance",
  report_outline: "Report outline",
  ppt_outline: "PPT outline"
};

export type KnowledgeRef = {
  knowledge_chunk_id: string;
  source_path: string;
  section_title: string;
  version: string;
  status?: KnowledgeReviewStatus;
  review_status?: KnowledgeReviewStatus;
  citation_label?: string;
};

export type ExperimentDesignJson = {
  schema_version: string;
  experiment_id: string;
  experiment_type: ExperimentType;
  prompt: string;
  teaching_level: string | null;
  review_status: KnowledgeReviewStatus;
  sections: Record<ExperimentDesignSectionKey, string[]>;
  knowledge_refs: KnowledgeRef[];
  generated_by: {
    agent: string;
    model: string;
    prompt_version: string;
  };
  source_job_id: string | null;
  orchestration_schema_version: string | null;
  metadata: Record<string, unknown>;
};

export type ExperimentProject = {
  id: string;
  owner_id: string;
  title: string;
  experiment_type: ExperimentType;
  status: ExperimentStatus;
  input_prompt: string;
  created_at: string;
  updated_at: string;
  generated_design_json: ExperimentDesignJson | null;
  knowledge_refs: KnowledgeRef[];
};

export type ExperimentSummary = {
  id: string;
  title: string;
  status: ExperimentStatus;
  updated_at: string;
  review_status: KnowledgeReviewStatus | null;
};

export type CreateExperimentInput = {
  title: string;
  input_prompt: string;
  experiment_type?: ExperimentType;
};

export type GenerateDesignInput = {
  teaching_level: string;
  language: string;
  template_version: string;
  prompt_options: Record<string, string>;
};

export type ApiRequestPreview = {
  method: "POST";
  endpoint: string;
  headers: Record<string, string>;
  body: Record<string, unknown>;
};

export type DesignJobSummary = {
  id: string;
  job_type: "generate_design";
  status: "queued";
  experiment_id: string;
  requested_at: string;
  request: ApiRequestPreview;
};

type DemoProjectFile = {
  experiments: ExperimentProject[];
};

export const experimentProjects = (demoProjects as DemoProjectFile).experiments;

export function listExperimentSummaries(): ExperimentSummary[] {
  return experimentProjects.map((project) => ({
    id: project.id,
    title: project.title,
    status: project.status,
    updated_at: project.updated_at,
    review_status: project.generated_design_json?.review_status ?? null
  }));
}

export function getExperimentWorkspace(id: string): ExperimentProject {
  return (
    experimentProjects.find((project) => project.id === id) ?? {
      id,
      owner_id: "usr_instructor_demo",
      title: id,
      experiment_type: "muon_lifetime",
      status: "draft",
      input_prompt: "New muon lifetime experiment design request.",
      created_at: new Date(0).toISOString(),
      updated_at: new Date(0).toISOString(),
      generated_design_json: null,
      knowledge_refs: []
    }
  );
}

export function createExperimentDraft(input: CreateExperimentInput): ExperimentProject {
  const timestamp = new Date().toISOString();
  const slug = input.title
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 36);

  return {
    id: `exp_${slug || "muon_lifetime"}`,
    owner_id: "usr_instructor_demo",
    title: input.title.trim(),
    experiment_type: input.experiment_type ?? "muon_lifetime",
    status: "draft",
    input_prompt: input.input_prompt.trim(),
    created_at: timestamp,
    updated_at: timestamp,
    generated_design_json: null,
    knowledge_refs: []
  };
}

export function buildCreateExperimentRequest(
  input: CreateExperimentInput,
  idempotencyKey: string
): ApiRequestPreview {
  return {
    method: "POST",
    endpoint: "/api/v1/experiments",
    headers: {
      "Idempotency-Key": idempotencyKey
    },
    body: {
      title: input.title.trim(),
      experiment_type: input.experiment_type ?? "muon_lifetime",
      input_prompt: input.input_prompt.trim()
    }
  };
}

export function buildGenerateDesignRequest(
  experimentId: string,
  input: GenerateDesignInput,
  idempotencyKey: string
): ApiRequestPreview {
  return {
    method: "POST",
    endpoint: `/api/v1/experiments/${experimentId}/generate-design`,
    headers: {
      "Idempotency-Key": idempotencyKey
    },
    body: {
      prompt_options: input.prompt_options,
      teaching_level: input.teaching_level,
      language: input.language,
      template_version: input.template_version
    }
  };
}

export function requestDesignGeneration(
  experimentId: string,
  input: GenerateDesignInput
): DesignJobSummary {
  const requestedAt = new Date().toISOString();
  const idempotencyKey = `ui-generate-design-${experimentId}`;

  return {
    id: `job_generate_design_${experimentId.replace(/^exp_/, "")}`,
    job_type: "generate_design",
    status: "queued",
    experiment_id: experimentId,
    requested_at: requestedAt,
    request: buildGenerateDesignRequest(experimentId, input, idempotencyKey)
  };
}

export function formatExperimentStatus(status: ExperimentStatus): string {
  return status
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function isReviewRequired(status: KnowledgeReviewStatus | null | undefined): boolean {
  return status === "draft_review_required";
}
