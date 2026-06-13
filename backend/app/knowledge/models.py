"""Knowledge ingestion domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import PurePosixPath, PureWindowsPath
import re
from typing import Any, Mapping


KNOWLEDGE_DOCUMENT_ID_PATTERN = re.compile(r"^kdoc_[A-Za-z0-9][A-Za-z0-9_-]*$")
KNOWLEDGE_CHUNK_ID_PATTERN = re.compile(r"^chunk_[A-Za-z0-9][A-Za-z0-9_-]*$")
CHECKSUM_SHA256_PATTERN = re.compile(r"^[A-Fa-f0-9]{64}$")


class KnowledgeValidationError(ValueError):
    """Raised when knowledge document or chunk data violates the contract."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class KnowledgeDocument:
    """Metadata for an ingested Markdown knowledge source."""

    id: str
    source_path: str
    title: str
    topic: str
    experiment_type: str
    language: str
    version: str
    checksum: str
    metadata: Mapping[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not KNOWLEDGE_DOCUMENT_ID_PATTERN.fullmatch(self.id):
            raise KnowledgeValidationError("Knowledge document id must use the 'kdoc_' prefix.")

        _validate_source_path(self.source_path)
        for field_name in ("title", "topic", "experiment_type", "language", "version"):
            _validate_required_string(field_name, getattr(self, field_name))

        if not CHECKSUM_SHA256_PATTERN.fullmatch(self.checksum):
            raise KnowledgeValidationError("checksum must be a 64-character hexadecimal SHA-256 digest.")

        if not isinstance(self.created_at, datetime):
            raise KnowledgeValidationError("created_at must be a datetime.")

        object.__setattr__(self, "metadata", dict(self.metadata))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source_path": self.source_path,
            "title": self.title,
            "topic": self.topic,
            "experiment_type": self.experiment_type,
            "language": self.language,
            "version": self.version,
            "checksum": self.checksum,
            "metadata": dict(self.metadata),
            "created_at": self.created_at,
        }


@dataclass(frozen=True)
class KnowledgeChunk:
    """Section-level retrieval unit for an ingested knowledge document."""

    id: str
    document_id: str
    section_title: str
    chunk_text: str
    metadata: Mapping[str, Any] = field(default_factory=dict)
    version: str = "1.0"
    created_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if not KNOWLEDGE_CHUNK_ID_PATTERN.fullmatch(self.id):
            raise KnowledgeValidationError("Knowledge chunk id must use the 'chunk_' prefix.")
        if not KNOWLEDGE_DOCUMENT_ID_PATTERN.fullmatch(self.document_id):
            raise KnowledgeValidationError("document_id must reference a valid knowledge document id.")

        _validate_required_string("section_title", self.section_title)
        _validate_required_string("chunk_text", self.chunk_text)
        _validate_required_string("version", self.version)

        if not isinstance(self.created_at, datetime):
            raise KnowledgeValidationError("created_at must be a datetime.")

        object.__setattr__(self, "metadata", dict(self.metadata))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "document_id": self.document_id,
            "section_title": self.section_title,
            "chunk_text": self.chunk_text,
            "metadata": dict(self.metadata),
            "version": self.version,
            "created_at": self.created_at,
        }


def _validate_required_string(field_name: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise KnowledgeValidationError(f"{field_name} is required.")


def _validate_source_path(source_path: str) -> None:
    _validate_required_string("source_path", source_path)
    if "\\" in source_path:
        raise KnowledgeValidationError("source_path must use forward slashes.")
    if source_path.startswith("/") or source_path.startswith("//"):
        raise KnowledgeValidationError("source_path must be project-relative.")
    if PureWindowsPath(source_path).is_absolute() or PurePosixPath(source_path).is_absolute():
        raise KnowledgeValidationError("source_path must not be absolute.")
    if re.match(r"^[A-Za-z]:", source_path):
        raise KnowledgeValidationError("source_path must not use a Windows drive-letter path.")
    if ".." in PurePosixPath(source_path).parts:
        raise KnowledgeValidationError("source_path must not contain parent directory traversal.")
