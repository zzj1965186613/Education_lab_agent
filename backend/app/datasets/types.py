"""Dataset enum definitions for upload and analysis state."""

from enum import Enum


class DatasetAnalysisStatus(str, Enum):
    NOT_STARTED = "not_started"
    VALIDATION_FAILED = "validation_failed"
    VALIDATED = "validated"
    ANALYSIS_QUEUED = "analysis_queued"
    ANALYSIS_RUNNING = "analysis_running"
    ANALYSIS_READY = "analysis_ready"
    ANALYSIS_FAILED = "analysis_failed"

