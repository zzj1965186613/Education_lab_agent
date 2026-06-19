"""Main Agent orchestration skeleton for experiment design generation."""

from __future__ import annotations

from hashlib import sha256
from typing import Any, Mapping

from backend.app.auth import Operation, PermissionService, ProjectAccessContext, ResourceType, User
from backend.app.experiments import Experiment, ExperimentRepository
from backend.app.jobs import JobService, JobStatus, JobType
from backend.app.rag import RagRetrievalService

from .models import (
    AgentGenerationMetadata,
    AgentOrchestrationValidationError,
    DesignGenerationPlanResult,
    RetrievedKnowledgeContext,
    RetrievalSettings,
    build_generation_plan_metadata,
)
from .repository import (
    AgentGenerationMetadataRepository,
    InMemoryAgentGenerationMetadataRepository,
)


class MainAgentOrchestrator:
    """Coordinates TASK-205 retrieval, authorization, and job metadata only."""

    def __init__(
        self,
        *,
        experiments: ExperimentRepository,
        jobs: JobService,
        retrieval: RagRetrievalService,
        generation_metadata: AgentGenerationMetadataRepository | None = None,
        permissions: PermissionService | None = None,
    ) -> None:
        self._experiments = experiments
        self._jobs = jobs
        self._retrieval = retrieval
        self._generation_metadata = generation_metadata or InMemoryAgentGenerationMetadataRepository()
        self._permissions = permissions or PermissionService()

    def plan_design_generation(
        self,
        *,
        actor: User,
        experiment_id: str,
        prompt: str,
        options: Mapping[str, Any] | None = None,
        idempotency_key: str,
        retrieval_settings: RetrievalSettings | Mapping[str, Any] | None = None,
    ) -> DesignGenerationPlanResult:
        """Create or reuse a generate_design job with deterministic plan metadata.

        TASK-205 does not call an LLM and does not create final experiment design
        content. The generated design contract starts in TASK-206.
        """

        project = self._get_authorized_experiment(actor=actor, experiment_id=experiment_id)
        normalized_prompt = self._validate_prompt(prompt)
        normalized_options = self._validate_options(options)
        normalized_idempotency_key = self._validate_idempotency_key(idempotency_key)
        settings = RetrievalSettings.from_value(retrieval_settings)

        knowledge_context = self.retrieve_approved_knowledge(
            actor=actor,
            experiment_id=project.id,
            prompt=normalized_prompt,
            retrieval_settings=settings,
        )
        metadata = build_generation_plan_metadata(
            experiment_id=project.id,
            requested_by=actor.id,
            prompt=normalized_prompt,
            options=normalized_options,
            retrieval_settings=settings,
            knowledge_context=knowledge_context,
        )
        job = self._jobs.create_job(
            id=self._generate_job_id(
                experiment_id=project.id,
                requested_by=actor.id,
                idempotency_key=normalized_idempotency_key,
            ),
            job_type=JobType.GENERATE_DESIGN,
            status=JobStatus.QUEUED,
            experiment_id=project.id,
            dataset_id=None,
            requested_by=actor.id,
            input_json=metadata,
            output_artifact_ids=(),
            error=None,
            idempotency_key=normalized_idempotency_key,
            attempt_count=0,
            max_attempts=1,
        )
        self._generation_metadata.save(AgentGenerationMetadata.from_job(job))
        return self._result_from_job(job)

    def get_generation_metadata(self, job_id: str) -> AgentGenerationMetadata:
        return self._generation_metadata.get_by_job(job_id)

    def list_generation_metadata(self, experiment_id: str) -> list[AgentGenerationMetadata]:
        return self._generation_metadata.list_by_experiment(experiment_id)

    def retrieve_approved_knowledge(
        self,
        *,
        actor: User,
        experiment_id: str,
        prompt: str,
        retrieval_settings: RetrievalSettings | Mapping[str, Any] | None = None,
    ) -> RetrievedKnowledgeContext:
        project = self._get_authorized_experiment(actor=actor, experiment_id=experiment_id)
        settings = RetrievalSettings.from_value(retrieval_settings)
        query = settings.to_approved_query(
            prompt=self._validate_prompt(prompt),
            experiment_type=self._experiment_type_value(project),
        )
        return RetrievedKnowledgeContext(
            query=query,
            results=tuple(self._retrieval.retrieve(query)),
            review_status="approved",
            explicit_draft_helper_used=False,
        )

    def retrieve_development_draft_knowledge(
        self,
        *,
        actor: User,
        experiment_id: str,
        prompt: str,
        retrieval_settings: RetrievalSettings | Mapping[str, Any] | None = None,
    ) -> RetrievedKnowledgeContext:
        project = self._get_authorized_experiment(actor=actor, experiment_id=experiment_id)
        settings = RetrievalSettings.from_value(retrieval_settings)
        query = settings.to_development_draft_query(
            prompt=self._validate_prompt(prompt),
            experiment_type=self._experiment_type_value(project),
        )
        return RetrievedKnowledgeContext(
            query=query,
            results=tuple(self._retrieval.retrieve(query)),
            review_status="draft_review_required",
            explicit_draft_helper_used=True,
        )

    def _get_authorized_experiment(self, *, actor: User, experiment_id: str) -> Experiment:
        if actor is None:
            raise AgentOrchestrationValidationError("actor is required.")
        if not isinstance(experiment_id, str) or not experiment_id.strip():
            raise AgentOrchestrationValidationError("experiment_id is required.")

        project = self._experiments.get(experiment_id)
        self._permissions.require_permission(
            ResourceType.EXPERIMENT,
            Operation.GENERATE_DESIGN,
            actor,
            ProjectAccessContext(
                experiment_id=project.id,
                owner_id=project.owner_id,
                participant_ids=project.participant_ids,
                participant_roles=project.participant_roles,
                requested_by=actor.id,
            ),
        )
        return project

    @staticmethod
    def _result_from_job(job: Any) -> DesignGenerationPlanResult:
        metadata = dict(job.input_json)
        knowledge_refs = tuple(metadata.get("knowledge_refs", ()))
        return DesignGenerationPlanResult(
            job=job,
            metadata=metadata,
            knowledge_refs=knowledge_refs,
        )

    @staticmethod
    def _generate_job_id(*, experiment_id: str, requested_by: str, idempotency_key: str) -> str:
        digest = sha256(
            f"{JobType.GENERATE_DESIGN.value}\0{experiment_id}\0{requested_by}\0{idempotency_key}".encode("utf-8")
        ).hexdigest()[:20]
        return f"job_generate_design_{digest}"

    @staticmethod
    def _validate_prompt(prompt: str) -> str:
        if not isinstance(prompt, str) or not prompt.strip():
            raise AgentOrchestrationValidationError("prompt is required.")
        return prompt.strip()

    @staticmethod
    def _validate_options(options: Mapping[str, Any] | None) -> Mapping[str, Any]:
        if options is None:
            return {}
        if not isinstance(options, Mapping):
            raise AgentOrchestrationValidationError("options must be a mapping when provided.")
        return dict(options)

    @staticmethod
    def _validate_idempotency_key(idempotency_key: str) -> str:
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise AgentOrchestrationValidationError("idempotency_key is required.")
        return idempotency_key.strip()

    @staticmethod
    def _experiment_type_value(project: Experiment) -> str:
        value = project.experiment_type
        return value.value if hasattr(value, "value") else str(value)
