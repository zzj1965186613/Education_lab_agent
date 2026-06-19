# Educational Lab Agent - MVP API Contracts

## 1. Document Purpose

This document defines the MVP HTTP API contracts for Educational Lab Agent. It is the authoritative source for API versioning, request and response schemas, error contracts, RBAC endpoint mappings, idempotency behavior, file upload conventions, artifact download behavior, and job polling responses.

This document is planning-only. It does not create FastAPI applications, Pydantic models, database models, frontend pages, worker processes, or business logic.

## 2. API Versioning

All MVP HTTP endpoints use the `/api/v1` prefix.

Versioning rules:

- The first implementation uses only `/api/v1`.
- Backward-incompatible changes require a new major path prefix such as `/api/v2`.
- Additive response fields are allowed within `/api/v1` if existing clients can ignore them.
- Removed fields, renamed fields, changed enum values, or changed status-code semantics require a new major version.
- Deprecation notices should use response headers when a later version exists: `Deprecation: true`, `Sunset: <http-date>`, and `Link: </api/v2/...>; rel="successor-version"`.

## 3. ID Naming Rules

IDs are opaque strings. Clients must not parse timestamps, database keys, or embedded metadata from IDs.

| Resource | Prefix | Example |
| --- | --- | --- |
| Request | `req_` | `req_01H...` |
| User | `usr_` | `usr_01H...` |
| Experiment | `exp_` | `exp_01H...` |
| Dataset | `ds_` | `ds_01H...` |
| Generic job | `job_` | `job_01H...` |
| Analysis job | `anjob_` | `anjob_01H...` |
| Report | `rpt_` | `rpt_01H...` |
| Artifact | `art_` | `art_01H...` |
| Knowledge document | `kdoc_` | `kdoc_01H...` |
| Knowledge chunk | `chunk_` | `chunk_01H...` |
| Audit log entry | `aud_` | `aud_01H...` |

Common ID rules:

- Path parameters use `{id}` in route templates but field names use resource-specific names such as `experiment_id`, `dataset_id`, `job_id`, or `artifact_id`.
- Foreign keys in responses use explicit field names.
- IDs are stable for the lifetime of the resource.
- Deleted or archived resources must not reuse IDs.

## 4. Common JSON Response Format

JSON endpoints use a common response envelope.

Success envelope:

```json
{
  "data": {},
  "meta": {
    "request_id": "req_...",
    "api_version": "v1"
  }
}
```

List envelope:

```json
{
  "data": [],
  "meta": {
    "request_id": "req_...",
    "api_version": "v1",
    "pagination": {
      "page": 1,
      "page_size": 25,
      "total_count": 100,
      "has_next": true,
      "has_previous": false
    }
  }
}
```

File responses do not use the JSON envelope. Signed URL responses do use the JSON envelope.

## 5. Pagination

List endpoints use page-based pagination for MVP.

Query parameters:

| Field | Type | Required | Default | Notes |
| --- | --- | --- | --- | --- |
| `page` | integer | No | `1` | Must be greater than or equal to 1. |
| `page_size` | integer | No | `25` | Minimum 1, maximum 100. |
| `sort` | string | No | Endpoint-specific | Supported values must be documented per endpoint if more than `created_at_desc` is available. |

Paginated endpoints:

- `GET /api/v1/experiments`
- `GET /api/v1/experiments/{id}/artifacts`
- `GET /api/v1/knowledge/search`

## 6. Error Response Schema

Error responses use this schema for every JSON error.

```json
{
  "error": {
    "error_code": "VALIDATION_ERROR",
    "user_message": "The request could not be processed.",
    "developer_message": "Field 'title' is required.",
    "request_id": "req_...",
    "details": {}
  }
}
```

Required fields:

| Field | Type | Description |
| --- | --- | --- |
| `error_code` | string | Stable machine-readable error code. |
| `user_message` | string | Safe message for end users. |
| `developer_message` | string | Diagnostic message safe for logs and developer tools. |
| `request_id` | string | Request identifier for support and logs. |
| `details` | object | Structured context such as invalid fields, limits, or conflicting resources. |

Common error codes:

| Error code | Default HTTP status | Typical use |
| --- | --- | --- |
| `UNAUTHENTICATED` | 401 | Missing, invalid, or expired credentials. |
| `FORBIDDEN` | 403 | Authenticated user lacks RBAC permission. |
| `RESOURCE_NOT_FOUND` | 404 | Resource is missing or hidden from the caller. |
| `VALIDATION_ERROR` | 422 | Request body, query, or path parameter validation failed. |
| `INVALID_ID` | 422 | ID prefix or format is invalid. |
| `UNSUPPORTED_MEDIA_TYPE` | 415 | Request content type is not accepted. |
| `INVALID_FILE_TYPE` | 422 | Uploaded file extension or content type is not accepted. |
| `FILE_TOO_LARGE` | 413 | Uploaded file exceeds the configured MVP limit. |
| `METADATA_PARSE_ERROR` | 422 | Multipart metadata JSON cannot be parsed or validated. |
| `IDEMPOTENCY_KEY_REQUIRED` | 400 | Required idempotency key is missing. |
| `IDEMPOTENCY_KEY_REPLAY_CONFLICT` | 409 | Same idempotency key was reused with a different request payload. |
| `DUPLICATE_RESOURCE` | 409 | A create request conflicts with an existing resource. |
| `JOB_IN_PROGRESS` | 409 | A conflicting queued or running job already exists. |
| `JOB_NOT_CANCELABLE` | 409 | Job state does not allow cancellation. |
| `ARTIFACT_NOT_AVAILABLE` | 409 | Artifact is pending, failed, deleted, or superseded. |
| `DOWNLOAD_NOT_AUTHORIZED` | 403 | Artifact download authorization failed. |
| `RATE_LIMITED` | 429 | Request rate exceeds configured policy. |
| `INTERNAL_ERROR` | 500 | Unexpected server error. |

## 7. HTTP Status Code Guidelines

| Status | Use |
| --- | --- |
| 200 | Successful read, job cancellation, signed URL response, or synchronous metadata response. |
| 201 | Resource created, such as an experiment or dataset record. |
| 202 | Long-running job accepted and queued. |
| 204 | Reserved for future delete/archive operations with no body; not required for MVP endpoints in this document. |
| 400 | Required header or high-level request contract is missing. |
| 401 | Authentication failed or token missing. |
| 403 | Authentication succeeded but RBAC, project access, or artifact download authorization failed. |
| 404 | Resource does not exist or should be hidden from the caller. |
| 409 | State conflict, duplicate resource, idempotency replay conflict, or conflicting job in progress. |
| 413 | Uploaded file is too large. |
| 415 | Unsupported content type. |
| 422 | Request fields are syntactically valid JSON but semantically invalid. |
| 429 | Rate limit exceeded. |
| 500 | Unexpected server failure. |

## 8. Idempotency

State-changing endpoints that create resources or enqueue jobs require an `Idempotency-Key` header unless otherwise noted.

Header:

```text
Idempotency-Key: client-generated-opaque-key
```

Rules:

- The key is scoped to authenticated user, endpoint, method, and canonical request payload hash.
- Repeating the same request with the same key returns the original response.
- Reusing the same key with a different payload returns `IDEMPOTENCY_KEY_REPLAY_CONFLICT`.
- API-triggered jobs must persist the idempotency key on the job record.
- The minimum retention window for MVP is 24 hours.

Endpoints requiring idempotency:

- `POST /api/v1/experiments`
- `POST /api/v1/experiments/{id}/generate-design`
- `POST /api/v1/experiments/{id}/datasets`
- `POST /api/v1/datasets/{id}/analyze`
- `POST /api/v1/experiments/{id}/generate-report`
- `POST /api/v1/experiments/{id}/generate-ppt`

`POST /api/v1/jobs/{id}/cancel` is naturally idempotent by job state and does not require an idempotency key.

## 9. File Upload Contract

Dataset upload uses `multipart/form-data`.

Fields:

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `file` | file | Yes | CSV file bytes. |
| `metadata` | JSON string | No | Upload metadata and optional column mapping hints. |

`metadata` fields:

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `original_filename` | string | No | User-facing file name when different from multipart file name. |
| `column_mapping_hints` | object | No | Optional client hints such as `time_column` and `count_column`. |
| `notes` | string | No | Short user note about the dataset. |

Restrictions:

- Accepted extension: `.csv`.
- Accepted content types: `text/csv`, `application/csv`, and `application/vnd.ms-excel` when the file extension is `.csv`.
- MVP size limit: 25 MB unless deployment configuration sets a lower limit.
- Raw uploads are immutable after the raw dataset artifact is marked `available`.
- The server computes checksum and stores raw bytes before validation.
- CSV validation may be represented by a queued `validate_dataset` job.

Upload-specific errors:

- `INVALID_FILE_TYPE`
- `FILE_TOO_LARGE`
- `METADATA_PARSE_ERROR`
- `UNSUPPORTED_MEDIA_TYPE`
- `VALIDATION_ERROR`

## 10. Artifact Download Contract

Downloads must use Artifact Registry authorization before storage is resolved.

Supported delivery modes:

| Mode | Query | Response |
| --- | --- | --- |
| File response | `delivery=file` or omitted | Binary response with headers. |
| Signed URL | `delivery=signed_url` | JSON envelope containing a short-lived URL. |

File response headers:

- `Content-Type`: Based on artifact content type.
- `Content-Disposition`: `attachment; filename="<filename>"`.
- `X-Request-ID`: Request ID.
- `ETag`: Artifact checksum where available.

Supported content type mapping:

| Artifact type | Content-Type |
| --- | --- |
| `raw_dataset_csv`, `cleaned_dataset_csv` | `text/csv` |
| `validation_result_json`, `analysis_result_json`, `analysis_diagnostics_json`, `report_content_json`, `ppt_slide_model_json`, `job_log_json` | `application/json` |
| `chart_png` | `image/png` |
| `chart_svg` | `image/svg+xml` |
| `report_docx` | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| `report_pdf` | `application/pdf` |
| `pptx` | `application/vnd.openxmlformats-officedocument.presentationml.presentation` |

Signed URL response fields:

| Field | Type | Description |
| --- | --- | --- |
| `artifact_id` | string | Artifact being downloaded. |
| `delivery` | string | `signed_url`. |
| `url` | string | Short-lived URL. |
| `expires_at` | datetime | Expiration timestamp. MVP default maximum is 5 minutes. |
| `filename` | string | User-facing file name. |
| `content_type` | string | Download content type. |
| `checksum_sha256` | string | Artifact checksum where available. |

Download-specific errors:

- `FORBIDDEN`
- `DOWNLOAD_NOT_AUTHORIZED`
- `ARTIFACT_NOT_AVAILABLE`
- `RESOURCE_NOT_FOUND`

## 11. Job Polling Schema

Supported job states:

- `queued`
- `running`
- `succeeded`
- `failed`
- `canceled`

Common job response fields:

| Field | Type | Description |
| --- | --- | --- |
| `job_id` | string | Generic job ID. |
| `job_type` | string | One of `generate_design`, `validate_dataset`, `analyze_dataset`, `generate_report`, `export_report_pdf`, `generate_ppt`. |
| `status` | string | Supported job state. |
| `experiment_id` | string | Owning experiment. |
| `dataset_id` | string or null | Dataset context when applicable. |
| `requested_by` | string | User ID that requested the job. |
| `idempotency_key` | string or null | Original key for API-triggered jobs. |
| `progress_percent` | integer or null | 0 through 100 when known. |
| `progress_message` | string or null | Safe user-facing progress message. |
| `steps` | array | Optional step status list. |
| `output_artifact_ids` | array | Artifact IDs produced by succeeded jobs. |
| `error` | object or null | Error payload for failed jobs. |
| `cancellation_reason` | string or null | Safe reason for canceled jobs. |
| `created_at` | datetime | Creation time. |
| `started_at` | datetime or null | Start time. |
| `completed_at` | datetime or null | Completion time. |

Job step fields:

- `name`
- `status`
- `progress_percent`
- `message`
- `error`

Failed job `error` uses the common error response inner shape: `error_code`, `user_message`, `developer_message`, `request_id`, and `details`.

## 12. Common Resource Schemas

### 12.1 User Profile

| Field | Type |
| --- | --- |
| `user_id` | string |
| `email` | string |
| `name` | string |
| `role` | string |
| `institution` | string or null |
| `mvp_role_enabled` | boolean |

### 12.2 Experiment Summary

| Field | Type |
| --- | --- |
| `experiment_id` | string |
| `title` | string |
| `experiment_type` | string |
| `status` | string |
| `owner_id` | string |
| `participant_role` | string |
| `created_at` | datetime |
| `updated_at` | datetime |

### 12.3 Experiment Detail

Experiment detail includes all summary fields plus:

- `input_prompt`
- `generated_design_artifact_id`
- `latest_dataset_id`
- `latest_analysis_job_id`
- `latest_report_id`
- `artifact_counts`
- `allowed_actions`

`allowed_actions` is a server-provided usability hint. It is not a security boundary.

### 12.4 Dataset Metadata

| Field | Type |
| --- | --- |
| `dataset_id` | string |
| `experiment_id` | string |
| `uploader_id` | string |
| `filename` | string |
| `raw_artifact_id` | string |
| `cleaned_artifact_id` | string or null |
| `validation_result_artifact_id` | string or null |
| `schema` | object or null |
| `row_count` | integer or null |
| `analysis_status` | string |
| `created_at` | datetime |

### 12.5 Analysis Job Metadata

| Field | Type |
| --- | --- |
| `analysis_job_id` | string |
| `job_id` | string |
| `experiment_id` | string |
| `dataset_id` | string |
| `status` | string |
| `parameters` | object |
| `results_artifact_id` | string or null |
| `chart_artifact_ids` | array |
| `diagnostics_artifact_id` | string or null |
| `created_at` | datetime |
| `completed_at` | datetime or null |

### 12.6 Report Metadata

| Field | Type |
| --- | --- |
| `report_id` | string |
| `experiment_id` | string |
| `dataset_id` | string or null |
| `analysis_job_id` | string or null |
| `report_type` | string |
| `status` | string |
| `content_artifact_id` | string or null |
| `docx_artifact_id` | string or null |
| `pdf_artifact_id` | string or null |
| `pptx_artifact_id` | string or null |
| `template_version` | string |
| `created_at` | datetime |
| `updated_at` | datetime |

### 12.7 Artifact Metadata

| Field | Type |
| --- | --- |
| `artifact_id` | string |
| `artifact_type` | string |
| `status` | string |
| `experiment_id` | string |
| `dataset_id` | string or null |
| `job_id` | string or null |
| `created_by` | string |
| `storage_uri` | string or null |
| `filename` | string |
| `content_type` | string |
| `byte_size` | integer or null |
| `checksum_sha256` | string or null |
| `schema_version` | string or null |
| `template_version` | string or null |
| `source_artifact_ids` | array |
| `metadata` | object |
| `created_at` | datetime |
| `updated_at` | datetime |

The API must not expose raw object storage credentials or machine-local filesystem paths in artifact metadata.

### 12.8 Audit Event Contract

MVP audit or operational events are append-only. Full admin audit search is deferred.

| Field | Type |
| --- | --- |
| `audit_id` | string |
| `actor_id` | string |
| `action` | string |
| `target_type` | string |
| `target_id` | string |
| `experiment_id` | string or null |
| `request_id` | string |
| `metadata` | object |
| `created_at` | datetime |

## 13. Endpoint Contracts

Each endpoint below uses the `/api/v1` prefix.

### 13.1 `POST /api/v1/auth/login`

| Attribute | Value |
| --- | --- |
| Purpose | Authenticate a user for MVP local or configured auth. |
| Auth required | No |
| RBAC mapping | Pre-authentication endpoint; no RBAC matrix resource. |
| Audit log | Yes, security event for success and failure. |
| Job created | No |
| Idempotency required | No |

Request fields:

- `email`
- `password`

Response fields:

- `access_token`
- `token_type`
- `expires_at`
- `user`: User Profile

Typical errors:

- `VALIDATION_ERROR`
- `UNAUTHENTICATED`
- `FORBIDDEN` when role is deferred or reserved for MVP

### 13.2 `GET /api/v1/users/me`

| Attribute | Value |
| --- | --- |
| Purpose | Return the current authenticated user profile. |
| Auth required | Yes |
| RBAC mapping | Authenticated principal self-read; no project resource. |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Request fields:

- None beyond auth token.

Response fields:

- User Profile
- `allowed_global_actions`

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`

### 13.3 `POST /api/v1/experiments`

| Attribute | Value |
| --- | --- |
| Purpose | Create a muon lifetime experiment project. |
| Auth required | Yes |
| RBAC mapping | `experiment:create` |
| Audit log | Yes |
| Job created | No |
| Idempotency required | Yes |

Request fields:

- `title`
- `experiment_type`: MVP value `muon_lifetime`
- `input_prompt`

Response fields:

- Experiment Detail

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `VALIDATION_ERROR`
- `IDEMPOTENCY_KEY_REQUIRED`
- `IDEMPOTENCY_KEY_REPLAY_CONFLICT`
- `DUPLICATE_RESOURCE`

### 13.4 `GET /api/v1/experiments`

| Attribute | Value |
| --- | --- |
| Purpose | List experiments accessible to the current user. |
| Auth required | Yes |
| RBAC mapping | `experiment:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Query fields:

- `page`
- `page_size`
- `status`
- `experiment_type`
- `sort`

Response fields:

- Paginated list of Experiment Summary

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `VALIDATION_ERROR`

### 13.5 `GET /api/v1/experiments/{id}`

| Attribute | Value |
| --- | --- |
| Purpose | Get experiment detail for an accessible project. |
| Auth required | Yes |
| RBAC mapping | `experiment:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `exp_...`

Response fields:

- Experiment Detail

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `INVALID_ID`

### 13.6 `POST /api/v1/experiments/{id}/generate-design`

| Attribute | Value |
| --- | --- |
| Purpose | Queue experiment design generation. |
| Auth required | Yes |
| RBAC mapping | `experiment:generate_design` |
| Audit log | Yes |
| Job created | Yes, `generate_design` |
| Idempotency required | Yes |

Path fields:

- `id`: `exp_...`

Request fields:

- `prompt_options`
- `teaching_level`
- `language`
- `template_version`

Response fields:

- Job response for `generate_design`
- `experiment_id`

TASK-206 backend contract note:

- The Experiment Design Agent output contract validates and attaches structured design JSON to `experiment.generated_design_json` with `knowledge_refs` and `review_status`.
- TASK-206 does not add or change this FastAPI route; endpoint wiring and frontend flow remain outside the TASK-206 backend contract.

TASK-207 frontend flow note:

- The frontend experiment design flow builds request previews matching this endpoint and displays TASK-206 structured design JSON from contract-shaped project data.
- TASK-207 does not change this API contract or add persistence; real endpoint wiring remains tied to the documented backend route when the API layer is implemented.

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `VALIDATION_ERROR`
- `IDEMPOTENCY_KEY_REQUIRED`
- `JOB_IN_PROGRESS`

### 13.7 `POST /api/v1/experiments/{id}/datasets`

| Attribute | Value |
| --- | --- |
| Purpose | Upload a CSV dataset and queue validation. |
| Auth required | Yes |
| RBAC mapping | `dataset:upload` |
| Audit log | Yes |
| Job created | Yes, `validate_dataset` |
| Idempotency required | Yes |

Path fields:

- `id`: `exp_...`

Multipart fields:

- `file`
- `metadata`

Response fields:

- Dataset Metadata
- `validation_job`: Job response for `validate_dataset`

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `INVALID_FILE_TYPE`
- `FILE_TOO_LARGE`
- `METADATA_PARSE_ERROR`
- `UNSUPPORTED_MEDIA_TYPE`
- `IDEMPOTENCY_KEY_REQUIRED`

TASK-301 implementation note: the initial backend route is dependency-injected and storage-backed. It stores immutable raw CSV bytes, creates Dataset Metadata, creates a raw `raw_dataset_csv` artifact record, and returns a queued `validate_dataset` job. CSV content validation, schema detection, cleaned artifacts, and analysis execution remain deferred to TASK-302 and later tasks.

TASK-302 implementation note: uploads now run dependency-free CSV validation and schema detection before returning. The Dataset Metadata `schema`, `row_count`, and `analysis_status` fields carry validation status, detected encoding, delimiter, source format, column roles and units, row count, and user-readable issue diagnostics. `validation_result_artifact_id` remains null; the raw CSV artifact is still stored immutably.

TASK-303 implementation note: validated datasets can now produce a separate `cleaned_dataset_csv` artifact through the backend cleaning service. The service updates Dataset Metadata `cleaned_artifact_id`, `schema.cleaned_dataset_artifact_id`, `schema.row_count_cleaned`, and validation-linked cleaning metadata. TASK-303 does not add a new public API route or start analysis jobs.

TASK-304 implementation note: the backend now has a service-layer analysis executor that can enqueue and execute `analyze_dataset` jobs from TASK-303 cleaned datasets, persist `analysis_result_json` outputs on success, and persist `analysis_diagnostics_json` outputs on failure. TASK-304 does not add the public `POST /api/v1/datasets/{id}/analyze` or `GET /api/v1/analysis-jobs/{id}` routes; those contracts remain the target for later API implementation work.

TASK-305 implementation note: the service-layer analysis executor now adds deterministic lifetime histogram data and a static SVG `chart_svg` artifact when an `analyze_dataset` job succeeds. The result JSON includes `histogram`, `chart_artifact_ids`, and `charts` metadata, while the analysis job record and generic job output artifact IDs link the same chart artifact. TASK-305 does not add public analysis routes, frontend behavior, fitting results, reports, PPT outputs, or database persistence.

TASK-307 implementation note: the backend now exposes a dependency-injected `GET /api/v1/analysis-jobs/{id}/result` route for persisted analysis review data. The response returns analysis job metadata, generic job metadata, the result artifact metadata, stored `analysis_result_json`, and linked chart artifact metadata. The route reads persisted JSON and Artifact Registry metadata only; it does not recompute histogram, fit, uncertainty, residual, fitted-count, or chi-square values. The frontend TASK-307 review UI consumes the same response shape through a persisted fixture until live API integration is introduced.

### 13.8 `GET /api/v1/datasets/{id}`

| Attribute | Value |
| --- | --- |
| Purpose | Get dataset metadata and validation state. |
| Auth required | Yes |
| RBAC mapping | `dataset:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `ds_...`

Response fields:

- Dataset Metadata

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `INVALID_ID`

### 13.9 `POST /api/v1/datasets/{id}/analyze`

| Attribute | Value |
| --- | --- |
| Purpose | Queue deterministic analysis for a validated dataset. |
| Auth required | Yes |
| RBAC mapping | `dataset:run_analysis` |
| Audit log | Yes |
| Job created | Yes, `analyze_dataset` and an `analysis_job` record |
| Idempotency required | Yes |

Path fields:

- `id`: `ds_...`

Request fields:

- `fit_model`
- `fit_range`
- `background_model`
- `binning`
- `analysis_parameters`

Response fields:

- Analysis Job Metadata
- `job`: Job response for `analyze_dataset`

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `VALIDATION_ERROR`
- `JOB_IN_PROGRESS`
- `IDEMPOTENCY_KEY_REQUIRED`

### 13.10 `GET /api/v1/analysis-jobs/{id}`

| Attribute | Value |
| --- | --- |
| Purpose | Get analysis-specific job metadata and outputs. |
| Auth required | Yes |
| RBAC mapping | `analysis_job:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `anjob_...`

Response fields:

- Analysis Job Metadata
- `job`: Job response

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `INVALID_ID`

### 13.10.1 `GET /api/v1/analysis-jobs/{id}/result`

| Attribute | Value |
| --- | --- |
| Purpose | Get persisted analysis result JSON and chart artifact metadata for review UI display. |
| Auth required | Yes |
| RBAC mapping | `analysis_job:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `anjob_...`

Response fields:

- `schema_version`: `analysis_result_review.v1`
- `analysis_job`: Analysis Job Metadata
- `job`: Job response for the generic `analyze_dataset` job
- `result_artifact`: Artifact Metadata for the `analysis_result_json` artifact
- `analysis_result_json`: Stored analysis result JSON object, including persisted `histogram`, `fit`, `fit_quality`, `residuals`, `normalized_residuals`, `fitted_counts`, `diagnostic_codes`, `chart_artifact_ids`, and `charts`
- `chart_artifacts`: array of Artifact Metadata for linked `chart_png` or `chart_svg` artifacts

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `INVALID_ANALYSIS_JOB_ID`
- `ANALYSIS_JOB_NOT_FOUND`
- `ANALYSIS_RESULT_NOT_READY`
- `ANALYSIS_RESULT_ARTIFACT_NOT_FOUND`
- `ANALYSIS_RESULT_OBJECT_NOT_FOUND`
- `ANALYSIS_RESULT_JSON_INVALID`

### 13.11 `GET /api/v1/jobs/{id}`

| Attribute | Value |
| --- | --- |
| Purpose | Poll generic job status. |
| Auth required | Yes |
| RBAC mapping | `job:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `job_...`

Response fields:

- Job response

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `INVALID_ID`

### 13.12 `POST /api/v1/jobs/{id}/cancel`

| Attribute | Value |
| --- | --- |
| Purpose | Cancel a queued or running job when cancellation is supported. |
| Auth required | Yes |
| RBAC mapping | `job:cancel_job` |
| Audit log | Yes |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `job_...`

Request fields:

- `reason`

Response fields:

- Job response with status `canceled` when cancellation succeeds

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `JOB_NOT_CANCELABLE`
- `VALIDATION_ERROR`

### 13.13 `POST /api/v1/experiments/{id}/generate-report`

| Attribute | Value |
| --- | --- |
| Purpose | Queue report content generation and DOCX/PDF export. |
| Auth required | Yes |
| RBAC mapping | `experiment:generate_report` |
| Audit log | Yes |
| Job created | Yes, `generate_report` |
| Idempotency required | Yes |

Path fields:

- `id`: `exp_...`

Request fields:

- `dataset_id`
- `analysis_job_id`
- `template_version`
- `export_formats`: allowed values `docx`, `pdf`
- `language`

Response fields:

- Report Metadata
- `job`: Job response for `generate_report`

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `VALIDATION_ERROR`
- `JOB_IN_PROGRESS`
- `IDEMPOTENCY_KEY_REQUIRED`

### 13.14 `POST /api/v1/experiments/{id}/generate-ppt`

| Attribute | Value |
| --- | --- |
| Purpose | Queue PPT slide model and PPTX generation. |
| Auth required | Yes |
| RBAC mapping | `experiment:generate_ppt` |
| Audit log | Yes |
| Job created | Yes, `generate_ppt` |
| Idempotency required | Yes |

Path fields:

- `id`: `exp_...`

Request fields:

- `dataset_id`
- `analysis_job_id`
- `template_version`
- `language`

Response fields:

- Report Metadata with PPT artifact fields
- `job`: Job response for `generate_ppt`

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `VALIDATION_ERROR`
- `JOB_IN_PROGRESS`
- `IDEMPOTENCY_KEY_REQUIRED`

### 13.15 `GET /api/v1/reports/{id}`

| Attribute | Value |
| --- | --- |
| Purpose | Get report or PPT generation metadata. |
| Auth required | Yes |
| RBAC mapping | `report:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `rpt_...`

Response fields:

- Report Metadata

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `INVALID_ID`

### 13.16 `GET /api/v1/reports/{id}/download`

| Attribute | Value |
| --- | --- |
| Purpose | Download a report-related artifact by report ID and format. |
| Auth required | Yes |
| RBAC mapping | `report:download`, then artifact authorization |
| Audit log | Yes |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `rpt_...`

Query fields:

- `format`: `docx`, `pdf`, or `pptx`
- `delivery`: `file` or `signed_url`

Response fields:

- File response, or signed URL envelope

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `DOWNLOAD_NOT_AUTHORIZED`
- `ARTIFACT_NOT_AVAILABLE`
- `VALIDATION_ERROR`

### 13.17 `GET /api/v1/artifacts/{id}`

| Attribute | Value |
| --- | --- |
| Purpose | Get artifact registry metadata without file bytes. |
| Auth required | Yes |
| RBAC mapping | `generated_artifact:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `art_...`

Response fields:

- Artifact Metadata

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `INVALID_ID`

### 13.18 `GET /api/v1/artifacts/{id}/download`

| Attribute | Value |
| --- | --- |
| Purpose | Download artifact bytes or request a signed URL. |
| Auth required | Yes |
| RBAC mapping | `generated_artifact:download` |
| Audit log | Yes |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `art_...`

Query fields:

- `delivery`: `file` or `signed_url`

Response fields:

- File response, or signed URL envelope

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `DOWNLOAD_NOT_AUTHORIZED`
- `ARTIFACT_NOT_AVAILABLE`

### 13.19 `GET /api/v1/experiments/{id}/artifacts`

| Attribute | Value |
| --- | --- |
| Purpose | List artifacts for an accessible experiment. |
| Auth required | Yes |
| RBAC mapping | `generated_artifact:read` with `experiment:read` project scope |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Path fields:

- `id`: `exp_...`

Query fields:

- `page`
- `page_size`
- `artifact_type`
- `status`
- `dataset_id`
- `job_id`
- `sort`

Response fields:

- Paginated list of Artifact Metadata

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `RESOURCE_NOT_FOUND`
- `VALIDATION_ERROR`

### 13.20 `GET /api/v1/knowledge/search`

| Attribute | Value |
| --- | --- |
| Purpose | Search approved knowledge chunks for MVP experiment generation and review. |
| Auth required | Yes |
| RBAC mapping | `knowledge_document:read` |
| Audit log | No |
| Job created | No |
| Idempotency required | No |

Query fields:

- `query`
- `experiment_type`
- `topic`
- `language`
- `page`
- `page_size`

Status policy:

- The MVP public API searches `approved` knowledge only.
- Draft seed retrieval is an internal development workflow using `build_development_draft_retrieval_query`; it is not exposed as a public status selector.
- Outputs grounded in `draft_review_required` knowledge must remain review-required and must not be presented as approved teaching material.
- TASK-206 design JSON carries this as `review_status: draft_review_required`.

Response fields:

- Paginated list of:
  - `knowledge_chunk_id`
  - `document_id`
  - `source_path`
  - `title`
  - `section_title`
  - `snippet`
  - `metadata`
  - `version`

Typical errors:

- `UNAUTHENTICATED`
- `FORBIDDEN`
- `VALIDATION_ERROR`

## 14. Endpoint RBAC Summary

| Endpoint | RBAC mapping |
| --- | --- |
| `POST /api/v1/auth/login` | Pre-authentication |
| `GET /api/v1/users/me` | Authenticated principal self-read |
| `POST /api/v1/experiments` | `experiment:create` |
| `GET /api/v1/experiments` | `experiment:read` |
| `GET /api/v1/experiments/{id}` | `experiment:read` |
| `POST /api/v1/experiments/{id}/generate-design` | `experiment:generate_design` |
| `POST /api/v1/experiments/{id}/datasets` | `dataset:upload` |
| `GET /api/v1/datasets/{id}` | `dataset:read` |
| `POST /api/v1/datasets/{id}/analyze` | `dataset:run_analysis` |
| `GET /api/v1/analysis-jobs/{id}` | `analysis_job:read` |
| `GET /api/v1/analysis-jobs/{id}/result` | `analysis_job:read` |
| `GET /api/v1/jobs/{id}` | `job:read` |
| `POST /api/v1/jobs/{id}/cancel` | `job:cancel_job` |
| `POST /api/v1/experiments/{id}/generate-report` | `experiment:generate_report` |
| `POST /api/v1/experiments/{id}/generate-ppt` | `experiment:generate_ppt` |
| `GET /api/v1/reports/{id}` | `report:read` |
| `GET /api/v1/reports/{id}/download` | `report:download` plus artifact authorization |
| `GET /api/v1/artifacts/{id}` | `generated_artifact:read` |
| `GET /api/v1/artifacts/{id}/download` | `generated_artifact:download` |
| `GET /api/v1/experiments/{id}/artifacts` | `generated_artifact:read` with `experiment:read` scope |
| `GET /api/v1/knowledge/search` | `knowledge_document:read` |

## 15. TASK-105 Completion Checklist

- [x] API versioning conventions are defined.
- [x] Common ID naming and prefix conventions are defined.
- [x] Common response envelope and pagination format are defined.
- [x] Common error response schema is defined with stable error codes, user message, developer message, request ID, and details.
- [x] HTTP status code usage guidelines are defined.
- [x] Idempotency key requirements are defined for generate, analyze, export, upload, and create endpoints.
- [x] Multipart upload conventions and upload error cases are defined.
- [x] Artifact download authorization and file or signed URL behavior are defined.
- [x] Job polling schema and supported job states are defined.
- [x] All MVP endpoints requested for TASK-105 are documented.
- [x] Every endpoint has explicit auth, RBAC, audit, job, request, response, and typical error behavior.
