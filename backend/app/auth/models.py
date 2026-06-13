"""Authentication domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Mapping

from .types import UserRole, coerce_user_role


USER_ID_PATTERN = re.compile(r"^usr_[A-Za-z0-9][A-Za-z0-9_-]*$")


class UserValidationError(ValueError):
    """Raised when user metadata violates the auth contract."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_email(email: str) -> str:
    if not isinstance(email, str):
        raise UserValidationError("email must be a string.")

    normalized = email.strip().lower()
    if not normalized or "@" not in normalized:
        raise UserValidationError("email must be a valid address.")
    return normalized


@dataclass(frozen=True)
class User:
    """MVP user domain model for local authentication and role checks."""

    id: str
    email: str
    name: str
    role: UserRole | str
    institution: str | None
    auth_provider: str | None
    password_hash: str
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        role = coerce_user_role(self.role)
        email = normalize_email(self.email)

        object.__setattr__(self, "role", role)
        object.__setattr__(self, "email", email)

        if not USER_ID_PATTERN.fullmatch(self.id):
            raise UserValidationError("User id must use the 'usr_' prefix.")

        if not isinstance(self.name, str) or not self.name.strip():
            raise UserValidationError("name is required.")

        if self.institution is not None and not isinstance(self.institution, str):
            raise UserValidationError("institution must be a string when provided.")

        if self.auth_provider is not None and not isinstance(self.auth_provider, str):
            raise UserValidationError("auth_provider must be a string when provided.")

        if not isinstance(self.password_hash, str) or not self.password_hash.strip():
            raise UserValidationError("password_hash is required.")

        for field_name in ("created_at", "updated_at"):
            if not isinstance(getattr(self, field_name), datetime):
                raise UserValidationError(f"{field_name} must be a datetime.")

    @property
    def mvp_role_enabled(self) -> bool:
        return self.role in {UserRole.INSTRUCTOR, UserRole.TEACHING_ASSISTANT}


@dataclass(frozen=True)
class ProjectAccessContext:
    """Project relationship data needed for MVP project-scoped checks."""

    experiment_id: str
    owner_id: str
    participant_ids: frozenset[str] = field(default_factory=frozenset)
    participant_roles: Mapping[str, UserRole | str] = field(default_factory=dict)
    artifact_status: str | None = None
    requested_by: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.experiment_id, str) or not self.experiment_id:
            raise UserValidationError("experiment_id is required.")
        if not isinstance(self.owner_id, str) or not self.owner_id:
            raise UserValidationError("owner_id is required.")

        participant_ids = frozenset(self.participant_ids)
        participant_roles = {
            user_id: coerce_user_role(role)
            for user_id, role in dict(self.participant_roles).items()
        }

        object.__setattr__(self, "participant_ids", participant_ids)
        object.__setattr__(self, "participant_roles", participant_roles)
