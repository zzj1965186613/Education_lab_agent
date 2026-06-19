"""Analysis job execution domain foundation."""

from .models import AnalysisJobRecord, AnalysisJobValidationError
from .repository import (
    AnalysisJobConflictError,
    AnalysisJobNotFoundError,
    AnalysisJobRepository,
    InMemoryAnalysisJobRepository,
)
from .results import (
    ANALYSIS_RESULT_REVIEW_SCHEMA_VERSION,
    AnalysisResultRetrievalError,
    AnalysisResultReviewService,
    PersistedAnalysisResult,
    serialize_analysis_job_metadata,
    serialize_artifact_metadata,
    serialize_job_metadata,
)
from .charts import (
    CHART_SCHEMA_VERSION,
    HISTOGRAM_SCHEMA_VERSION,
    LIFETIME_HISTOGRAM_CHART_NAME,
    LIFETIME_HISTOGRAM_CHART_TYPE,
    SVG_CONTENT_TYPE,
)
from .fitting import EXPONENTIAL_FIT_ENGINE_VERSION, EXPONENTIAL_FIT_SCHEMA_VERSION
from .service import (
    ANALYSIS_DIAGNOSTICS_SCHEMA_VERSION,
    ANALYSIS_RESULT_SCHEMA_VERSION,
    ANALYSIS_SERVICE_VERSION,
    AnalysisExecutionResult,
    AnalysisJobExecutionError,
    AnalysisJobExecutionService,
    QueuedAnalysisJob,
)

__all__ = [
    "ANALYSIS_DIAGNOSTICS_SCHEMA_VERSION",
    "ANALYSIS_RESULT_SCHEMA_VERSION",
    "ANALYSIS_RESULT_REVIEW_SCHEMA_VERSION",
    "ANALYSIS_SERVICE_VERSION",
    "AnalysisExecutionResult",
    "AnalysisJobConflictError",
    "AnalysisJobExecutionError",
    "AnalysisJobExecutionService",
    "AnalysisJobNotFoundError",
    "AnalysisJobRecord",
    "AnalysisJobRepository",
    "AnalysisJobValidationError",
    "AnalysisResultRetrievalError",
    "AnalysisResultReviewService",
    "CHART_SCHEMA_VERSION",
    "EXPONENTIAL_FIT_ENGINE_VERSION",
    "EXPONENTIAL_FIT_SCHEMA_VERSION",
    "HISTOGRAM_SCHEMA_VERSION",
    "InMemoryAnalysisJobRepository",
    "LIFETIME_HISTOGRAM_CHART_NAME",
    "LIFETIME_HISTOGRAM_CHART_TYPE",
    "PersistedAnalysisResult",
    "QueuedAnalysisJob",
    "SVG_CONTENT_TYPE",
    "serialize_analysis_job_metadata",
    "serialize_artifact_metadata",
    "serialize_job_metadata",
]
