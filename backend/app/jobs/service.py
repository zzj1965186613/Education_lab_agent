"""Job System service layer."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from typing import Any, Mapping

from .models import JobError, JobRecord, JobValidationError
from .repository import IdempotencyScope, JobRepository
from .types import JobStatus, JobType, TERMINAL_JOB_STATUSES


class JobStateTransitionError(ValueError):
    """Raised when a job lifecycle transition is not allowed."""


class JobService:
    """Coordinates job metadata creation and lifecycle transitions."""

    _ALLOWED_TRANSITIONS = {
        (JobStatus.QUEUED, JobStatus.RUNNING),
        (JobStatus.QUEUED, JobStatus.CANCELED),
        (JobStatus.RUNNING, JobStatus.SUCCEEDED),
        (JobStatus.RUNNING, JobStatus.FAILED),
        (JobStatus.RUNNING, JobStatus.CANCELED),
    }

    def __init__(self, repository: JobRepository) -> None:
        self._repository = repository

    def create_job(self, **fields: Any) -> JobRecord:
        idempotency_key = fields.get("idempotency_key")
        if idempotency_key is not None:
            scope = self._idempotency_scope_from_fields(fields)
            existing = self._repository.find_by_idempotency_scope(scope)
            if existing is not None:
                return existing

        job = JobRecord(**fields)
        return self._repository.add(job)

    def get_job(self, job_id: str) -> JobRecord:
        return self._repository.get(job_id)

    def list_by_experiment(self, experiment_id: str) -> list[JobRecord]:
        return self._repository.list_by_experiment(experiment_id)

    def claim_next_queued(self, job_type: JobType | str | None = None) -> JobRecord | None:
        try:
            expected_type = JobType(job_type) if job_type is not None else None
        except ValueError as exc:
            raise JobValidationError(f"Unsupported job_type for queued claim: {job_type!r}") from exc

        for job in self._repository.list_all():
            if job.status != JobStatus.QUEUED:
                continue

            if expected_type is not None and job.job_type != expected_type:
                continue

            if job.attempt_count >= job.max_attempts:
                continue

            return self._transition(
                job.id,
                JobStatus.RUNNING,
                attempt_count=job.attempt_count + 1,
                started_at=datetime.now(timezone.utc),
            )

        return None

    def mark_succeeded(self, job_id: str, output_artifact_ids: list[str]) -> JobRecord:
        if not isinstance(output_artifact_ids, list) or not all(
            isinstance(artifact_id, str) and artifact_id for artifact_id in output_artifact_ids
        ):
            raise JobValidationError("output_artifact_ids must be a list of nonempty strings.")

        return self._transition(
            job_id,
            JobStatus.SUCCEEDED,
            output_artifact_ids=tuple(output_artifact_ids),
            error=None,
            completed_at=datetime.now(timezone.utc),
        )

    def mark_failed(
        self,
        job_id: str,
        error: JobError | Mapping[str, Any],
    ) -> JobRecord:
        job_error = error if isinstance(error, JobError) else JobError(**error)

        return self._transition(
            job_id,
            JobStatus.FAILED,
            error=job_error,
            completed_at=datetime.now(timezone.utc),
        )

    def cancel_job(self, job_id: str) -> JobRecord:
        return self._transition(
            job_id,
            JobStatus.CANCELED,
            canceled_at=datetime.now(timezone.utc),
        )

    @staticmethod
    def _idempotency_scope_from_fields(fields: Mapping[str, Any]) -> IdempotencyScope:
        try:
            job_type = JobType(fields["job_type"])
            experiment_id = fields["experiment_id"]
            dataset_id = fields.get("dataset_id")
            requested_by = fields["requested_by"]
            idempotency_key = fields["idempotency_key"]
        except KeyError as exc:
            raise JobValidationError(f"Missing idempotency scope field: {exc.args[0]}") from exc
        except ValueError as exc:
            raise JobValidationError(f"Unsupported job_type for idempotency scope: {fields.get('job_type')!r}") from exc

        if not isinstance(experiment_id, str) or not isinstance(requested_by, str):
            raise JobValidationError("experiment_id and requested_by are required for idempotency scope.")

        if dataset_id is not None and not isinstance(dataset_id, str):
            raise JobValidationError("dataset_id must be a string or None for idempotency scope.")

        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise JobValidationError("idempotency_key must be a nonempty string.")

        return (
            job_type,
            experiment_id,
            dataset_id,
            requested_by,
            idempotency_key,
        )

    def _transition(
        self,
        job_id: str,
        next_status: JobStatus,
        **updates: Any,
    ) -> JobRecord:
        current = self._repository.get(job_id)

        if current.status in TERMINAL_JOB_STATUSES:
            raise JobStateTransitionError(f"Terminal job {job_id} cannot be transitioned.")

        transition = (current.status, next_status)
        if transition not in self._ALLOWED_TRANSITIONS:
            raise JobStateTransitionError(
                f"Job transition {current.status.value!r} -> {next_status.value!r} is not allowed."
            )

        updated = replace(
            current,
            **updates,
            status=next_status,
        )
        return self._repository.update(updated)
