"""Job System domain models and validation rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any, Mapping

from .types import JobStatus, JobType


JOB_ID_PATTERN = re.compile(r"^job_[A-Za-z0-9][A-Za-z0-9_-]*$")
ERROR_CODE_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")


class JobValidationError(ValueError):
    """Raised when job metadata violates the job system contract."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _coerce_job_type(value: JobType | str) -> JobType:
    try:
        return JobType(value)
    except ValueError as exc:
        raise JobValidationError(f"Unsupported job_type: {value!r}") from exc


def _coerce_status(value: JobStatus | str) -> JobStatus:
    try:
        return JobStatus(value)
    except ValueError as exc:
        raise JobValidationError(f"Unsupported job status: {value!r}") from exc


def _validate_job_id(job_id: str) -> None:
    if not JOB_ID_PATTERN.fullmatch(job_id):
        raise JobValidationError(
            "Job id must use the 'job_' prefix and contain only letters, "
            "numbers, underscores, or hyphens."
        )


def _validate_required_string(field_name: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise JobValidationError(f"{field_name} is required.")


@dataclass(frozen=True)
class JobError:
    """Structured error payload for failed jobs."""

    error_type: str
    error_code: str
    user_message: str
    developer_message: str
    source_artifact_ids: tuple[str, ...] = field(default_factory=tuple)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _validate_required_string("error_type", self.error_type)
        _validate_required_string("error_code", self.error_code)
        _validate_required_string("user_message", self.user_message)

        if not ERROR_CODE_PATTERN.fullmatch(self.error_code):
            raise JobValidationError("error_code must be a stable uppercase identifier.")

        if not isinstance(self.developer_message, str):
            raise JobValidationError("developer_message must be a string.")

        source_artifact_ids = tuple(self.source_artifact_ids)
        if not all(isinstance(artifact_id, str) and artifact_id for artifact_id in source_artifact_ids):
            raise JobValidationError("source_artifact_ids must contain only nonempty strings.")

        object.__setattr__(self, "source_artifact_ids", source_artifact_ids)
        object.__setattr__(self, "metadata", dict(self.metadata))


@dataclass(frozen=True)
class JobRecord:
    """Storage-independent job metadata.

    This object represents job lifecycle state only. It does not execute jobs,
    authorize requests, or resolve artifact metadata.
    """

    id: str
    job_type: JobType | str
    status: JobStatus | str
    experiment_id: str
    dataset_id: str | None
    requested_by: str
    input_json: Mapping[str, Any] = field(default_factory=dict)
    output_artifact_ids: tuple[str, ...] = field(default_factory=tuple)
    error: JobError | Mapping[str, Any] | None = None
    idempotency_key: str | None = None
    attempt_count: int = 0
    max_attempts: int = 1
    created_at: datetime = field(default_factory=_utc_now)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    canceled_at: datetime | None = None

    def __post_init__(self) -> None:
        job_type = _coerce_job_type(self.job_type)
        status = _coerce_status(self.status)
        input_json = dict(self.input_json)
        output_artifact_ids = tuple(self.output_artifact_ids)
        error = self._coerce_error(self.error)

        object.__setattr__(self, "job_type", job_type)
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "input_json", input_json)
        object.__setattr__(self, "output_artifact_ids", output_artifact_ids)
        object.__setattr__(self, "error", error)

        _validate_job_id(self.id)
        _validate_required_string("experiment_id", self.experiment_id)
        _validate_required_string("requested_by", self.requested_by)
        self._validate_optional_strings()
        self._validate_attempts()
        self._validate_output_artifact_ids()
        self._validate_timestamps()
        self._validate_status_shape()

    @staticmethod
    def _coerce_error(error: JobError | Mapping[str, Any] | None) -> JobError | None:
        if error is None or isinstance(error, JobError):
            return error

        if isinstance(error, Mapping):
            return JobError(**error)

        raise JobValidationError("error must be a JobError, mapping, or None.")

    def _validate_optional_strings(self) -> None:
        for field_name in ("dataset_id", "idempotency_key"):
            value = getattr(self, field_name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise JobValidationError(f"{field_name} must be a nonempty string when provided.")

    def _validate_attempts(self) -> None:
        if not isinstance(self.attempt_count, int) or self.attempt_count < 0:
            raise JobValidationError("attempt_count must be a nonnegative integer.")

        if not isinstance(self.max_attempts, int) or self.max_attempts < 1:
            raise JobValidationError("max_attempts must be a positive integer.")

        if self.attempt_count > self.max_attempts:
            raise JobValidationError("attempt_count must not exceed max_attempts.")

    def _validate_output_artifact_ids(self) -> None:
        if not all(isinstance(artifact_id, str) and artifact_id for artifact_id in self.output_artifact_ids):
            raise JobValidationError("output_artifact_ids must contain only nonempty strings.")

    def _validate_timestamps(self) -> None:
        if not isinstance(self.created_at, datetime):
            raise JobValidationError("created_at must be a datetime.")

        for field_name in ("started_at", "completed_at", "canceled_at"):
            value = getattr(self, field_name)
            if value is not None and not isinstance(value, datetime):
                raise JobValidationError(f"{field_name} must be a datetime when provided.")

    def _validate_status_shape(self) -> None:
        if self.status == JobStatus.RUNNING and self.started_at is None:
            raise JobValidationError("running jobs require started_at.")

        if self.status == JobStatus.SUCCEEDED:
            if self.completed_at is None:
                raise JobValidationError("succeeded jobs require completed_at.")
            if self.error is not None:
                raise JobValidationError("succeeded jobs must not include error metadata.")

        if self.status == JobStatus.FAILED:
            if self.completed_at is None:
                raise JobValidationError("failed jobs require completed_at.")
            if self.error is None:
                raise JobValidationError("failed jobs require error metadata.")

        if self.status == JobStatus.CANCELED and self.canceled_at is None:
            raise JobValidationError("canceled jobs require canceled_at.")

