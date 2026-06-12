# Educational Lab Agent - MVP RBAC Permission Matrix

## 1. Document Purpose

This document defines the MVP role-based access control model for Educational Lab Agent. It is the TASK-104 source of truth for future authentication, project access control, file downloads, Artifact Registry access, Job System authorization, and API schema design.

This document is planning-only. It does not implement authentication, APIs, database models, UI, workers, RAG, analysis, report generation, or PPT generation.

## 2. MVP Role Decision

### 2.1 MVP-Enabled Roles

| Role | MVP status | Description |
| --- | --- | --- |
| `instructor` | Enabled | Teaching staff role that can own or participate in muon lifetime experiment projects. |
| `teaching_assistant` | Enabled | Teaching support role that can own or participate in experiment projects and perform delegated workflow operations. |

### 2.2 Student Role Decision

`student` is deferred as an authenticated MVP role.

Rationale:

- The Architecture Review recommends narrowing the first implementation slice to instructor and teaching assistant workflows.
- Student-facing upload, report generation, grading, and academic integrity controls require additional policy that is out of MVP foundation scope.
- MVP validation may use student-like datasets, but those actions are performed by an instructor or teaching assistant account.

Implementation consequence:

- No MVP endpoint, UI, worker, or job should require student permissions.
- If a `student` role value exists for future compatibility, it must be denied all MVP operations until a later task explicitly activates read-only or upload-limited student behavior.

### 2.3 Reserved Future Roles

These roles are reserved for later phases and are not fully implemented in MVP. In the matrix, `R` means reserved and must be treated as denied by MVP authorization logic.

| Role | Planned future purpose | MVP behavior |
| --- | --- | --- |
| `lab_administrator` | Manage lab resources, experiment catalogs, storage policies, and institution-level operational views. | Reserved and denied. |
| `knowledge_curator` | Create, update, approve, and version knowledge documents and templates. | Reserved and denied. |
| `system_administrator` | Configure deployment, authentication providers, storage, backups, observability, and platform policy. | Reserved and denied. |

## 3. Authorization Concepts

### 3.1 Principal Types

| Principal | Description |
| --- | --- |
| User actor | Authenticated human user with a role such as `instructor` or `teaching_assistant`. |
| System actor | Backend service, agent, or worker executing an already authorized job. System actors are not human users and must not bypass permission checks. |

### 3.2 Project Boundaries

Project access is scoped by experiment project.

| Boundary | Definition | Permission meaning |
| --- | --- | --- |
| Project owner | User who created the experiment project or was explicitly assigned ownership. | May perform owner-scoped actions such as archive, generation, upload, analysis, and export within the project. |
| Project participant | Instructor or teaching assistant explicitly associated with the experiment project. | May read project state and perform delegated workflow actions within the project. |
| System actor | Service context for an authorized job with `job_id`, `experiment_id`, `requested_by`, and scoped input artifact IDs. | May execute only the job it was assigned and may write only expected outputs for that job. |

MVP has no institution tenant boundary. Future tenant and SSO policy belongs to Phase 4.

### 3.3 Permission Evaluation Order

Every protected operation must evaluate authorization in this order:

1. Authenticate the user actor, or validate the internal system actor context.
2. Resolve the target resource and its `experiment_id` where applicable.
3. Deny by default if the resource does not exist, is deleted, or lacks project scope required for the operation.
4. Check whether the role is MVP-enabled. Reserved and deferred roles are denied.
5. Check the user's project relationship: owner or participant.
6. Check the resource-operation rule in this matrix.
7. For downloads, check Artifact Registry ownership, status, project access, and role permission before resolving object storage.
8. Record permission-sensitive operations in the operational event log where available.

## 4. Permission Legend

| Code | Meaning |
| --- | --- |
| A | Allowed in MVP. |
| C | Conditionally allowed in MVP. Conditions are listed in the notes column and boundary rules. |
| D | Denied in MVP. |
| R | Reserved future role. Treat as denied in MVP. |
| N/A | Operation is not meaningful for the resource. |

## 5. Complete MVP Permission Matrix

Reserved future role columns use `R` throughout because those roles are not active in MVP.

| Resource | Operation | instructor | teaching_assistant | student | lab_administrator | knowledge_curator | system_administrator | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| experiment | create | A | A | D | R | R | R | Creator becomes project owner. |
| experiment | read | C | C | D | R | R | R | Owner or participant only. |
| experiment | update | C | C | D | R | R | R | Owner or participant; implementation may restrict some fields to owner in TASK-105. |
| experiment | delete/archive | C | C | D | R | R | R | Owner only; archive is preferred over hard delete. |
| experiment | upload | N/A | N/A | D | R | R | R | Dataset upload is controlled on `dataset`. |
| experiment | download | N/A | N/A | D | R | R | R | Downloads are controlled on `generated_artifact`, `dataset`, or `report`. |
| experiment | generate_design | C | C | D | R | R | R | Owner or participant may request a design generation job. |
| experiment | run_analysis | N/A | N/A | D | R | R | R | Analysis is controlled on `dataset` or `analysis_job`. |
| experiment | generate_report | C | C | D | R | R | R | Owner or participant with readable analysis artifacts. |
| experiment | generate_ppt | C | C | D | R | R | R | Owner or participant with readable design and analysis artifacts. |
| experiment | cancel_job | N/A | N/A | D | R | R | R | Job cancellation is controlled on `job` and `analysis_job`. |
| dataset | create | N/A | N/A | D | R | R | R | Dataset records are created by upload. |
| dataset | read | C | C | D | R | R | R | Owner or participant on the experiment. |
| dataset | update | C | C | D | R | R | R | Metadata and mapping updates only; raw uploads remain immutable. |
| dataset | delete/archive | C | C | D | R | R | R | Owner only unless a later schema grants participant archive rights. |
| dataset | upload | C | C | D | R | R | R | Owner or participant on the experiment. |
| dataset | download | C | C | D | R | R | R | Must resolve through Artifact Registry and project access. |
| dataset | generate_design | N/A | N/A | D | R | R | R | Design generation is controlled on `experiment`. |
| dataset | run_analysis | C | C | D | R | R | R | Owner or participant with readable dataset artifacts. |
| dataset | generate_report | N/A | N/A | D | R | R | R | Report generation is controlled on `experiment` and `report`. |
| dataset | generate_ppt | N/A | N/A | D | R | R | R | PPT generation is controlled on `experiment` and `report`. |
| dataset | cancel_job | N/A | N/A | D | R | R | R | Job cancellation is controlled on `job` and `analysis_job`. |
| analysis_job | create | N/A | N/A | D | R | R | R | Created through `run_analysis`, not direct generic creation. |
| analysis_job | read | C | C | D | R | R | R | Owner or participant on the experiment. |
| analysis_job | update | D | D | D | R | R | R | System actor updates lifecycle and results. |
| analysis_job | delete/archive | D | D | D | R | R | R | Preserve analysis provenance in MVP. |
| analysis_job | upload | N/A | N/A | D | R | R | R | Not meaningful. |
| analysis_job | download | N/A | N/A | D | R | R | R | Results are downloaded through generated artifacts. |
| analysis_job | generate_design | N/A | N/A | D | R | R | R | Not meaningful. |
| analysis_job | run_analysis | C | C | D | R | R | R | Owner or participant may request analysis for readable dataset. |
| analysis_job | generate_report | N/A | N/A | D | R | R | R | Report generation is controlled on `experiment` and `report`. |
| analysis_job | generate_ppt | N/A | N/A | D | R | R | R | PPT generation is controlled on `experiment` and `report`. |
| analysis_job | cancel_job | C | C | D | R | R | R | Requester, project owner, or participant with project write rights when cancellation is supported. |
| job | create | D | D | D | R | R | R | Direct generic job creation is denied; specific operations enqueue jobs after auth. |
| job | read | C | C | D | R | R | R | Owner or participant on the experiment. |
| job | update | D | D | D | R | R | R | System actor only. |
| job | delete/archive | D | D | D | R | R | R | Preserve job history in MVP. |
| job | upload | N/A | N/A | D | R | R | R | Not meaningful. |
| job | download | N/A | N/A | D | R | R | R | Job logs, if exposed, are artifacts or diagnostics. |
| job | generate_design | N/A | N/A | D | R | R | R | Use experiment operation. |
| job | run_analysis | N/A | N/A | D | R | R | R | Use dataset or analysis operation. |
| job | generate_report | N/A | N/A | D | R | R | R | Use experiment or report operation. |
| job | generate_ppt | N/A | N/A | D | R | R | R | Use experiment or report operation. |
| job | cancel_job | C | C | D | R | R | R | Requester, project owner, or participant with write rights. |
| generated_artifact | create | D | D | D | R | R | R | System actor creates artifacts as job outputs. |
| generated_artifact | read | C | C | D | R | R | R | Owner or participant on the owning experiment. |
| generated_artifact | update | D | D | D | R | R | R | System actor updates status and metadata. |
| generated_artifact | delete/archive | C | C | D | R | R | R | Owner only; prefer archive or supersede over delete. |
| generated_artifact | upload | N/A | N/A | D | R | R | R | Uploads create dataset artifacts through dataset upload. |
| generated_artifact | download | C | C | D | R | R | R | Requires artifact status `available` and project access. |
| generated_artifact | generate_design | N/A | N/A | D | R | R | R | Not meaningful. |
| generated_artifact | run_analysis | N/A | N/A | D | R | R | R | Not meaningful. |
| generated_artifact | generate_report | N/A | N/A | D | R | R | R | Use experiment or report operation. |
| generated_artifact | generate_ppt | N/A | N/A | D | R | R | R | Use experiment or report operation. |
| generated_artifact | cancel_job | N/A | N/A | D | R | R | R | Use job operation. |
| report | create | N/A | N/A | D | R | R | R | Created through `generate_report`. |
| report | read | C | C | D | R | R | R | Owner or participant on the experiment. |
| report | update | C | C | D | R | R | R | Editable content only; numeric values must remain artifact-derived. |
| report | delete/archive | C | C | D | R | R | R | Owner only; archive or supersede preferred. |
| report | upload | N/A | N/A | D | R | R | R | Not meaningful in MVP. |
| report | download | C | C | D | R | R | R | Must resolve to report artifacts and pass artifact download auth. |
| report | generate_design | N/A | N/A | D | R | R | R | Not meaningful. |
| report | run_analysis | N/A | N/A | D | R | R | R | Not meaningful. |
| report | generate_report | C | C | D | R | R | R | Owner or participant with readable source artifacts. |
| report | generate_ppt | N/A | N/A | D | R | R | R | Use experiment PPT operation and PPT artifacts. |
| report | cancel_job | N/A | N/A | D | R | R | R | Use job operation. |
| knowledge_document | create | D | D | D | R | R | R | Knowledge curation workflow is deferred. |
| knowledge_document | read | A | A | D | R | R | R | Approved knowledge only. Draft knowledge is out of MVP. |
| knowledge_document | update | D | D | D | R | R | R | Deferred to knowledge curator workflow. |
| knowledge_document | delete/archive | D | D | D | R | R | R | Deferred. |
| knowledge_document | upload | D | D | D | R | R | R | Deferred. |
| knowledge_document | download | D | D | D | R | R | R | Direct knowledge download is not an MVP feature. |
| knowledge_document | generate_design | N/A | N/A | D | R | R | R | Retrieval supports experiment generation but is not user generation on this resource. |
| knowledge_document | run_analysis | N/A | N/A | D | R | R | R | Not meaningful. |
| knowledge_document | generate_report | N/A | N/A | D | R | R | R | Not meaningful. |
| knowledge_document | generate_ppt | N/A | N/A | D | R | R | R | Not meaningful. |
| knowledge_document | cancel_job | N/A | N/A | D | R | R | R | Not meaningful. |
| audit_log | create | D | D | D | R | R | R | System actor creates append-only events. |
| audit_log | read | C | C | D | R | R | R | Limited project event history only; admin audit search is deferred. |
| audit_log | update | D | D | D | R | R | R | Audit logs are append-only. |
| audit_log | delete/archive | D | D | D | R | R | R | Retention policy deferred to production hardening. |
| audit_log | upload | N/A | N/A | D | R | R | R | Not meaningful. |
| audit_log | download | D | D | D | R | R | R | Audit export is deferred. |
| audit_log | generate_design | N/A | N/A | D | R | R | R | Not meaningful. |
| audit_log | run_analysis | N/A | N/A | D | R | R | R | Not meaningful. |
| audit_log | generate_report | N/A | N/A | D | R | R | R | Not meaningful. |
| audit_log | generate_ppt | N/A | N/A | D | R | R | R | Not meaningful. |
| audit_log | cancel_job | N/A | N/A | D | R | R | R | Not meaningful. |

## 6. System Actor Rules

System actors include backend services, agents, and workers. They execute jobs but are not users. They must not create new authority.

| Resource | Allowed system actions | Explicitly denied system actions | Boundary |
| --- | --- | --- | --- |
| experiment | Read project state and update workflow status for an authorized job. | Create arbitrary experiments; archive or delete experiments. | Must carry `job_id`, `experiment_id`, and `requested_by`. |
| dataset | Read input artifacts and write validation metadata for an authorized job. | Upload data as a user; access datasets outside the job scope. | Input dataset must belong to the job experiment. |
| analysis_job | Create or update analysis lifecycle records for an authorized analysis job. | Start analysis without a user-authorized job. | Must reference the parent generic job. |
| job | Claim queued jobs, update lifecycle, write safe failure metadata, and link output artifact IDs. | Claim jobs outside worker scope; change `requested_by`; bypass idempotency rules. | Must atomically claim only eligible jobs. |
| generated_artifact | Create and update artifact records expected by the job type. | Expose object storage credentials; create unrelated artifacts; hard-delete artifacts. | All artifacts must link to experiment and source artifacts where applicable. |
| report | Create or update report records for an authorized report or PPT job. | Recompute analysis values; create reports outside project scope. | Must use source artifact IDs. |
| knowledge_document | Read approved knowledge needed for authorized generation. | Create, update, archive, or approve knowledge documents. | Draft curation is deferred. |
| audit_log | Append safe operational events. | Update, delete, or broadly read audit logs. | Append-only behavior. |

Agents and workers may only execute authorized jobs in a system execution context. A job is authorized only if the user request that created it passed the user permission matrix at enqueue time and the referenced resources still belong to the same experiment scope at execution time.

## 7. Download Authorization Policy

All downloads must be authorized through the Artifact Registry. Direct object storage access must not be exposed before authorization succeeds.

Download flow:

1. Resolve `artifact_id` in the Artifact Registry.
2. Verify the artifact status is `available`.
3. Verify the artifact has an `experiment_id`.
4. Verify the requesting user is project owner or participant for that experiment.
5. Verify the user's role has `download` permission for the artifact's effective resource type.
6. Verify artifact-specific constraints, such as source dataset visibility or report availability.
7. Issue a file response or short-lived signed URL without exposing storage credentials or local paths.
8. Record a download event when operational logging exists.

Report downloads, dataset downloads, chart downloads, and PPTX downloads all use this policy. A report-specific endpoint may exist for user convenience, but it must resolve to an artifact and use the same authorization path.

## 8. API and Implementation Guidance

Future API schemas from TASK-105 should include:

- Auth requirement for every endpoint.
- Required role and project relationship for every endpoint.
- Resource type and operation name from this matrix.
- Expected `403 forbidden` behavior for authenticated users without permission.
- Expected `404 not found` behavior when hiding resource existence is safer.
- Job requester identity and project scope for long-running operations.
- Artifact ID behavior for every file or generated output.

Implementation tasks must keep authorization checks server-side. Frontend role-aware visibility is useful for user experience but is not a security boundary.

## 9. Out of Scope for MVP

- Student authenticated workflows.
- Full institution tenant management.
- SSO role mapping.
- Self-service role administration.
- Knowledge curation UI and approval workflow.
- Admin audit search and audit export.
- Cross-project sharing links.
- Public artifact links.
- Fine-grained field-level permissions beyond the conditions listed in this document.

## 10. TASK-104 Completion Checklist

- [x] MVP-enabled roles are defined.
- [x] Student role decision is explicit.
- [x] Reserved future roles are listed.
- [x] Required resource types are covered.
- [x] Required operation types are covered.
- [x] A complete role-resource-operation matrix is provided.
- [x] Project owner, project participant, and system actor boundaries are defined.
- [x] Download authorization is tied to artifact ownership and project access.
- [x] Agents and workers are prohibited from bypassing permission boundaries.
