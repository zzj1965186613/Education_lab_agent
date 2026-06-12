"""Artifact Registry domain model and validation rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import PurePosixPath, PureWindowsPath
import re
from typing import Any, Mapping

from .types import ArtifactStatus, ArtifactType, FILE_ARTIFACT_TYPES, JSON_ARTIFACT_TYPES


ARTIFACT_ID_PATTERN = re.compile(r"^art_[A-Za-z0-9][A-Za-z0-9_-]*$")
CHECKSUM_SHA256_PATTERN = re.compile(r"^[A-Fa-f0-9]{64}$")


class ArtifactValidationError(ValueError):
    """Raised when artifact metadata violates the registry contract."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _coerce_artifact_type(value: ArtifactType | str) -> ArtifactType:
    try:
        return ArtifactType(value)
    except ValueError as exc:
        raise ArtifactValidationError(f"Unsupported artifact_type: {value!r}") from exc


def _coerce_status(value: ArtifactStatus | str) -> ArtifactStatus:
    try:
        return ArtifactStatus(value)
    except ValueError as exc:
        raise ArtifactValidationError(f"Unsupported artifact status: {value!r}") from exc


def _validate_artifact_id(artifact_id: str) -> None:
    if not ARTIFACT_ID_PATTERN.fullmatch(artifact_id):
        raise ArtifactValidationError(
            "Artifact id must use the 'art_' prefix and contain only letters, "
            "numbers, underscores, or hyphens."
        )


def _validate_storage_uri(storage_uri: str | None) -> None:
    if storage_uri is None:
        return

    if not storage_uri.strip():
        raise ArtifactValidationError("storage_uri must not be blank.")

    if "\\" in storage_uri:
        raise ArtifactValidationError("storage_uri must be a relative object key using forward slashes.")

    if storage_uri.startswith("/") or storage_uri.startswith("//"):
        raise ArtifactValidationError("storage_uri must not be an absolute POSIX or UNC-like path.")

    if PureWindowsPath(storage_uri).is_absolute() or PurePosixPath(storage_uri).is_absolute():
        raise ArtifactValidationError("storage_uri must not be an absolute filesystem path.")

    if re.match(r"^[A-Za-z]:", storage_uri):
        raise ArtifactValidationError("storage_uri must not use a Windows drive-letter path.")

    parts = PurePosixPath(storage_uri).parts
    if ".." in parts:
        raise ArtifactValidationError("storage_uri must not contain parent directory traversal.")


def _validate_checksum(
    artifact_type: ArtifactType,
    status: ArtifactStatus,
    checksum_sha256: str | None,
) -> None:
    # Pending JSON artifacts may be registered before their JSON payload is
    # materialized, so their checksum can be absent until completion.
    if checksum_sha256 is None and artifact_type in JSON_ARTIFACT_TYPES and status == ArtifactStatus.PENDING:
        return

    if checksum_sha256 is None:
        raise ArtifactValidationError("checksum_sha256 is required unless this is a pending JSON artifact.")

    if not CHECKSUM_SHA256_PATTERN.fullmatch(checksum_sha256):
        raise ArtifactValidationError("checksum_sha256 must be a 64-character hexadecimal SHA-256 digest.")


@dataclass(frozen=True)
class GeneratedArtifact:
    """Storage-independent artifact metadata.

    This object carries registry metadata only. It never reads or writes file
    bytes and never authorizes downloads.
    """

    id: str
    artifact_type: ArtifactType | str
    status: ArtifactStatus | str
    experiment_id: str
    dataset_id: str | None
    job_id: str | None
    created_by: str
    storage_uri: str | None
    content_type: str
    filename: str | None
    byte_size: int | None
    checksum_sha256: str | None
    schema_version: str | None
    template_version: str | None
    source_artifact_ids: tuple[str, ...] = field(default_factory=tuple)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        artifact_type = _coerce_artifact_type(self.artifact_type)
        status = _coerce_status(self.status)
        source_artifact_ids = tuple(self.source_artifact_ids)
        metadata = dict(self.metadata)

        object.__setattr__(self, "artifact_type", artifact_type)
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "source_artifact_ids", source_artifact_ids)
        object.__setattr__(self, "metadata", metadata)

        _validate_artifact_id(self.id)
        self._validate_required_identity_fields()
        _validate_storage_uri(self.storage_uri)
        _validate_checksum(artifact_type, status, self.checksum_sha256)
        self._validate_byte_size()
        self._validate_schema_version()
        self._validate_source_artifacts()
        self._validate_file_artifact_storage()
        self._validate_timestamps()

    @property
    def is_json_artifact(self) -> bool:
        return self.artifact_type in JSON_ARTIFACT_TYPES

    @property
    def is_file_artifact(self) -> bool:
        return self.artifact_type in FILE_ARTIFACT_TYPES

    def _validate_required_identity_fields(self) -> None:
        for field_name in ("experiment_id", "created_by", "content_type"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ArtifactValidationError(f"{field_name} is required.")

    def _validate_byte_size(self) -> None:
        if self.byte_size is None:
            return
        if not isinstance(self.byte_size, int) or self.byte_size < 0:
            raise ArtifactValidationError("byte_size must be a nonnegative integer when provided.")

    def _validate_schema_version(self) -> None:
        if self.artifact_type in JSON_ARTIFACT_TYPES and not self.schema_version:
            raise ArtifactValidationError("schema_version is required for JSON artifacts.")

    def _validate_source_artifacts(self) -> None:
        if self.id in self.source_artifact_ids:
            raise ArtifactValidationError("source_artifact_ids must not include the artifact's own id.")

        for source_id in self.source_artifact_ids:
            _validate_artifact_id(source_id)

    def _validate_file_artifact_storage(self) -> None:
        if self.artifact_type not in FILE_ARTIFACT_TYPES:
            return

        if self.status == ArtifactStatus.AVAILABLE and not self.storage_uri:
            raise ArtifactValidationError("available file artifacts require storage_uri.")

    def _validate_timestamps(self) -> None:
        for field_name in ("created_at", "updated_at"):
            value = getattr(self, field_name)
            if not isinstance(value, datetime):
                raise ArtifactValidationError(f"{field_name} must be a datetime.")

