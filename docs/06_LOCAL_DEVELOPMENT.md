# Educational Lab Agent - Local Development Profile

## 1. Document Purpose

This document defines TASK-102 local development assumptions, execution boundaries, dependency status, and command conventions for future implementation work.

It does not install software, initialize application stacks, define API schemas, implement database schema, implement frontend UI, or implement analysis logic. Those belong to later tasks in [04_TASKS.md](04_TASKS.md).

## 2. Current Scope

Current project state:

- Documentation exists under `docs\`.
- Structural scaffold directories exist: `frontend\`, `backend\`, `knowledge\`, `templates\reports\`, `templates\ppt\`, and `tests\`.
- No source code exists.
- No dependencies have been installed.
- The project directory is not initialized as a Git repository.

TASK-102 is complete when this local profile exists, uses relative path conventions, covers Windows paths with spaces, distinguishes planned dependencies from later-phase dependencies, and avoids secrets or machine-specific absolute paths.

## 3. Windows Development Assumptions

Primary local development target:

- Operating system: Windows.
- Shell: PowerShell.
- Project root: the current workspace root.
- Path handling: all tools and future code must support paths containing spaces.
- Encoding: UTF-8 should be used for generated docs, logs, schemas, and CSV fixtures unless a test explicitly covers another encoding.

Path rules:

- Use project-relative paths in docs, configs, scripts, and examples.
- Quote paths in PowerShell examples when a path may contain spaces.
- Do not hardcode absolute paths such as a developer-specific drive or home directory in application code.
- Future Python code should use `pathlib.Path`.
- Future Node.js code should use path utilities rather than string-concatenated paths.
- Object storage keys must use normalized object keys, not local filesystem paths.

Example path references:

```powershell
Set-Location "E:\Codex\Project\Educational Lab Agent"
```

Preferred project-relative references:

```text
backend\.venv\
frontend\
knowledge\
templates\reports\
templates\ppt\
tests\
```

## 4. Local Execution Boundaries

### 4.1 Frontend

Planned location:

```text
frontend\
```

Future responsibility:

- Next.js, React, and TypeScript workspace.
- User workspace, project views, upload UI, analysis review UI, report preview, and PPT generation UI.

Current TASK-102 boundary:

- No Node.js project is initialized.
- No `package.json` is created.
- No `npm install` is run.
- No frontend UI code is created.

TASK-109 frontend shell update:

- `frontend/` now contains a minimal Next.js App Router scaffold and package manifest.
- The shell is no-install: no `node_modules`, lock file, or build output is required or expected.
- MVP workspace routes are static placeholders until API, auth, upload, analysis, report, and PPT tasks are implemented.
- `npm run typecheck`, `npm run lint`, `npm run build`, and dev-server startup remain deferred until dependencies are intentionally installed in an approved task.

### 4.2 Backend

Planned location:

```text
backend\
```

Future responsibility:

- FastAPI application.
- API contracts for auth, experiments, datasets, jobs, artifacts, analysis, reports, PPT generation, and knowledge search.
- Artifact Registry and Job System foundations.

Current TASK-102 boundary:

- No Python package is initialized.
- No `.venv` is created.
- No `pip install` is run.
- No FastAPI source code is created.

TASK-110 backend shell update:

- `backend/app/` now contains a minimal API shell and pure-Python tests.
- FastAPI imports are optional so compile and unittest validation pass when dependencies have not been installed.
- `/api/v1/health` is the only route shell contract; business endpoints remain deferred.
- No database, object storage, auth provider, worker, RAG service, analysis service, report renderer, or PPT renderer is required for TASK-110.

### 4.3 Worker

Planned location:

```text
backend\
```

Future responsibility:

- Minimum viable single-node worker process backed by persisted job rows.
- Executes queued jobs for validation, analysis, report export, and PPT export after those modules exist.

Current TASK-102 boundary:

- No worker package or process is created.
- No job execution code is created.
- Worker conventions are documented only.

### 4.4 Database

Planned MVP dependency:

- PostgreSQL.
- pgvector extension for MVP RAG support.

Local execution boundary:

- PostgreSQL is a planned external service for later setup.
- This task does not install PostgreSQL.
- This task does not create database schema or migrations.
- Future local configuration must reference database connection settings through environment variables.

TASK-111 database schema update:

- `backend/app/db/migrations/001_initial_schema.sql` defines a reviewable PostgreSQL baseline.
- TASK-111 does not start PostgreSQL, connect to a database, install pgvector, or run migrations.
- Static unittest checks validate the SQL file until a later task introduces a migration runner and local database profile.

### 4.5 Object Storage

Planned MVP dependency:

- MinIO for local or on-premise S3-compatible object storage.

Local execution boundary:

- MinIO is a planned external service for later setup.
- This task does not install MinIO.
- This task does not create buckets.
- Future local configuration must reference endpoint, bucket, access key, and secret key through environment variables.

TASK-112 object storage update:

- `backend/app/storage/` now defines a provider-neutral object storage interface and strict object key validation.
- `LocalObjectStorageProvider` is available for unit tests and local development only.
- Local storage roots must be supplied by the caller and must not be hardcoded to a developer-specific absolute path.
- The local provider stores bytes under the supplied root, creates parent directories, records lightweight sidecar metadata, and rejects keys that resolve outside the root.
- MinIO, S3-compatible adapters, bucket setup, signed URLs, and API download behavior remain deferred to later approved tasks.

## 5. Dependency Status

### 5.1 Planned MVP Dependencies

These dependencies are part of the current MVP technical direction, but they are not installed or initialized by TASK-102:

| Area | Planned Dependency | Status |
| --- | --- | --- |
| Frontend | Node.js, Next.js, React, TypeScript | Planned for frontend implementation tasks. |
| Backend API | Python, FastAPI, Uvicorn or equivalent ASGI server | Planned for backend implementation tasks. |
| Database | PostgreSQL | Planned for schema and persistence tasks. |
| Vector Search | pgvector | Planned for RAG persistence after database setup. |
| Object Storage | MinIO | Planned for local object storage setup. |
| Data Parsing | pandas | Planned for deterministic analysis service implementation. |
| Computation | SciPy | Planned as the only authoritative CSV numerical computation source. |
| Charting | Matplotlib | Planned for static report/PPT chart artifacts. |
| Report DOCX | docxtpl, python-docx | Final MVP technology decision, planned for report generation tasks. |
| Report PDF | WeasyPrint | Final MVP technology decision, planned for report generation tasks. |
| PPTX | python-pptx | Final MVP technology decision, planned for PPT generation tasks. |

### 5.2 Later-Phase Dependencies

These are not required for early Phase 1 foundation work:

| Area | Later Dependency | Target |
| --- | --- | --- |
| Vector Search Scale | Qdrant | Post-MVP scale decision. |
| Workflow Orchestration | LangGraph | Only if CrewAI and service-level orchestration are insufficient. |
| Physics File Format | PyROOT | Phase 3 or later. |
| Interactive Charts | Plotly | Phase 3 beta teaching workflow. |
| Institution Auth | SSO providers | Phase 4 production hardening. |
| LMS | LMS-specific APIs or export adapters | Phase 5 ecosystem expansion. |

## 6. Configuration Conventions

Future local configuration files should use these names:

```text
.env.example
.env.local
backend\.env.example
backend\.env.local
frontend\.env.example
frontend\.env.local
```

Rules:

- `.env.example` files may be committed and must contain placeholder values only.
- `.env.local` files are developer-local and must not be committed.
- Secrets must never appear in docs, source files, tests, or committed examples.
- Configuration values must not contain machine-specific absolute paths unless explicitly marked as local-only.
- Local-only file paths must be derived from project-relative paths where possible.

Expected future environment variable groups:

```text
APP_ENV
APP_BASE_URL
BACKEND_PORT
FRONTEND_PORT
DATABASE_URL
OBJECT_STORAGE_ENDPOINT
OBJECT_STORAGE_BUCKET
OBJECT_STORAGE_ACCESS_KEY
OBJECT_STORAGE_SECRET_KEY
RAG_EMBEDDING_PROVIDER
REPORT_TEMPLATE_DIR
PPT_TEMPLATE_DIR
ARTIFACT_STORAGE_PREFIX
```

## 7. Command Conventions

Commands in future documentation should be PowerShell-first and run from the project root unless stated otherwise.

Backend virtual environment convention:

```text
backend\.venv\
```

Future backend command examples should follow this shape:

```powershell
Set-Location "E:\Codex\Project\Educational Lab Agent"
.\backend\.venv\Scripts\python.exe --version
```

Frontend project convention:

```text
frontend\
```

Future frontend command examples should follow this shape:

```powershell
Set-Location "E:\Codex\Project\Educational Lab Agent\frontend"
npm --version
```

TASK-102 does not run or require these commands. They are naming and location conventions for future tasks.

## 8. Planned Local Ports

These are conventions for later tasks and may be revised before implementation:

| Component | Planned Local Port |
| --- | --- |
| Frontend dev server | 3000 |
| Backend API | 8000 |
| Worker | No HTTP port required for MVP. |
| PostgreSQL | 5432 |
| MinIO API | 9000 |
| MinIO Console | 9001 |

## 9. Scaffold Placeholder Policy

Structural placeholder files are allowed only to make empty directories trackable later.

Allowed placeholder:

```text
.gitkeep
```

Rules:

- Placeholders must not contain business logic.
- Placeholders must not define package metadata.
- Placeholders must not configure tools.
- Placeholders must not create executable behavior.
- Placeholder files may be replaced by real implementation files in later tasks.

## 10. Out-of-Scope for TASK-102

The following are explicitly out of scope:

- Git initialization.
- `npm install`.
- `pip install`.
- Creating `package.json`, `pyproject.toml`, migrations, app modules, or source files.
- API implementation.
- Database schema implementation.
- Frontend UI implementation.
- Worker implementation.
- CSV analysis implementation.
- Report or PPT rendering implementation.

## 11. Completion Status

TASK-102 is complete when this document exists and scaffold placeholders have been added according to the placeholder policy.
