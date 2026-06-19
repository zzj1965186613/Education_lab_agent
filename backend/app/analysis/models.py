"""Analysis job domain models and validation rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any, Mapping

from ..jobs import JobStatus


ANALYSIS_JOB_ID_PATTERN = re.compile(r"^anjob_[A-Za-z0-9][A-Za-z0-9_-]*$")


class AnalysisJobValidationError(ValueError):
    """Raised when analysis job metadata violates the contract."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _coerce_status(value: JobStatus | str) -> JobStatus:
    try:
        return JobStatus(value)
    except ValueError as exc:
        raise AnalysisJobValidationError(f"Unsupported analysis job status: {value!r}") from exc


def _validate_required_string(field_name: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise AnalysisJobValidationError(f"{field_name} is required.")


@dataclass(frozen=True)
class AnalysisJobRecord:
    """Storage-independent analysis job metadata.

    This record mirrors the analysis-specific lifecycle fields from the API
    contract while keeping persistence in repository implementations.
    """

    id: str
    job_id: str
    experiment_id: str
    dataset_id: str
    status: JobStatus | str
    parameters: Mapping[str, Any] = field(default_factory=dict)
    results_artifact_id: str | None = None
    chart_artifact_ids: tuple[str, ...] = field(default_factory=tuple)
    diagnostics_artifact_id: str | None = None
    created_at: datetime = field(default_factory=_utc_now)
    completed_at: datetime | None = None

    def __post_init__(self) -> None:
        status = _coerce_status(self.status)
        parameters = dict(self.parameters)
        chart_artifact_ids = tuple(self.chart_artifact_ids)

        object.__setattr__(self, "status", status)
        object.__setattr__(self, "parameters", parameters)
        object.__setattr__(self, "chart_artifact_ids", chart_artifact_ids)

        if not ANALYSIS_JOB_ID_PATTERN.fullmatch(self.id):
            raise AnalysisJobValidationError(
                "Analysis job id must use the 'anjob_' prefix and contain only letters, "
                "numbers, underscores, or hyphens."
            )

        for field_name in ("job_id", "experiment_id", "dataset_id"):
            _validate_required_string(field_name, getattr(self, field_name))

        for field_name in ("results_artifact_id", "diagnostics_artifact_id"):
            value = getattr(self, field_name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise AnalysisJobValidationError(f"{field_name} must be a nonempty string when provided.")

        if not all(isinstance(artifact_id, str) and artifact_id for artifact_id in chart_artifact_ids):
            raise AnalysisJobValidationError("chart_artifact_ids must contain only nonempty strings.")

        if not isinstance(self.created_at, datetime):
            raise AnalysisJobValidationError("created_at must be a datetime.")

        if self.completed_at is not None and not isinstance(self.completed_at, datetime):
            raise AnalysisJobValidationError("completed_at must be a datetime when provided.")

        if status in {JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELED} and self.completed_at is None:
            raise AnalysisJobValidationError("terminal analysis jobs require completed_at.")

        if status == JobStatus.SUCCEEDED and self.results_artifact_id is None:
            raise AnalysisJobValidationError("succeeded analysis jobs require results_artifact_id.")
