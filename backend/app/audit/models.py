"""Audit event domain model and validation rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any, Mapping

from .types import AuditAction, AuditTargetType, coerce_audit_action, coerce_audit_target_type


AUDIT_EVENT_ID_PATTERN = re.compile(r"^aud_[A-Za-z0-9][A-Za-z0-9_-]*$")
SECRET_METADATA_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "token",
        "access_token",
        "refresh_token",
        "auth_token",
        "session_token",
        "secret",
        "api_key",
        "private_key",
        "credential",
        "credentials",
    }
)
SECRET_METADATA_KEY_FRAGMENTS = ("password", "token", "secret", "api_key", "private_key", "credential")


class AuditEventValidationError(ValueError):
    """Raised when audit event data violates the event contract."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class AuditEvent:
    """Append-only operational event metadata.

    This model is intentionally standard-library only. It provides Pydantic-like
    validation through ``__post_init__`` without introducing a dependency.
    """

    id: str
    actor_id: str | None
    action: AuditAction | str
    target_type: AuditTargetType | str
    target_id: str | None
    experiment_id: str | None = None
    dataset_id: str | None = None
    job_id: str | None = None
    artifact_id: str | None = None
    request_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not AUDIT_EVENT_ID_PATTERN.fullmatch(self.id):
            raise AuditEventValidationError("id must use the 'aud_' prefix and must not be empty.")

        try:
            action = coerce_audit_action(self.action)
            target_type = coerce_audit_target_type(self.target_type)
        except ValueError as exc:
            raise AuditEventValidationError(str(exc)) from exc

        if not isinstance(self.metadata, dict):
            raise AuditEventValidationError("metadata must be a dict.")

        metadata = dict(self.metadata)

        object.__setattr__(self, "action", action)
        object.__setattr__(self, "target_type", target_type)
        object.__setattr__(self, "metadata", metadata)

        self._validate_optional_identifiers()

        if target_type != AuditTargetType.SYSTEM and not self.target_id:
            raise AuditEventValidationError("target_id is required for non-system audit targets.")

        if not isinstance(self.created_at, datetime):
            raise AuditEventValidationError("created_at must be a datetime.")

        _validate_metadata(metadata)

    def _validate_optional_identifiers(self) -> None:
        for field_name in (
            "actor_id",
            "target_id",
            "experiment_id",
            "dataset_id",
            "job_id",
            "artifact_id",
            "request_id",
        ):
            value = getattr(self, field_name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise AuditEventValidationError(f"{field_name} must be a nonempty string when provided.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "actor_id": self.actor_id,
            "action": self.action.value,
            "target_type": self.target_type.value,
            "target_id": self.target_id,
            "experiment_id": self.experiment_id,
            "dataset_id": self.dataset_id,
            "job_id": self.job_id,
            "artifact_id": self.artifact_id,
            "request_id": self.request_id,
            "metadata": dict(self.metadata),
            "created_at": self.created_at,
        }


def _validate_metadata(metadata: Mapping[str, Any]) -> None:
    if not isinstance(metadata, dict):
        raise AuditEventValidationError("metadata must be a dict.")

    for key, value in metadata.items():
        _validate_metadata_key(key)
        if isinstance(value, dict):
            _validate_metadata(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    _validate_metadata(item)


def _validate_metadata_key(key: str) -> None:
    if not isinstance(key, str) or not key:
        raise AuditEventValidationError("metadata keys must be nonempty strings.")

    normalized = key.strip().lower().replace("-", "_")
    if normalized in SECRET_METADATA_KEYS:
        raise AuditEventValidationError(f"metadata must not contain secret-like key: {key}")

    if any(fragment in normalized for fragment in SECRET_METADATA_KEY_FRAGMENTS):
        raise AuditEventValidationError(f"metadata must not contain secret-like key: {key}")
