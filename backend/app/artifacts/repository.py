"""Artifact Registry repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import GeneratedArtifact


class ArtifactNotFoundError(LookupError):
    """Raised when an artifact id does not exist."""


class ArtifactConflictError(ValueError):
    """Raised when an artifact id already exists."""


class ArtifactRepository(Protocol):
    """Storage-independent artifact metadata repository."""

    def add(self, artifact: GeneratedArtifact) -> GeneratedArtifact:
        """Persist a new artifact record."""

    def get(self, artifact_id: str) -> GeneratedArtifact:
        """Return an artifact by id."""

    def update(self, artifact: GeneratedArtifact) -> GeneratedArtifact:
        """Replace an existing artifact record."""

    def list_by_experiment(self, experiment_id: str) -> list[GeneratedArtifact]:
        """List artifacts owned by an experiment."""


class InMemoryArtifactRepository:
    """In-memory repository for unit tests and early service validation."""

    def __init__(self) -> None:
        self._artifacts: dict[str, GeneratedArtifact] = {}

    def add(self, artifact: GeneratedArtifact) -> GeneratedArtifact:
        if artifact.id in self._artifacts:
            raise ArtifactConflictError(f"Artifact already exists: {artifact.id}")

        self._artifacts[artifact.id] = artifact
        return artifact

    def get(self, artifact_id: str) -> GeneratedArtifact:
        try:
            return self._artifacts[artifact_id]
        except KeyError as exc:
            raise ArtifactNotFoundError(f"Artifact not found: {artifact_id}") from exc

    def update(self, artifact: GeneratedArtifact) -> GeneratedArtifact:
        if artifact.id not in self._artifacts:
            raise ArtifactNotFoundError(f"Artifact not found: {artifact.id}")

        self._artifacts[artifact.id] = artifact
        return artifact

    def list_by_experiment(self, experiment_id: str) -> list[GeneratedArtifact]:
        return [
            artifact
            for artifact in self._artifacts.values()
            if artifact.experiment_id == experiment_id
        ]

