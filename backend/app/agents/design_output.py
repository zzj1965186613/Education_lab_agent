"""Experiment Design Agent output contract for TASK-206."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from backend.app.experiments import Experiment, ExperimentRepository

from .models import AgentGenerationMetadata
from .types import KnowledgeReviewStatus


EXPERIMENT_DESIGN_SCHEMA_VERSION = "experiment_design.v1"
EXPERIMENT_DESIGN_REQUIRED_SECTIONS = (
    "objectives",
    "principles",
    "equipment",
    "procedures",
    "precautions",
    "data_processing_plan",
    "error_analysis_guidance",
    "report_outline",
    "ppt_outline",
)
EXPERIMENT_DESIGN_GENERATED_BY = {
    "agent": "Experiment Design Agent",
    "model": "not_executed_by_contract",
    "prompt_version": "task-206",
}


class ExperimentDesignValidationError(ValueError):
    """Raised when generated experiment design JSON violates the TASK-206 contract."""


@dataclass(frozen=True)
class ExperimentDesignOutput:
    """Validated, JSON-compatible Experiment Design Agent output."""

    experiment_id: str
    experiment_type: str
    prompt: str
    sections: Mapping[str, Iterable[str]]
    knowledge_refs: tuple[Mapping[str, Any], ...]
    teaching_level: str | None = None
    review_status: KnowledgeReviewStatus | str = KnowledgeReviewStatus.APPROVED
    generated_by: Mapping[str, str] = field(default_factory=lambda: dict(EXPERIMENT_DESIGN_GENERATED_BY))
    schema_version: str = EXPERIMENT_DESIGN_SCHEMA_VERSION
    source_job_id: str | None = None
    orchestration_schema_version: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _validate_required_text("experiment_id", self.experiment_id)
        _validate_required_text("experiment_type", self.experiment_type)
        _validate_required_text("prompt", self.prompt)
        _validate_required_text("schema_version", self.schema_version)

        object.__setattr__(self, "sections", _normalize_sections(self.sections))
        object.__setattr__(self, "knowledge_refs", _normalize_knowledge_refs(self.knowledge_refs))
        object.__setattr__(self, "review_status", _coerce_review_status(self.review_status))
        object.__setattr__(self, "generated_by", _normalize_generated_by(self.generated_by))
        object.__setattr__(self, "teaching_level", _normalize_optional_text(self.teaching_level))
        object.__setattr__(self, "source_job_id", _normalize_optional_text(self.source_job_id))
        object.__setattr__(
            self,
            "orchestration_schema_version",
            _normalize_optional_text(self.orchestration_schema_version),
        )
        object.__setattr__(self, "metadata", dict(self.metadata))

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "ExperimentDesignOutput":
        if not isinstance(value, Mapping):
            raise ExperimentDesignValidationError("experiment design output must be a mapping.")

        fields = dict(value)
        try:
            sections = fields["sections"]
            knowledge_refs = fields["knowledge_refs"]
        except KeyError as exc:
            raise ExperimentDesignValidationError(f"{exc.args[0]} is required.") from exc

        return cls(
            schema_version=fields.get("schema_version", EXPERIMENT_DESIGN_SCHEMA_VERSION),
            experiment_id=fields.get("experiment_id", ""),
            experiment_type=fields.get("experiment_type", ""),
            prompt=fields.get("prompt", ""),
            teaching_level=fields.get("teaching_level"),
            sections=sections,
            knowledge_refs=knowledge_refs,
            review_status=fields.get("review_status", KnowledgeReviewStatus.APPROVED),
            generated_by=fields.get("generated_by", EXPERIMENT_DESIGN_GENERATED_BY),
            source_job_id=fields.get("source_job_id"),
            orchestration_schema_version=fields.get("orchestration_schema_version"),
            metadata=fields.get("metadata", {}),
        )

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "schema_version": self.schema_version,
            "experiment_id": self.experiment_id,
            "experiment_type": self.experiment_type,
            "prompt": self.prompt,
            "teaching_level": self.teaching_level,
            "review_status": self.review_status.value,
            "sections": {
                key: list(self.sections[key])
                for key in EXPERIMENT_DESIGN_REQUIRED_SECTIONS
            },
            "knowledge_refs": [dict(ref) for ref in self.knowledge_refs],
            "generated_by": dict(self.generated_by),
            "source_job_id": self.source_job_id,
            "orchestration_schema_version": self.orchestration_schema_version,
            "metadata": dict(self.metadata),
        }
        return payload


class ExperimentDesignOutputService:
    """Builds and attaches validated TASK-206 experiment design outputs."""

    def __init__(self, experiments: ExperimentRepository) -> None:
        self._experiments = experiments

    def build_from_generation_metadata(
        self,
        *,
        generation_metadata: AgentGenerationMetadata,
        sections: Mapping[str, Iterable[str]],
        teaching_level: str | None = None,
        generated_by: Mapping[str, str] | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> ExperimentDesignOutput:
        orchestration = dict(generation_metadata.metadata)
        retrieval = _mapping_value(orchestration, "retrieval")

        return ExperimentDesignOutput(
            experiment_id=generation_metadata.experiment_id,
            experiment_type=str(retrieval.get("experiment_type", "")),
            prompt=str(orchestration.get("prompt", "")),
            teaching_level=teaching_level,
            sections=sections,
            knowledge_refs=generation_metadata.knowledge_refs,
            review_status=_review_status_from_orchestration(orchestration),
            generated_by=generated_by or EXPERIMENT_DESIGN_GENERATED_BY,
            source_job_id=generation_metadata.job_id,
            orchestration_schema_version=str(orchestration.get("schema_version", "")) or None,
            metadata=metadata or {},
        )

    def validate(self, payload: Mapping[str, Any]) -> ExperimentDesignOutput:
        return ExperimentDesignOutput.from_mapping(payload)

    def attach_to_experiment(self, design: ExperimentDesignOutput | Mapping[str, Any]) -> Experiment:
        output = design if isinstance(design, ExperimentDesignOutput) else self.validate(design)
        project = self._experiments.get(output.experiment_id)
        experiment_type = (
            project.experiment_type.value
            if hasattr(project.experiment_type, "value")
            else str(project.experiment_type)
        )
        if output.experiment_type != experiment_type:
            raise ExperimentDesignValidationError(
                "experiment_type must match the target experiment before design output can be attached."
            )

        updated = replace(
            project,
            generated_design_json=output.to_dict(),
            knowledge_refs=output.knowledge_refs,
        )
        return self._experiments.update(updated)


def _review_status_from_orchestration(metadata: Mapping[str, Any]) -> KnowledgeReviewStatus:
    retrieval = _mapping_value(metadata, "retrieval")
    if retrieval.get("review_status") == KnowledgeReviewStatus.DRAFT_REVIEW_REQUIRED.value:
        return KnowledgeReviewStatus.DRAFT_REVIEW_REQUIRED

    statuses = _mapping_value(retrieval, "knowledge_ref_statuses")
    if KnowledgeReviewStatus.DRAFT_REVIEW_REQUIRED.value in set(statuses.values()):
        return KnowledgeReviewStatus.DRAFT_REVIEW_REQUIRED

    for ref in metadata.get("knowledge_refs", ()):
        if isinstance(ref, Mapping):
            ref_status = ref.get("status") or ref.get("review_status")
            if ref_status == KnowledgeReviewStatus.DRAFT_REVIEW_REQUIRED.value:
                return KnowledgeReviewStatus.DRAFT_REVIEW_REQUIRED

    return KnowledgeReviewStatus.APPROVED


def _normalize_sections(values: Mapping[str, Iterable[str]]) -> dict[str, tuple[str, ...]]:
    if not isinstance(values, Mapping):
        raise ExperimentDesignValidationError("sections must be a mapping.")

    section_keys = set(values)
    required_keys = set(EXPERIMENT_DESIGN_REQUIRED_SECTIONS)
    missing = sorted(required_keys - section_keys)
    unsupported = sorted(section_keys - required_keys)
    if missing:
        raise ExperimentDesignValidationError(f"Missing experiment design sections: {', '.join(missing)}")
    if unsupported:
        raise ExperimentDesignValidationError(f"Unsupported experiment design sections: {', '.join(unsupported)}")

    return {
        key: _normalize_section_items(key, values[key])
        for key in EXPERIMENT_DESIGN_REQUIRED_SECTIONS
    }


def _normalize_section_items(field_name: str, values: Iterable[str]) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise ExperimentDesignValidationError(f"{field_name} must be an iterable of text items.")

    normalized = []
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ExperimentDesignValidationError(f"{field_name} must contain only nonempty text items.")
        normalized.append(value.strip())

    return tuple(normalized)


def _normalize_knowledge_refs(values: Iterable[Mapping[str, Any]]) -> tuple[dict[str, Any], ...]:
    if isinstance(values, (str, bytes)) or isinstance(values, Mapping) or not isinstance(values, Iterable):
        raise ExperimentDesignValidationError("knowledge_refs must be an iterable of mappings.")

    normalized = []
    for value in values:
        if not isinstance(value, Mapping):
            raise ExperimentDesignValidationError("knowledge_refs must contain only mapping values.")
        ref = dict(value)
        for field_name in ("knowledge_chunk_id", "source_path", "section_title", "version"):
            _validate_required_text(f"knowledge_refs.{field_name}", ref.get(field_name))
        normalized.append(ref)

    return tuple(normalized)


def _normalize_generated_by(value: Mapping[str, str]) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise ExperimentDesignValidationError("generated_by must be a mapping.")

    generated_by = dict(value)
    for field_name in ("agent", "model", "prompt_version"):
        _validate_required_text(f"generated_by.{field_name}", generated_by.get(field_name))
    return generated_by


def _coerce_review_status(value: KnowledgeReviewStatus | str) -> KnowledgeReviewStatus:
    try:
        return KnowledgeReviewStatus(value)
    except ValueError as exc:
        raise ExperimentDesignValidationError(f"Unsupported review_status: {value!r}") from exc


def _mapping_value(values: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = values.get(key, {})
    return value if isinstance(value, Mapping) else {}


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ExperimentDesignValidationError("optional text fields must be strings when provided.")

    normalized = value.strip()
    return normalized or None


def _validate_required_text(field_name: str, value: Any) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ExperimentDesignValidationError(f"{field_name} is required.")
