"""Experiment project domain model and validation rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re

from .types import ExperimentStatus, ExperimentType


EXPERIMENT_ID_PATTERN = re.compile(r"^exp_[A-Za-z0-9][A-Za-z0-9_-]*$")


class ExperimentValidationError(ValueError):
    """Raised when experiment project metadata violates the contract."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _coerce_experiment_type(value: ExperimentType | str) -> ExperimentType:
    try:
        return ExperimentType(value)
    except ValueError as exc:
        raise ExperimentValidationError(f"Unsupported experiment_type: {value!r}") from exc


def _coerce_status(value: ExperimentStatus | str) -> ExperimentStatus:
    try:
        return ExperimentStatus(value)
    except ValueError as exc:
        raise ExperimentValidationError(f"Unsupported experiment status: {value!r}") from exc


def _validate_required_string(field_name: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ExperimentValidationError(f"{field_name} is required.")


@dataclass(frozen=True)
class Experiment:
    """Storage-independent experiment project metadata."""

    id: str
    owner_id: str
    title: str
    experiment_type: ExperimentType | str
    status: ExperimentStatus | str
    input_prompt: str
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        experiment_type = _coerce_experiment_type(self.experiment_type)
        status = _coerce_status(self.status)

        object.__setattr__(self, "experiment_type", experiment_type)
        object.__setattr__(self, "status", status)

        if not EXPERIMENT_ID_PATTERN.fullmatch(self.id):
            raise ExperimentValidationError(
                "Experiment id must use the 'exp_' prefix and contain only letters, "
                "numbers, underscores, or hyphens."
            )

        _validate_required_string("owner_id", self.owner_id)
        _validate_required_string("title", self.title)
        _validate_required_string("input_prompt", self.input_prompt)

        for field_name in ("created_at", "updated_at"):
            if not isinstance(getattr(self, field_name), datetime):
                raise ExperimentValidationError(f"{field_name} must be a datetime.")
