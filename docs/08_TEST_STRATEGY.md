# Educational Lab Agent - Phase 1 Test Strategy

## 1. Document Purpose

This document defines the Phase 1 test strategy for future implementation. It complements [07_QUALITY_GATES.md](07_QUALITY_GATES.md), which defines pass/fail gates.

TASK-103 is strategy-only. It does not install dependencies, create package manifests, write tests, configure CI, or implement frontend/backend functionality.

## 2. Current Phase 1 Scope

Phase 1 test preparation is limited to:

- Selecting quality gate categories.
- Defining when test tools should be introduced.
- Defining MVP-required versus deferred test coverage.
- Defining deterministic analysis fixture and tolerance expectations.
- Defining documentation traceability checks.

Phase 1 test preparation does not include:

- Running `npm install`, `pip install`, or dependency manager equivalents.
- Creating `package.json`, lock files, `pyproject.toml`, pytest config, mypy config, ruff config, Playwright config, or frontend test runner config.
- Creating API logic, database models, UI, workers, RAG pipelines, analysis logic, report generation logic, PPT generation logic, or test implementation files.

## 3. Tool Introduction Timing

| Tool or gate | Introduce when | Purpose | Notes |
| --- | --- | --- | --- |
| pytest | After the backend package and approved dependency manifest are created by a future backend setup task | Backend unit, API, and integration tests | TASK-103 defines strategy only. |
| ruff | With the backend Python project configuration | Backend linting and formatting checks | Rules must be documented with the backend setup task. |
| mypy | With the backend Python project configuration | Backend static type checking | Strictness may increase by phase, but MVP schema and service boundaries must be typed. |
| Frontend test runner | With the frontend workspace shell | Component and workflow tests | Candidate stack can be selected during TASK-109; scripts must hide tool-specific commands behind `npm run test`. |
| TypeScript checking | With the frontend workspace shell | Compile-time UI and API type safety | Must be available before frontend workflow code expands. |
| Frontend linting | With the frontend workspace shell | UI code quality and accessibility basics | Must run through `npm run lint`. |
| Playwright | After the frontend shell and API stubs or backend shell exist | Browser smoke tests for critical routes and workflow states | Full workflow tests come later with MVP implementation. |
| API contract validation | After TASK-105 schemas exist and backend routes begin | Validate request, response, error, auth, and permission behavior | Must be in place before endpoint behavior is considered complete. |
| Deterministic analysis fixtures | TASK-106 | Define sample CSV cases and numeric tolerances | Initial fixture files live under `samples/`; automated tests may mirror or reference them later. |

## 4. MVP Test Coverage

The MVP test suite should cover the narrow muon lifetime workflow and the system foundations that protect correctness.

Backend MVP tests:

- Auth and MVP RBAC behavior from TASK-104.
- Positive and negative permission checks for every active role, resource, and operation in `docs/09_RBAC_PERMISSION_MATRIX.md`.
- Denial checks proving `student` and reserved future roles cannot access MVP resources until explicitly activated.
- Artifact download authorization checks that validate project access before object storage is resolved.
- System actor checks proving agents and workers execute only authorized jobs within job scope.
- Project workspace CRUD behavior for the MVP experiment workflow.
- API schema validation from TASK-105.
- API contract tests for every endpoint in `docs/10_API_CONTRACTS.md`, including request schema, response schema, error schema, HTTP status, idempotency, pagination, upload, download, job polling, audit expectation, and RBAC mapping behavior.
- Artifact Registry behavior from TASK-107.
- Job System lifecycle behavior from TASK-108.
- Object storage abstraction behavior from TASK-112.
- CSV upload, validation, cleaning, and diagnostics.
- Deterministic analysis outputs using TASK-106 fixtures and tolerance rules.
- Report content generation and DOCX/PDF export provenance.
- PPT slide model and PPTX export provenance.

Frontend MVP tests:

- Application shell and workspace navigation.
- Project creation and reopening workflow states.
- Dataset upload and validation feedback states.
- Analysis job status and result review states.
- Report preview/download states.
- PPT generation/download states.
- Artifact index states.
- Permission-aware visibility and disabled actions.
- Permission-denied and not-found states for inaccessible projects, jobs, reports, and artifacts.

Deterministic analysis MVP tests:

- Valid dataset produces expected lifetime, uncertainty, fit-quality, chart, and diagnostics values within documented tolerance.
- Noisy and sparse datasets produce warnings or wider tolerances as defined in TASK-106.
- Invalid datasets fail validation or fitting with user-readable diagnostics.
- Generated analysis artifacts include provenance metadata and source artifact IDs.
- Report and PPT outputs render stored analysis values without recomputation.

Documentation MVP checks:

- PRD, Tech Spec, Engineering Plan, Tasks, Architecture Review, Local Development, Quality Gates, and Test Strategy agree on Phase 1 scope.
- Phase 1 task prerequisites remain ordered so RBAC, API schemas, sample data, Artifact Registry, and Job System definitions precede implementation.
- Documentation references future tools as planned until the corresponding workspace and manifest exist.
- RBAC matrix decisions remain aligned with Tech Spec authorization rules, API schema requirements, quality gates, and future test expectations.
- API contracts remain aligned with Tech Spec module boundaries, RBAC mappings, Artifact Registry rules, Job System rules, and generated output schemas.

API contract MVP tests:

- Every route implemented in the backend has a matching entry in `docs/10_API_CONTRACTS.md`.
- Every documented endpoint has at least one success contract test and at least one relevant error contract test.
- Common error responses include `error_code`, `user_message`, `developer_message`, `request_id`, and `details`.
- Paginated endpoints return the documented pagination metadata.
- Idempotent endpoints enforce `Idempotency-Key` behavior for replay and conflict cases.
- Upload endpoints validate media type, extension, size, and metadata errors.
- Download endpoints do not resolve storage before authorization succeeds.
- Job polling endpoints expose only documented states: `queued`, `running`, `succeeded`, `failed`, and `canceled`.

## 5. Deferred Test Coverage

The following test categories are intentionally deferred beyond the MVP foundation unless risk changes:

- Production load and soak testing.
- Large browser matrix testing beyond the selected MVP smoke target.
- Visual regression testing for polished teaching-material previews.
- SSO and institutional tenant boundary testing.
- LMS export and integration testing.
- Device ingestion testing.
- Optional ROOT comparison backend testing.
- Multi-experiment regression suites.
- Advanced observability, backup, restore, and disaster recovery drills.
- Full accessibility certification beyond basic lint and workflow checks.

## 6. Deterministic Analysis Test Data Strategy

TASK-106 owns the sample CSV dataset specification and initial fixture files under `samples/`. TASK-501 later validates the fixtures against the implemented SciPy-backed Analysis Service and may lock revised expected result notes when real deterministic outputs exist.

Required fixture design rules:

- Every fixture has an ID, version, description, expected validation result, expected analysis result or failure reason, and tolerance policy.
- Fixture paths are project-relative.
- Expected numeric results are expressed with units and explicit tolerance.
- Numeric targets created before the SciPy implementation are future acceptance targets, not already validated results.
- Dependency versions that affect numeric results require fixture metadata updates.
- Fixture changes require review because they define scientific acceptance criteria.

Required TASK-106 fixture coverage:

- Counts-format valid data.
- Events-format valid data requiring deterministic histogram binning.
- Unit-conversion boundary data.
- Missing required column failure.
- Malformed numeric row failure.
- Sparse or poor-fit diagnostic path.

## 7. Tool-Agnostic Script Contract

Future package manifests should expose stable script names so AI Coding Agents do not need to know tool internals:

Backend command contract:

- `test`: run backend tests.
- `lint`: run backend linting.
- `typecheck`: run backend type checking.
- `quality`: run backend linting, type checking, and tests.

Frontend command contract:

- `typecheck`: run TypeScript checking.
- `lint`: run frontend linting.
- `test`: run component and workflow tests.
- `smoke:e2e`: run Playwright smoke tests.
- `quality`: run frontend type checking, linting, component tests, and smoke tests where applicable.

These commands are planned conventions only. TASK-103 does not create manifests or scripts.

## 8. Adoption Sequence

1. TASK-103 defines gates and strategy.
2. TASK-104 defines MVP RBAC so auth and permission tests have expected behavior.
3. TASK-105 defines API schemas so contract tests have expected behavior.
4. TASK-106 defines CSV fixtures and tolerance rules so analysis tests have expected behavior.
5. TASK-107 and TASK-108 implement Artifact Registry and Job System foundations with focused backend tests.
6. TASK-109 and TASK-110 introduce frontend and backend shells with approved tooling.
7. TASK-501 through TASK-504 validate the MVP workflow end to end.

## 9. TASK-103 Completion Check

TASK-103 is complete when:

- [x] [07_QUALITY_GATES.md](07_QUALITY_GATES.md) contains explicit pass/fail gates for backend, frontend, deterministic analysis, artifact/job/export provenance, and documentation traceability.
- [x] [04_TASKS.md](04_TASKS.md) explicitly identifies TASK-103 inputs, outputs, and acceptance criteria.
- [x] This document states that Phase 1 is test strategy only and no dependencies are installed.
- [x] This document defines when pytest, ruff, mypy, Playwright, and the frontend test runner are introduced.
- [x] This document separates MVP-required tests from deferred tests.
- [x] No source code, package manifests, lock files, test implementation files, or dependency installations are added.
