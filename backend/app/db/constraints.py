"""Shared schema constraint values for static validation."""

USER_ROLES = (
    "instructor",
    "teaching_assistant",
    "student",
    "lab_administrator",
    "knowledge_curator",
    "system_administrator",
)

EXPERIMENT_STATUSES = (
    "draft",
    "generating_design",
    "design_ready",
    "dataset_uploaded",
    "analysis_running",
    "analysis_ready",
    "report_ready",
    "ppt_ready",
    "archived",
    "failed",
)

DATASET_ANALYSIS_STATUSES = (
    "not_started",
    "validation_failed",
    "validated",
    "analysis_queued",
    "analysis_running",
    "analysis_ready",
    "analysis_failed",
)

ANALYSIS_JOB_STATUSES = (
    "queued",
    "running",
    "succeeded",
    "failed",
    "canceled",
)

REPORT_TYPES = (
    "experiment_report",
    "courseware_ppt",
)

REPORT_STATUSES = (
    "draft",
    "generating",
    "available",
    "failed",
    "superseded",
)

PARTICIPANT_ACCESS_LEVELS = (
    "owner",
    "editor",
    "viewer",
)

