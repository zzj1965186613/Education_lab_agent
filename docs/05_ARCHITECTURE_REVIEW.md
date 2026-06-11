# Educational Lab Agent - Architecture Review

## 1. Review Purpose

This document reviews the current project documentation from the perspective of a senior technical lead. It covers:

- Conflicts between `01_PRD.md`, `02_TECH_SPEC.md`, `03_ENGINEERING_PLAN.md`, and `04_TASKS.md`.
- Technical risks.
- Overengineering.
- Missing modules.
- MVP reasonableness.
- Development sequence reasonableness.
- Modules to postpone.
- Modules to prioritize.

This review does not introduce application code. It is intended to guide implementation planning before AI Coding Agents begin substantial development work.

## 2. Executive Verdict

The documentation set is a strong starting point, but it is not yet ready for full parallel implementation by AI Coding Agents without scope tightening.

The product direction is coherent: a muon lifetime teaching workflow with knowledge-grounded design generation, CSV analysis, report output, and PPT output. The main risk is that the MVP currently includes too many platform concerns at once: RAG, multi-agent orchestration, PostgreSQL with pgvector, object storage, background jobs, authentication, report rendering, PDF export, PPTX generation, and a full UI workflow.

Recommended verdict: proceed with Phase 0 and a narrowed Phase 1, but do not start broad feature implementation until the MVP slice, artifact model, job model, test strategy, and export strategy are clarified.

## 3. Cross-Document Conflict Review

### 3.1 True Conflicts

| ID | Conflict | Documents | Impact | Recommendation |
| --- | --- | --- | --- | --- |
| C-001 | Testing is required in Phase 1 acceptance criteria, but testing tasks appear mostly at the end of Phase 2. | `03_ENGINEERING_PLAN.md`, `04_TASKS.md` | Core modules may be implemented before test infrastructure exists. | Add Phase 1 test setup and require tests inside each implementation task, not only TASK-502 and TASK-503. |
| C-002 | Audit logging is treated as a later or should-level product requirement, but the tech spec and Phase 1 tasks make audit logging a core early module. | `01_PRD.md`, `02_TECH_SPEC.md`, `04_TASKS.md` | MVP scope expands into production governance before core value is proven. | Keep minimal append-only operational logs in MVP; move searchable audit administration to Phase 4. |
| C-003 | PPT artifacts are modeled partly through `reports`, including `pptx_uri`, while the tech spec describes report and PPT generation as separate modules. | `02_TECH_SPEC.md`, `04_TASKS.md` | Data ownership and download logic may become confused as more artifact types are added. | Add a distinct `artifacts` or `generated_artifacts` entity and let reports and PPTs reference it. |
| C-004 | Data analysis is assigned to both a deterministic Analysis Service and a Data Analysis Agent. | `02_TECH_SPEC.md` | AI agents may re-compute or reinterpret numeric outputs inconsistently. | Make deterministic services the only source for calculations; the agent may explain stored results but must not calculate authoritative values. |
| C-005 | Knowledge curation appears as a user role and scenario, while implementation tasks only cover initial content creation and ingestion. | `01_PRD.md`, `02_TECH_SPEC.md`, `04_TASKS.md` | Knowledge updates, approval, and versioning could be implemented ad hoc. | Define a minimal curator workflow or explicitly postpone curation UI while preserving version metadata. |

### 3.2 Non-Blocking Ambiguities

| ID | Ambiguity | Impact | Recommendation |
| --- | --- | --- | --- |
| A-001 | The MVP includes "basic user, project, report, and dataset management" but does not define how many roles must be active in MVP. | Developers may overbuild role workflows. | Limit MVP to instructor and teaching assistant roles, with student support simulated or read-only until beta. |
| A-002 | The report generation technology is not selected. | Export work may stall or diverge across agents. | Select one DOCX/PDF rendering path before TASK-401. |
| A-003 | The PPT generation technology is not selected. | PPT output quality and editability are uncertain. | Select one PPTX rendering library and define slide model constraints before TASK-405. |
| A-004 | Background job implementation is required but not specified. | Long-running analysis and generation may be handled inconsistently. | Pick a simple MVP job runner first, then defer distributed queues. |
| A-005 | Performance targets are qualitative. | Acceptance tests cannot determine whether analysis and generation are fast enough. | Add baseline targets for CSV size, analysis latency, generation latency, and upload limits. |

## 4. Technical Risks

| Risk | Severity | Why It Matters | Mitigation |
| --- | --- | --- | --- |
| Data analysis correctness | High | Wrong lifetime estimates or uncertainty calculations damage trust immediately. | Create sample datasets with known expected ranges before building UI polish. Add tests for fitting, residuals, covariance handling, and failure states. |
| CSV variability | High | Real lab data may have inconsistent delimiters, encodings, column names, missing rows, and sparse data. | Build validation as a first-class module with clear diagnostics and fixtures. |
| Report and PPT export fidelity | High | Editable DOCX/PDF/PPTX output is a major product promise and often costly to stabilize. | Select renderers early, create golden export examples, and define minimum layout acceptance criteria. |
| RAG citation quality | High | Physics teaching content must be grounded and reviewable. | Keep the MVP knowledge base small, curated, and versioned. Require visible references in generated design content. |
| Agent orchestration complexity | Medium | Multi-agent workflows can obscure failures and make debugging hard. | Start with a service-level orchestrator and structured outputs; introduce more autonomous agents only after the deterministic workflow works. |
| Storage and artifact traceability | Medium | Reports, PPTs, charts, raw files, and cleaned files need stable provenance. | Add an artifact registry with type, owner, source job, checksum, URI, and version fields. |
| Security and privacy | Medium | Uploaded student data and generated reports require access control even in MVP. | Implement minimal RBAC, secure file download authorization, upload limits, and file validation in Phase 1. |
| Background processing | Medium | Analysis and generation should not block request threads. | Define an MVP queue approach and job retry behavior before implementation. |
| Windows development reliability | Medium | The project path contains spaces, and scientific tooling can be path-sensitive. | Test path handling early and avoid hardcoded absolute paths in application design. |
| Documentation drift | Medium | AI Coding Agents will rely on documents as source of truth. | Require every PR to update requirements, tech spec, and tasks when behavior changes. |

## 5. Overengineering Assessment

### 5.1 Overengineered for the First MVP Slice

| Area | Assessment | Recommendation |
| --- | --- | --- |
| Full multi-agent system | Valuable long term, but too much orchestration for validating one muon lifetime workflow. | Implement a deterministic workflow with one generation orchestrator first. Keep agent roles as logical boundaries. |
| PostgreSQL plus pgvector plus object storage from day one | Reasonable for the target architecture, but heavy for early validation if local setup is not automated. | Keep abstractions aligned with the tech spec, but allow a minimal local profile for early development. |
| Report DOCX plus PDF plus PPTX in one MVP | Strong product value, but export fidelity can consume a large part of MVP effort. | Prioritize one polished report export and one basic PPTX export before PDF perfection. |
| Audit logs in Phase 1 | Useful, but full auditability belongs closer to production readiness. | Keep basic event records; defer admin audit views and compliance workflows. |
| Large role model | Six roles are useful for roadmap planning but excessive for the first workflow. | Implement only the minimum roles needed to protect MVP actions. |
| RAG infrastructure | Needed for product trust, but full hybrid search and curation workflow can be phased. | Start with a small curated Markdown knowledge base, metadata filters, and citations. Add advanced retrieval later. |

### 5.2 Appropriately Scoped

- Next.js, React, TypeScript, FastAPI, and Python scientific tooling are appropriate.
- Separating deterministic analysis from language generation is the right architecture.
- Keeping ROOT, LMS, multi-language courseware, grading, and device integration out of MVP is correct.
- Stable requirement IDs and task IDs are valuable for AI Coding Agent execution.

## 6. Missing Modules

| Missing Module | Why It Is Needed | Recommended Phase |
| --- | --- | --- |
| Artifact registry | Current model spreads files across datasets, reports, chart metadata, and PPT fields. A unified registry improves provenance and downloads. | Phase 1 |
| Template management | Report and PPT generation depend on templates, but template versioning and selection are not fully modeled. | Phase 1 or early Phase 2 |
| Prompt and generation metadata registry | Agent outputs need prompt version, model, parameters, knowledge refs, and generation status. | Phase 1 |
| Validation result model | CSV validation diagnostics need stable storage independent of dataset records. | Phase 2 before analysis |
| Job runner specification | Long-running analysis, report generation, and PPT generation need a selected execution model. | Phase 1 |
| RBAC policy definition | Roles are listed, but permissions per role and endpoint are not specified. | Phase 1 |
| Export renderer selection | DOCX, PDF, and PPTX libraries are not chosen. | Phase 1 before report/PPT tasks |
| Knowledge curation workflow | Knowledge curator is a role, but approval and update workflow are not scoped. | Phase 3, with minimal version metadata in MVP |
| Observability baseline | Health checks are mentioned, but structured logging, job diagnostics, and error tracking should exist earlier. | Phase 1 minimal, Phase 4 full |
| Prompt injection and content safety controls | RAG and user prompts can introduce unsupported or malicious instructions. | Phase 2 before generation is user-facing |
| Data retention and deletion policy | Uploaded datasets and generated reports need lifecycle rules. | Phase 3 or Phase 4 |
| Experiment configuration schema | Expansion is planned, but a lightweight schema should be considered before hardcoding muon lifetime too deeply. | Phase 2 minimal, Phase 3 full |

## 7. MVP Reasonableness

### 7.1 What Is Reasonable

The MVP goal is directionally reasonable if it is interpreted as one complete, narrow workflow:

1. Instructor or teaching assistant creates a muon lifetime project.
2. System retrieves a small approved knowledge base.
3. System generates structured experiment design content with references.
4. User uploads a CSV file.
5. System validates and cleans the CSV.
6. System runs deterministic SciPy analysis and produces charts.
7. System generates a simple editable report.
8. System generates a simple editable PPTX.
9. User downloads artifacts and can trace them to dataset, knowledge refs, and analysis parameters.

### 7.2 What Is Too Much for MVP

The MVP becomes unreasonable if it requires all of the following at production quality:

- Multi-agent autonomous collaboration.
- Full hybrid RAG.
- Full PostgreSQL plus pgvector plus MinIO operational setup without automation.
- DOCX, PDF, and PPTX all with polished formatting.
- Full role management across six roles.
- Full audit logging and admin search.
- Student-facing report workflows with academic integrity controls.
- Knowledge curator UI.

### 7.3 Recommended MVP Definition

Use a two-step MVP:

| Stage | Goal | Included | Excluded |
| --- | --- | --- | --- |
| MVP-0 Technical Spike | Prove scientific and export feasibility. | CSV validation, fitting, chart generation, report/PPT renderer proof, sample data baseline. | Full auth, full RAG, full UI, multi-agent workflow. |
| MVP-1 Product Workflow | Deliver one complete muon lifetime teaching workflow. | Basic auth, project workspace, small RAG, structured design, CSV analysis, basic report, basic PPTX, artifact traceability. | Multiple experiments, ROOT, rubrics, LMS, SSO, tenant management, device integration. |

## 8. Development Sequence Review

### 8.1 What Is Reasonable

The documented sequence is broadly correct:

1. Documentation and conventions.
2. Project foundation.
3. Database and storage.
4. Auth and access.
5. Project CRUD and workspace.
6. Knowledge ingestion.
7. Design generation.
8. CSV and analysis.
9. Report and PPT.
10. Validation.
11. Beta and production capabilities.

### 8.2 Recommended Adjustments

| Adjustment | Reason |
| --- | --- |
| Move test framework setup into Phase 1. | Phase 1 acceptance already requires validation, and AI agents need tests from the start. |
| Add an early analysis/export spike before full app scaffolding. | Data fitting and document/PPT rendering are the highest feasibility risks. |
| Define artifact and job models before report/PPT implementation. | Generated outputs need consistent ownership, status, and download behavior. |
| Select report/PPT renderers before creating templates. | Template shape depends on renderer capabilities. |
| Add minimal observability in Phase 1. | Job failures and export errors need diagnosis from the start. |
| Keep advanced audit, SSO, tenancy, and admin reporting in Phase 4. | These are important but not needed to prove MVP value. |

### 8.3 Revised High-Level Sequence

1. Phase 0: finalize scope, glossary, permissions matrix, artifact model, job model, renderer choices, and test strategy.
2. Phase 1A: create project skeleton, test framework, local development profile, backend health, frontend shell.
3. Phase 1B: prove CSV analysis and export rendering with sample data.
4. Phase 1C: implement core database models, storage abstraction, artifact registry, and job lifecycle.
5. Phase 2A: implement small curated knowledge base and retrieval.
6. Phase 2B: implement muon lifetime project workflow and structured design generation.
7. Phase 2C: implement upload, validation, fitting, charts, and analysis review UI.
8. Phase 2D: implement report and PPT export using selected renderers.
9. Phase 2E: run end-to-end MVP validation.
10. Later phases: instructor review, interactive charts, rubrics, ROOT, production hardening, integrations, and expansion.

## 9. Modules to Postpone

| Module | Recommended Target | Reason |
| --- | --- | --- |
| ROOT and PyROOT comparison | Phase 3 or later | High setup complexity and not required for first muon lifetime teaching workflow. |
| Multiple experiment types | Phase 3 or Phase 5 | Requires stable configuration model and knowledge workflow first. |
| Instructor approval workflow | Phase 3 | Useful, but first prove generation and analysis workflow. |
| Rubric checks and grading | Phase 3 or Phase 5 | Adds academic integrity and review complexity. |
| LMS integration | Phase 5 | External dependency with institution-specific requirements. |
| Lab device integration | Phase 5 | Hardware and data ingestion variability is high. |
| Multi-language courseware | Phase 5 | Requires terminology controls and validation by language. |
| SSO and multi-tenant institution management | Phase 4 | Production requirement, not MVP validation requirement. |
| Admin audit search and reporting | Phase 4 | Keep basic event records earlier, but postpone full audit product surface. |
| Qdrant migration | Post-MVP scale decision | pgvector is sufficient for a small curated knowledge base. |
| LangGraph adoption | Only if CrewAI orchestration proves insufficient | Avoid switching orchestration frameworks before the core workflow works. |
| Full interactive Plotly analysis | Phase 3 | Static charts are enough for report/PPT MVP. |

## 10. Modules to Prioritize

| Priority | Module | Why It Should Move Early |
| --- | --- | --- |
| P0 | CSV validation and deterministic fitting | Scientific correctness is the core trust boundary. |
| P0 | Sample datasets and expected analysis baselines | Gives implementation agents concrete pass/fail targets. |
| P0 | Artifact registry and provenance model | Reports, PPTs, charts, raw data, cleaned data, and diagnostics all depend on this. |
| P0 | Job lifecycle and failure diagnostics | Analysis and generation are asynchronous or failure-prone workflows. |
| P0 | Report/PPT renderer selection | Export fidelity is high risk and affects templates and data models. |
| P1 | Minimal curated knowledge base with citations | Keeps generated teaching content grounded without overbuilding RAG. |
| P1 | Basic RBAC and permission matrix | Protects project and file access without implementing full institution management. |
| P1 | Test infrastructure and module-level acceptance fixtures | AI Coding Agents need immediate feedback loops. |
| P1 | Structured output schemas for design, analysis, report, and slides | Prevents agents from producing incompatible free-form data. |
| P1 | Frontend workflow skeleton | Validates the actual teaching workflow before deep platform work. |
| P2 | Observability baseline | Job and export failures need logs and status visibility. |
| P2 | Knowledge version metadata | Required for traceability, but can start minimal. |

## 11. AI Coding Agent Readiness

### 11.1 Strengths

- Documents are separated by responsibility.
- Requirements, phases, and tasks have stable IDs.
- The task backlog includes prerequisites, inputs, outputs, and acceptance criteria.
- The technical spec separates deterministic computation from language generation.
- The roadmap correctly postpones most ecosystem integrations.

### 11.2 Weaknesses

- Some tasks are still too broad for reliable single-agent execution.
- Renderer, job runner, artifact registry, and permission rules are not specific enough.
- Test strategy is too late in the backlog.
- API endpoints are listed, but request and response schemas are not specified.
- Error codes and failure states need stronger definitions.
- Data science acceptance criteria need sample datasets and expected numeric tolerances.

### 11.3 Readiness Decision

Ready for Phase 0 refinement and technical spikes: yes.

Ready for broad AI Coding Agent implementation: not yet.

Required before broad implementation:

1. Add artifact registry design.
2. Add permission matrix.
3. Select report and PPT renderers.
4. Define MVP job runner.
5. Add Phase 1 test infrastructure tasks.
6. Add sample datasets and expected fitting tolerances.
7. Add API request and response schemas for MVP endpoints.
8. Narrow MVP roles and export expectations.

## 12. Final Recommendations

1. Keep the product goal, but narrow the first implementation slice to a single instructor or teaching assistant workflow.
2. Treat deterministic analysis as the foundation; do not let agents compute authoritative scientific results.
3. Build the artifact registry before report and PPT generation.
4. Move testing, sample data, and export renderer decisions earlier.
5. Keep RAG small and curated for MVP.
6. Implement minimal auth and RBAC, not full institutional identity.
7. Defer ROOT, rubrics, LMS, device integrations, multi-language support, SSO, and tenant management.
8. Convert the largest tasks into smaller sub-tasks before assigning them to AI Coding Agents.
9. Add concrete numeric acceptance criteria for fitting accuracy, CSV limits, generation latency, and export completeness.
10. Re-review the docs after these changes before starting broad implementation.

