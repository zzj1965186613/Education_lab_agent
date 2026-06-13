# Educational Lab Agent - Phase 1 Quality Gates

## 1. Document Purpose

This document defines Phase 1 quality gates for the Educational Lab Agent project. It converts the preliminary TASK-102 gate notes into explicit pass/fail expectations for future backend, frontend, deterministic analysis, artifact, job, export, and documentation work.

TASK-103 is documentation-only. It does not install test tools, create package manifests, add CI workflows, or implement application logic. Tool introduction timing is defined in [08_TEST_STRATEGY.md](08_TEST_STRATEGY.md).

## 2. Gate Operating Rules

- Use project-relative paths in documentation, such as `backend/`, `frontend/`, `tests/`, and `docs/`.
- PowerShell command examples may use backslashes when they are Windows-specific.
- A gate is "not applicable" until the task that creates the relevant workspace, manifest, API schema, or implementation exists.
- Once a gate becomes applicable, a failed gate blocks merge or handoff unless a documented waiver is approved.
- Waivers must include owner, reason, affected gate ID, expiration condition, and follow-up task.
- Security, permission bypass, missing artifact provenance, and numerical computation outside the SciPy-backed analysis layer are not waivable for MVP code.

## 3. Phase 1 Gate Summary

| Gate ID | Area | Applies when | Blocking condition |
| --- | --- | --- | --- |
| GATE-DOC-01 | Documentation traceability | Every Phase 1 task | Required docs disagree on scope, dependency timing, task order, or generated output contracts. |
| GATE-SCAF-01 | Scaffold integrity | TASK-101 through TASK-106 | Business logic, package manifests, dependency lock files, or generated artifacts are introduced before the approved implementation task. |
| GATE-BE-01 | Backend tests | Backend package and test dependencies are intentionally added | pytest fails, tests require undeclared external services, or core service behavior lacks coverage. |
| GATE-BE-02 | Backend typing | Backend Python package exists | mypy or equivalent type checking reports unapproved errors in application modules. |
| GATE-BE-03 | Backend linting | Backend lint configuration exists | ruff or equivalent linting reports unapproved errors. |
| GATE-BE-04 | API contracts | TASK-105 schemas exist and backend routes are implemented | Route behavior, OpenAPI output, request/response schemas, auth rules, RBAC mappings, error shape, idempotency, pagination, upload, download, or job response behavior diverges from [10_API_CONTRACTS.md](10_API_CONTRACTS.md). |
| GATE-RBAC-01 | MVP RBAC policy | TASK-104 is complete and permission-related implementation begins | Endpoint, worker, artifact, or UI behavior diverges from [09_RBAC_PERMISSION_MATRIX.md](09_RBAC_PERMISSION_MATRIX.md). |
| GATE-FE-01 | Frontend type checks | Frontend package exists | TypeScript type checking fails. |
| GATE-FE-02 | Frontend linting | Frontend lint configuration exists | Linting reports unapproved errors. |
| GATE-FE-03 | Frontend component/workflow tests | UI workflow components exist | User-visible workflow states lack tests or tests fail. |
| GATE-FE-04 | Playwright smoke tests | Frontend shell and backend/API stubs exist | MVP route smoke path fails or user-visible critical state is unreachable. |
| GATE-AN-01 | Deterministic analysis fixtures | TASK-106 is complete and analysis exists | Numeric results exceed documented tolerances or use non-approved computation sources. |
| GATE-ART-01 | Artifact provenance | Artifact Registry foundation exists | Generated outputs lack artifact records, source artifact IDs, checksums where required, or job linkage. |
| GATE-JOB-01 | Job lifecycle | Job System foundation exists | Long-running workflow state transitions are invalid, untraceable, or missing failure metadata. |
| GATE-EXP-01 | Report/PPT export provenance | Export implementation exists | Report/PPT outputs recompute numeric values or are not registered as artifacts. |

## 4. Backend Quality Gates

Backend gates become enforceable only after backend tooling is intentionally introduced in an approved implementation task. TASK-103 defines the standard; it does not create `pyproject.toml`, test files, or a virtual environment.

TASK-110 adds a minimal backend shell without installing dependencies. Until backend dependencies are formally declared and installed, the enforceable shell checks are `python -m compileall backend/app` and `python -m unittest discover -s backend/tests`. FastAPI-specific checks are conditional on FastAPI already being present in the active Python environment.

### 4.1 pytest Strategy

Planned execution convention:

```powershell
backend\.venv\Scripts\python.exe -m pytest tests\backend
```

Required test organization once backend code exists:

- `tests/backend/unit/` for pure service behavior.
- `tests/backend/api/` for FastAPI request/response behavior.
- `tests/backend/integration/` for database, job, storage, and artifact boundary tests using local test doubles or approved local services.
- `samples/` for TASK-106 planning fixtures; future automated tests may mirror or reference them from `tests/fixtures/`.

Required MVP backend coverage:

- Artifact Registry metadata creation, status transitions, source artifact linkage, checksum handling, and storage URI rules.
- Job System creation, claiming, success, failure, cancellation, idempotency, and output artifact linkage.
- RBAC checks for protected project, dataset, job, artifact, report, and PPT resources.
- API contract behavior for request validation, response shape, error shape, pagination where applicable, and auth requirements.
- Deterministic CSV validation and analysis service behavior after TASK-106 and analysis implementation tasks are complete.
- Report and PPT generation services proving that numeric values are read from analysis artifacts instead of recomputed.

Failure criteria:

- Any required pytest test fails.
- Tests depend on live external network calls.
- Tests require machine-specific absolute paths.
- Tests pass while violating Tech Spec computation or artifact provenance boundaries.

### 4.2 Type Checking Strategy

Planned execution convention:

```powershell
backend\.venv\Scripts\python.exe -m mypy backend
```

Expected typing rules once backend code exists:

- Application services, schema models, and tool boundaries use explicit types.
- Public service functions and API handlers do not use untyped parameters or untyped returns.
- Any ignored type error must include a local justification and follow-up task if it affects MVP behavior.
- Generated or third-party code may be excluded only through documented configuration.

Failure criteria:

- Type checking reports unapproved errors in application modules.
- Public backend contracts rely on untyped dictionaries where a documented schema exists.
- Tool-call payloads or artifact schemas diverge from Tech Spec Section 14.

### 4.3 Linting Strategy

Planned execution convention:

```powershell
backend\.venv\Scripts\python.exe -m ruff check backend tests\backend
backend\.venv\Scripts\python.exe -m ruff format --check backend tests\backend
```

Expected linting rules once backend code exists:

- Import ordering, unused code, unreachable code, broad exception handling, and unsafe mutable defaults are blocked.
- Formatting is deterministic and enforced through the same toolchain selected for the backend workspace.
- Test code follows the same import and readability rules as application code, with documented exceptions for fixtures.

Failure criteria:

- Linting reports unapproved errors.
- Formatting check fails.
- New code suppresses lint rules without a local justification.

### 4.4 API Contract Validation

API contract validation depends on TASK-105. No API implementation should begin until [10_API_CONTRACTS.md](10_API_CONTRACTS.md) documents MVP request/response schemas.

Required contract checks once routes exist:

- Each MVP endpoint maps to a documented request body, response body, error body, auth requirement, and permission expectation.
- OpenAPI output matches the documented schemas.
- Example payloads in the schema document are valid against the implemented schema.
- API tests cover success, validation failure, unauthorized, forbidden, not found, and job/artifact state conflict paths where applicable.
- Long-running operations return job IDs and never return unregistered generated files.
- List endpoints follow the documented pagination envelope.
- State-changing create, upload, generate, analyze, and export endpoints enforce documented idempotency behavior.
- Multipart upload endpoints enforce documented file type, size, metadata, and media-type errors.
- Download endpoints follow documented Artifact Registry authorization and file or signed URL response behavior.
- Job polling endpoints expose only the documented states and fields.

Failure criteria:

- An implemented endpoint has no documented schema.
- A documented schema cannot be validated against implemented responses.
- Auth or RBAC behavior differs from TASK-104.
- Endpoint behavior differs from [10_API_CONTRACTS.md](10_API_CONTRACTS.md).
- Error responses leak stack traces, local paths, secrets, or implementation-only diagnostics.

### 4.5 MVP RBAC Policy Gate

RBAC validation depends on TASK-104. No authentication, API, artifact download, or job execution implementation should begin until [09_RBAC_PERMISSION_MATRIX.md](09_RBAC_PERMISSION_MATRIX.md) exists.

Required RBAC checks once permission-related code exists:

- Every protected endpoint maps to a resource type and operation from the RBAC matrix.
- Only `instructor` and `teaching_assistant` are active MVP roles.
- `student` and reserved future roles are denied unless a later task explicitly activates them.
- Project access is evaluated through project owner or project participant relationship.
- Artifact downloads are authorized through Artifact Registry metadata before object storage is resolved.
- Job creation stores `requested_by`, `experiment_id`, and scoped input artifact IDs.
- Workers and agents execute only authorized jobs and cannot access resources outside job scope.
- Permission-sensitive operations create operational event records when event logging exists.

Failure criteria:

- An endpoint, worker, or agent action has no RBAC matrix mapping.
- A deferred or reserved role can access MVP resources.
- A user can access a project, artifact, job, dataset, report, or audit event without owner or participant access.
- A download endpoint resolves a storage URI before authorization succeeds.
- A system actor can create, update, or download resources outside its authorized job scope.

## 5. Frontend Quality Gates

Frontend gates become enforceable only after frontend tooling is intentionally introduced in an approved implementation task. TASK-103 does not create a Node project, package manifest, or test files.

TASK-109 adds a no-install frontend workspace shell. Until dependencies are installed in an approved task, the enforceable frontend check is package manifest parsing with Node when available. Typecheck, lint, build, and Playwright checks are skipped when `frontend/node_modules/` is absent.

### 5.1 TypeScript Checking Strategy

Planned execution convention:

```powershell
Set-Location frontend
npm run typecheck
```

Required expectations once frontend code exists:

- UI data models use types generated from, or manually aligned with, the approved API schemas.
- Components do not use `any` for API payloads, artifact metadata, job states, or analysis result values unless explicitly justified.
- Frontend code never computes CSV-derived numerical results; it displays API and artifact values only.

Failure criteria:

- TypeScript checking fails.
- Frontend types drift from API schemas.
- Client code performs deterministic analysis, fitting, uncertainty estimation, or report/PPT numerical recomputation.

### 5.2 Linting Strategy

Planned execution convention:

```powershell
Set-Location frontend
npm run lint
```

Required expectations once frontend code exists:

- Hooks, accessibility, unused imports, unsafe async handling, and stale dependency arrays are linted.
- Components use project-relative imports according to the future frontend workspace convention.
- Lint waivers require local justification.

Failure criteria:

- Linting reports unapproved errors.
- A user workflow has inaccessible controls or invalid form labeling.
- Code introduces machine-specific paths or hardcoded local service URLs.

### 5.3 Component and Workflow Testing Strategy

Planned execution convention:

```powershell
Set-Location frontend
npm run test
```

Required MVP workflow coverage once UI components exist:

- Project workspace route availability.
- Dataset upload states: idle, selected file, validation pending, validation failed, and validation passed.
- Job polling states: queued, running, succeeded, failed, and canceled where exposed.
- Artifact list states: empty, available, failed, and download action visible when permitted.
- Report and PPT generation states: request submitted, job active, artifact available, and failure message.
- RBAC-visible UI behavior: unavailable actions are hidden or disabled according to TASK-104.

Failure criteria:

- Component tests fail.
- A documented user workflow state lacks test coverage.
- UI displays analysis values not present in API responses or artifact metadata.

### 5.4 Playwright Smoke Testing Strategy

Planned execution convention:

```powershell
Set-Location frontend
npm run smoke:e2e
```

Required MVP smoke path once app shell and API stubs exist:

- Application shell loads.
- User can reach the project workspace entry point.
- Dataset upload placeholder or workflow page is reachable.
- Job status page or panel can display a synthetic queued/running/succeeded state.
- Artifact index can display synthetic report, PPT, chart, raw dataset, and cleaned dataset records.
- Permission-denied and not-found states show user-readable messages.

Failure criteria:

- Smoke path cannot complete.
- A critical route renders blank content.
- User-facing error states expose stack traces, local filesystem paths, or secrets.

## 6. Deterministic Analysis Layer Gates

The deterministic analysis layer is the highest-risk MVP area. The Agent, frontend, report generator, and PPT generator must not perform numerical computation. They may only call approved tools and display or render stored outputs.

### 6.1 Sample Fixtures

TASK-106 defines fixture specifications before analysis implementation in [11_SAMPLE_DATA_AND_FIT_BASELINE.md](11_SAMPLE_DATA_AND_FIT_BASELINE.md). Sample files live under `samples/`.

Required fixture classes:

- Valid counts-format teaching dataset with expected lifetime range.
- Valid events-format teaching dataset requiring deterministic histogram binning.
- Valid boundary dataset for explicit unit conversion.
- Valid sparse or poor-fit dataset with expected warning or failure behavior.
- Invalid missing-column dataset.
- Invalid malformed numeric dataset.
- Invalid delimiter or encoding case when such fixtures are added.
- Dataset that should fail fitting and produce diagnostics rather than a numeric result.

Fixture metadata must include:

- Fixture ID and version.
- Source description.
- Required columns and units.
- Expected validation outcome.
- Expected fit outcome or expected failure reason.
- Accepted absolute and relative tolerance bands.
- Input artifact checksum once fixture files exist.

### 6.2 Numeric Tolerance Rules

Numeric acceptance rules must be documented in TASK-106 before implementation:

- Use both absolute and relative tolerance when comparing floating-point outputs.
- Tolerances are field-specific; lifetime, uncertainty, chi-square, covariance, residual summaries, and histogram bins are not allowed to share a single generic tolerance.
- Random or sampled behavior must use fixed seeds or be removed from MVP analysis.
- Snapshot tests are insufficient for numeric correctness unless paired with explicit tolerance checks.
- Dependency version changes that alter expected numeric output require fixture version updates and review notes.
- Numeric targets in [11_SAMPLE_DATA_AND_FIT_BASELINE.md](11_SAMPLE_DATA_AND_FIT_BASELINE.md) are future acceptance targets until validated by the SciPy-backed Analysis Service.

Failure criteria:

- Any required numeric field exceeds its documented tolerance.
- Expected failure fixtures produce successful fit artifacts.
- Successful fixtures omit required diagnostics, units, or fit-quality metadata.
- Analysis tests treat manually designed targets as already validated SciPy results without a recorded validation update.

### 6.3 SciPy-Only Computation Boundary

The authoritative computation source for MVP CSV analysis is the SciPy-backed Analysis Service defined in the Tech Spec. The Agent and UI layers are orchestration and presentation layers only.

Failure criteria:

- Agent prompts, frontend code, report generation, or PPT generation compute lifetime, uncertainty, covariance, chi-square, residuals, or histogram values.
- A non-approved numerical library or LLM-derived value becomes the authoritative result.
- Report or PPT output contains a numerical result that cannot be traced to an analysis result artifact.

### 6.4 Artifact Provenance Testing

Analysis tests must verify artifact provenance once Artifact Registry and Job System foundations exist:

- Raw dataset artifact ID is linked to validation output.
- Cleaned dataset artifact ID is linked to analysis input.
- Analysis result JSON artifact ID is linked to analysis job output.
- Chart artifact IDs are linked to the analysis result and source job.
- Report and PPT artifacts reference analysis result artifact IDs rather than recomputing values.
- Checksums are present for file artifacts and stable across repeated reads.

Failure criteria:

- Generated output lacks an artifact record.
- Artifact source IDs are missing, invalid, or inconsistent.
- Job success is recorded before required output artifacts exist.

## 7. Artifact, Job, Report, and PPT Gates

These gates enforce Tech Spec Sections 8, 9, 12, 13, and 14.

Artifact Registry gate:

- Every generated file or structured generated output must have an artifact record.
- Artifact records must include type, status, owner, source job where applicable, storage URI where applicable, checksum where applicable, and source artifact IDs.
- Modules pass artifact IDs and storage abstractions, not direct local filesystem paths.

Job System gate:

- Long-running workflows return job IDs.
- Jobs use explicit lifecycle states.
- Jobs record failure metadata that is safe for user display or safe for operator display as appropriate.
- Jobs are not marked succeeded until final output artifact records are available.

Report gate:

- Report content JSON is generated before DOCX or PDF export.
- DOCX and PDF exports are separate artifact records.
- Report generation uses values from `analysis_result_json` artifacts without recomputing numbers.

PPT gate:

- Slide model JSON is generated before PPTX export.
- PPTX exports are separate artifact records.
- Slide-visible numerical values come from analysis result artifacts.

## 8. Documentation and Traceability Gates

Documentation gates apply to every Phase 1 task.

Required checks:

- [01_PRD.md](01_PRD.md) remains the product source of truth and is not edited by Phase 1 preparation tasks unless product scope changes are explicitly approved.
- [02_TECH_SPEC.md](02_TECH_SPEC.md) remains the technical source of truth for Artifact Registry, Job System, deterministic computation, generated output schemas, and renderer decisions.
- [03_ENGINEERING_PLAN.md](03_ENGINEERING_PLAN.md) remains aligned with the narrowed Phase 1 sequence recommended by the Architecture Review.
- [04_TASKS.md](04_TASKS.md) contains explicit prerequisites, inputs, outputs, and acceptance criteria for Phase 1 tasks.
- [10_API_CONTRACTS.md](10_API_CONTRACTS.md) remains the source of truth for endpoint-level request, response, error, idempotency, upload, download, job, audit, and RBAC behavior after TASK-105.
- [09_RBAC_PERMISSION_MATRIX.md](09_RBAC_PERMISSION_MATRIX.md) remains the source of truth for MVP permission decisions after TASK-104.
- [05_ARCHITECTURE_REVIEW.md](05_ARCHITECTURE_REVIEW.md) remains reflected in Phase 1 priorities: test strategy, RBAC, API schemas, sample data, Artifact Registry, and Job System before feature work.
- [06_LOCAL_DEVELOPMENT.md](06_LOCAL_DEVELOPMENT.md) remains aligned with no-install and Windows path assumptions.
- [08_TEST_STRATEGY.md](08_TEST_STRATEGY.md) remains aligned with this quality gate document and does not introduce implementation work.

Manual validation commands allowed during documentation tasks:

```powershell
rg -n "TO[D]O|TB[D]|FIX[M]E" docs
rg -n "TASK-103|TASK-104|TASK-105|pytest|mypy|ruff|Playwright|SciPy|RBAC|API contract|artifact provenance|traceability" docs
git status --short
```

Failure criteria:

- A Phase 1 task changes scope without updating affected docs.
- TASK IDs, prerequisites, or acceptance criteria conflict between the Engineering Plan and Task Backlog.
- Documentation references installed tools, package manifests, or implementation files that do not exist yet without labeling them as planned.
- New docs use machine-specific absolute paths for project behavior.

## 9. Phase 1 Documentation-Only Checklist

TASK-103 is complete when:

- [x] This document defines backend pytest, type checking, linting, and API contract gates.
- [x] This document defines frontend TypeScript, linting, component/workflow, and Playwright smoke gates.
- [x] This document defines deterministic analysis fixture, tolerance, SciPy-only, and artifact provenance gates.
- [x] This document defines documentation traceability checks.
- [x] [04_TASKS.md](04_TASKS.md) explicitly lists TASK-103 inputs, outputs, and acceptance criteria.
- [x] [08_TEST_STRATEGY.md](08_TEST_STRATEGY.md) defines test tool introduction timing and MVP versus deferred tests.
- [x] No dependencies are installed.
- [x] No package manifests or lock files are created.
- [x] No backend, frontend, worker, database, RAG, analysis, report, or PPT implementation logic is created.
