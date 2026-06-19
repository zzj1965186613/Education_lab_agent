"""Agent generation metadata repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import AgentGenerationMetadata


class AgentGenerationMetadataNotFoundError(LookupError):
    """Raised when generation metadata does not exist for a job id."""


class AgentGenerationMetadataRepository(Protocol):
    """Storage-independent repository for persisted generation metadata."""

    def save(self, metadata: AgentGenerationMetadata) -> AgentGenerationMetadata:
        """Persist or replace generation metadata."""

    def get_by_job(self, job_id: str) -> AgentGenerationMetadata:
        """Return generation metadata by job id."""

    def list_by_experiment(self, experiment_id: str) -> list[AgentGenerationMetadata]:
        """List generation metadata records for an experiment."""


class InMemoryAgentGenerationMetadataRepository:
    """In-memory repository for unit tests and early service validation."""

    def __init__(self) -> None:
        self._metadata_by_job: dict[str, AgentGenerationMetadata] = {}
        self._job_order: list[str] = []

    def save(self, metadata: AgentGenerationMetadata) -> AgentGenerationMetadata:
        if metadata.job_id not in self._metadata_by_job:
            self._job_order.append(metadata.job_id)

        self._metadata_by_job[metadata.job_id] = metadata
        return metadata

    def get_by_job(self, job_id: str) -> AgentGenerationMetadata:
        try:
            return self._metadata_by_job[job_id]
        except KeyError as exc:
            raise AgentGenerationMetadataNotFoundError(
                f"Agent generation metadata not found for job: {job_id}"
            ) from exc

    def list_by_experiment(self, experiment_id: str) -> list[AgentGenerationMetadata]:
        return [
            self._metadata_by_job[job_id]
            for job_id in self._job_order
            if self._metadata_by_job[job_id].experiment_id == experiment_id
        ]
