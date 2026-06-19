# Educational Lab Agent - Technical Specification

## 1. Document Purpose

This technical specification defines how Educational Lab Agent should be built to satisfy the requirements in [01_PRD.md](01_PRD.md). It covers architecture, agent design, technology choices, data model, APIs, MVP authorization, storage, artifact registry, job system, RAG, deterministic data analysis, report generation, PPT generation, and generated output schemas.

This document does not define product priority, delivery schedule, or task execution. Those belong in [01_PRD.md](01_PRD.md), [03_ENGINEERING_PLAN.md](03_ENGINEERING_PLAN.md), and [04_TASKS.md](04_TASKS.md).

## 2. System Architecture

### 2.1 Logical Components

| Component | Responsibility | Primary PRD Coverage |
| --- | --- | --- |
| Web Frontend | User workspace, project creation, uploads, analysis review, report preview, PPT generation UI. | FR-001, FR-016 |
| Backend API | Typed service boundary for users, projects, datasets, analysis jobs, generated artifacts, and downloads. | FR-001, FR-006, FR-009, FR-016 |
| Authorization Policy | Enforces MVP role, project relationship, artifact download, and system actor boundaries defined in [09_RBAC_PERMISSION_MATRIX.md](09_RBAC_PERMISSION_MATRIX.md). | FR-001, NFR-004 |
| Agent Orchestrator | Coordinates experiment design, data analysis, report generation, and PPT generation agents. | FR-002, FR-004, FR-012, FR-014 |
| RAG Service | Indexes and retrieves approved knowledge base content with metadata and citations. | FR-003, FR-005 |
| Analysis Service | Validates CSV files, cleans data, builds histograms, fits models, and computes uncertainty. | FR-007, FR-008, FR-009, FR-010, FR-011 |
| Report Service | Generates editable reports and PDF exports from templates and artifacts. | FR-012, FR-013 |
| PPT Service | Generates PPTX courseware from design content, figures, and templates. | FR-014 |
| Job System | Persists and executes minimum viable background jobs for design generation, validation, analysis, report export, and PPT export. | FR-009, FR-012, FR-014, FR-015 |
| Artifact Registry | Maintains the authoritative metadata index for raw files, cleaned files, validation outputs, analysis JSON, charts, reports, PDFs, slide models, and PPTX files. | FR-006, FR-011, FR-013, FR-014, FR-015, FR-016 |
| Relational Database | Stores users, experiments, datasets, reports, jobs, metadata, permissions, and audit records. | FR-001, FR-015, FR-016 |
| Object Storage | Stores uploaded CSV files, cleaned datasets, charts, reports, PPTX files, and generated artifacts. | FR-006, FR-011, FR-013, FR-014, FR-015 |

### 2.2 Runtime Flow

1. User authenticates with an MVP-enabled role.
2. Backend verifies role permission and project relationship before creating, reading, mutating, downloading, or enqueueing work.
3. User creates an experiment project.
4. Backend persists the project and creates a `generate_design` job only after authorization succeeds.
5. RAG service retrieves approved knowledge sections for the selected experiment type.
6. Experiment Design Agent generates structured design content with references and writes an artifact registry record for the design JSON.
7. User uploads a CSV dataset.
8. Backend stores the raw file, creates a raw dataset artifact, validates the CSV through the deterministic Analysis Service, creates validation and cleaned dataset artifacts, and creates an `analyze_dataset` job when validation passes.
9. Analysis Service is the only component allowed to compute histogram, fit parameters, residuals, confidence intervals, chi-square metrics, and uncertainty values.
10. Data Analysis Agent may call analysis tools and explain returned results, but it must not calculate or alter numeric results.
11. Report Generation Agent creates structured report content and calls the Report Service to render DOCX/PDF artifacts.
12. PPT Generation Agent creates a structured slide model and calls the PPT Service to render PPTX artifacts.
13. Artifact Registry records every generated file or structured output and exposes artifact metadata for authorized project views and downloads.
14. Frontend displays project state, job status, generated artifacts, and downloads according to server-provided permissions.

### 2.3 Deployment Shape

MVP should support a local or on-premise-friendly deployment:

- Frontend: Next.js application.
- Backend: FastAPI application.
- Database: PostgreSQL with pgvector extension.
- Object storage: MinIO locally, S3-compatible storage in cloud deployments.
- Worker process: minimum viable single-node job worker backed by persisted PostgreSQL job rows.
- Knowledge base: Markdown source files indexed into PostgreSQL plus pgvector.

## 3. Agent Architecture

### 3.1 Agent Roles

| Agent | Responsibility | Inputs | Outputs |
| --- | --- | --- | --- |
| Main Agent | Orchestrates workflow, validates state transitions, routes tasks to specialized agents, and assembles final experiment package. | User request, role, project state, uploaded files, selected experiment type. | Task plan, agent calls, package status, final artifact index. |
| Experiment Design Agent | Generates teaching design content grounded in retrieved knowledge. | Experiment topic, teaching level, syllabus constraints, retrieved sections. | Objectives, principles, equipment, procedures, precautions, data-processing plan, report outline, PPT outline. |
| Data Analysis Agent | Calls deterministic analysis tools and converts stored numerical outputs into educational explanations. It must not compute, estimate, transform, round, or correct numerical results itself. | Dataset metadata, cleaned data artifact IDs, column mapping, fit output artifact IDs, chart artifact IDs. | Analysis interpretation, residual comments, uncertainty explanation, error-analysis summary based only on returned tool outputs. |
| Report Generation Agent | Produces structured experiment reports. | Design content, analysis output, charts, templates, metadata. | Editable report content, document export request, PDF export request, report metadata. |
| PPT Generation Agent | Produces courseware slides. | Design content, analysis summary, charts, teaching template. | PPTX outline, slide content, generated PPTX artifact, speaker-note candidates. |

### 3.2 Orchestration Rules

- Main Agent must retrieve knowledge before any design generation.
- Agents must receive explicit experiment type and user role context.
- Agents and workers must receive scoped authorization context and must not perform work for resources outside the authorized job or project.
- Generated scientific claims should include knowledge references when the claim depends on source material.
- Data analysis calculations must be performed by deterministic analysis services, not by free-form text generation.
- SciPy-backed Analysis Service outputs are the only authoritative source for CSV-derived numerical results.
- Agents must not calculate, estimate, round, interpolate, extrapolate, normalize, aggregate, or otherwise transform numerical results.
- Agents may only request computations through registered deterministic tools or services and explain the returned values without changing them.
- Report and PPT agents should consume structured analysis outputs rather than re-computing numerical results.
- Agent outputs should be persisted with model, prompt version, template version, and knowledge version metadata.

### 3.3 Agent Failure Handling

- Missing knowledge: return a blocked generation status and identify missing sections.
- Invalid dataset: return validation errors and do not start fitting.
- Fit failure: persist diagnostics and show recommended user actions.
- Export failure: keep report or PPT content state and retry artifact rendering independently.

### 3.4 Agent Computation Boundary

Agents are not computation engines. In the MVP, an agent is allowed to:

- Select a registered tool or service based on workflow state.
- Pass artifact IDs, job IDs, user-selected parameters, and schema-validated inputs to that tool.
- Explain returned values in teaching language.
- Cite the artifact, job, schema version, and analysis parameter set used to produce a value.

An agent is prohibited from:

- Performing arithmetic or statistical calculations on CSV-derived values.
- Computing histograms, fitted parameters, uncertainties, residuals, chi-square values, confidence intervals, rates, averages, or percentages.
- Reformatting a numerical value in a way that changes precision, rounding, units, or interpretation unless that formatted display value is returned by the deterministic service.
- Filling missing numerical values from model knowledge or guesses.
- Recomputing an exported chart, table, report value, or slide value outside the deterministic services.

If an agent needs a value that is not present in the stored analysis output, it must create or request a new deterministic job rather than deriving the value itself.

## 4. Technology Stack Selection

| Layer | Selection | Rationale |
| --- | --- | --- |
| Frontend | Next.js, React, TypeScript | Supports structured teaching workspace, modern React patterns, typed UI development, and report/PPT preview flows. |
| Backend | FastAPI, Python | Fits scientific analysis workflows and supports typed APIs, async handling, and Python scientific libraries. |
| Agent Framework | CrewAI for MVP, LangGraph optional later | CrewAI matches role-based multi-agent collaboration. LangGraph may be introduced later for lower-level stateful graph orchestration. |
| Database | PostgreSQL | Stores relational project, user, dataset, report, job, and audit data. |
| Vector Search | pgvector for MVP, Qdrant if scale requires | pgvector keeps embeddings and metadata close to core data for MVP. Qdrant is a later option for higher retrieval volume or advanced filtering. |
| Object Storage | MinIO locally, S3-compatible cloud storage | Supports uploaded datasets, generated charts, reports, PPTX files, and artifact versioning. |
| Artifact Registry | PostgreSQL metadata table plus object storage URIs | Provides one authoritative index for every stored or generated artifact without storing file bytes in the database. |
| Job System | PostgreSQL-backed job table plus a single-node Python worker for MVP | Avoids adding Celery, Redis, or a distributed queue before the workflow is proven. Can be replaced later behind the same job API. |
| Data Analysis | pandas for CSV IO/schema inspection, SciPy for all authoritative numerical computation, Matplotlib for chart rendering | Keeps parsing separate from deterministic computation. Published numerical results must come from the SciPy-backed Analysis Service. |
| Static Charts | Matplotlib | Publication-ready PNG, SVG, and PDF chart generation for reports and PPTs. |
| Interactive Charts | Plotly in beta | Web preview and exploration without changing report/PPT static export requirements. |
| ROOT Support | PyROOT optional in beta | Useful for particle and nuclear physics workflows where ROOT is required by instructors. |
| Report DOCX Generation | docxtpl plus python-docx | Final MVP decision. Use controlled `.docx` templates with structured report JSON. `python-docx` may be used for post-processing and document assembly. |
| Report PDF Generation | WeasyPrint from controlled HTML/CSS rendered from the same structured report JSON | Final MVP decision. Avoids requiring Microsoft Word, LibreOffice, or Office automation on Windows. Startup preflight must verify required runtime dependencies. |
| PPT Generation | python-pptx | Final MVP decision. Generates editable `.pptx` files from structured slide model JSON and project-maintained templates without requiring PowerPoint automation. |

## 5. Data Model

### 5.1 Core Entities

| Entity | Key Fields | Notes |
| --- | --- | --- |
| users | id, email, name, role, institution, auth_provider, password_hash, created_at, updated_at | MVP-enabled roles are `instructor` and `teaching_assistant`. `student`, `lab_administrator`, `knowledge_curator`, and `system_administrator` are reserved or deferred until explicitly activated. `password_hash` stores local MVP password credentials only; no plaintext passwords are stored. |
| experiments | id, owner_id, title, experiment_type, status, input_prompt, generated_design_json, knowledge_refs_json, created_at, updated_at | Stores the project-level experiment package. |
| experiment_participants | id, experiment_id, user_id, role, access_level, added_by, created_at | MVP project membership table for instructor and teaching assistant participants. Student membership is deferred. |
| datasets | id, experiment_id, uploader_id, filename, file_uri, cleaned_file_uri, schema_json, row_count, analysis_status, created_at, updated_at | Tracks raw and cleaned dataset files. |
| jobs | id, job_type, status, experiment_id, dataset_id, requested_by, input_json, output_artifact_ids_json, error_json, idempotency_key, attempt_count, max_attempts, created_at, started_at, completed_at, canceled_at | Minimum viable persisted job system for analysis and generation workflows. |
| analysis_jobs | id, job_id, experiment_id, dataset_id, status, parameters_json, results_artifact_id, chart_artifact_ids_json, diagnostics_artifact_id, created_at, completed_at | Domain-specific analysis lifecycle and reproducibility metadata. `job_id` references the generic jobs table. |
| reports | id, experiment_id, dataset_id, analysis_job_id, report_type, status, content_artifact_id, docx_artifact_id, pdf_artifact_id, pptx_artifact_id, template_version, created_at, updated_at | Tracks report and PPT generation records while file metadata lives in the artifact registry. |
| generated_artifacts | id, artifact_type, status, experiment_id, dataset_id, job_id, created_by, storage_uri, content_type, filename, byte_size, checksum_sha256, schema_version, template_version, source_artifact_ids_json, metadata_json, created_at, updated_at | Authoritative metadata registry for every stored or generated artifact. File bytes remain in object storage. |
| knowledge_documents | id, source_path, title, topic, experiment_type, language, version, checksum, created_at, updated_at | Represents source knowledge files. |
| knowledge_chunks | id, document_id, section_title, chunk_text, embedding, metadata_json, version, created_at, updated_at | Retrieval unit for RAG. |
| audit_logs | id, actor_id, action, target_type, target_id, experiment_id, dataset_id, job_id, artifact_id, request_id, metadata_json, created_at | Required for upload, generation, download, permission, job, auth, and administrative events. |

### 5.2 Relationships

- A user owns many experiments.
- An experiment may have many instructor or teaching assistant participants.
- Project access is determined by ownership or explicit participant membership.
- An experiment has many datasets, analysis jobs, reports, and generated artifacts.
- A dataset belongs to one experiment and can have many analysis jobs.
- A report belongs to one experiment and may reference one dataset and one analysis job.
- A job belongs to one experiment and may reference one dataset.
- A job produces zero or more generated artifacts.
- A generated artifact may reference source artifacts to preserve provenance.
- Reports and PPT generation records reference generated artifacts instead of storing file URIs directly.
- Knowledge chunks belong to knowledge documents and are referenced by generated experiment design content.
- Audit logs reference actors, target resources, request context, and optional experiment, dataset, job, and artifact scope.

### 5.3 Database Schema Baseline

TASK-111 defines the initial PostgreSQL schema as reviewable SQL in `backend/app/db/migrations/001_initial_schema.sql`. The baseline is not an executed migration runner and does not connect to PostgreSQL.

The baseline schema:

- Uses PostgreSQL `JSONB` for structured metadata fields.
- Declares `vector(1536)` for knowledge chunk embeddings and requires pgvector when the migration is eventually executed.
- Adds primary keys, foreign keys, status checks, role checks, job type checks, artifact type checks, checksum format checks, and relative path checks for stored file/object keys.
- Keeps storage URI and file URI values as relative object keys; machine-specific absolute paths remain invalid.

### 5.4 Status Values

Experiment status:

- draft
- generating_design
- design_ready
- dataset_uploaded
- analysis_running
- analysis_ready
- report_ready
- ppt_ready
- archived
- failed

Job status:

- queued
- running
- succeeded
- failed
- canceled

Artifact status:

- pending
- available
- superseded
- failed
- deleted

Artifact type:

- raw_dataset_csv
- cleaned_dataset_csv
- validation_result_json
- experiment_design_json
- analysis_result_json
- analysis_diagnostics_json
- chart_png
- chart_svg
- report_content_json
- report_docx
- report_pdf
- ppt_slide_model_json
- pptx
- job_log_json

## 6. API Design

### 6.1 API Contract Source of Truth

[10_API_CONTRACTS.md](10_API_CONTRACTS.md) is the authoritative source for MVP HTTP API contracts.

That document owns:

- `/api/v1` endpoint paths.
- Request and response schemas.
- Common response envelope and pagination format.
- Common error response schema and stable error codes.
- HTTP status code usage.
- Idempotency key rules.
- Multipart CSV upload conventions.
- Artifact download behavior.
- Job polling response schema.
- Endpoint RBAC mappings from [09_RBAC_PERMISSION_MATRIX.md](09_RBAC_PERMISSION_MATRIX.md).
- Per-endpoint authentication, audit logging, job creation, and typical error behavior.

This Tech Spec defines system architecture and module responsibilities only. It must not duplicate endpoint-level field definitions that belong in the API contracts document.

### 6.2 API Design Rules

- API schemas should use explicit request and response models derived from [10_API_CONTRACTS.md](10_API_CONTRACTS.md).
- Every protected endpoint must enforce the auth requirement, project relationship requirement, RBAC resource, and RBAC operation defined in the API contracts.
- Long-running analysis and generation return job records instead of blocking HTTP requests.
- File downloads are authorized through Artifact Registry metadata before storage is resolved.
- Error responses use the common error contract from [10_API_CONTRACTS.md](10_API_CONTRACTS.md).
- Endpoints that mutate project state create audit or operational event records according to the endpoint contract.
- Endpoints that generate files or structured outputs return artifact IDs through job output metadata.
- APIs must never expose raw object storage credentials or machine-local filesystem paths.

### 6.3 Authorization Contract Rules

- Deny by default when no explicit permission rule exists.
- MVP-enabled user roles are `instructor` and `teaching_assistant`.
- `student` is deferred as an authenticated MVP role and must be denied all MVP operations if present in seed or test data.
- Reserved future roles must be denied until a future task activates them.
- Project-scoped access requires the user to be project owner or explicit project participant.
- Frontend role visibility is not a security boundary; all enforcement belongs to the Backend API and worker authorization checks.
- Job creation must store `requested_by`, `experiment_id`, and scoped input artifact IDs so workers can re-validate execution scope.
- Workers and agents execute as system actors only for already authorized jobs and never gain broad user permissions.
- Download endpoints must resolve an artifact record first, then check artifact status, project access, and role permission before returning bytes or a signed URL.

## 7. File Storage Design

### 7.1 Storage Classes

| Class | Examples | Retention Notes |
| --- | --- | --- |
| Raw uploads | Original CSV files. | Immutable after upload. |
| Cleaned data | Validated CSV or normalized JSON/Parquet candidate. | Reproducible from raw file and validation rules. |
| Charts | PNG, SVG, PDF chart files. | Versioned by analysis job. |
| Reports | DOCX, PDF, structured report JSON. | Versioned by report generation job. |
| PPT artifacts | PPTX, slide model JSON. | Versioned by PPT generation job. |
| Logs and diagnostics | Validation reports, fit diagnostics. | Retained for troubleshooting and audit. |

### 7.2 Object Key Pattern

Use relative object keys, not machine-specific absolute paths:

- experiments/{experiment_id}/datasets/raw/{dataset_id}/{filename}
- experiments/{experiment_id}/datasets/cleaned/{dataset_id}/cleaned.csv
- experiments/{experiment_id}/analysis/{analysis_job_id}/charts/{chart_name}
- experiments/{experiment_id}/reports/{report_id}/{format}/{filename}
- experiments/{experiment_id}/ppt/{report_id}/{filename}

### 7.3 Storage Rules

- Store file metadata in PostgreSQL and file bytes in object storage.
- Never rely on local filesystem paths as permanent identifiers.
- Preserve raw uploads unchanged.
- Associate every generated file with a project, job, artifact registry record, template version where applicable, schema version, checksum, and creation time.
- Use checksums for uploaded files and generated artifacts where practical.
- Validate object keys before any provider resolves them to local paths, signed URLs, or provider-native identifiers.

### 7.4 Storage Abstraction Baseline

TASK-112 defines the initial provider-neutral storage abstraction in `backend/app/storage/`.

The baseline storage package:

- Uses `ObjectStorageProvider` as the read/write/stat/delete interface for stored bytes.
- Uses `ObjectMetadata` for provider-neutral object metadata: object key, content type, byte size, SHA-256 checksum, and update time.
- Uses strict object key validation shared by the local provider and future storage adapters.
- Provides builders for documented object key patterns for raw datasets, cleaned datasets, analysis charts, reports, and PPT artifacts.
- Provides `LocalObjectStorageProvider` for local development and tests only.
- Requires the local provider root to be supplied by the caller; no machine-specific root path is hardcoded.
- Prevents local-provider writes from escaping the configured root after path resolution.

The baseline does not integrate MinIO, S3, signed URLs, API downloads, database persistence, or Artifact Registry writes. Future adapters must implement the same provider protocol and preserve the same object-key validation rules.

### 7.5 TASK-301 CSV Upload Baseline

TASK-301 adds the initial CSV upload/storage foundation in `backend/app/datasets/` and `backend/app/api/v1/datasets.py`.

- Stores raw CSV bytes through the TASK-112 `ObjectStorageProvider` using dataset-scoped immutable raw object keys.
- Creates in-memory dataset metadata, raw `raw_dataset_csv` Artifact Registry records, and queued `validate_dataset` jobs.
- Provides an optional FastAPI route factory for `POST /api/v1/experiments/{id}/datasets` when application composition supplies a dataset upload service and actor resolver.
- Enforces upload envelope rules for `.csv` extension, documented CSV content types, metadata JSON shape, and configured file size.
- Does not perform CSV content validation, schema detection, cleaned artifact creation, SciPy analysis, report rendering, PPT generation, embeddings, pgvector integration, or database persistence.

### 7.6 TASK-302 CSV Validation and Schema Detection Baseline

TASK-302 adds dependency-free CSV validation in `backend/app/datasets/validation.py` and integrates it with the TASK-301 upload service.

- Validates uploaded CSV bytes against the TASK-106 sample data conventions for counts and events formats.
- Detects UTF-8 encoding, UTF-8 BOM warnings, non-UTF-8 decode failures, comma delimiter requirements, semicolon or tab delimiter issues, headers, duplicate columns, row length mismatches, required columns, missing values, malformed numeric cells, negative counts or times, and row-count limits.
- Detects counts schemas from documented time columns plus count aliases, and events schemas from documented event-time columns.
- Persists validation metadata through the existing in-memory `DatasetMetadata.schema`, `row_count`, and `analysis_status` fields. Valid datasets are marked `validated`; invalid datasets are marked `validation_failed`.
- Keeps raw dataset artifacts immutable and leaves `validation_result_artifact_id` and cleaned dataset artifact creation to later tasks.
- Does not implement cleaned dataset artifact creation, SciPy analysis, report rendering, PPT generation, embeddings, pgvector integration, or database persistence.
- Validation evidence from 2026-06-17:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 171 tests.

### 7.7 TASK-303 Cleaned Dataset Artifact Baseline

TASK-303 adds dependency-free cleaned CSV artifact creation in `backend/app/datasets/cleaning.py`.

- Requires existing TASK-302 validation metadata with `analysis_status` set to `validated`.
- Reads immutable raw CSV bytes through object storage and writes cleaned CSV bytes to the cleaned dataset object key pattern.
- Registers a `cleaned_dataset_csv` artifact with the raw dataset artifact as its source artifact.
- Updates dataset metadata with `cleaned_artifact_id`, `schema.cleaned_dataset_artifact_id`, `schema.row_count_cleaned`, and cleaning metadata derived from the validation schema.
- Canonicalizes counts data to `time_us,count` and events data to `event_time_us` plus supported optional event metadata.
- Does not implement validation result JSON artifacts, analysis jobs, SciPy fitting, chart rendering, reports, PPT generation, embeddings, pgvector integration, API routes, frontend behavior, or database persistence.
- Validation evidence from 2026-06-17:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 176 tests.

### 7.8 TASK-304 Analysis Job Execution Baseline

TASK-304 adds dependency-free analysis job execution in `backend/app/analysis/`.

- Requires a TASK-303 cleaned dataset artifact linked from `DatasetMetadata.cleaned_artifact_id`.
- Enqueues `analyze_dataset` generic jobs and records analysis-specific metadata with an in-memory repository.
- Claims only queued `analyze_dataset` jobs, records attempts and running/succeeded/failed transitions through the existing Job System, and updates dataset `analysis_status` to `analysis_queued`, `analysis_running`, `analysis_ready`, or `analysis_failed`.
- Writes successful `analysis_result_json` artifacts through object storage and registers Artifact Registry metadata with job, dataset, raw artifact, and cleaned artifact provenance.
- Writes failed `analysis_diagnostics_json` artifacts through object storage and links diagnostics from structured failed job metadata.
- Successful TASK-304 result JSON records execution metadata and cleaned dataset shape only. Histogram generation, static charts, exponential fitting, uncertainty estimation, residuals, reports, PPT generation, embeddings, pgvector integration, API routes, frontend behavior, and database persistence remain deferred to later tasks.
- Validation evidence from 2026-06-17:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 178 tests.

## 8. Artifact Registry Design

### 8.1 Purpose

The Artifact Registry is the authoritative metadata index for every file or structured output stored by the system. Object storage stores bytes; the Artifact Registry stores ownership, provenance, type, schema, status, and download metadata.

No service should pass object storage URIs directly between modules as the primary reference. Services should pass `artifact_id` values and resolve storage metadata through the registry.

### 8.2 Artifact Registry Record

| Field | Required | Description |
| --- | --- | --- |
| id | Yes | Stable artifact ID. |
| artifact_type | Yes | One of the defined artifact types, such as `raw_dataset_csv`, `analysis_result_json`, `report_docx`, or `pptx`. |
| status | Yes | `pending`, `available`, `superseded`, `failed`, or `deleted`. |
| experiment_id | Yes | Owning experiment project. |
| dataset_id | No | Dataset source, when applicable. |
| job_id | No | Job that produced the artifact, when applicable. |
| created_by | Yes | User or system actor that created the artifact. |
| storage_uri | Required for file artifacts | Relative object storage key. Must not be a local absolute filesystem path, drive-letter path, UNC path, leading-slash path, or contain `..`. |
| content_type | Yes | MIME type or structured content type. |
| filename | Yes for downloads | User-facing filename. |
| byte_size | Yes for file artifacts | File size in bytes. |
| checksum_sha256 | Yes for persisted files | SHA-256 checksum for integrity checks. Pending JSON artifacts may omit this until their payload is materialized. |
| schema_version | Yes for JSON artifacts | Version of the output schema. |
| template_version | No | Template version for report and PPT artifacts. |
| source_artifact_ids_json | No | Source artifact IDs used to produce this artifact. |
| metadata_json | No | Type-specific metadata, such as chart dimensions, export format, or analysis parameter summary. |
| created_at | Yes | Creation timestamp. |
| updated_at | Yes | Last metadata update timestamp. |

### 8.3 Registry Rules

- Raw uploaded files are immutable once marked `available`.
- Cleaned datasets, analysis outputs, charts, reports, and PPTs must reference their source artifact IDs.
- A report or PPT export must not be considered complete until its artifact registry record is `available`.
- Re-generated outputs should create new artifacts and mark old artifacts `superseded` rather than overwrite stored files.
- Failed export attempts should create or update a failed artifact record with diagnostic metadata when a partial output exists.
- Download authorization must be checked against Artifact Registry metadata, experiment ownership or project participation, and role permissions from [09_RBAC_PERMISSION_MATRIX.md](09_RBAC_PERMISSION_MATRIX.md) before resolving the storage URI.
- The initial thin registry foundation uses a repository protocol plus in-memory repository for tests only; PostgreSQL persistence and object storage integration remain later tasks.
- MVP registry transitions are conservative: `pending` to `available`, `pending` to `failed`, and `available` to `superseded`. A failed artifact must not be marked available; create a new artifact instead.

### 8.4 Artifact Retention for MVP

MVP retention is conservative:

- Raw dataset artifacts are retained until the owning experiment is deleted or archived under a future retention policy.
- Cleaned datasets, analysis result JSON, report content JSON, slide model JSON, DOCX, PDF, and PPTX artifacts are retained with the experiment.
- Intermediate temporary files not represented in the Artifact Registry may be deleted after job completion.
- Failed job diagnostics should be retained long enough for troubleshooting and may be pruned by an operator policy in later phases.

## 9. Job System Design

### 9.1 Purpose

The MVP Job System provides durable state for workflows that may take longer than a normal HTTP request or may fail independently: design generation, dataset validation, dataset analysis, report generation, PDF export, and PPT generation.

The MVP must not introduce a distributed queue unless required by later scale testing. A PostgreSQL-backed job table plus one backend worker process is sufficient for the first implementation slice.

### 9.2 Job Types

| Job Type | Producer | Consumer | Main Outputs |
| --- | --- | --- | --- |
| generate_design | Backend API | Agent Orchestrator | `experiment_design_json` artifact. |
| validate_dataset | Backend API | Analysis Service | `validation_result_json` and optionally `cleaned_dataset_csv` artifacts. |
| analyze_dataset | Backend API | Analysis Service | `analysis_result_json`, chart artifacts, diagnostics artifact. |
| generate_report | Backend API | Report Generation Agent and Report Service | `report_content_json`, `report_docx`, and optionally `report_pdf` artifacts. |
| export_report_pdf | Report Service | Report Service | `report_pdf` artifact. |
| generate_ppt | Backend API | PPT Generation Agent and PPT Service | `ppt_slide_model_json` and `pptx` artifacts. |

### 9.3 Job Lifecycle

| Status | Meaning |
| --- | --- |
| queued | Job is persisted and waiting for worker execution. |
| running | Worker has claimed the job and recorded `started_at`. |
| succeeded | Job completed and output artifact IDs are available. |
| failed | Job ended with error metadata and no further automatic work is pending. |
| canceled | User or system canceled the job before completion. |

### 9.4 Job Record

| Field | Required | Description |
| --- | --- | --- |
| id | Yes | Stable job ID. |
| job_type | Yes | One of the MVP job types. |
| status | Yes | Current lifecycle status. |
| experiment_id | Yes | Owning experiment. |
| dataset_id | No | Dataset context when applicable. |
| requested_by | Yes | User that requested the job, or system actor for internally chained jobs. API-triggered jobs must preserve the human requester. |
| input_json | Yes | Schema-validated input references and parameters. |
| output_artifact_ids_json | No | Artifact IDs produced by the job. |
| error_json | No | Structured error metadata when failed. |
| idempotency_key | Yes for API-triggered jobs | Prevents duplicate job creation from repeated requests. |
| attempt_count | Yes | Number of execution attempts. |
| max_attempts | Yes | Retry limit. MVP default is 1 unless explicitly configured. |
| created_at | Yes | Creation timestamp. |
| started_at | No | Worker start timestamp. |
| completed_at | No | Completion timestamp. |
| canceled_at | No | Cancellation timestamp. |

### 9.5 Job Execution Rules

- API endpoints enqueue jobs and return job IDs for polling.
- API endpoints must authorize the requested operation before enqueueing a job.
- Workers claim only `queued` jobs and must update jobs atomically to avoid duplicate execution.
- Workers execute in a system actor context scoped to the authorized job, requester, experiment, and input artifacts.
- MVP supports a single worker process or a small configurable worker pool on one machine.
- Failed jobs must include `error_type`, `error_code`, `user_message`, `developer_message`, and source artifact IDs when relevant.
- Jobs must be idempotent where practical. Repeated API requests with the same idempotency scope should return the existing job. The MVP scope includes `job_type`, `experiment_id`, `dataset_id`, `requested_by`, and `idempotency_key`.
- Jobs may produce multiple artifacts, but every final output must be registered before the job is marked `succeeded`.
- Agents can request jobs and inspect job outputs, but they cannot bypass the job system or RBAC policy for long-running computation, export, artifact access, or download.
- The initial thin job foundation uses a repository protocol plus in-memory repository for tests only; PostgreSQL persistence, API routes, worker loops, and execution logic remain later tasks.
- MVP job transitions are conservative: `queued` to `running`, `queued` to `canceled`, `running` to `succeeded`, `running` to `failed`, and `running` to `canceled`. Terminal states `succeeded`, `failed`, and `canceled` must not transition further.
- Claiming a queued job sets `running`, records `started_at`, increments `attempt_count`, and must not claim jobs that have already reached `max_attempts`.

### 9.6 Deferred Job Features

The following are not MVP requirements:

- Celery, Redis Queue, distributed workers, or scheduled batch execution.
- Priority queues.
- Cross-machine worker coordination.
- Complex retry policies.
- Real-time WebSocket job updates. MVP may use polling.

## 10. RAG Design

### 10.1 Knowledge Source Layout

| Area | Example Content |
| --- | --- |
| experiments | muon_lifetime, muon_velocity, muon_flux. |
| physics | cosmic_rays, muon_decay, poisson_statistics, exponential_decay. |
| equipment | scintillator_detector, photomultiplier_tube, time_to_digital_converter, mugrid_system. |
| templates | report_template, ppt_courseware_template. |
| rubrics | muon_lifetime_rubric and future scoring guides. |

MVP Markdown knowledge sources use YAML frontmatter with consistent metadata keys: `title`, `topic`, `experiment_type`, `teaching_level`, `language`, `version`, `status`, and `source_type`. TASK-201 seed content may use `status: draft_review_required` until a physics instructor or knowledge curator approves it.

### 10.2 Chunking Strategy

- Chunk by semantic section instead of arbitrary length.
- Preserve section title, source file, experiment type, teaching level, topic, equipment, language, source, version, and checksum.
- Keep chunks short enough for reliable citation but long enough to preserve scientific context.

### 10.3 Retrieval Strategy

- MVP: PostgreSQL plus pgvector.
- Retrieval combines metadata filters and vector similarity.
- Keyword search should be available for exact physics terms, equipment names, formulas, and template names.
- Main Agent should retrieve knowledge before generation and pass cited context to sub-agents.
- Generated content should store knowledge chunk IDs in knowledge_refs_json.

### 10.4 Quality Controls

- Reject or flag generation when required knowledge coverage is missing.
- Track source versions used by each generated artifact.
- Separate approved teaching knowledge from draft or experimental notes.
- Keep a manual review path for knowledge updates.

### 10.5 Knowledge Ingestion Foundation Baseline

TASK-202 defines the initial dependency-free knowledge ingestion foundation in `backend/app/knowledge/`.

The baseline:

- Parses current Markdown knowledge files using simple `---` frontmatter and `key: value` metadata lines.
- Validates the required metadata keys defined in the TASK-201 knowledge source convention.
- Supports the statuses `approved`, `draft_review_required`, and `deprecated`.
- Normalizes Markdown text for stable SHA-256 checksums across Windows and Unix line endings.
- Chunks body content by semantic Markdown headings at level 2 and deeper.
- Produces in-memory `KnowledgeDocument` and `KnowledgeChunk` records with source path, topic, experiment type, language, version, status, source type, checksum, section title, and chunk text metadata.
- Rejects files outside the source root, non-Markdown files, missing or malformed frontmatter, unsupported status values, and empty content after frontmatter.

The baseline does not create embeddings, write pgvector rows, connect to PostgreSQL, implement `/knowledge/search`, rank chunks, call agents, or generate experiment content. PostgreSQL persistence and vector indexing remain deferred to later RAG tasks.

### 10.6 Retrieval Foundation Baseline

TASK-203 defines the initial dependency-free retrieval foundation in `backend/app/rag/`.

The baseline:

- Retrieves from existing `KnowledgeChunk` records through the knowledge repository protocol.
- Supports `RetrievalQuery` filters for `experiment_type`, `topic`, `language`, `version`, and `allowed_statuses`.
- Uses deterministic keyword scoring with case normalization, token matching, phrase boost, and section/title/topic metadata boosts.
- Sorts tied results stably by score, source path, section title, and chunk ID.
- Returns `RetrievalResult` records with preserved chunk text plus `KnowledgeRef` citation data containing chunk ID, source path, section title, and version.
- Rejects empty text queries unless filter-only retrieval is explicitly enabled and at least one metadata filter is supplied.
- Defaults to `approved` knowledge only. `draft_review_required` content is returned only when explicitly included in `allowed_statuses`; future production generation should require approved content once curation exists.
- Provides `build_development_draft_retrieval_query` as an explicit draft-only helper for development seed workflows. This helper must not be used for production or reviewed generation, and outputs grounded in its results must remain review-required.

The baseline does not create embeddings, write pgvector rows, connect to PostgreSQL, implement `/knowledge/search`, call LLMs or agents, or generate experiment, analysis, report, PPT, or frontend content. Vector ranking, database persistence, API integration, and generation quality gates remain deferred.

## 11. Data Analysis Module Design

The sample CSV format conventions, fixture manifest, future acceptance targets, and tolerance policy are defined in [11_SAMPLE_DATA_AND_FIT_BASELINE.md](11_SAMPLE_DATA_AND_FIT_BASELINE.md). That document is the TASK-106 source of truth for sample data and expected analysis baselines. This Tech Spec defines module responsibilities and computation boundaries.

### 11.1 CSV Workflow

1. Validate file type and size.
2. Infer delimiter and encoding.
3. Detect candidate columns.
4. Request or confirm column mapping.
5. Clean missing, malformed, duplicated, or invalid rows.
6. Persist raw and cleaned files.
7. Create an analysis job with explicit parameters.
8. Run deterministic SciPy-backed analysis through the Analysis Service.
9. Generate histogram, fit outputs, and chart artifacts.
10. Return analysis status and user-readable diagnostics.

### 11.2 Deterministic Computation Constraints

For MVP, CSV-derived numerical outputs are authoritative only when produced by the deterministic Analysis Service.

Rules:

- SciPy-backed Analysis Service functions are the only approved source for published numerical analysis results.
- `scipy.optimize.curve_fit` is the approved fitting API for the muon lifetime exponential model.
- SciPy statistical APIs are the approved source for published goodness-of-fit and statistical metrics where applicable.
- pandas may be used for CSV reading, delimiter/encoding handling, column discovery, schema inspection, and non-authoritative validation.
- NumPy arrays may be used as internal data containers required by SciPy, but standalone NumPy or pandas calculations must not become published analysis outputs unless wrapped by the deterministic Analysis Service and recorded in the analysis result schema.
- Matplotlib may render charts from stored deterministic results, but it must not be treated as a computation source for published metrics.
- Agents, prompts, templates, frontend code, and report/PPT renderers must not compute or alter numerical values.
- If a value is not present in `analysis_result_json`, it must be produced by a new deterministic analysis job.

Published numerical outputs include, at minimum:

- Histogram bin edges and counts.
- Fitted amplitude, lifetime, and optional background parameters.
- Parameter covariance matrix.
- Parameter standard errors.
- Confidence intervals.
- Residuals.
- Chi-square and reduced chi-square.
- Fit range.
- Dataset row counts used for analysis.
- Fit-quality flags and deterministic diagnostic codes.
- Sample fixture IDs and tolerance policy reference from [11_SAMPLE_DATA_AND_FIT_BASELINE.md](11_SAMPLE_DATA_AND_FIT_BASELINE.md), when the result is produced for baseline validation.

### 11.3 Muon Lifetime Fitting

MVP fitting model:

- Counts over time are modeled as an exponential decay with optional background.
- Fit outputs include amplitude, lifetime, background term when enabled, covariance matrix, parameter uncertainties, confidence interval, residuals, chi-square, reduced chi-square, and fit-quality notes.
- Counts-format data may be fitted after validation and unit normalization.
- Events-format data must be deterministically binned into counts before fitting.

The Analysis Service must perform numerical fitting with SciPy. The agent layer may explain results but must not invent, compute, round, or alter computed values.

### 11.4 Chart Outputs

MVP static charts:

- Lifetime histogram.
- Fitted exponential curve overlay.
- Residual plot.
- Optional fit-quality summary visualization.

Beta interactive charts:

- Plotly-based preview for selecting fit ranges and inspecting residuals.

### 11.5 Error Handling

- Invalid CSV format: return row and column diagnostics.
- Missing required data: return required column guidance.
- Poor fit quality: persist diagnostics and recommend checking fit range, background, and dataset quality.
- Empty or sparse datasets: block fitting and return a clear user message.

### 11.6 Analysis Provenance

Every analysis result artifact must include:

- Source raw dataset artifact ID.
- Source cleaned dataset artifact ID.
- Validation result artifact ID.
- Analysis job ID.
- Analysis parameter set.
- Analysis service version.
- SciPy version used by the runtime.
- Chart artifact IDs.
- Deterministic diagnostic codes.

## 12. Report Generation Module Design

### 12.1 Final Technology Decision

MVP report generation uses:

- DOCX: `docxtpl` for template rendering with controlled `.docx` templates and structured report JSON.
- DOCX post-processing: `python-docx` for document assembly and controlled adjustments that are awkward in templates.
- PDF: WeasyPrint from controlled HTML/CSS generated from the same structured report JSON.

Rationale:

- DOCX remains editable for instructors and teaching assistants.
- WeasyPrint avoids automating Microsoft Word, LibreOffice, or GUI desktop software on Windows servers.
- The same structured report JSON is the source for both DOCX and PDF, reducing content drift.
- User-uploaded templates are not supported in MVP. Templates must be project-maintained and versioned.

Runtime constraints:

- The application must perform startup or worker preflight checks for WeasyPrint runtime dependencies.
- PDF rendering failure must not invalidate the report content JSON or DOCX artifact.
- DOCX and PDF artifacts must be separate generated artifacts linked to the same report content artifact.

### 12.2 Inputs

- Experiment project metadata.
- Generated design content.
- Knowledge references.
- Dataset metadata.
- Analysis result JSON.
- Chart artifact URIs.
- Report template version.
- User role and export format.

### 12.3 Report Structure

MVP generated reports should include:

- Title and experiment metadata.
- Objectives.
- Principles.
- Equipment.
- Procedure.
- Dataset summary.
- Data processing method.
- Lifetime spectrum chart.
- Fit results and uncertainty.
- Residuals and fit-quality discussion.
- Error analysis.
- Conclusion.
- References to knowledge base sections.

### 12.4 Export Requirements

- Store structured report content before rendering export files.
- Generate editable report output and PDF export.
- Persist export status, file URI, template version, and generation metadata.
- Allow failed PDF rendering to be retried without regenerating all report content.
- Report content must consume numerical values only from `analysis_result_json`.
- Report generation agents may write explanations, but must not compute or alter analysis values.
- Report exports must create artifact registry records for `report_content_json`, `report_docx`, and `report_pdf`.

## 13. PPT Generation Module Design

### 13.1 Final Technology Decision

MVP PPT generation uses `python-pptx` to render editable `.pptx` files from structured slide model JSON and project-maintained PowerPoint templates.

Rationale:

- PPTX output remains editable after export.
- PowerPoint desktop automation is not required.
- Slide generation can be driven from structured JSON and stored chart artifacts.
- The same artifact registry and template-version rules used by reports can be reused for PPT outputs.

Runtime constraints:

- PPT generation must not compute chart data or numerical values.
- PPT slides must reference stored chart artifacts and stored analysis values.
- PPT generation must create artifact registry records for `ppt_slide_model_json` and `pptx`.

### 13.2 Inputs

- Experiment design content.
- Analysis summary.
- Chart artifacts.
- Teaching flow template.
- Target audience and class duration.
- Template version.

### 13.3 Slide Structure

MVP generated PPTX should include:

- Title slide.
- Learning objectives.
- Background and principles.
- Equipment and MuGrid context where applicable.
- Experimental setup.
- Procedure and precautions.
- Data processing workflow.
- Lifetime spectrum and fit results.
- Error analysis and discussion.
- Student questions or teaching prompts.
- Summary and references.

### 13.4 Generation Rules

- PPT generation should use structured slide models before rendering PPTX.
- Charts must come from stored analysis artifacts.
- Slides should remain editable.
- Slide notes may be generated for instructors but should be marked separately from visible slide content.
- PPT artifacts should be tied to the experiment, dataset, analysis job, and template version.
- Slide text may explain numerical outputs, but visible numerical values must be copied from `analysis_result_json` or chart artifact metadata.

## 14. Generated Output Data Structures

### 14.1 Schema Rules

- All generated JSON artifacts must include `schema_version`.
- Schema versions use `major.minor` format, starting with `1.0`.
- A generated artifact must include source artifact IDs where source data or generated content contributed to the output.
- A generated artifact that contains numerical CSV-derived values must include the producing analysis job ID.
- Agents must validate generated structured outputs before requesting export jobs.

### 14.2 Common Artifact Metadata Schema

```json
{
  "schema_version": "1.0",
  "artifact_id": "art_...",
  "artifact_type": "analysis_result_json",
  "status": "available",
  "experiment_id": "exp_...",
  "dataset_id": "ds_...",
  "job_id": "job_...",
  "created_by": "user_or_system_id",
  "storage_uri": "experiments/{experiment_id}/analysis/{job_id}/analysis_result.json",
  "content_type": "application/json",
  "filename": "analysis_result.json",
  "byte_size": 0,
  "checksum_sha256": "hex_sha256",
  "source_artifact_ids": ["art_..."],
  "template_version": null,
  "metadata": {},
  "created_at": "ISO-8601 timestamp",
  "updated_at": "ISO-8601 timestamp"
}
```

### 14.3 Experiment Design Output Schema

```json
{
  "schema_version": "1.0",
  "experiment_id": "exp_...",
  "experiment_type": "muon_lifetime",
  "prompt": "User request text",
  "teaching_level": "undergraduate",
  "review_status": "approved",
  "sections": {
    "objectives": [],
    "principles": [],
    "equipment": [],
    "procedures": [],
    "precautions": [],
    "data_processing_plan": [],
    "error_analysis_guidance": [],
    "report_outline": [],
    "ppt_outline": []
  },
  "knowledge_refs": [
    {
      "knowledge_chunk_id": "chunk_...",
      "source_path": "knowledge/physics/muon_decay.md",
      "section_title": "Muon decay",
      "version": "1.0"
    }
  ],
  "generated_by": {
    "agent": "Experiment Design Agent",
    "model": "configured_model_name",
    "prompt_version": "1.0"
  },
  "source_job_id": "job_...",
  "orchestration_schema_version": "agent_orchestration_plan.v1",
  "metadata": {}
}
```

### 14.4 CSV Validation Output Schema

```json
{
  "schema_version": "1.0",
  "dataset_id": "ds_...",
  "raw_dataset_artifact_id": "art_...",
  "cleaned_dataset_artifact_id": "art_...",
  "status": "valid",
  "detected_encoding": "utf-8",
  "detected_delimiter": ",",
  "row_count_raw": 0,
  "row_count_cleaned": 0,
  "columns": [
    {
      "name": "time",
      "detected_type": "float",
      "mapped_role": "time"
    }
  ],
  "issues": [
    {
      "severity": "warning",
      "code": "MISSING_VALUE",
      "row": 10,
      "column": "count",
      "message": "Row contains missing count value and was excluded."
    }
  ]
}
```

TASK-303 implementation note: cleaned dataset creation updates `cleaned_dataset_artifact_id`, `row_count_cleaned`, and a `cleaning` metadata object on the in-memory dataset validation schema. `validation_result_artifact_id` remains nullable until a future task creates a separate validation result JSON artifact.

### 14.5 Analysis Result Output Schema

The Analysis Service is the only component allowed to create this artifact.

```json
{
  "schema_version": "1.0",
  "analysis_job_id": "job_...",
  "experiment_id": "exp_...",
  "dataset_id": "ds_...",
  "raw_dataset_artifact_id": "art_...",
  "cleaned_dataset_artifact_id": "art_...",
  "validation_result_artifact_id": "art_...",
  "analysis_service_version": "1.0",
  "scipy_version": "runtime_version",
  "parameters": {
    "model": "exponential_decay_with_optional_background",
    "fit_range": {
      "min": 0.0,
      "max": 0.0,
      "unit": "microsecond"
    },
    "background_enabled": true
  },
  "histogram": {
    "bin_edges": [],
    "counts": [],
    "unit": "microsecond"
  },
  "fit": {
    "amplitude": {
      "value": 0.0,
      "standard_error": 0.0
    },
    "lifetime": {
      "value": 0.0,
      "standard_error": 0.0,
      "confidence_interval": [0.0, 0.0],
      "unit": "microsecond"
    },
    "background": {
      "value": 0.0,
      "standard_error": 0.0
    },
    "covariance_matrix": []
  },
  "fit_quality": {
    "chi_square": 0.0,
    "reduced_chi_square": 0.0,
    "degrees_of_freedom": 0,
    "diagnostic_codes": []
  },
  "residuals": [],
  "chart_artifact_ids": []
}
```

### 14.6 Report Content Output Schema

```json
{
  "schema_version": "1.0",
  "report_id": "rep_...",
  "experiment_id": "exp_...",
  "dataset_id": "ds_...",
  "analysis_job_id": "job_...",
  "template_version": "1.0",
  "source_artifact_ids": ["art_design", "art_analysis", "art_chart"],
  "sections": [
    {
      "section_id": "objectives",
      "title": "Objectives",
      "blocks": [
        {
          "type": "paragraph",
          "text": "Generated text with cited references.",
          "knowledge_refs": ["chunk_..."]
        }
      ]
    }
  ],
  "analysis_value_refs": [
    {
      "label": "Muon lifetime",
      "path": "fit.lifetime.value",
      "analysis_result_artifact_id": "art_..."
    }
  ],
  "export_artifact_ids": {
    "docx": "art_...",
    "pdf": "art_..."
  }
}
```

### 14.7 PPT Slide Model Output Schema

```json
{
  "schema_version": "1.0",
  "presentation_id": "ppt_...",
  "experiment_id": "exp_...",
  "dataset_id": "ds_...",
  "analysis_job_id": "job_...",
  "template_version": "1.0",
  "source_artifact_ids": ["art_design", "art_analysis", "art_chart"],
  "slides": [
    {
      "slide_id": "slide_001",
      "layout": "title",
      "title": "Muon Lifetime Measurement",
      "elements": [
        {
          "type": "text",
          "placeholder": "subtitle",
          "text": "Courseware generated from approved experiment context."
        }
      ],
      "speaker_notes": []
    }
  ],
  "export_artifact_ids": {
    "pptx": "art_..."
  }
}
```

### 14.8 Chart Artifact Metadata Schema

```json
{
  "schema_version": "1.0",
  "chart_id": "chart_...",
  "analysis_job_id": "job_...",
  "chart_type": "lifetime_histogram_with_fit",
  "source_analysis_result_artifact_id": "art_...",
  "file_artifact_ids": {
    "png": "art_...",
    "svg": "art_..."
  },
  "title": "Muon Lifetime Spectrum",
  "x_axis": {
    "label": "Time",
    "unit": "microsecond"
  },
  "y_axis": {
    "label": "Counts",
    "unit": "count"
  }
}
```

## 15. MVP Authorization and RBAC Design

### 15.1 Source of Truth

[09_RBAC_PERMISSION_MATRIX.md](09_RBAC_PERMISSION_MATRIX.md) is the source of truth for MVP authorization policy.

The MVP authorization model intentionally activates only:

- `instructor`
- `teaching_assistant`

The `student` role is deferred as an authenticated MVP role. Reserved future roles are not active in MVP and must be treated as denied until future tasks explicitly activate them.

### 15.2 Protected Resource Types

MVP authorization must cover these resource types:

- `experiment`
- `dataset`
- `analysis_job`
- `job`
- `generated_artifact`
- `report`
- `knowledge_document`
- `audit_log`

### 15.3 Project Access Model

Project access is based on:

- Project owner: the creator or explicitly assigned owner of an experiment.
- Project participant: an instructor or teaching assistant explicitly associated with an experiment.
- System actor: an internal service, agent, or worker executing a previously authorized job.

MVP does not include institution tenant policy, SSO role mapping, self-service role administration, or student project membership.

### 15.4 Enforcement Points

Authorization must be enforced by:

- Backend API before project, dataset, report, job, artifact, or knowledge operations.
- Backend API before enqueueing long-running jobs.
- Worker process before claiming or executing a job.
- Artifact download endpoint before resolving object storage.
- Agent Orchestrator before requesting tools, jobs, artifacts, reports, or PPT exports.

The frontend may hide or disable unavailable actions, but frontend checks are only usability helpers and are not authorization enforcement.

### 15.5 Artifact Download Rule

Every file download must pass through Artifact Registry authorization:

1. Resolve the artifact record.
2. Confirm artifact status is `available`.
3. Confirm the artifact belongs to an accessible experiment.
4. Confirm the user has the `download` operation for the effective resource.
5. Return bytes or a short-lived signed URL without exposing object storage credentials or local paths.

Report download endpoints and dataset download endpoints may be convenient aliases, but they must use the same artifact authorization path.

### 15.6 Agent and Worker Boundary

Agents and workers must never bypass permission boundaries.

- User-triggered jobs must store the human `requested_by` principal.
- Workers must execute only jobs that were authorized at creation time.
- Workers must re-check that referenced experiments, datasets, and artifacts still match the job scope before producing outputs.
- Agents must pass artifact IDs and job IDs, not raw storage URIs.
- System actor permissions are limited to the expected outputs of the assigned job.

### 15.7 Auth and RBAC Foundation Baseline

TASK-113 defines the initial standard-library authentication and permission foundation in `backend/app/auth/`.

The baseline:

- Uses PBKDF2-HMAC-SHA256 password hashing with per-password salts and constant-time verification.
- Provides an in-memory user repository for tests and early service validation only.
- Defines `instructor` and `teaching_assistant` as MVP-enabled roles.
- Represents `student`, `lab_administrator`, `knowledge_curator`, and `system_administrator` while denying MVP operations unless future tasks explicitly activate them.
- Enforces project owner and project participant access checks for project-scoped resources.
- Requires generated artifact downloads to pass project access and artifact availability checks before storage resolution.
- Allows system actor behavior only through explicit job-scoped system execution context.

The baseline does not implement JWTs, sessions, cookies, OAuth, SSO, FastAPI login routes, PostgreSQL user repositories, tenant policy, worker execution, or frontend auth flows.

### 15.8 Operational Event Log Foundation Baseline

TASK-114 defines the initial standard-library operational event log foundation in `backend/app/audit/`.

The baseline:

- Defines known MVP event actions for login success/failure, experiment changes, dataset upload/validation failure, job lifecycle changes, artifact creation/download, permission denial, report generation, and PPT generation.
- Defines target types for user, experiment, dataset, job, analysis job, generated artifact, report, knowledge document, and system-level events.
- Uses an `AuditEvent` domain model aligned with the `audit_logs` schema fields: event ID, actor, action, target, scoped experiment/dataset/job/artifact IDs, request ID, metadata, and creation timestamp.
- Rejects unknown actions or target types, missing target IDs for non-system events, non-dict metadata, and metadata keys that look like secrets.
- Provides a repository protocol plus in-memory repository for tests and early service validation only.
- Provides service helpers for permission-denied, job, and artifact-download events without coupling directly to auth, jobs, artifacts, FastAPI, or database persistence.

The baseline does not implement audit API endpoints, PostgreSQL-backed audit repositories, admin audit search/reporting UI, retention policy enforcement, tenant-level audit isolation, worker execution, or automatic integration into auth/job/artifact services. Searchable audit administration remains deferred to Phase 4.

## 16. Cross-Cutting Technical Requirements

- Use stable IDs across requirements, APIs, jobs, and generated artifacts.
- Use structured JSON for generated content that later needs editing or rendering.
- Keep deterministic numerical computation separate from natural-language generation.
- Avoid hardcoded absolute paths in application design.
- Support Windows development paths and paths containing spaces.
- Keep all generated scientific outputs traceable to source data, analysis parameters, and knowledge references.
- Use artifact IDs instead of direct file paths when passing generated outputs between modules.
- Use job IDs for long-running generation, validation, analysis, and export workflows.
- Enforce role, project relationship, artifact, job, and system actor boundaries from the MVP RBAC matrix before accessing protected resources.
- Treat schema validation failures as blocking errors before rendering reports or PPTs.
