"""Job System enum definitions.

These values mirror the MVP job types and job lifecycle states documented in
``docs/02_TECH_SPEC.md``.
"""

from enum import Enum


class JobType(str, Enum):
    GENERATE_DESIGN = "generate_design"
    VALIDATE_DATASET = "validate_dataset"
    ANALYZE_DATASET = "analyze_dataset"
    GENERATE_REPORT = "generate_report"
    EXPORT_REPORT_PDF = "export_report_pdf"
    GENERATE_PPT = "generate_ppt"


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"


TERMINAL_JOB_STATUSES = frozenset(
    {
        JobStatus.SUCCEEDED,
        JobStatus.FAILED,
        JobStatus.CANCELED,
    }
)

