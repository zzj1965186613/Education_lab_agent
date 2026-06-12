"""Job System repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import JobRecord
from .types import JobType


IdempotencyScope = tuple[JobType, str, str | None, str, str]


class JobNotFoundError(LookupError):
    """Raised when a job id does not exist."""


class JobConflictError(ValueError):
    """Raised when a job id already exists."""


class JobRepository(Protocol):
    """Storage-independent job metadata repository."""

    def add(self, job: JobRecord) -> JobRecord:
        """Persist a new job record."""

    def get(self, job_id: str) -> JobRecord:
        """Return a job by id."""

    def update(self, job: JobRecord) -> JobRecord:
        """Replace an existing job record."""

    def list_all(self) -> list[JobRecord]:
        """List all jobs in repository order."""

    def list_by_experiment(self, experiment_id: str) -> list[JobRecord]:
        """List jobs owned by an experiment."""

    def find_by_idempotency_scope(self, scope: IdempotencyScope) -> JobRecord | None:
        """Return a job matching an idempotency scope, if present."""


class InMemoryJobRepository:
    """In-memory repository for unit tests and early service validation."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._idempotency_index: dict[IdempotencyScope, str] = {}

    def add(self, job: JobRecord) -> JobRecord:
        if job.id in self._jobs:
            raise JobConflictError(f"Job already exists: {job.id}")

        self._jobs[job.id] = job
        scope = self._scope_for(job)
        if scope is not None:
            self._idempotency_index[scope] = job.id

        return job

    def get(self, job_id: str) -> JobRecord:
        try:
            return self._jobs[job_id]
        except KeyError as exc:
            raise JobNotFoundError(f"Job not found: {job_id}") from exc

    def update(self, job: JobRecord) -> JobRecord:
        if job.id not in self._jobs:
            raise JobNotFoundError(f"Job not found: {job.id}")

        self._jobs[job.id] = job
        scope = self._scope_for(job)
        if scope is not None:
            self._idempotency_index[scope] = job.id

        return job

    def list_all(self) -> list[JobRecord]:
        return list(self._jobs.values())

    def list_by_experiment(self, experiment_id: str) -> list[JobRecord]:
        return [
            job
            for job in self._jobs.values()
            if job.experiment_id == experiment_id
        ]

    def find_by_idempotency_scope(self, scope: IdempotencyScope) -> JobRecord | None:
        job_id = self._idempotency_index.get(scope)
        if job_id is None:
            return None

        return self._jobs[job_id]

    @staticmethod
    def _scope_for(job: JobRecord) -> IdempotencyScope | None:
        if job.idempotency_key is None:
            return None

        return (
            job.job_type,
            job.experiment_id,
            job.dataset_id,
            job.requested_by,
            job.idempotency_key,
        )

