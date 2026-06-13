"""Audit event action and target type definitions."""

from enum import Enum


class AuditAction(str, Enum):
    AUTH_LOGIN_SUCCEEDED = "auth.login_succeeded"
    AUTH_LOGIN_FAILED = "auth.login_failed"
    EXPERIMENT_CREATED = "experiment.created"
    EXPERIMENT_UPDATED = "experiment.updated"
    DATASET_UPLOADED = "dataset.uploaded"
    DATASET_VALIDATION_FAILED = "dataset.validation_failed"
    JOB_CREATED = "job.created"
    JOB_CANCELED = "job.canceled"
    JOB_SUCCEEDED = "job.succeeded"
    JOB_FAILED = "job.failed"
    ARTIFACT_CREATED = "artifact.created"
    ARTIFACT_DOWNLOADED = "artifact.downloaded"
    PERMISSION_DENIED = "permission.denied"
    REPORT_GENERATED = "report.generated"
    PPT_GENERATED = "ppt.generated"


class AuditTargetType(str, Enum):
    USER = "user"
    EXPERIMENT = "experiment"
    DATASET = "dataset"
    JOB = "job"
    ANALYSIS_JOB = "analysis_job"
    GENERATED_ARTIFACT = "generated_artifact"
    REPORT = "report"
    KNOWLEDGE_DOCUMENT = "knowledge_document"
    SYSTEM = "system"


def coerce_audit_action(value: AuditAction | str) -> AuditAction:
    try:
        return AuditAction(value)
    except ValueError as exc:
        raise ValueError(f"Unsupported audit action: {value!r}") from exc


def coerce_audit_target_type(value: AuditTargetType | str) -> AuditTargetType:
    try:
        return AuditTargetType(value)
    except ValueError as exc:
        raise ValueError(f"Unsupported audit target_type: {value!r}") from exc
