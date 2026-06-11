# Educational Lab Agent - Engineering Plan

## 1. Document Purpose

This plan defines delivery phases, MVP boundaries, phase goals, acceptance criteria, branching strategy, risks, and development sequence. It translates the product intent in [01_PRD.md](01_PRD.md) and the architecture in [02_TECH_SPEC.md](02_TECH_SPEC.md) into an execution roadmap.

Executable task details belong in [04_TASKS.md](04_TASKS.md).

## 1.1 Current Documentation State

The project is still in preparation. There is no application source code and no initialized Git repository in the current project directory. The current source of truth is:

- [01_PRD.md](01_PRD.md)
- [02_TECH_SPEC.md](02_TECH_SPEC.md)
- [03_ENGINEERING_PLAN.md](03_ENGINEERING_PLAN.md)
- [04_TASKS.md](04_TASKS.md)
- [05_ARCHITECTURE_REVIEW.md](05_ARCHITECTURE_REVIEW.md)

The architecture review explicitly blocks a broad MVP sprint until Phase 1 scope is narrowed and the missing foundation items are defined: test strategy, permission model, API schemas, sample datasets, fitting tolerances, artifact registry, job system, and local development profile.

## 2. Development Phase Breakdown

| Phase | Name | Outcome |
| --- | --- | --- |
| Phase 0 | Definition and Project Readiness | Documentation baseline, architecture review, narrowed scope, scaffold-only TASK-101 preparation, and implementation readiness criteria. |
| Phase 1 | Foundation Scope and Thin Infrastructure | Test framework, quality gates, local development profile, MVP permission model, API schemas, sample data baselines, Artifact Registry foundation, and Job System foundation. |
| Phase 2 | Muon Lifetime MVP Core | End-to-end muon lifetime workflow from prompt to experiment design, CSV analysis, report, and PPT. |
| Phase 3 | Beta Teaching Workflow | Pilot-ready teaching workflows with editing, review, improved templates, interactive analysis, and optional ROOT comparison. |
| Phase 4 | Production Hardening | Multi-tenant-ready deployment, observability, SSO, auditability, backup, security, and operational controls. |
| Phase 5 | Ecosystem Expansion | Additional experiments, LMS integration, lab device integration, multi-language courseware, and advanced grading. |

## 3. MVP Definition

The MVP is complete when a user can:

1. Sign in with a basic role.
2. Create a muon lifetime experiment project from a prompt.
3. Generate experiment design content from approved knowledge base references.
4. Upload and validate a CSV dataset.
5. Run muon lifetime histogram and exponential fitting analysis.
6. Review charts, fit parameters, uncertainty, residuals, and fit-quality notes.
7. Generate an editable report and PDF export.
8. Generate editable PPTX courseware.
9. Download generated artifacts.
10. Reopen the project and trace artifacts to dataset, analysis job, template version, and knowledge references.

Deferred features include multiple experiments, ROOT upload, instructor approval workflow, rubrics, SSO, LMS integration, multi-language courseware, and lab device integration.

## 4. Phase Goals and Acceptance Criteria

### 4.1 Phase 0 - Definition and Project Readiness

Goals:

- Finalize project documentation structure.
- Establish requirement IDs, task IDs, glossary, and ownership boundaries.
- Confirm no critical gaps remain in the source specification.
- Define local Windows development assumptions.
- Align the engineering plan and task backlog with the Artifact Registry, Job System, renderer decisions, deterministic analysis constraints, and generated output schemas in the tech spec.
- Prepare TASK-101 by creating only the minimal project directory scaffold, without business logic.

Acceptance criteria:

- `docs/01_PRD.md`, `docs/02_TECH_SPEC.md`, `docs/03_ENGINEERING_PLAN.md`, and `docs/04_TASKS.md` exist and are internally consistent.
- Every functional requirement in the PRD maps to at least one task in the task backlog.
- No document duplicates another document's primary responsibility.
- All project paths used in documentation are relative unless a local tool path is explicitly required.
- `docs/03_ENGINEERING_PLAN.md` and `docs/04_TASKS.md` reflect the narrowed Phase 1 scope recommended in [05_ARCHITECTURE_REVIEW.md](05_ARCHITECTURE_REVIEW.md).
- The scaffold directories `frontend/`, `backend/`, `knowledge/`, `templates/reports/`, `templates/ppt/`, and `tests/` exist and contain no business logic.
- Git is not initialized unless explicitly requested.

### 4.2 Phase 1 - Foundation Scope and Thin Infrastructure

Goals:

- Establish a local development profile without installing new software as part of documentation preparation.
- Define and then implement the minimum testing framework and quality gates before feature work.
- Define the MVP permission model and RBAC strategy before building authenticated workflows.
- Define MVP API request and response schemas before endpoint implementation.
- Create sample CSV dataset specifications and expected fitting tolerances before analysis implementation.
- Implement the thin Artifact Registry and Job System foundations required by the updated tech spec.
- Keep Phase 1 focused on infrastructure readiness, not full business workflow implementation.

Acceptance criteria:

- The local development profile is documented and uses relative project paths.
- Phase 1 quality gates define required checks for docs, tests, schemas, and scaffold integrity.
- MVP RBAC documentation defines roles, permissions, protected resources, and endpoint-level access rules.
- API request and response schemas are documented for auth, experiments, datasets, jobs, artifacts, analysis, reports, PPT generation, and knowledge search.
- Sample CSV dataset specifications define required columns, valid/invalid cases, and fitting tolerance targets.
- Artifact Registry and Job System foundations match [02_TECH_SPEC.md](02_TECH_SPEC.md) Sections 8 and 9.
- No Phase 1 task implements the full experiment design, analysis, report, or PPT business workflow before the above foundations are accepted.

### 4.3 Phase 2 - Muon Lifetime MVP Core

Goals:

- Deliver the first complete user workflow for muon lifetime measurement.
- Implement RAG-backed design generation, CSV validation, SciPy fitting, charts, report export, and PPT export.
- Persist all generated outputs with traceability metadata.

Acceptance criteria:

- A user can generate a muon lifetime experiment package from a prompt.
- Generated design content includes objectives, principles, equipment, procedure, precautions, data processing, error analysis, report outline, and PPT outline.
- CSV validation reports actionable errors for invalid files and accepts a valid teaching dataset.
- Analysis produces histogram, exponential fit, uncertainty, residuals, chi-square, reduced chi-square, and fit-quality notes.
- Report export contains title, date, experiment context, dataset summary, at least three analysis outputs or figures, fit results, error analysis, conclusion, and references.
- PPTX export contains teaching flow, principles, setup, procedure, analysis results, discussion prompts, and references.

### 4.4 Phase 3 - Beta Teaching Workflow

Goals:

- Improve instructor usability and pilot readiness.
- Add editing, review, richer previews, rubric checks, and multiple experiment foundations.
- Introduce optional ROOT support if required by pilot users.

Acceptance criteria:

- Instructors can edit generated design content before exporting.
- Review status is tracked for generated materials.
- Plotly previews support interactive fit inspection without replacing static export charts.
- Rubric checks can flag missing report sections or weak analysis explanations.
- Additional experiment support is implemented through configuration rather than one-off duplication.
- ROOT comparison can be enabled or disabled without breaking the SciPy path.

### 4.5 Phase 4 - Production Hardening

Goals:

- Prepare the system for institutional deployment.
- Add multi-tenant controls, SSO, audit logs, observability, backups, and deployment hardening.

Acceptance criteria:

- Institution or tenant boundaries prevent unauthorized cross-tenant access.
- SSO authentication can be configured for supported providers.
- Audit logs capture uploads, analysis runs, generation events, downloads, permission changes, and administrative actions.
- System health, job failures, storage errors, and API errors are observable.
- Backup and restore procedures are documented and tested.
- Deployment documentation covers local, on-premise, and cloud-compatible storage options.

### 4.6 Phase 5 - Ecosystem Expansion

Goals:

- Expand curriculum coverage and external integrations.
- Add more experiment types, LMS workflows, lab device integration, multi-language courseware, and advanced grading capabilities.

Acceptance criteria:

- At least two additional experiments are implemented through the experiment configuration model.
- LMS export or integration workflow is validated with a target platform or interchange format.
- Multi-language courseware generation preserves scientific terminology and references.
- Device integration has a controlled ingestion path and does not bypass dataset validation.
- Advanced grading or rubric functionality remains instructor-reviewable.

## 5. Git Branching Strategy

Recommended long-term strategy:

- `main`: stable branch, always deployable or release-ready.
- `develop`: integration branch for accepted feature work before release stabilization.
- `feature/<task-id>-short-name`: feature branches tied to task IDs from [04_TASKS.md](04_TASKS.md).
- `fix/<task-id>-short-name`: bug fix branches tied to task IDs or defect IDs.
- `docs/<task-id>-short-name`: documentation-only changes.
- `release/<version>`: release stabilization branch.
- `hotfix/<issue-id>`: urgent production fixes branched from `main`.

Pull request requirements:

- Reference task IDs and related FR/NFR IDs.
- Include validation evidence.
- Update documentation when behavior, requirements, APIs, or data models change.
- Avoid unrelated formatting churn.

Note: the current project folder may not yet be initialized as a Git repository. Initialize Git before applying this strategy.

## 6. Risk Analysis

| Risk | Impact | Probability | Mitigation |
| --- | --- | --- | --- |
| Poor CSV quality causes failed or misleading analysis. | High | High | Strong validation, user-readable diagnostics, fit-quality warnings, sample datasets. |
| Fitting results are unstable for sparse or noisy data. | High | Medium | Fit range controls, background term option, residual checks, confidence intervals, failure states. |
| Generated physics content is unsupported or hallucinated. | High | Medium | RAG-first generation, knowledge references, curator review, versioned sources. |
| Report and PPT formatting is inconsistent. | Medium | Medium | Structured content models, templates, rendering tests, artifact previews. |
| Artifact provenance becomes fragmented. | High | Medium | Build the Artifact Registry foundation before report, PPT, and chart generation. |
| Long-running work is implemented inconsistently. | High | Medium | Build the minimum viable Job System before analysis and export workflows. |
| API contracts drift during parallel AI-agent work. | Medium | High | Define MVP request/response schemas before endpoint implementation. |
| Permissions are overbuilt or under-specified. | High | Medium | Define MVP RBAC before authenticated project workflows. |
| ROOT environment adds installation complexity. | Medium | Medium | Keep ROOT out of MVP; make PyROOT optional in beta. |
| Users over-rely on generated student reports. | High | Medium | Instructor review, academic integrity controls, rubric checks, visible provenance. |
| Windows paths with spaces cause tooling failures. | Medium | Medium | Test paths with spaces, avoid hardcoded absolute paths, use path-safe APIs. |
| Large files or long jobs degrade user experience. | Medium | Medium | Background jobs, file limits, progress states, storage quotas. |
| Documentation becomes stale as agents modify the project. | Medium | High | Require PRD, tech spec, and task updates when related implementation changes. |
| Institution deployment requirements vary widely. | High | Medium | Keep storage and auth configurable; separate MVP from production hardening. |

## 7. Development Sequence

1. Complete Phase 0 documentation validation, glossary alignment, task alignment, and scaffold-only TASK-101.
2. Define the local development profile, test strategy, quality gates, RBAC strategy, API schemas, and sample CSV/tolerance baselines.
3. Establish the project skeleton and local validation workflow.
4. Implement the thin Artifact Registry foundation.
5. Implement the thin Job System foundation.
6. Build database schema and storage abstraction after the artifact and job contracts are accepted.
7. Implement authentication and role-aware project access using the MVP RBAC matrix.
8. Build experiment project CRUD and frontend workspace shell.
9. Implement knowledge source ingestion and retrieval.
10. Implement RAG-backed muon lifetime design generation.
11. Implement CSV upload, validation, cleaning, and dataset persistence.
12. Implement deterministic SciPy analysis jobs, histogram generation, fitting, and chart artifacts.
13. Implement report structured content, DOCX/PDF rendering, and downloads.
14. Implement PPT slide model, PPTX rendering, and downloads.
15. Complete MVP end-to-end testing and usability review.
16. Add beta teaching workflow features.
17. Harden production deployment and operations.
18. Expand experiments and integrations.

## 8. Documentation Maintenance Rules

- Product changes update [01_PRD.md](01_PRD.md).
- Architecture, API, data model, storage, and module design changes update [02_TECH_SPEC.md](02_TECH_SPEC.md).
- Phase, risk, branch, and release process changes update this document.
- Work item additions, splits, or completion evidence update [04_TASKS.md](04_TASKS.md).
- Every new task should reference related FR/NFR IDs.
- Every new user-facing feature should be traceable from PRD to tech spec to task.
