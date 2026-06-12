"""Job System domain foundation."""

from .models import JobError, JobRecord, JobValidationError
from .repository import (
    InMemoryJobRepository,
    JobConflictError,
    JobNotFoundError,
    JobRepository,
)
from .service import JobService, JobStateTransitionError
from .types import JobStatus, JobType

__all__ = [
    "InMemoryJobRepository",
    "JobConflictError",
    "JobError",
    "JobNotFoundError",
    "JobRecord",
    "JobRepository",
    "JobService",
    "JobStateTransitionError",
    "JobStatus",
    "JobType",
    "JobValidationError",
]

