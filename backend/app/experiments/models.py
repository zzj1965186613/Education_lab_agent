"""Experiment project domain model and validation rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any, Iterable, Mapping

from .types import ExperimentStatus, ExperimentType


EXPERIMENT_ID_PATTERN = re.compile(r"^exp_[A-Za-z0-9][A-Za-z0-9_-]*$")
PARTICIPANT_ROLES = frozenset({"instructor", "teaching_assistant"})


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


def _normalize_string_set(field_name: str, values: Iterable[str]) -> frozenset[str]:
    if isinstance(values, str):
        raise ExperimentValidationError(f"{field_name} must be an iterable of user ids, not a string.")

    normalized = frozenset(values)
    if not all(isinstance(value, str) and value.strip() for value in normalized):
        raise ExperimentValidationError(f"{field_name} must contain only nonempty strings.")

    return normalized


def _normalize_knowledge_refs(values: Iterable[Mapping[str, Any]]) -> tuple[dict[str, Any], ...]:
    if isinstance(values, (str, bytes)) or isinstance(values, Mapping):
        raise ExperimentValidationError("knowledge_refs must be an iterable of mappings.")

    try:
        return tuple(dict(value) for value in values)
    except (TypeError, ValueError) as exc:
        raise ExperimentValidationError("knowledge_refs must contain only mapping values.") from exc


@dataclass(frozen=True)
class Experiment:
    """Storage-independent experiment project metadata.

    This object stores project-level state only. It does not persist data,
    enqueue generation work, call agents, or expose API route behavior.
    """

    id: str
    owner_id: str
    title: str
    experiment_type: ExperimentType | str
    status: ExperimentStatus | str
    input_prompt: str
    generated_design_json: Mapping[str, Any] | None = None
    knowledge_refs: tuple[Mapping[str, Any], ...] = field(default_factory=tuple)
    participant_ids: frozenset[str] = field(default_factory=frozenset)
    participant_roles: Mapping[str, str] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        experiment_type = _coerce_experiment_type(self.experiment_type)
        status = _coerce_status(self.status)
        generated_design_json = (
            None
            if self.generated_design_json is None
            else dict(self.generated_design_json)
        )
        knowledge_refs = _normalize_knowledge_refs(self.knowledge_refs)
        participant_ids = _normalize_string_set("participant_ids", self.participant_ids)
        participant_roles = self._normalize_participant_roles(self.participant_roles)

        object.__setattr__(self, "experiment_type", experiment_type)
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "generated_design_json", generated_design_json)
        object.__setattr__(self, "knowledge_refs", knowledge_refs)
        object.__setattr__(self, "participant_ids", participant_ids)
        object.__setattr__(self, "participant_roles", participant_roles)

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

    def can_be_accessed_by(self, user_id: str) -> bool:
        return (
            self.owner_id == user_id
            or user_id in self.participant_ids
            or user_id in self.participant_roles
        )

    @staticmethod
    def _normalize_participant_roles(values: Mapping[str, str]) -> dict[str, str]:
        participant_roles = dict(values)
        for user_id, role in participant_roles.items():
            if not isinstance(user_id, str) or not user_id.strip():
                raise ExperimentValidationError("participant_roles keys must be nonempty user ids.")
            if role not in PARTICIPANT_ROLES:
                raise ExperimentValidationError(f"Unsupported participant role: {role!r}")
        return participant_roles
