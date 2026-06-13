-- Educational Lab Agent initial PostgreSQL schema baseline.
-- This migration is reviewable SQL only for TASK-111; it is not executed by tests.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY CHECK (id ~ '^usr_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    institution TEXT,
    auth_provider TEXT,
    password_hash TEXT NOT NULL CHECK (length(trim(password_hash)) > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT users_role_check CHECK (
        role IN (
            'instructor',
            'teaching_assistant',
            'student',
            'lab_administrator',
            'knowledge_curator',
            'system_administrator'
        )
    )
);

CREATE TABLE IF NOT EXISTS experiments (
    id TEXT PRIMARY KEY CHECK (id ~ '^exp_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    owner_id TEXT NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    experiment_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    input_prompt TEXT,
    generated_design_json JSONB,
    knowledge_refs_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT experiments_status_check CHECK (
        status IN (
            'draft',
            'generating_design',
            'design_ready',
            'dataset_uploaded',
            'analysis_running',
            'analysis_ready',
            'report_ready',
            'ppt_ready',
            'archived',
            'failed'
        )
    ),
    CONSTRAINT experiments_type_check CHECK (
        experiment_type IN ('muon_lifetime', 'muon_velocity', 'muon_flux')
    )
);

CREATE TABLE IF NOT EXISTS experiment_participants (
    id TEXT PRIMARY KEY CHECK (id ~ '^part_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    access_level TEXT NOT NULL DEFAULT 'editor',
    added_by TEXT REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT experiment_participants_role_check CHECK (
        role IN ('instructor', 'teaching_assistant')
    ),
    CONSTRAINT experiment_participants_access_level_check CHECK (
        access_level IN ('owner', 'editor', 'viewer')
    ),
    CONSTRAINT experiment_participants_unique_user UNIQUE (experiment_id, user_id)
);

CREATE TABLE IF NOT EXISTS datasets (
    id TEXT PRIMARY KEY CHECK (id ~ '^ds_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    uploader_id TEXT NOT NULL REFERENCES users(id),
    filename TEXT NOT NULL,
    file_uri TEXT NOT NULL,
    cleaned_file_uri TEXT,
    schema_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    row_count INTEGER CHECK (row_count IS NULL OR row_count >= 0),
    analysis_status TEXT NOT NULL DEFAULT 'not_started',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT datasets_analysis_status_check CHECK (
        analysis_status IN (
            'not_started',
            'validation_failed',
            'validated',
            'analysis_queued',
            'analysis_running',
            'analysis_ready',
            'analysis_failed'
        )
    ),
    CONSTRAINT datasets_file_uri_relative_check CHECK (
        file_uri !~ '^[A-Za-z]:'
        AND file_uri !~ '^/'
        AND file_uri !~ '\\'
        AND file_uri !~ '(^|/)\\.\\.(/|$)'
    ),
    CONSTRAINT datasets_cleaned_file_uri_relative_check CHECK (
        cleaned_file_uri IS NULL
        OR (
            cleaned_file_uri !~ '^[A-Za-z]:'
            AND cleaned_file_uri !~ '^/'
            AND cleaned_file_uri !~ '\\'
            AND cleaned_file_uri !~ '(^|/)\\.\\.(/|$)'
        )
    )
);

CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY CHECK (id ~ '^job_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    job_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    dataset_id TEXT REFERENCES datasets(id) ON DELETE SET NULL,
    requested_by TEXT NOT NULL,
    input_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    output_artifact_ids_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    error_json JSONB,
    idempotency_key TEXT,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    canceled_at TIMESTAMPTZ,
    CONSTRAINT jobs_type_check CHECK (
        job_type IN (
            'generate_design',
            'validate_dataset',
            'analyze_dataset',
            'generate_report',
            'export_report_pdf',
            'generate_ppt'
        )
    ),
    CONSTRAINT jobs_status_check CHECK (
        status IN ('queued', 'running', 'succeeded', 'failed', 'canceled')
    ),
    CONSTRAINT jobs_attempts_check CHECK (
        attempt_count >= 0 AND max_attempts >= 1 AND attempt_count <= max_attempts
    ),
    CONSTRAINT jobs_terminal_timestamp_check CHECK (
        (status <> 'succeeded' OR completed_at IS NOT NULL)
        AND (status <> 'failed' OR (completed_at IS NOT NULL AND error_json IS NOT NULL))
        AND (status <> 'canceled' OR canceled_at IS NOT NULL)
    )
);

CREATE UNIQUE INDEX IF NOT EXISTS jobs_idempotency_scope_idx
    ON jobs (
        job_type,
        experiment_id,
        COALESCE(dataset_id, ''),
        requested_by,
        idempotency_key
    )
    WHERE idempotency_key IS NOT NULL;

CREATE TABLE IF NOT EXISTS generated_artifacts (
    id TEXT PRIMARY KEY CHECK (id ~ '^art_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    artifact_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    dataset_id TEXT REFERENCES datasets(id) ON DELETE SET NULL,
    job_id TEXT REFERENCES jobs(id) ON DELETE SET NULL,
    created_by TEXT NOT NULL,
    storage_uri TEXT,
    content_type TEXT NOT NULL,
    filename TEXT,
    byte_size BIGINT CHECK (byte_size IS NULL OR byte_size >= 0),
    checksum_sha256 TEXT,
    schema_version TEXT,
    template_version TEXT,
    source_artifact_ids_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT generated_artifacts_type_check CHECK (
        artifact_type IN (
            'raw_dataset_csv',
            'cleaned_dataset_csv',
            'validation_result_json',
            'experiment_design_json',
            'analysis_result_json',
            'analysis_diagnostics_json',
            'chart_png',
            'chart_svg',
            'report_content_json',
            'report_docx',
            'report_pdf',
            'ppt_slide_model_json',
            'pptx',
            'job_log_json'
        )
    ),
    CONSTRAINT generated_artifacts_status_check CHECK (
        status IN ('pending', 'available', 'superseded', 'failed', 'deleted')
    ),
    CONSTRAINT generated_artifacts_checksum_sha256_check CHECK (
        checksum_sha256 IS NULL OR checksum_sha256 ~ '^[0-9A-Fa-f]{64}$'
    ),
    CONSTRAINT generated_artifacts_storage_uri_relative_check CHECK (
        storage_uri IS NULL
        OR (
            storage_uri !~ '^[A-Za-z]:'
            AND storage_uri !~ '^/'
            AND storage_uri !~ '\\'
            AND storage_uri !~ '(^|/)\\.\\.(/|$)'
        )
    ),
    CONSTRAINT generated_artifacts_json_schema_version_check CHECK (
        artifact_type NOT IN (
            'validation_result_json',
            'experiment_design_json',
            'analysis_result_json',
            'analysis_diagnostics_json',
            'report_content_json',
            'ppt_slide_model_json',
            'job_log_json'
        )
        OR schema_version IS NOT NULL
    )
);

CREATE TABLE IF NOT EXISTS analysis_jobs (
    id TEXT PRIMARY KEY CHECK (id ~ '^anjob_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    job_id TEXT NOT NULL UNIQUE REFERENCES jobs(id) ON DELETE CASCADE,
    experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    dataset_id TEXT NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'queued',
    parameters_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    results_artifact_id TEXT REFERENCES generated_artifacts(id) ON DELETE SET NULL,
    chart_artifact_ids_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    diagnostics_artifact_id TEXT REFERENCES generated_artifacts(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    CONSTRAINT analysis_jobs_status_check CHECK (
        status IN ('queued', 'running', 'succeeded', 'failed', 'canceled')
    )
);

CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY CHECK (id ~ '^rpt_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    dataset_id TEXT REFERENCES datasets(id) ON DELETE SET NULL,
    analysis_job_id TEXT REFERENCES analysis_jobs(id) ON DELETE SET NULL,
    report_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    content_artifact_id TEXT REFERENCES generated_artifacts(id) ON DELETE SET NULL,
    docx_artifact_id TEXT REFERENCES generated_artifacts(id) ON DELETE SET NULL,
    pdf_artifact_id TEXT REFERENCES generated_artifacts(id) ON DELETE SET NULL,
    pptx_artifact_id TEXT REFERENCES generated_artifacts(id) ON DELETE SET NULL,
    template_version TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT reports_type_check CHECK (
        report_type IN ('experiment_report', 'courseware_ppt')
    ),
    CONSTRAINT reports_status_check CHECK (
        status IN ('draft', 'generating', 'available', 'failed', 'superseded')
    )
);

CREATE TABLE IF NOT EXISTS knowledge_documents (
    id TEXT PRIMARY KEY CHECK (id ~ '^kdoc_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    source_path TEXT NOT NULL,
    title TEXT NOT NULL,
    topic TEXT NOT NULL,
    experiment_type TEXT,
    language TEXT NOT NULL DEFAULT 'en',
    version TEXT NOT NULL,
    checksum TEXT NOT NULL CHECK (checksum ~ '^[0-9A-Fa-f]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT knowledge_documents_source_path_relative_check CHECK (
        source_path !~ '^[A-Za-z]:'
        AND source_path !~ '^/'
        AND source_path !~ '\\'
        AND source_path !~ '(^|/)\\.\\.(/|$)'
    )
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id TEXT PRIMARY KEY CHECK (id ~ '^chunk_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    document_id TEXT NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    section_title TEXT NOT NULL,
    chunk_text TEXT NOT NULL,
    embedding vector(1536),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    version TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY CHECK (id ~ '^aud_[A-Za-z0-9][A-Za-z0-9_-]*$'),
    actor_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT,
    experiment_id TEXT REFERENCES experiments(id) ON DELETE SET NULL,
    dataset_id TEXT REFERENCES datasets(id) ON DELETE SET NULL,
    job_id TEXT REFERENCES jobs(id) ON DELETE SET NULL,
    artifact_id TEXT REFERENCES generated_artifacts(id) ON DELETE SET NULL,
    request_id TEXT,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT audit_logs_action_check CHECK (
        action IN (
            'auth.login_succeeded',
            'auth.login_failed',
            'experiment.created',
            'experiment.updated',
            'dataset.uploaded',
            'dataset.validation_failed',
            'job.created',
            'job.canceled',
            'job.succeeded',
            'job.failed',
            'artifact.created',
            'artifact.downloaded',
            'permission.denied',
            'report.generated',
            'ppt.generated'
        )
    ),
    CONSTRAINT audit_logs_target_type_check CHECK (
        target_type IN (
            'user',
            'experiment',
            'dataset',
            'job',
            'analysis_job',
            'generated_artifact',
            'report',
            'knowledge_document',
            'system'
        )
    ),
    CONSTRAINT audit_logs_target_id_required_check CHECK (
        target_type = 'system' OR target_id IS NOT NULL
    )
);

CREATE INDEX IF NOT EXISTS experiments_owner_id_idx ON experiments(owner_id);
CREATE INDEX IF NOT EXISTS datasets_experiment_id_idx ON datasets(experiment_id);
CREATE INDEX IF NOT EXISTS jobs_experiment_id_idx ON jobs(experiment_id);
CREATE INDEX IF NOT EXISTS jobs_status_idx ON jobs(status);
CREATE INDEX IF NOT EXISTS generated_artifacts_experiment_id_idx ON generated_artifacts(experiment_id);
CREATE INDEX IF NOT EXISTS generated_artifacts_job_id_idx ON generated_artifacts(job_id);
CREATE INDEX IF NOT EXISTS knowledge_chunks_document_id_idx ON knowledge_chunks(document_id);
CREATE INDEX IF NOT EXISTS audit_logs_actor_id_idx ON audit_logs(actor_id);
CREATE INDEX IF NOT EXISTS audit_logs_experiment_id_idx ON audit_logs(experiment_id);
CREATE INDEX IF NOT EXISTS audit_logs_target_idx ON audit_logs(target_type, target_id);
