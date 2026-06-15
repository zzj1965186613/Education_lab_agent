"""RAG retrieval models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from backend.app.knowledge import ALLOWED_STATUSES


DEFAULT_ALLOWED_STATUSES = ("approved",)
DRAFT_REVIEW_REQUIRED_STATUSES = ("draft_review_required",)


class RetrievalValidationError(ValueError):
    """Raised when a retrieval query or result violates the contract."""


@dataclass(frozen=True)
class KnowledgeRef:
    """Citation-ready reference to a retrieved knowledge chunk."""

    knowledge_chunk_id: str
    source_path: str
    section_title: str
    version: str

    def __post_init__(self) -> None:
        for field_name in ("knowledge_chunk_id", "source_path", "section_title", "version"):
            _validate_required_string(field_name, getattr(self, field_name))

    def to_dict(self) -> dict[str, str]:
        return {
            "knowledge_chunk_id": self.knowledge_chunk_id,
            "source_path": self.source_path,
            "section_title": self.section_title,
            "version": self.version,
        }


@dataclass(frozen=True)
class RetrievalQuery:
    """Metadata-filtered keyword retrieval request."""

    query_text: str = ""
    experiment_type: str | None = None
    topic: str | None = None
    language: str | None = None
    version: str | None = None
    allowed_statuses: tuple[str, ...] = DEFAULT_ALLOWED_STATUSES
    top_k: int = 5
    allow_filter_only: bool = False

    def __post_init__(self) -> None:
        query_text = _normalize_optional_text(self.query_text) or ""
        object.__setattr__(self, "query_text", query_text)

        for field_name in ("experiment_type", "topic", "language", "version"):
            value = _normalize_optional_text(getattr(self, field_name))
            object.__setattr__(self, field_name, value)

        if isinstance(self.allowed_statuses, str):
            raise RetrievalValidationError("allowed_statuses must be an iterable of status strings.")
        statuses = tuple(self.allowed_statuses)
        if not statuses:
            raise RetrievalValidationError("allowed_statuses must include at least one status.")
        unsupported_statuses = sorted(set(statuses) - set(ALLOWED_STATUSES))
        if unsupported_statuses:
            raise RetrievalValidationError(f"Unsupported status values: {', '.join(unsupported_statuses)}")
        object.__setattr__(self, "allowed_statuses", statuses)

        if not isinstance(self.top_k, int) or self.top_k <= 0:
            raise RetrievalValidationError("top_k must be a positive integer.")

        if not query_text and not self.allow_filter_only:
            raise RetrievalValidationError("query_text is required unless filter-only retrieval is explicitly allowed.")
        if not query_text and self.allow_filter_only and not self.has_metadata_filter:
            raise RetrievalValidationError("filter-only retrieval requires at least one metadata filter.")

    @property
    def has_metadata_filter(self) -> bool:
        return any((self.experiment_type, self.topic, self.language, self.version))

    @property
    def includes_draft_review_required(self) -> bool:
        return "draft_review_required" in self.allowed_statuses


@dataclass(frozen=True)
class RetrievalResult:
    """One retrieved chunk with deterministic score and citation metadata."""

    chunk_id: str
    document_id: str
    source_path: str
    section_title: str
    chunk_text: str
    score: float
    knowledge_ref: KnowledgeRef
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for field_name in ("chunk_id", "document_id", "source_path", "section_title", "chunk_text"):
            _validate_required_string(field_name, getattr(self, field_name))
        if self.score < 0:
            raise RetrievalValidationError("score must be non-negative.")
        if not isinstance(self.knowledge_ref, KnowledgeRef):
            raise RetrievalValidationError("knowledge_ref is required.")

        object.__setattr__(self, "metadata", dict(self.metadata))

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "source_path": self.source_path,
            "section_title": self.section_title,
            "chunk_text": self.chunk_text,
            "score": self.score,
            "metadata": dict(self.metadata),
            "knowledge_ref": self.knowledge_ref.to_dict(),
        }


def build_development_draft_retrieval_query(
    *,
    query_text: str = "",
    experiment_type: str | None = None,
    topic: str | None = None,
    language: str | None = None,
    version: str | None = None,
    top_k: int = 5,
    allow_filter_only: bool = False,
) -> RetrievalQuery:
    """Build an explicit draft-only query for development seed workflows.

    This helper must not be used for production or reviewed generation paths.
    Outputs grounded in draft knowledge remain review-required.
    """

    return RetrievalQuery(
        query_text=query_text,
        experiment_type=experiment_type,
        topic=topic,
        language=language,
        version=version,
        allowed_statuses=DRAFT_REVIEW_REQUIRED_STATUSES,
        top_k=top_k,
        allow_filter_only=allow_filter_only,
    )


def _validate_required_string(field_name: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise RetrievalValidationError(f"{field_name} is required.")


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise RetrievalValidationError("text fields must be strings when provided.")

    normalized = value.strip()
    return normalized or None
