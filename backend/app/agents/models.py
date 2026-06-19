"""Models for the dependency-free Main Agent orchestration skeleton."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from backend.app.jobs import JobRecord
from backend.app.rag import (
    DEFAULT_ALLOWED_STATUSES,
    RetrievalQuery,
    RetrievalResult,
    build_development_draft_retrieval_query,
)

from .types import AgentGenerationStatus, AgentPlanStepStatus


DESIGN_GENERATION_PLAN_STEPS = (
    {
        "step": "retrieve_approved_knowledge",
        "status": AgentPlanStepStatus.COMPLETED.value,
        "description": "Retrieve citation-ready knowledge context through the RAG service.",
    },
    {
        "step": "queue_generate_design_job",
        "status": AgentPlanStepStatus.QUEUED.value,
        "description": "Create or reuse the generate_design job record.",
    },
    {
        "step": "generate_experiment_design_content",
        "status": AgentPlanStepStatus.DEFERRED.value,
        "description": "Structured design content generation is deferred to TASK-206.",
    },
)

DEFERRED_AGENT_CAPABILITIES = (
    "llm_generation",
    "csv_analysis",
    "report_generation",
    "ppt_generation",
)

AGENT_ORCHESTRATION_SCHEMA_VERSION = "agent_orchestration_plan.v1"


class AgentOrchestrationValidationError(ValueError):
    """Raised when orchestration input or retrieved context violates TASK-205."""


@dataclass(frozen=True)
class RetrievalSettings:
    """Safe retrieval filters controlled by the Main Agent orchestration layer."""

    topic: str | None = None
    language: str | None = None
    version: str | None = None
    top_k: int = 5
    allow_filter_only: bool = False

    def __post_init__(self) -> None:
        for field_name in ("topic", "language", "version"):
            value = _normalize_optional_text(getattr(self, field_name))
            object.__setattr__(self, field_name, value)

        if not isinstance(self.top_k, int) or self.top_k <= 0:
            raise AgentOrchestrationValidationError("top_k must be a positive integer.")
        if not isinstance(self.allow_filter_only, bool):
            raise AgentOrchestrationValidationError("allow_filter_only must be a boolean.")

    @classmethod
    def from_value(cls, value: "RetrievalSettings | Mapping[str, Any] | None") -> "RetrievalSettings":
        if value is None:
            return cls()
        if isinstance(value, cls):
            return value
        if not isinstance(value, Mapping):
            raise AgentOrchestrationValidationError("retrieval_settings must be a mapping or RetrievalSettings.")

        unsupported = sorted(
            set(value) - {"topic", "language", "version", "top_k", "allow_filter_only"},
            key=str,
        )
        if unsupported:
            if "allowed_statuses" in unsupported:
                raise AgentOrchestrationValidationError(
                    "allowed_statuses is controlled by the orchestrator; use the explicit draft helper for drafts."
                )
            raise AgentOrchestrationValidationError(
                f"Unsupported retrieval settings: {', '.join(str(key) for key in unsupported)}"
            )

        return cls(**dict(value))

    def to_approved_query(self, *, prompt: str, experiment_type: str) -> RetrievalQuery:
        return RetrievalQuery(
            query_text=prompt,
            experiment_type=experiment_type,
            topic=self.topic,
            language=self.language,
            version=self.version,
            allowed_statuses=DEFAULT_ALLOWED_STATUSES,
            top_k=self.top_k,
            allow_filter_only=self.allow_filter_only,
        )

    def to_development_draft_query(self, *, prompt: str, experiment_type: str) -> RetrievalQuery:
        return build_development_draft_retrieval_query(
            query_text=prompt,
            experiment_type=experiment_type,
            topic=self.topic,
            language=self.language,
            version=self.version,
            top_k=self.top_k,
            allow_filter_only=self.allow_filter_only,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic": self.topic,
            "language": self.language,
            "version": self.version,
            "top_k": self.top_k,
            "allow_filter_only": self.allow_filter_only,
        }


@dataclass(frozen=True)
class RetrievedKnowledgeContext:
    """Retrieved chunks plus citation-ready references for an orchestration run."""

    query: RetrievalQuery
    results: tuple[RetrievalResult, ...]
    review_status: str
    explicit_draft_helper_used: bool = False
    knowledge_refs: tuple[Mapping[str, str], ...] = field(init=False)

    def __post_init__(self) -> None:
        results = tuple(self.results)
        object.__setattr__(self, "results", results)
        object.__setattr__(
            self,
            "knowledge_refs",
            tuple(result.knowledge_ref.to_dict() for result in results),
        )
        self._validate_statuses()

    def to_metadata(self) -> dict[str, Any]:
        return {
            "query": self.query.query_text,
            "experiment_type": self.query.experiment_type,
            "topic": self.query.topic,
            "language": self.query.language,
            "version": self.query.version,
            "allowed_statuses": list(self.query.allowed_statuses),
            "top_k": self.query.top_k,
            "allow_filter_only": self.query.allow_filter_only,
            "review_status": self.review_status,
            "explicit_draft_helper_used": self.explicit_draft_helper_used,
            "knowledge_refs": [dict(ref) for ref in self.knowledge_refs],
            "knowledge_ref_statuses": {
                result.knowledge_ref.knowledge_chunk_id: str(result.metadata.get("status", ""))
                for result in self.results
            },
        }

    def _validate_statuses(self) -> None:
        allowed_statuses = set(self.query.allowed_statuses)
        for result in self.results:
            status = result.metadata.get("status")
            if status not in allowed_statuses:
                raise AgentOrchestrationValidationError(
                    f"Retrieved knowledge status {status!r} is outside allowed statuses."
                )
            if status == "draft_review_required" and not self.explicit_draft_helper_used:
                raise AgentOrchestrationValidationError(
                    "draft_review_required knowledge requires the explicit draft retrieval helper."
                )


@dataclass(frozen=True)
class DesignGenerationPlanResult:
    """TASK-205 orchestration result without generated design content."""

    job: JobRecord
    metadata: Mapping[str, Any]
    knowledge_refs: tuple[Mapping[str, str], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", dict(self.metadata))
        object.__setattr__(self, "knowledge_refs", tuple(dict(ref) for ref in self.knowledge_refs))

    @property
    def job_id(self) -> str:
        return self.job.id

    @property
    def generation_status(self) -> str:
        return str(self.metadata["generation_status"])

    @property
    def generation_plan(self) -> tuple[Mapping[str, str], ...]:
        return tuple(dict(step) for step in self.metadata["generation_plan"])

    @property
    def deferred_capabilities(self) -> tuple[str, ...]:
        return tuple(self.metadata["deferred_capabilities"])


@dataclass(frozen=True)
class AgentGenerationMetadata:
    """Persisted Main Agent generation metadata keyed by the generate_design job."""

    job_id: str
    experiment_id: str
    requested_by: str
    generation_status: str
    generation_plan: tuple[Mapping[str, str], ...]
    knowledge_refs: tuple[Mapping[str, str], ...]
    metadata: Mapping[str, Any]

    def __post_init__(self) -> None:
        _validate_required_text("job_id", self.job_id)
        _validate_required_text("experiment_id", self.experiment_id)
        _validate_required_text("requested_by", self.requested_by)
        _validate_required_text("generation_status", self.generation_status)
        object.__setattr__(self, "generation_plan", tuple(dict(step) for step in self.generation_plan))
        object.__setattr__(self, "knowledge_refs", tuple(dict(ref) for ref in self.knowledge_refs))
        object.__setattr__(self, "metadata", dict(self.metadata))

    @classmethod
    def from_job(cls, job: JobRecord) -> "AgentGenerationMetadata":
        metadata = dict(job.input_json)
        return cls(
            job_id=job.id,
            experiment_id=job.experiment_id,
            requested_by=job.requested_by,
            generation_status=str(metadata["generation_status"]),
            generation_plan=tuple(metadata["generation_plan"]),
            knowledge_refs=tuple(metadata.get("knowledge_refs", ())),
            metadata=metadata,
        )


def build_generation_plan_metadata(
    *,
    experiment_id: str,
    requested_by: str,
    prompt: str,
    options: Mapping[str, Any],
    retrieval_settings: RetrievalSettings,
    knowledge_context: RetrievedKnowledgeContext,
) -> dict[str, Any]:
    return {
        "schema_version": AGENT_ORCHESTRATION_SCHEMA_VERSION,
        "experiment_id": experiment_id,
        "requested_by": requested_by,
        "prompt": prompt,
        "options": _stable_value(options),
        "retrieval_settings": retrieval_settings.to_dict(),
        "retrieval": knowledge_context.to_metadata(),
        "knowledge_refs": [dict(ref) for ref in knowledge_context.knowledge_refs],
        "generation_status": AgentGenerationStatus.QUEUED_FOR_TASK_206.value,
        "generation_plan": [dict(step) for step in DESIGN_GENERATION_PLAN_STEPS],
        "deferred_task": "TASK-206",
        "deferred_capabilities": list(DEFERRED_AGENT_CAPABILITIES),
        "final_design_content": None,
    }


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise AgentOrchestrationValidationError("retrieval text filters must be strings when provided.")

    normalized = value.strip()
    return normalized or None


def _validate_required_text(field_name: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise AgentOrchestrationValidationError(f"{field_name} is required.")


def _stable_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            str(key): _stable_value(inner_value)
            for key, inner_value in sorted(value.items(), key=lambda item: str(item[0]))
        }
    if isinstance(value, tuple):
        return [_stable_value(inner_value) for inner_value in value]
    if isinstance(value, list):
        return [_stable_value(inner_value) for inner_value in value]

    return value
