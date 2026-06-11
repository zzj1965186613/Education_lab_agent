# Educational Lab Agent - Preliminary Quality Gates

## 1. Document Purpose

This document defines preliminary quality gate conventions for early Phase 1 planning. It supports TASK-102 and prepares TASK-103, but it does not implement tests, install tools, create CI workflows, or initialize application stacks.

Detailed test framework implementation remains part of TASK-103 and later implementation tasks.

## 2. Gate Philosophy

Quality gates should protect the project from scope creep while implementation is still immature.

Early gates prioritize:

- Documentation consistency.
- Windows path safety.
- No accidental business logic during preparation tasks.
- Schema clarity before endpoint implementation.
- Deterministic computation boundaries.
- Artifact and job traceability.

## 3. Preparation Gates

These gates apply before full MVP implementation begins:

| Gate | Purpose | Current Enforcement |
| --- | --- | --- |
| Documentation source-of-truth gate | PRD, tech spec, engineering plan, tasks, and architecture review remain aligned. | Manual review. |
| Scaffold integrity gate | Scaffold directories contain only structural placeholders before implementation starts. | Manual filesystem check. |
| No-install gate | Preparation tasks do not install software or create dependency lock files. | Manual command discipline and file review. |
| No-business-logic gate | Preparation tasks do not add API logic, UI logic, DB schema, analysis code, or worker code. | Manual file review. |
| Windows path gate | Documentation examples account for paths containing spaces. | Manual doc review. |

## 4. Future Backend Gates

These gates are planned for later backend implementation tasks:

- Backend tests must run from project root.
- Backend commands must use `backend\.venv\`.
- Unit tests should cover pure service behavior.
- Integration tests should cover API contracts, job state transitions, artifact metadata, and storage boundaries.
- Analysis tests must use sample datasets and expected fitting tolerances from TASK-106.
- Numerical outputs must come from the deterministic SciPy-backed Analysis Service.

No backend test framework is implemented by TASK-102.

## 5. Future Frontend Gates

These gates are planned for later frontend implementation tasks:

- Frontend commands must run from `frontend\`.
- UI tests should cover route availability, upload workflow states, job polling states, and artifact download states.
- Frontend must not compute CSV-derived numerical values.
- Frontend must display numerical values from API responses and artifact metadata only.

No frontend test framework is implemented by TASK-102.

## 6. Future Schema Gates

Before endpoint implementation, schemas should exist for:

- Auth request and response.
- Experiment create/list/detail.
- Dataset upload and validation result.
- Generic job status.
- Artifact metadata and download.
- Analysis job request and result.
- Report generation request and artifact response.
- PPT generation request and artifact response.
- Knowledge search request and result.

Each schema should include:

- Required fields.
- Optional fields.
- Error shape.
- Example payload.
- Auth and permission expectation.
- Job ID and artifact ID behavior where relevant.

## 7. Future Artifact and Job Gates

Artifact Registry gate:

- Every generated file or structured output must have an artifact record.
- Artifact records must include type, status, owner, source job, storage URI, checksum where applicable, and source artifact IDs.
- Modules must pass artifact IDs, not direct local paths.

Job System gate:

- Long-running workflows must return job IDs.
- Jobs must have explicit lifecycle states.
- Jobs must record failure metadata.
- Jobs must not be marked succeeded until final output artifact records are available.

## 8. Future Report and PPT Gates

Report gate:

- Report content JSON is generated before DOCX/PDF export.
- DOCX and PDF artifacts are separate artifact records.
- Report generation must use values from `analysis_result_json` without recomputing numbers.

PPT gate:

- Slide model JSON is generated before PPTX export.
- PPTX artifacts are separate artifact records.
- Slide-visible numerical values must come from analysis result artifacts.

## 9. TASK-102 Verification Checklist

TASK-102 is considered complete when:

- [ ] `docs\06_LOCAL_DEVELOPMENT.md` exists.
- [ ] `docs\07_QUALITY_GATES.md` exists.
- [ ] Existing scaffold directories contain only structural placeholders.
- [ ] No package manifests are created.
- [ ] No dependency lock files are created.
- [ ] No API, DB, UI, worker, or analysis logic exists.
- [ ] No Git repository is initialized unless explicitly requested.

This checklist is informational until TASK-103 defines the full testing framework and enforcement strategy.

