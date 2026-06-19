# Educational Lab Agent - Executable Task Backlog

## 1. Document Purpose

This backlog breaks the project into executable tasks for human developers and AI Coding Agents. Each task includes an ID, description, prerequisites, estimated effort, inputs, outputs, and acceptance criteria.

Use [01_PRD.md](01_PRD.md) for product requirements, [02_TECH_SPEC.md](02_TECH_SPEC.md) for technical design, and [03_ENGINEERING_PLAN.md](03_ENGINEERING_PLAN.md) for phase sequencing.

## 2. Task Conventions

- Estimated effort is expressed in ideal person-days.
- Inputs include related PRD requirement IDs and relevant design references.
- Outputs use project-relative paths or artifact names, not hardcoded absolute paths.
- Each task should be completed on a branch named with its task ID once Git is initialized.
- Tasks may be split further during implementation, but child tasks must keep traceability to the parent task and PRD IDs.

## 3. Phase 0 - Definition and Project Readiness

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-001 | Finalize documentation baseline and glossary. | Source specification available. | 1 day | PRD all sections, Tech Spec all sections, Engineering Plan Phase 0. | `docs/` documentation set, glossary section or separate glossary candidate. | All required docs exist; terminology for experiment, dataset, report, artifact, job, knowledge chunk, and role is consistent. |
| TASK-002 | Confirm requirement traceability matrix. | TASK-001. | 0.5 day | FR-001 through FR-020, NFR-001 through NFR-012. | Requirement-to-task mapping in this backlog. | Every FR maps to at least one task; every task references at least one PRD or NFR input. |
| TASK-003 | Define repository and environment conventions. | TASK-001. | 0.5 day | NFR-005, NFR-012, Engineering Plan branching strategy. | Project setup notes, branch naming rules, environment naming rules. | Windows paths with spaces are explicitly considered; no app design requires machine-specific absolute paths. |
| TASK-004 | Define UX workflow inventory for MVP. | TASK-001. | 1 day | UR-001 through UR-008, FR-001 through FR-016. | MVP workflow list for project creation, upload, analysis, report, and PPT. | Each MVP workflow has actor, entry point, success state, and failure state. |
| TASK-005 | Define validation and quality gates. | TASK-001. | 1 day | NFR-001 through NFR-012, Engineering Plan acceptance criteria. | Quality gate checklist for docs, tests, analysis, generation, and exports. | Gates are measurable and can be applied by AI Coding Agents before handoff. |
| TASK-006 | Align Phase 0 planning documents with architecture review and updated tech spec. | TASK-001, TASK-002. | 0.5 day | Tech Spec Sections 8, 9, 14; Architecture Review Sections 7, 8, 10, 11. | Updated `docs/03_ENGINEERING_PLAN.md` and `docs/04_TASKS.md`. | Engineering plan and task backlog reflect Artifact Registry, Job System, renderer decisions, deterministic analysis constraints, and narrowed Phase 1 scope. |

## 4. Phase 1 - Foundation Scope and Thin Infrastructure

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-101 | Create minimal project directory scaffold only. | TASK-003, TASK-006. | 0.5 day | NFR-005, NFR-012, Engineering Plan Phase 0 acceptance criteria. | Empty directories: `frontend/`, `backend/`, `knowledge/`, `templates/reports/`, `templates/ppt/`, `tests/`. | The exact requested directories exist; no source code, package manifests, config files, sample data, or business logic are created; Git is not initialized. |
| TASK-102 | Define local development profile and environment assumptions. | TASK-101. | 1 day | NFR-005, Tech Spec deployment shape, Architecture Review Section 8. | `docs/06_LOCAL_DEVELOPMENT.md`, preliminary `docs/07_QUALITY_GATES.md`, and scaffold placeholder files. | Development profile uses relative paths; Windows paths with spaces are explicitly covered; no secrets or machine-specific absolute paths are required; placeholders are structural only and no app logic is introduced. |
| TASK-103 | Define Phase 1 testing framework and quality gates. | TASK-101, TASK-102. | 1 day | `docs/01_PRD.md`, `docs/02_TECH_SPEC.md`, `docs/03_ENGINEERING_PLAN.md`, `docs/04_TASKS.md`, `docs/05_ARCHITECTURE_REVIEW.md`, `docs/06_LOCAL_DEVELOPMENT.md`, NFR-012, Engineering Plan Phase 1 acceptance criteria, Architecture Review Sections 8 and 11. | Updated `docs/07_QUALITY_GATES.md`, new `docs/08_TEST_STRATEGY.md`, and clarified TASK-103 backlog entry. | Gates define backend pytest/type/lint/API contract checks, frontend TypeScript/lint/component/Playwright checks, deterministic analysis fixture/tolerance/provenance checks, and documentation traceability checks; TASK-103 remains documentation-only with no dependency installation, package manifests, lock files, source code, or test implementation. |
| TASK-104 | Define MVP permission model and RBAC strategy. | TASK-102, TASK-103. | 1 day | FR-001, NFR-004, PRD user roles, Tech Spec API contract rules, Architecture Review Sections 6, 8, 10, and 11. | `docs/09_RBAC_PERMISSION_MATRIX.md`, Tech Spec authorization updates, and RBAC quality/test strategy updates. | MVP roles, deferred roles, reserved roles, protected resources, operations, project owner/participant boundaries, system actor boundaries, artifact download authorization, and agent/worker permission rules are documented; no auth, API, DB, UI, worker, or business logic is implemented. |
| TASK-105 | Define MVP API request and response schemas. | TASK-102, TASK-103, TASK-104. | 2 days | FR-001 through FR-016, Tech Spec API Design, Tech Spec Generated Output Data Structures, `docs/09_RBAC_PERMISSION_MATRIX.md`. | `docs/10_API_CONTRACTS.md` and Tech Spec API source-of-truth update. | Every MVP endpoint has auth behavior, RBAC resource/operation mapping, audit behavior, job creation behavior, primary request fields, primary response fields, typical error codes, idempotency rules where applicable, and job/artifact response conventions; no API implementation or schema code is created. |
| TASK-106 | Define sample CSV datasets and expected fitting tolerances. | TASK-103, TASK-105. | 2 days | FR-007, FR-009, FR-010, NFR-003, Tech Spec deterministic computation constraints, API CSV upload contract. | `docs/11_SAMPLE_DATA_AND_FIT_BASELINE.md`, `samples/README.md`, and small CSV fixture files. | CSV conventions, counts/events formats, units, mapping rules, valid/boundary/invalid fixture purposes, expected output fields, manually designed future fit targets, numerical tolerance policy, and SciPy-only computation boundary are documented; no analysis implementation is created. |
| TASK-107 | Implement thin Artifact Registry foundation. | TASK-105. | 2 days | FR-015, FR-016, Tech Spec Artifact Registry Design, Tech Spec Generated Output Data Structures. | `backend/app/artifacts/` domain package, metadata model, artifact type/status constants, repository protocol, in-memory repository, service transitions, and validation tests. | Artifact metadata can be created, read, status-updated, listed by experiment, and linked to source artifacts using stdlib-only tests, without implementing API, database, object storage, RBAC, report/PPT, or data-analysis workflows. |
| TASK-108 | Implement minimum viable Job System foundation. | TASK-105, TASK-107. | 2 days | FR-009, FR-012, FR-014, FR-015, Tech Spec Job System Design. | `backend/app/jobs/` domain package, generic job model, job status constants, repository protocol, in-memory repository, idempotency scope rule, service transitions, and failure metadata tests. | Jobs can be created, idempotently replayed, claimed, marked succeeded/failed/canceled, listed by experiment, and linked to output artifact ID strings without implementing databases, APIs, worker loops, analysis, report, PPT, or generation execution. |
| TASK-109 | Establish frontend workspace shell. | TASK-101, TASK-103, TASK-105. | 2 days | FR-001, FR-016, Tech Spec Web Frontend, API route conventions. | `frontend/` Next.js App Router scaffold, package/config files, workspace navigation, MVP placeholder routes, presentation-only components, feature folders, and no-install validation. | Frontend shell represents project list, project detail, dataset, analysis, report, and PPT workspace routes without API calls, auth, upload, analysis, generation, artifact download, build output, lock files, or installed dependencies. |
| TASK-110 | Establish backend API shell. | TASK-101, TASK-103, TASK-105. | 2 days | FR-001, FR-016, Tech Spec Backend API, API contract conventions. | `backend/app/main.py`, API/core package shell, optional FastAPI app factory, `/api/v1/health` contract, config defaults, base error response helper, backend README, and stdlib tests. | Backend shell imports and tests pass without installing dependencies; FastAPI is used only if already available; health and error helpers exist; no database, auth, business endpoints, workers, RAG, analysis, report, PPT, or frontend implementation is introduced. |
| TASK-111 | Implement database schema baseline. | TASK-107, TASK-108, TASK-110. | 2 days | FR-001, FR-015, FR-016, Tech Spec Data Model, RBAC roles, API ID conventions, Artifact Registry foundation, Job System foundation. | SQL migration baseline, schema metadata module, static schema tests, and reports ignore rule. | Reviewable PostgreSQL SQL covers users, experiments, experiment participants, datasets, jobs, analysis jobs, reports, generated artifacts, knowledge documents, knowledge chunks, and audit logs with key constraints, without connecting to a database or implementing persistence. |
| TASK-112 | Implement object storage abstraction. | TASK-107, TASK-110. | 2 days | FR-006, FR-011, FR-013, FR-014, FR-015, Tech Spec File Storage Design. | `backend/app/storage/` provider-neutral interface, object key validation, object key builders, local test/development provider, checksum helpers, and storage unit tests. | Raw uploads, cleaned data, charts, reports, PPT files, and diagnostics can be stored and addressed through strict relative object keys without MinIO/S3 integration, API endpoints, database persistence, or Artifact Registry coupling. |
| TASK-113 | Implement basic authentication and MVP role checks. | TASK-104, TASK-111. | 3 days | FR-001, NFR-004, MVP RBAC matrix, API auth contract, database users schema. | `backend/app/auth/` stdlib auth package, password hashing helpers, in-memory user repository, auth service, permission service, schema alignment for `password_hash`, and auth/RBAC unit tests. | Users can be created and password-authenticated through local service code; MVP roles and deferred roles are represented; project owner, participant, artifact download, and narrow system context checks follow the MVP RBAC matrix without JWTs, API routes, database persistence, or frontend behavior. |
| TASK-114 | Implement minimal operational event log baseline. | TASK-111, TASK-113. | 1.5 days | FR-019, NFR-009, Architecture Review scope control, Tech Spec audit log baseline. | `backend/app/audit/` domain package, event action and target type enums, audit event model, repository protocol, in-memory repository, audit service helpers, schema alignment, and unit tests. | MVP event logging exists for troubleshooting and traceability with stdlib-only validation and tests; no audit API, database persistence repository, admin UI, worker integration, RAG, analysis, report, PPT, or frontend logic is implemented; searchable admin audit reporting remains deferred to Phase 4. |

### 4.1 TASK-103 Detail

TASK-103 inputs:

- Product scope and MVP boundaries from `docs/01_PRD.md`.
- Technical constraints from `docs/02_TECH_SPEC.md`, especially Agent computation boundary, Artifact Registry, Job System, deterministic analysis, renderer decisions, and generated output schemas.
- Phase sequencing from `docs/03_ENGINEERING_PLAN.md`.
- Existing task dependencies from this backlog.
- Architecture Review recommendations to add test strategy, acceptance criteria, RBAC, API schemas, sample data, and artifact/job foundations before feature work.
- Local Windows and no-install assumptions from `docs/06_LOCAL_DEVELOPMENT.md`.

TASK-103 outputs:

- `docs/07_QUALITY_GATES.md` updated from preliminary preparation gates to explicit Phase 1 pass/fail gates.
- `docs/08_TEST_STRATEGY.md` created to define tool introduction timing, MVP-required tests, deferred tests, and documentation-only scope.
- This TASK-103 backlog entry updated with explicit inputs, outputs, and acceptance criteria.

TASK-103 acceptance criteria:

- Backend strategy covers pytest, type checking, linting, and API contract validation.
- Frontend strategy covers TypeScript checking, linting, component/workflow testing, and Playwright smoke testing.
- Deterministic analysis strategy covers sample fixtures, numeric tolerance rules, the SciPy-only computation boundary, and artifact provenance testing.
- Documentation strategy covers PRD, Tech Spec, Engineering Plan, Tasks, Architecture Review, Local Development, Quality Gates, and Test Strategy traceability.
- The documents clearly state that TASK-103 does not install dependencies, create package manifests, create lock files, implement tests, or add application logic.

### 4.2 TASK-104 Detail

TASK-104 inputs:

- Product roles and MVP boundaries from `docs/01_PRD.md`.
- Authorization, Artifact Registry, Job System, API, and generated output rules from `docs/02_TECH_SPEC.md`.
- Phase 1 sequencing from `docs/03_ENGINEERING_PLAN.md`.
- Architecture Review recommendations to narrow MVP roles, define permission rules before implementation, and secure artifact downloads.
- Local development and quality gate constraints from `docs/06_LOCAL_DEVELOPMENT.md`, `docs/07_QUALITY_GATES.md`, and `docs/08_TEST_STRATEGY.md`.

TASK-104 outputs:

- `docs/09_RBAC_PERMISSION_MATRIX.md` defining the MVP permission model.
- Updated `docs/02_TECH_SPEC.md` authorization and permission sections.
- Updated `docs/04_TASKS.md` TASK-104 deliverables and acceptance criteria.
- Updated `docs/07_QUALITY_GATES.md` and `docs/08_TEST_STRATEGY.md` with RBAC-specific future gates and testing requirements.

TASK-104 acceptance criteria:

- MVP-enabled roles are limited to `instructor` and `teaching_assistant`.
- `student` is explicitly deferred as an authenticated MVP role and denied all MVP operations until later activation.
- Reserved future roles `lab_administrator`, `knowledge_curator`, and `system_administrator` are listed and treated as denied in MVP.
- Resource types `experiment`, `dataset`, `analysis_job`, `job`, `generated_artifact`, `report`, `knowledge_document`, and `audit_log` are covered.
- Operation types `create`, `read`, `update`, `delete/archive`, `upload`, `download`, `generate_design`, `run_analysis`, `generate_report`, `generate_ppt`, and `cancel_job` are covered.
- Project owner, project participant, and system actor boundaries are defined.
- Download authorization is tied to Artifact Registry metadata plus project access rights before storage is resolved.
- Agents and workers are prohibited from bypassing permission boundaries and may only execute authorized jobs.
- TASK-104 remains documentation-only with no authentication, database, API, UI, worker, RAG, analysis, report, or PPT implementation.

### 4.3 TASK-105 Detail

TASK-105 inputs:

- Product requirements from `docs/01_PRD.md`.
- System architecture, data model, job, artifact, generated output, and authorization rules from `docs/02_TECH_SPEC.md`.
- Phase sequencing from `docs/03_ENGINEERING_PLAN.md`.
- API drift and implementation-readiness concerns from `docs/05_ARCHITECTURE_REVIEW.md`.
- Local development constraints from `docs/06_LOCAL_DEVELOPMENT.md`.
- Quality and test expectations from `docs/07_QUALITY_GATES.md` and `docs/08_TEST_STRATEGY.md`.
- RBAC resource and operation rules from `docs/09_RBAC_PERMISSION_MATRIX.md`.

TASK-105 outputs:

- `docs/10_API_CONTRACTS.md` defining MVP API conventions and endpoint contracts.
- Updated `docs/02_TECH_SPEC.md` API section identifying `docs/10_API_CONTRACTS.md` as the authoritative API contract source.
- Updated `docs/04_TASKS.md` TASK-105 deliverables and acceptance criteria.
- Updated `docs/07_QUALITY_GATES.md` and `docs/08_TEST_STRATEGY.md` with future API contract validation expectations where needed.

TASK-105 acceptance criteria:

- API versioning, ID prefix rules, response envelope, pagination format, common error response schema, HTTP status usage, idempotency, multipart upload rules, artifact download behavior, and job polling schema are documented.
- All TASK-105 MVP endpoints are documented: auth, user profile, experiments, design generation, dataset upload and read, analysis jobs, generic jobs, cancellation, report generation and download, PPT generation, artifact metadata and download, experiment artifacts, and knowledge search.
- Every endpoint explicitly lists authentication, RBAC resource and operation, audit behavior, job creation behavior, primary request fields, primary response fields, and typical error codes.
- Generate, analyze, export, upload, and create endpoints define idempotency requirements.
- List endpoints define pagination behavior.
- Download endpoints require Artifact Registry authorization before storage is resolved.
- The Tech Spec avoids duplicate endpoint-level API definitions that could conflict with `docs/10_API_CONTRACTS.md`.
- TASK-105 remains documentation-only with no FastAPI application, Pydantic model, database model, frontend page, worker, RAG, analysis, report, or PPT implementation.

### 4.4 TASK-106 Detail

TASK-106 inputs:

- CSV upload, validation, and deterministic analysis requirements from `docs/01_PRD.md`.
- Analysis Service and generated output rules from `docs/02_TECH_SPEC.md`.
- Sample-data readiness recommendations from `docs/05_ARCHITECTURE_REVIEW.md`.
- Local encoding and path assumptions from `docs/06_LOCAL_DEVELOPMENT.md`.
- Deterministic analysis gates and test strategy from `docs/07_QUALITY_GATES.md` and `docs/08_TEST_STRATEGY.md`.
- Upload and analysis job API contracts from `docs/10_API_CONTRACTS.md`.

TASK-106 outputs:

- `docs/11_SAMPLE_DATA_AND_FIT_BASELINE.md` defining sample data, CSV conventions, future expected outputs, and tolerance policy.
- `samples/README.md` describing fixture purposes and expected states.
- Small CSV fixtures under `samples/`: valid counts, valid events, unit-conversion boundary, missing-column invalid, malformed invalid, and sparse or poor-fit data.
- Updated Tech Spec, quality gates, and test strategy references.

TASK-106 acceptance criteria:

- MVP CSV conventions include counts format and events format.
- Required and optional columns are documented, including `time_us`, `count`, and `event_time_us`.
- Unit conventions define microseconds as canonical and document explicit nanosecond or millisecond conversion behavior.
- Encoding, delimiter, file-size, row-count, and column mapping rules are documented.
- Valid, boundary, invalid, malformed, and sparse or poor-fit fixtures are created and described.
- The fitting model is documented with and without optional constant background.
- Expected output fields include histogram, fit parameters, covariance, uncertainty, confidence interval, residuals, chi-square, reduced chi-square, and diagnostic codes.
- Numeric tolerances are documented as future acceptance targets or manually designed baselines, not already validated SciPy results.
- The document clearly states that authoritative values must only be generated by the deterministic SciPy Analysis Service.
- TASK-106 remains documentation and sample-data only with no SciPy code, API, database, UI, worker, RAG, report, or PPT implementation.

### 4.5 TASK-107 Detail

TASK-107 inputs:

- Artifact Registry record, lifecycle, retention, and generated output schema rules from `docs/02_TECH_SPEC.md`.
- Artifact metadata and download conventions from `docs/10_API_CONTRACTS.md`.
- RBAC boundaries from `docs/09_RBAC_PERMISSION_MATRIX.md`, without implementing authorization checks.
- Sample data and deterministic analysis provenance assumptions from `docs/11_SAMPLE_DATA_AND_FIT_BASELINE.md`.

TASK-107 outputs:

- `backend/app/__init__.py` and `backend/app/artifacts/__init__.py` package markers.
- `backend/app/artifacts/types.py` defining `ArtifactType` and `ArtifactStatus` values from the Tech Spec.
- `backend/app/artifacts/models.py` defining `GeneratedArtifact` and metadata validation.
- `backend/app/artifacts/repository.py` defining `ArtifactRepository` and `InMemoryArtifactRepository`.
- `backend/app/artifacts/service.py` defining `ArtifactRegistryService` lifecycle operations.
- `backend/tests/test_artifact_registry.py` with stdlib unit tests.
- Small Tech Spec alignment notes for storage URI, checksum, repository, and transition constraints if needed.

TASK-107 acceptance criteria:

- The implementation uses only the Python standard library and introduces no package manifest, dependency install, FastAPI app, database schema, storage client, auth, worker, RAG, analysis, report, PPT, or UI logic.
- Artifact types include `raw_dataset_csv`, `cleaned_dataset_csv`, `validation_result_json`, `experiment_design_json`, `analysis_result_json`, `analysis_diagnostics_json`, `chart_png`, `chart_svg`, `report_content_json`, `report_docx`, `report_pdf`, `ppt_slide_model_json`, `pptx`, and `job_log_json`.
- Artifact statuses include `pending`, `available`, `superseded`, `failed`, and `deleted`.
- `GeneratedArtifact` validates artifact ID format, enum values, relative object-key `storage_uri`, 64-hex SHA-256 checksums, nonnegative `byte_size`, required JSON `schema_version`, and source self-reference rejection.
- Pending JSON artifacts may omit `checksum_sha256` until materialized; available artifacts must carry valid integrity metadata.
- The repository abstraction remains storage-independent, with the in-memory implementation used only for tests and early service validation.
- Service transitions allow only `pending` to `available`, `pending` to `failed`, and `available` to `superseded`; failed artifacts cannot be marked available.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 4.6 TASK-108 Detail

TASK-108 inputs:

- Job System record, lifecycle, idempotency, and execution boundary rules from `docs/02_TECH_SPEC.md`.
- Job polling, status, idempotency, and error-contract conventions from `docs/10_API_CONTRACTS.md`.
- Artifact Registry foundation from TASK-107, without coupling job execution to artifact metadata resolution.

TASK-108 outputs:

- `backend/app/jobs/__init__.py` package marker and exports.
- `backend/app/jobs/types.py` defining `JobType` and `JobStatus` values from the Tech Spec.
- `backend/app/jobs/models.py` defining `JobRecord`, `JobError`, and validation rules.
- `backend/app/jobs/repository.py` defining `JobRepository` and `InMemoryJobRepository`.
- `backend/app/jobs/service.py` defining `JobService` lifecycle and idempotency operations.
- `backend/tests/test_job_system.py` with stdlib unit tests.
- Small Tech Spec alignment notes for idempotency scope, repository boundary, transition constraints, and claim behavior if needed.

TASK-108 acceptance criteria:

- The implementation uses only the Python standard library and introduces no package manifest, dependency install, FastAPI app, database schema, SQLAlchemy model, storage client, auth, worker loop, RAG, analysis, report, PPT, or UI logic.
- Job types include `generate_design`, `validate_dataset`, `analyze_dataset`, `generate_report`, `export_report_pdf`, and `generate_ppt`.
- Job statuses include `queued`, `running`, `succeeded`, `failed`, and `canceled`.
- `JobRecord` includes `id`, `job_type`, `status`, `experiment_id`, `dataset_id`, `requested_by`, `input_json`, `output_artifact_ids`, `error`, `idempotency_key`, `attempt_count`, `max_attempts`, `created_at`, `started_at`, `completed_at`, and `canceled_at`.
- `JobError` includes `error_type`, stable `error_code`, `user_message`, `developer_message`, `source_artifact_ids`, and `metadata`.
- Repeated `create_job` calls with the same idempotency scope return the existing job instead of creating a duplicate. The scope includes `job_type`, `experiment_id`, `dataset_id`, `requested_by`, and `idempotency_key`.
- `claim_next_queued` only claims queued jobs, sets `running`, records `started_at`, increments `attempt_count`, and refuses jobs that have reached `max_attempts`.
- Service transitions allow only `queued` to `running`, `queued` to `canceled`, `running` to `succeeded`, `running` to `failed`, and `running` to `canceled`; terminal states are immutable.
- `mark_succeeded` requires output artifact IDs as a list of strings and stores them as metadata only.
- `mark_failed` requires structured error metadata with at least a stable `error_code` and `user_message`.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 4.7 TASK-109 Detail

TASK-109 inputs:

- Web Frontend responsibility and Next.js technology selection from `docs/02_TECH_SPEC.md`.
- Local frontend execution and no-install assumptions from `docs/06_LOCAL_DEVELOPMENT.md`.
- Frontend quality gates and test timing from `docs/07_QUALITY_GATES.md` and `docs/08_TEST_STRATEGY.md`.
- MVP API route and workflow conventions from `docs/10_API_CONTRACTS.md`.

TASK-109 outputs:

- `frontend/package.json`, `frontend/tsconfig.json`, `frontend/next.config.mjs`, and `frontend/next-env.d.ts`.
- `frontend/app/layout.tsx`, `frontend/app/page.tsx`, and `frontend/app/globals.css`.
- App Router pages for project list, project detail, datasets, analysis, reports, and PPT.
- Presentation-only components under `frontend/components/`.
- Feature namespace folders under `frontend/features/experiments/`, `frontend/features/datasets/`, `frontend/features/analysis/`, `frontend/features/reports/`, and `frontend/features/ppt/`.
- `frontend/README.md` documenting the shell boundary.

TASK-109 acceptance criteria:

- The implementation does not install dependencies, create `node_modules`, create lock files, generate build artifacts, start a dev server, or modify backend business logic.
- The shell is workspace-oriented and does not create a marketing landing page.
- Placeholder UI remains concise and maps to MVP project list, project detail, dataset upload, analysis review, report preview/download, and PPT generation/download routes.
- The shell does not implement real authentication, API calls, uploads, analysis, reporting, PPT generation, RAG, or artifact downloads.
- `package.json` declares future `dev`, `build`, `lint`, and `typecheck` scripts without running installs.
- Package JSON parses with Node when Node is available.
- Typecheck and lint commands are skipped unless dependencies already exist without installation.
- Unrelated untracked files such as `reports/` are not deleted or staged.

### 4.8 TASK-110 Detail

TASK-110 inputs:

- Backend API module responsibility and API design rules from `docs/02_TECH_SPEC.md`.
- Local backend execution and no-install assumptions from `docs/06_LOCAL_DEVELOPMENT.md`.
- Backend shell quality gates and test timing from `docs/07_QUALITY_GATES.md` and `docs/08_TEST_STRATEGY.md`.
- API versioning and common error contract conventions from `docs/10_API_CONTRACTS.md`.
- Existing backend package style from TASK-107 and TASK-108.

TASK-110 outputs:

- `backend/app/main.py` optional FastAPI application factory.
- `backend/app/api/__init__.py`, `backend/app/api/v1/__init__.py`, and `backend/app/api/v1/health.py`.
- `backend/app/core/__init__.py`, `backend/app/core/config.py`, and `backend/app/core/errors.py`.
- `backend/tests/test_backend_health.py` with stdlib unit tests and optional FastAPI TestClient coverage when available.
- `backend/README.md` documenting the shell boundary.
- Documentation updates describing optional dependency behavior and TASK-110 acceptance criteria.

TASK-110 acceptance criteria:

- The implementation does not install dependencies or add database schemas, SQLAlchemy models, auth, business endpoints, worker loops, RAG, analysis, report, PPT, frontend code, or external service checks.
- Configuration is loaded from environment variables without machine-specific absolute paths.
- Defaults include `environment=local` and API prefix `/api/v1`.
- The health payload for `/api/v1/health` includes `status`, `service`, `version`, and `environment`.
- Health checks do not inspect PostgreSQL, MinIO, RAG services, workers, or other unavailable dependencies.
- The base error response helper includes `error.code`, `error.user_message`, `error.developer_message`, `request_id`, and `details`, with an `error_code` alias for API contract compatibility.
- FastAPI app creation uses optional imports so `python -m compileall backend/app` and `python -m unittest discover -s backend/tests` pass when FastAPI is unavailable.
- If FastAPI is already present, tests may verify `/api/v1/health` through TestClient without making FastAPI an installed project dependency.

### 4.9 TASK-111 Detail

TASK-111 inputs:

- Core entity, relationship, status, Artifact Registry, and Job System requirements from `docs/02_TECH_SPEC.md`.
- MVP role values and authorization boundaries from `docs/09_RBAC_PERMISSION_MATRIX.md`.
- API ID prefix and job/artifact conventions from `docs/10_API_CONTRACTS.md`.
- Artifact Registry domain values from `backend/app/artifacts/`.
- Job System domain values from `backend/app/jobs/`.

TASK-111 outputs:

- `backend/app/db/__init__.py`, `backend/app/db/types.py`, `backend/app/db/schema.py`, and `backend/app/db/constraints.py`.
- `backend/app/db/migrations/README.md`.
- `backend/app/db/migrations/001_initial_schema.sql`.
- `backend/tests/test_db_schema_baseline.py`.
- `.gitignore` update for externally generated `reports/` review output.
- Minimal Tech Spec alignment for timestamp fields and schema baseline location.

TASK-111 acceptance criteria:

- The implementation uses SQL plus pure Python static validation only.
- No dependency is installed and no real PostgreSQL connection is created.
- No SQLAlchemy model, repository persistence layer, FastAPI endpoint, authentication/session/token logic, worker loop, RAG, analysis, report, PPT, Docker Compose, or runtime migration runner is introduced.
- The SQL baseline covers `users`, `experiments`, `experiment_participants`, `datasets`, `jobs`, `analysis_jobs`, `reports`, `generated_artifacts`, `knowledge_documents`, `knowledge_chunks`, and `audit_logs`.
- Schema constraints include primary keys, foreign keys, status checks, artifact type checks, job type checks, role checks, checksum SHA-256 format validation, and relative storage/file URI checks.
- `generated_artifacts` aligns with the Artifact Registry types, statuses, checksum, schema version, source artifact, and storage URI rules.
- `jobs` aligns with the Job System job types, statuses, idempotency scope, attempt count, output artifact ID, and failure metadata rules.
- Static tests validate required tables, required columns, key constraints, enum alignment, and forbidden SQL patterns.
- `reports/` contents are not staged or committed.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 4.10 TASK-112 Detail

TASK-112 inputs:

- File storage classes, object key patterns, and storage rules from `docs/02_TECH_SPEC.md`.
- Artifact Registry storage URI, checksum, and artifact type compatibility from `backend/app/artifacts/`.
- Database schema relative storage URI constraints from `backend/app/db/`.
- Local development no-install and Windows path requirements from `docs/06_LOCAL_DEVELOPMENT.md`.

TASK-112 outputs:

- `backend/app/storage/__init__.py`, `backend/app/storage/keys.py`, `backend/app/storage/models.py`, `backend/app/storage/provider.py`, `backend/app/storage/local.py`, and `backend/app/storage/checksum.py`.
- `backend/tests/test_storage_abstraction.py`.
- Tech Spec and Local Development notes documenting the provider-neutral abstraction and deferred MinIO/S3 adapters.

TASK-112 acceptance criteria:

- The implementation uses only the Python standard library.
- No dependency is installed and no MinIO, S3, boto3, database persistence, FastAPI endpoint, authentication/session/token logic, worker loop, RAG, analysis, report, PPT, or Artifact Registry write integration is introduced.
- `ObjectStorageProvider` defines `put_bytes`, `get_bytes`, `exists`, `delete`, and `stat`.
- `ObjectMetadata` includes `object_key`, `content_type`, `byte_size`, `checksum_sha256`, and `updated_at`.
- Object key validation accepts the documented relative key patterns for raw datasets, cleaned datasets, charts, reports, and PPT files.
- Object key validation rejects empty keys, Windows drive paths, UNC paths, leading slash paths, any key containing `..`, empty path segments, current-directory segments, and backslash path separators.
- The local provider requires a caller-supplied root directory, creates parent directories as needed, and prevents resolved object paths from escaping that root.
- `put_bytes` and `stat` return `ObjectMetadata`, and checksums are SHA-256 hex digests.
- Unit tests cover key validation, checksum correctness, local put/get/stat/exists/delete behavior, and root-escape prevention.
- `reports/` contents are not staged or committed.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 4.11 TASK-113 Detail

TASK-113 inputs:

- MVP role, project boundary, artifact download, and system actor rules from `docs/09_RBAC_PERMISSION_MATRIX.md`.
- Auth endpoint expectations and error behavior from `docs/10_API_CONTRACTS.md`.
- Authorization contract rules and user data model from `docs/02_TECH_SPEC.md`.
- Static database schema baseline from `backend/app/db/`.
- Existing backend shell error/config boundaries from `backend/app/core/`.

TASK-113 outputs:

- `backend/app/auth/__init__.py`, `backend/app/auth/types.py`, `backend/app/auth/models.py`, `backend/app/auth/passwords.py`, `backend/app/auth/repository.py`, `backend/app/auth/service.py`, and `backend/app/auth/permissions.py`.
- `backend/tests/test_auth_rbac.py`.
- Static users schema alignment for local password hash storage.
- Tech Spec note documenting the auth/RBAC foundation boundary.

TASK-113 acceptance criteria:

- The implementation uses only the Python standard library.
- No dependency is installed and no JWT, session, cookie, OAuth, SSO, FastAPI auth route, PostgreSQL connection, database persistence repository, worker execution, RAG, analysis, report, PPT, frontend API call, or tenant policy is introduced.
- MVP-enabled roles are `instructor` and `teaching_assistant`.
- Deferred or reserved roles `student`, `lab_administrator`, `knowledge_curator`, and `system_administrator` are represented but denied MVP operations.
- `User` includes `id`, `email`, `name`, `role`, `institution`, `auth_provider`, `password_hash`, `created_at`, and `updated_at`.
- Password hashes use per-password salts, are not plaintext, and are verified with constant-time comparison.
- The in-memory repository is explicitly for tests and early validation only.
- `AuthService` supports `create_user`, `authenticate_with_password`, and `get_user`.
- `PermissionService` supports `can_access_experiment`, `can_perform`, and `require_permission`.
- Permission behavior covers project owner access, teaching assistant participant access, non-participant denial, student denial, artifact download authorization through project access and artifact availability, and narrow explicit system execution context.
- `reports/` contents are not staged or committed.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 4.12 TASK-114 Detail

TASK-114 inputs:

- Operational event and audit requirements from `docs/02_TECH_SPEC.md`.
- MVP permission-sensitive boundaries from `docs/09_RBAC_PERMISSION_MATRIX.md`.
- API audit expectations from `docs/10_API_CONTRACTS.md`.
- Static audit log schema baseline from `backend/app/db/`.
- Existing stdlib service patterns from `backend/app/auth/`, `backend/app/jobs/`, and `backend/app/artifacts/`.

TASK-114 outputs:

- `backend/app/audit/__init__.py`, `backend/app/audit/types.py`, `backend/app/audit/models.py`, `backend/app/audit/repository.py`, and `backend/app/audit/service.py`.
- `backend/tests/test_audit_log.py`.
- Static audit log schema alignment in `backend/app/db/schema.py` and `backend/app/db/migrations/001_initial_schema.sql`.
- Tech Spec note documenting the operational event log foundation boundary.

TASK-114 acceptance criteria:

- The implementation uses only the Python standard library.
- No dependency is installed and no FastAPI audit endpoint, PostgreSQL connection, database persistence repository, audit admin/search UI, worker execution, RAG, analysis, report, PPT, or frontend API call is introduced.
- Event actions include login success/failure, experiment create/update, dataset upload/validation failure, job create/cancel/succeed/fail, artifact create/download, permission denial, report generation, and PPT generation.
- Target types include user, experiment, dataset, job, analysis job, generated artifact, report, knowledge document, and system.
- `AuditEvent` includes `id`, `actor_id`, `action`, `target_type`, `target_id`, `experiment_id`, `dataset_id`, `job_id`, `artifact_id`, `request_id`, `metadata`, and `created_at`.
- Validation rejects unknown actions, unknown target types, missing target IDs for non-system events, non-dict metadata, unset or malformed IDs, and secret-like metadata keys.
- The in-memory repository is explicitly for tests and early validation only and preserves insertion order for list methods.
- `AuditLogService` supports generic event recording plus helpers for permission-denied, job, and artifact-download events.
- Unit tests cover valid event creation, invalid action/target types, target ID rules, secret metadata protection, repository conflicts, list queries, serialization, and service helper behavior.
- `reports/` contents are not staged or committed.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

## 5. Phase 2 - Knowledge and Agent Foundation

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-201 | Create MVP muon lifetime knowledge base content. | TASK-001. | 2 days | FR-003, FR-004, NFR-001, Tech Spec RAG source layout, TASK-106 sample data baseline. | Markdown knowledge source layout under `knowledge/` with experiment, physics, equipment, report-template, and PPT-template seed content. | Required muon lifetime, muon decay, cosmic-ray, exponential decay, statistics, equipment, report, and PPT template content exists with consistent metadata, semantic headings, review-source notes, and no RAG ingestion, embeddings, API, analysis, report, PPT, or frontend implementation. |
| TASK-202 | Implement knowledge ingestion pipeline. | TASK-111, TASK-201. | 3 days | FR-003, FR-005, NFR-011, Tech Spec RAG chunking, TASK-201 frontmatter convention. | `backend/app/knowledge/` dependency-free ingestion package, frontmatter parser, Markdown chunker, knowledge document/chunk models, in-memory repository, ingestion service, and unit tests. | Knowledge Markdown files are validated, checksummed, chunked by semantic headings, and stored as in-memory document/chunk records without embeddings, pgvector persistence, search API, agent generation, analysis, report, PPT, or frontend logic. |
| TASK-203 | Implement RAG retrieval service foundation. | TASK-202. | 3 days | FR-003, NFR-001, Tech Spec retrieval strategy, TASK-202 knowledge chunk records. | Dependency-free `backend/app/rag/` retrieval models, keyword scoring, repository-backed retrieval service, citation-ready knowledge refs, and unit tests. | Queries return relevant chunks filtered by experiment type, topic, language, version, and allowed status metadata; draft content is explicit opt-in; no `/knowledge/search`, embeddings, pgvector, database persistence, agents, analysis, report, PPT, or frontend logic is introduced. |
| TASK-204 | Implement experiment project CRUD. | TASK-111, TASK-113. | 2 days | FR-001, FR-002, FR-016. | Experiment create, list, detail, and status update behavior. | Users can create and reopen a muon lifetime experiment project with prompt and status. |
| TASK-205 | Implement Main Agent orchestration skeleton. | TASK-108, TASK-203, TASK-204. | 3 days | FR-002, FR-003, NFR-012, Tech Spec agent architecture. | Agent orchestration service and persisted generation metadata. | Main Agent retrieves approved knowledge by default before design generation and stores task plan and status; development draft retrieval requires the explicit RAG draft helper. |
| TASK-206 | Implement Experiment Design Agent output contract. | TASK-205. | 3 days | FR-004, FR-005, NFR-001. | Structured experiment design JSON and persistence. | Output contains objectives, principles, equipment, procedures, precautions, data-processing plan, error-analysis guidance, report outline, PPT outline, and knowledge refs; any output grounded in draft knowledge remains review-required. |
| TASK-207 | Implement experiment design UI flow. | TASK-109, TASK-204, TASK-206. | 3 days | FR-002, FR-004, FR-016. | Project creation and generated design view. | User can request generation and inspect structured design content in the workspace. |

### 5.1 TASK-201 Detail

TASK-201 inputs:

- Product requirements for grounded experiment design from `docs/01_PRD.md`.
- RAG source layout, chunking, and quality controls from `docs/02_TECH_SPEC.md`.
- Deterministic analysis and sample-data constraints from `docs/11_SAMPLE_DATA_AND_FIT_BASELINE.md`.
- Existing task sequencing from this backlog.

TASK-201 outputs:

- `knowledge/README.md`.
- `knowledge/experiments/muon_lifetime.md`.
- `knowledge/physics/cosmic_rays.md`, `knowledge/physics/muon_decay.md`, `knowledge/physics/exponential_decay.md`, and `knowledge/physics/poisson_statistics.md`.
- `knowledge/equipment/scintillator_detector.md`, `knowledge/equipment/photomultiplier_tube.md`, `knowledge/equipment/time_to_digital_converter.md`, and `knowledge/equipment/mugrid_system.md`.
- `knowledge/templates/report_template.md` and `knowledge/templates/ppt_courseware_template.md`.
- Minimal Tech Spec clarification for knowledge Markdown metadata.

TASK-201 acceptance criteria:

- Every Markdown source file uses consistent frontmatter keys: `title`, `topic`, `experiment_type`, `teaching_level`, `language`, `version`, `status`, and `source_type`.
- Content uses semantic headings suitable for later section-based RAG chunking.
- Content supports MVP generation of objectives, background principles, muon decay explanation, cosmic-ray context, exponential fit interpretation, Poisson uncertainty basics, equipment overview, procedure outline, data-processing guidance, common quality issues, report outline, and PPT courseware outline.
- Unsupported apparatus-specific values are avoided or marked review required.
- Relevant files include short references or review-source notes without copying long external passages.
- TASK-201 remains content-only: no RAG ingestion, embeddings, knowledge search, API route, database persistence, frontend call, analysis logic, report generation, or PPT generation is implemented.
- `reports/` contents are not staged or committed.
- Validation passes with `rg --files knowledge`, `python -m compileall backend/app`, and `python -m unittest discover -s backend/tests`.

### 5.2 TASK-202 Detail

TASK-202 inputs:

- RAG source layout, chunking strategy, and quality controls from `docs/02_TECH_SPEC.md`.
- TASK-201 Markdown knowledge source files and frontmatter convention under `knowledge/`.
- Database knowledge document/chunk field expectations from `backend/app/db/schema.py`.
- Existing backend stdlib domain/repository/test patterns from Phase 1 foundation modules.

TASK-202 outputs:

- `backend/app/knowledge/__init__.py`, `backend/app/knowledge/frontmatter.py`, `backend/app/knowledge/markdown.py`, `backend/app/knowledge/models.py`, `backend/app/knowledge/repository.py`, and `backend/app/knowledge/ingestion.py`.
- `backend/tests/test_knowledge_ingestion.py`.
- Tech Spec clarification that TASK-202 creates records-only ingestion, with embeddings and pgvector persistence deferred.
- Updated TASK-202 backlog entry and acceptance criteria.

TASK-202 acceptance criteria:

- The implementation uses only the Python standard library and does not install dependencies.
- Frontmatter parsing supports the current simple `---` plus `key: value` metadata format without PyYAML or Markdown libraries.
- Required metadata fields are validated: `title`, `topic`, `experiment_type`, `teaching_level`, `language`, `version`, `status`, and `source_type`.
- Supported statuses are limited to `approved`, `draft_review_required`, and `deprecated`.
- Ingestion rejects missing or malformed frontmatter, missing required metadata, unsupported status values, non-Markdown files, files outside `source_root`, and empty body content after frontmatter.
- Checksums are SHA-256 digests of normalized Markdown content and are stable across LF and CRLF line endings.
- Markdown body content is chunked by semantic headings at level 2 and deeper; frontmatter is never included in chunk text and empty chunks are skipped.
- `KnowledgeDocument` and `KnowledgeChunk` models carry source path, topic, experiment type, language, version, status/source metadata, checksum or section text, and creation timestamps as appropriate for future persistence.
- `KnowledgeIngestionService.ingest_file(path, source_root)` saves one document and its chunks to the repository and returns the `KnowledgeDocument`.
- `KnowledgeIngestionService.ingest_directory(source_root)` ingests all Markdown files below the source root in deterministic path order.
- `InMemoryKnowledgeRepository` supports `save_document`, `save_chunks`, `list_documents`, `list_chunks`, and `list_chunks_by_experiment`.
- Unit tests cover valid frontmatter, missing frontmatter, missing metadata, unsupported status, single-file ingestion, full-directory ingestion, section-title preservation, chunk metadata, checksum stability, non-Markdown rejection, path escape rejection, and experiment filtering.
- TASK-202 does not create embeddings, vector indexes, PostgreSQL persistence repositories, FastAPI endpoints, `/knowledge/search`, agent generation, analysis, report, PPT, or frontend API calls.
- `reports/` contents are not staged or committed.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 5.3 TASK-203 Detail

TASK-203 inputs:

- Retrieval strategy and quality controls from `docs/02_TECH_SPEC.md`.
- API contract boundary from `docs/10_API_CONTRACTS.md`, with `/knowledge/search` remaining unimplemented in this task.
- Knowledge source layout and metadata conventions from `knowledge/README.md`.
- `KnowledgeChunk`, `KnowledgeRepository`, and ingestion behavior from `backend/app/knowledge/`.

TASK-203 outputs:

- `backend/app/rag/__init__.py`, `backend/app/rag/models.py`, `backend/app/rag/scoring.py`, and `backend/app/rag/service.py`.
- `backend/tests/test_rag_retrieval.py`.
- Tech Spec clarification for the dependency-free retrieval baseline.
- Updated TASK-203 backlog entry and acceptance criteria.

TASK-203 acceptance criteria:

- The implementation uses only the Python standard library and does not install dependencies.
- `RetrievalQuery` supports `query_text`, `experiment_type`, `topic`, `language`, `version`, `allowed_statuses`, and `top_k`.
- Empty `query_text` is rejected unless filter-only retrieval is explicitly allowed and a metadata filter is supplied.
- `top_k` must be a positive integer.
- Metadata filtering supports experiment type, topic, language, version, and status.
- `draft_review_required` chunks are not returned by default and require explicit inclusion in `allowed_statuses`.
- `build_development_draft_retrieval_query` provides an explicit draft-only helper for development seed workflows without changing the approved-only default.
- Keyword scoring normalizes case, tokenizes query and chunk text, counts exact term matches, boosts exact query phrases, and boosts section/title/topic metadata matches.
- Tied scores sort deterministically by source path, section title, and chunk ID.
- `RetrievalResult` preserves the original chunk text and includes `KnowledgeRef` data with chunk ID, source path, section title, and version.
- Unit tests cover relevant muon lifetime retrieval, experiment type filter, topic filter, language filter, status filter, `top_k`, empty query validation, stable tied score ordering, knowledge refs, draft handling, and chunk-text preservation.
- TASK-203 does not create embeddings, pgvector indexes, PostgreSQL persistence repositories, FastAPI endpoints, `/knowledge/search`, LLM/agent generation, analysis, report, PPT, worker, or frontend logic.
- `reports/` contents are not staged or committed.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 5.4 TASK-205 Detail

TASK-205 outputs:

- `backend/app/agents/` with dependency-free Main Agent orchestration models and service.
- `backend/tests/test_main_agent_orchestration.py`.
- Generation plan/status metadata stored in the existing Job System `JobRecord.input_json`.

TASK-205 implementation boundaries:

- The Main Agent orchestrator checks `experiment:generate_design` through `PermissionService` and a project-scoped `ProjectAccessContext`.
- Default design planning retrieves approved knowledge only through `RagRetrievalService` and preserves citation-ready `knowledge_refs`.
- `draft_review_required` retrieval is available only through the explicit `retrieve_development_draft_knowledge` helper, which uses the RAG draft helper and keeps the context marked review-required.
- The orchestrator creates or reuses a `generate_design` job using the existing Job System idempotency scope.
- TASK-205 stores deterministic orchestration metadata only. It does not generate final design content, call LLMs, analyze CSV data, create reports, generate PPT files, create API routes, add frontend calls, install dependencies, add embeddings, add pgvector, or add database persistence.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 5.5 TASK-206 Detail

TASK-206 outputs:

- `backend/app/agents/design_output.py` with dependency-free Experiment Design Agent output contract models and attachment service.
- `backend/tests/test_experiment_design_output.py`.
- Structured design JSON attached to the existing experiment `generated_design_json` field with citation-ready `knowledge_refs`.

TASK-206 implementation boundaries:

- The output contract validates required sections: objectives, principles, equipment, procedures, precautions, data-processing plan, error-analysis guidance, report outline, and PPT outline.
- TASK-206 builds from TASK-205 generation metadata and preserves `knowledge_refs` without performing retrieval, LLM generation, CSV analysis, report rendering, PPT generation, FastAPI endpoint work, frontend work, dependency installation, embeddings, pgvector, or database persistence.
- Outputs grounded in `draft_review_required` TASK-205 retrieval metadata keep `review_status: draft_review_required`.
- Validation passes with `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`.

### 5.6 TASK-207 Detail

TASK-207 outputs:

- Frontend experiment project creation/request flow under `frontend/app/experiments` and `frontend/components`.
- Typed TASK-206 design JSON display helpers and fixtures under `frontend/features/experiments`.
- Structured design inspection for objectives, principles, equipment, procedures, precautions, data-processing plan, error-analysis guidance, report outline, PPT outline, and `knowledge_refs`.
- Review-required UI treatment for `review_status: draft_review_required`.
- Frontend validation coverage in `frontend/tests/experiment-design-flow.test.mjs`.

TASK-207 implementation boundaries:

- TASK-207 preserves the existing backend and API contracts; it only builds frontend client glue around the documented `POST /api/v1/experiments` and `POST /api/v1/experiments/{id}/generate-design` request shapes.
- The UI uses contract-shaped local data because the current backend API shell does not yet expose experiment routes.
- TASK-207 does not implement CSV upload, SciPy analysis, report rendering, PPT generation, embeddings, pgvector, or database persistence.
- Validation evidence from 2026-06-15:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 152 tests.
  - `npm.cmd run test` passed, 4 frontend tests.
  - `npm.cmd run typecheck` could not run because `tsc` is not installed in the no-install frontend workspace; no dependency installation was performed.

## 6. Phase 2 - Data Upload and Analysis MVP

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-301 | Implement CSV upload API and storage. | TASK-112, TASK-204. | 2 days | FR-006, FR-015. | Dataset upload endpoint, raw file storage, dataset record. | Valid CSV uploads create dataset records and immutable raw file artifacts. |
| TASK-302 | Implement CSV validation and schema detection. | TASK-301. | 3 days | FR-007, FR-008, NFR-007. | Validation service, schema JSON, user-readable errors. | File type, size, encoding, delimiter, required columns, missing values, and invalid rows are detected. |
| TASK-303 | Implement cleaned dataset artifact creation. | TASK-302, TASK-112. | 2 days | FR-006, FR-007, NFR-003. | Cleaned dataset file and cleaning metadata. | Raw and cleaned files are persisted separately and linked to validation metadata. |
| TASK-304 | Implement analysis job execution. | TASK-108, TASK-303. | 3 days | FR-009, Tech Spec analysis workflow. | Analysis job worker and result persistence. | Jobs transition through lifecycle states and persist results or failure diagnostics. |
| TASK-305 | Implement lifetime histogram and static charts. | TASK-304. | 2 days | FR-009, FR-011, NFR-003. | Histogram chart, chart metadata, chart artifact storage. | Histogram artifacts are generated from cleaned data and linked to the analysis job. |
| TASK-306 | Implement exponential fitting and uncertainty estimation. | TASK-304, TASK-305. | 4 days | FR-010, NFR-003, Tech Spec muon lifetime fitting. | Fit result JSON, covariance, uncertainty, residuals, chi-square metrics. | Valid teaching data produces lifetime estimate, uncertainty, residuals, and fit-quality metrics; invalid fit persists diagnostics. |
| TASK-307 | Implement analysis result API and review UI. | TASK-207, TASK-306. | 3 days | FR-009, FR-011, FR-016. | Analysis detail endpoint and UI result view. | User can inspect charts, fit parameters, residuals, confidence interval, and fit-quality notes. |

### 6.1 TASK-301 Detail

TASK-301 outputs:

- Dataset upload/storage domain package under `backend/app/datasets/`.
- Optional FastAPI route factory for `POST /api/v1/experiments/{id}/datasets`.
- Raw dataset storage through TASK-112 object storage keys.
- Raw `raw_dataset_csv` artifact records and queued `validate_dataset` jobs.
- Focused backend coverage in `backend/tests/test_dataset_upload.py`.

TASK-301 implementation boundaries:

- TASK-301 validates the upload envelope only: `.csv` filename, documented CSV content types, metadata JSON shape, configured file size, project access, and immutable raw object key behavior.
- TASK-301 creates in-memory dataset records and does not add database persistence.
- TASK-301 does not implement CSV content validation, schema detection, cleaned dataset artifacts, SciPy analysis, report rendering, PPT generation, embeddings, or pgvector.
- Validation evidence from 2026-06-17:
  - `python -m compileall backend/app` passed.
  - `python -m unittest backend.tests.test_dataset_upload` passed, 11 tests.
  - `python -m unittest discover -s backend/tests` passed, 163 tests.

### 6.2 TASK-302 Detail

TASK-302 outputs:

- Dependency-free CSV validation and schema detection in `backend/app/datasets/validation.py`.
- Upload-service integration that stores validation metadata in `DatasetMetadata.schema`, `row_count`, and `analysis_status`.
- Focused validator coverage in `backend/tests/test_dataset_csv_validation.py` and upload integration coverage in `backend/tests/test_dataset_upload.py`.

TASK-302 implementation boundaries:

- TASK-302 validates CSV contents against the TASK-106 sample data conventions for counts and events datasets.
- The validator detects encoding failures, UTF-8 BOM warnings, delimiter issues, headers, duplicate columns, row length mismatches, required columns, missing values, malformed numeric values, invalid negative counts or times, source format, column roles, units, and row count.
- Validation metadata remains in existing in-memory/domain fields only. TASK-302 does not create validation result artifacts, cleaned dataset artifacts, analysis jobs, reports, PPT files, embeddings, pgvector state, or database persistence.
- Uploads still store immutable raw CSV artifacts so users can inspect or retry invalid datasets later.
- Validation evidence from 2026-06-17:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 171 tests.

### 6.3 TASK-303 Detail

TASK-303 outputs:

- `backend/app/datasets/cleaning.py` with dependency-free cleaned dataset artifact creation.
- Dataset repository update support for linking cleaned artifact metadata back to `DatasetMetadata`.
- Focused coverage in `backend/tests/test_dataset_cleaning.py`.

TASK-303 implementation boundaries:

- TASK-303 creates cleaned CSV artifacts only for datasets whose TASK-302 validation metadata is valid and whose `analysis_status` is `validated`.
- Cleaned CSV bytes are written through TASK-112 object storage using the cleaned dataset key pattern, separately from immutable raw CSV storage.
- Cleaned artifacts are registered as `cleaned_dataset_csv` Artifact Registry records with source raw artifact IDs and validation-derived cleaning metadata.
- Dataset metadata is updated with `cleaned_artifact_id`, `schema.cleaned_dataset_artifact_id`, `schema.row_count_cleaned`, and cleaning metadata linking the cleaned output to validation metadata.
- Counts data is canonicalized to `time_us,count`; events data is canonicalized to `event_time_us` plus supported optional event metadata.
- TASK-303 does not create validation result artifacts, analysis jobs, SciPy outputs, charts, reports, PPT files, embeddings, pgvector state, FastAPI routes, frontend behavior, or database persistence.
- Validation evidence from 2026-06-17:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 176 tests.

### 6.4 TASK-304 Detail

TASK-304 outputs:

- `backend/app/analysis/` with analysis job metadata, in-memory repository, and execution service.
- Analysis result and diagnostics object key helpers in `backend/app/storage/keys.py`.
- Focused coverage in `backend/tests/test_analysis_job_execution.py`.

TASK-304 implementation boundaries:

- TASK-304 queues `analyze_dataset` jobs only for TASK-303 cleaned datasets whose dataset metadata is still `validated`.
- The analysis execution service claims only queued `analyze_dataset` jobs, updates dataset analysis status through queued, running, ready, and failed states, and uses the existing generic Job System lifecycle for attempt counts, terminal status, output artifact IDs, and structured `JobError` metadata.
- Successful execution persists an `analysis_result_json` artifact with execution metadata, source artifact provenance, cleaned dataset input metadata, and a dataset shape summary.
- Failed execution persists an `analysis_diagnostics_json` artifact and links its artifact ID from the failed job error metadata.
- TASK-304 does not compute histogram data, create histogram chart artifacts, perform exponential fitting, create reports, create PPT files, add embeddings or pgvector state, add frontend behavior, add public API routes, or add database persistence.
- Validation evidence from 2026-06-17:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 178 tests.

### 6.5 TASK-305 Detail

TASK-305 outputs:

- `backend/app/analysis/charts.py` with dependency-free deterministic lifetime histogram data generation and static SVG chart rendering.
- Analysis executor integration in `backend/app/analysis/service.py` that persists a `chart_svg` artifact and links it from the generic job outputs, `AnalysisJobRecord.chart_artifact_ids`, and the `analysis_result_json` payload.
- Focused coverage in `backend/tests/test_analysis_job_execution.py` for successful chart generation, deterministic events-format binning, and histogram failure diagnostics.

TASK-305 implementation boundaries:

- TASK-305 builds histogram data only from TASK-303 cleaned CSV artifacts during TASK-304 analysis job execution.
- Counts-format cleaned datasets preserve the cleaned `count` column and infer positive bin widths from `time_us` rows or an optional `bin_width_us` column.
- Events-format cleaned datasets use fixed deterministic 0.5 us bins unless an analysis parameter provides `histogram_bin_width_us` or `bin_width_us`.
- Static chart output is a stored SVG artifact using the existing analysis chart object-key pattern and Artifact Registry `chart_svg` type.
- Failed histogram or chart generation persists an `analysis_diagnostics_json` artifact through the existing analysis failure path.
- TASK-305 does not implement exponential fitting, uncertainty estimation, reports, PPT files, embeddings, pgvector state, frontend behavior, public API routes, or database persistence.
- Validation evidence from 2026-06-19:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 180 tests.

### 6.6 TASK-306 Detail

TASK-306 outputs:

- `backend/app/analysis/fitting.py` with deterministic exponential decay fitting, covariance, standard-error, confidence-interval, residual, chi-square, reduced chi-square, and fit-quality output generation.
- Analysis executor integration in `backend/app/analysis/service.py` that persists `fit`, `fit_quality`, `residuals`, `normalized_residuals`, `fitted_counts`, and `diagnostic_codes` in the existing `analysis_result_json` artifact.
- Focused coverage in `backend/tests/test_analysis_job_execution.py` for successful fit output on `samples/valid_muon_lifetime_counts.csv` and deterministic fit-failure diagnostics on `samples/sparse_or_poor_fit.csv`.

TASK-306 implementation boundaries:

- TASK-306 fits only the histogram data produced during TASK-304/TASK-305 analysis job execution.
- The default model is exponential decay with a fitted constant background term.
- Fit failures use the existing analysis failure path and persist an `analysis_diagnostics_json` artifact with `error_type="analysis_fit"` and stable error codes such as `INSUFFICIENT_BINS`, `LOW_TOTAL_COUNTS`, `POOR_FIT_QUALITY`, `FIT_DID_NOT_CONVERGE`, and `COVARIANCE_UNAVAILABLE`.
- TASK-306 does not add analysis result API routes, frontend behavior, reports, PPT files, embeddings, pgvector state, or database persistence.
- Validation evidence from 2026-06-19:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 181 tests.

### 6.7 TASK-307 Detail

TASK-307 outputs:

- `backend/app/analysis/results.py` with persisted analysis result retrieval, result/job/artifact metadata serialization, and error codes for invalid IDs, missing metadata, unavailable results, and invalid stored JSON.
- `backend/app/api/v1/analysis.py` with `GET /api/v1/analysis-jobs/{id}/result` route factory and pure response builder for no-install unit testing.
- `backend/app/main.py` optional `analysis_result_service` injection for mounting the analysis result router without changing default app startup behavior.
- `backend/tests/test_analysis_result_api.py` covering persisted JSON loading, chart artifact metadata, not-ready analysis jobs, and invalid ID handling.
- `frontend/features/analysis/` result response types, API request builder, and demo persisted result fixture.
- `frontend/components/AnalysisResultReview.tsx` and `frontend/app/experiments/[id]/analysis/page.tsx` review UI for histogram bins, fit parameters, residuals, confidence interval, fit-quality diagnostics, and chart artifact metadata.
- `frontend/tests/analysis-review.test.mjs` covering result fixture shape, route wiring, and persisted-only display behavior.

TASK-307 implementation boundaries:

- The backend result API reads the stored `analysis_result_json` object through object storage and returns linked Artifact Registry metadata; it does not rerun histogram generation, fitting, uncertainty, residual, or chi-square calculations.
- The frontend review UI displays persisted `analysis_result_json` and `chart_artifacts` fields only; it does not recompute histogram, fit parameters, confidence intervals, residuals, normalized residuals, fitted counts, or fit-quality diagnostics.
- TASK-307 does not implement report generation, PPT generation, embeddings, pgvector, database persistence, artifact download bytes, new analysis computations, or unrelated frontend flows.
- Validation evidence from 2026-06-19:
  - `python -m compileall backend/app` passed.
  - `python -m unittest discover -s backend/tests` passed, 184 tests.
  - `npm.cmd run test` in `frontend/` passed, 6 tests. Direct `npm run test` from PowerShell was blocked by the local `npm.ps1` execution policy before Node tests started.

## 7. Phase 2 - Report and PPT MVP

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-401 | Create MVP report template. | TASK-201, TASK-306. | 1.5 days | FR-012, FR-013, Tech Spec report structure. | `templates/reports/` MVP template and structured content schema. | Template supports all required report sections and references chart artifacts. |
| TASK-402 | Implement report structured content generation. | TASK-206, TASK-306, TASK-401. | 3 days | FR-012, NFR-001, NFR-006. | Report content JSON and report record. | Report content includes experiment context, dataset summary, charts, fit results, uncertainty, error analysis, conclusion, and references. |
| TASK-403 | Implement report document and PDF export. | TASK-402, TASK-112. | 3 days | FR-013, NFR-006. | Editable report file, PDF file, report artifact metadata. | User can download report exports; failed PDF rendering can be retried without rerunning analysis. |
| TASK-404 | Implement report preview UI. | TASK-307, TASK-403. | 2 days | FR-012, FR-013, FR-016. | Report preview route and download actions. | User can preview report metadata and download available formats from the project workspace. |
| TASK-405 | Create MVP PPT template and slide model. | TASK-201, TASK-306. | 1.5 days | FR-014, Tech Spec PPT slide structure. | `templates/ppt/` MVP template and slide model schema. | Slide model supports title, objectives, principles, setup, procedure, analysis, discussion, summary, and references. |
| TASK-406 | Implement PPTX generation. | TASK-206, TASK-306, TASK-405. | 3 days | FR-014, NFR-006. | PPTX artifact, slide model JSON, report record linkage. | User can generate and download editable PPTX courseware tied to experiment, dataset, analysis job, and template version. |
| TASK-407 | Implement generated artifact index. | TASK-403, TASK-406. | 2 days | FR-015, FR-016, NFR-003. | Artifact list, metadata view, download links. | Project detail shows generated reports, PPTs, charts, dataset files, statuses, and timestamps. |

## 8. Phase 2 - MVP Validation

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-501 | Create MVP sample dataset and expected analysis baseline. | TASK-106, TASK-306. | 1 day | FR-009, FR-010, NFR-003. | Sample CSV and expected result notes. | Sample dataset produces stable fit outputs within documented tolerances from TASK-106. |
| TASK-502 | Implement backend unit and integration tests for MVP services. | TASK-103, TASK-403, TASK-406. | 4 days | FR-001 through FR-016, NFR-003, NFR-004. | Backend test suite. | Tests cover auth, projects, uploads, validation, analysis, report, PPT, storage, and error paths. |
| TASK-503 | Implement frontend workflow tests for MVP. | TASK-103, TASK-404, TASK-407. | 3 days | FR-001, FR-002, FR-006, FR-009, FR-012, FR-014, FR-016. | Frontend workflow tests. | Tests cover project creation, design generation, dataset upload, analysis review, report download, and PPT download. |
| TASK-504 | Run MVP end-to-end acceptance validation. | TASK-501, TASK-502, TASK-503. | 2 days | MVP definition, Engineering Plan Phase 2 criteria. | MVP acceptance report. | A muon lifetime project can be completed from prompt to report and PPT exports with traceable artifacts. |

## 9. Phase 3 - Beta Teaching Workflow

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-601 | Implement instructor editing for generated design content. | TASK-504. | 3 days | FR-017, NFR-006. | Editable design content UI and version metadata. | Instructor can edit generated sections and preserve original generated version. |
| TASK-602 | Implement review and approval workflow. | TASK-601. | 3 days | FR-017, NFR-009, NFR-010. | Review statuses, reviewer metadata, audit events. | Materials can move through draft, reviewed, approved, and rejected states. |
| TASK-603 | Improve report and PPT templates for pilot teaching use. | TASK-504, TASK-602. | 3 days | UR-009, FR-012, FR-014. | Updated templates and pilot-ready exports. | Pilot users can produce consistent courseware and reports with fewer manual edits. |
| TASK-604 | Implement interactive Plotly analysis preview. | TASK-307. | 3 days | UR-009, FR-009, FR-011. | Interactive chart preview and fit inspection UI. | User can inspect data and fit visually without changing stored static report artifacts unless analysis is rerun. |
| TASK-605 | Implement rubric checks for generated reports. | TASK-402, TASK-602. | 3 days | UR-009, UR-012, FR-017, FR-020. | Rubric check service and report warnings. | Missing report sections and weak analysis explanations are flagged for instructor review. |
| TASK-606 | Add experiment configuration model for expansion. | TASK-504. | 4 days | FR-018, NFR-008. | Experiment type configuration schema and service changes. | Muon lifetime is represented through reusable configuration rather than hardcoded one-off logic. |
| TASK-607 | Add second experiment pilot. | TASK-606. | 4 days | UR-010, FR-018. | One additional configured experiment and knowledge set. | Additional experiment can generate design content and follow the same project workflow where analysis support is defined. |
| TASK-608 | Add optional ROOT comparison backend. | TASK-306, TASK-606. | 5 days | UR-012, FR-020. | Optional PyROOT analysis path and comparison output. | ROOT support can be enabled for compatible environments and disabled without affecting SciPy analysis. |

## 10. Phase 4 - Production Hardening

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-701 | Implement institution and tenant boundaries. | TASK-504. | 4 days | UR-011, FR-019, NFR-004. | Tenant model, permission checks, admin views. | Users cannot access projects, files, reports, or audit logs outside their authorized tenant. |
| TASK-702 | Implement SSO integration. | TASK-701. | 4 days | UR-011, NFR-004. | SSO configuration and authentication flow. | Supported SSO provider can authenticate users and assign or map roles. |
| TASK-703 | Expand audit logging and admin reporting. | TASK-114, TASK-701. | 3 days | FR-019, NFR-009. | Audit event coverage and admin audit views. | Upload, analysis, generation, download, permission, and admin events are searchable. |
| TASK-704 | Add observability and operational health checks. | TASK-504. | 3 days | NFR-002, NFR-007, NFR-009. | Metrics, logs, health checks, job failure visibility. | Operators can diagnose API errors, storage failures, job failures, and slow workflows. |
| TASK-705 | Implement backup and restore procedure. | TASK-701, TASK-704. | 3 days | NFR-003, NFR-004. | Backup plan, restore test evidence, retention configuration. | Database and object storage artifacts can be restored in a documented test. |
| TASK-706 | Harden deployment documentation and configuration. | TASK-704, TASK-705. | 3 days | NFR-005, Engineering Plan Phase 4. | Deployment guide for local, on-premise, and cloud-compatible environments. | New operator can deploy the platform using documented environment variables and storage settings. |
| TASK-707 | Run production readiness review. | TASK-701 through TASK-706. | 2 days | Engineering Plan Phase 4 acceptance criteria. | Production readiness report. | Security, backups, observability, deployment, tenant isolation, and auditability are reviewed with unresolved risks listed. |

## 11. Phase 5 - Ecosystem Expansion

| Task ID | Description | Prerequisites | Estimated effort | Inputs | Outputs | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-801 | Add additional experiment catalog. | TASK-606, TASK-707. | 5 days | UR-010, FR-018, FR-020. | Configured experiments such as muon velocity, muon flux, Compton scattering, Franck-Hertz, or Michelson interferometer. | At least two additional experiments are available through the reusable experiment model. |
| TASK-802 | Implement LMS export or integration workflow. | TASK-707. | 5 days | UR-012, FR-020. | LMS integration adapter or export package. | Instructors can export course materials in a format accepted by the target LMS workflow. |
| TASK-803 | Implement multi-language courseware workflow. | TASK-603, TASK-707. | 4 days | UR-012, FR-020, NFR-001. | Language-aware templates, terminology controls, translated exports. | Generated courseware preserves scientific terms and references across supported languages. |
| TASK-804 | Design lab device integration ingestion path. | TASK-707. | 4 days | UR-012, FR-020, NFR-003. | Device ingestion design and prototype connector. | Device data enters through validation and storage rules rather than bypassing dataset controls. |
| TASK-805 | Implement advanced rubric-based grading support. | TASK-605, TASK-707. | 5 days | UR-012, FR-020, NFR-010. | Rubric scoring workflow and instructor review UI. | Rubric output is explainable, editable, and never final without instructor review. |
| TASK-806 | Run ecosystem expansion acceptance review. | TASK-801 through TASK-805. | 2 days | Engineering Plan Phase 5 acceptance criteria. | Expansion readiness report. | Additional experiments and integrations are documented, tested, and mapped back to product requirements. |

## 12. Traceability Summary

| PRD Item | Primary Tasks |
| --- | --- |
| FR-001 | TASK-101, TASK-104, TASK-109, TASK-110, TASK-111, TASK-113 |
| FR-002 | TASK-204, TASK-205, TASK-207 |
| FR-003 | TASK-201, TASK-202, TASK-203, TASK-205 |
| FR-004 | TASK-206, TASK-207 |
| FR-005 | TASK-202, TASK-206 |
| FR-006 | TASK-107, TASK-112, TASK-301, TASK-303 |
| FR-007 | TASK-302, TASK-303 |
| FR-008 | TASK-302, TASK-307 |
| FR-009 | TASK-106, TASK-108, TASK-304, TASK-305, TASK-306, TASK-307 |
| FR-010 | TASK-106, TASK-306, TASK-501 |
| FR-011 | TASK-112, TASK-305, TASK-307 |
| FR-012 | TASK-108, TASK-401, TASK-402, TASK-404 |
| FR-013 | TASK-112, TASK-403, TASK-404 |
| FR-014 | TASK-108, TASK-112, TASK-405, TASK-406 |
| FR-015 | TASK-107, TASK-108, TASK-111, TASK-112, TASK-407 |
| FR-016 | TASK-105, TASK-107, TASK-109, TASK-110, TASK-204, TASK-207, TASK-307, TASK-404, TASK-407 |
| FR-017 | TASK-601, TASK-602 |
| FR-018 | TASK-606, TASK-607, TASK-801 |
| FR-019 | TASK-114, TASK-701, TASK-703 |
| FR-020 | TASK-608, TASK-801, TASK-802, TASK-803, TASK-804, TASK-805 |
