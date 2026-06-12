"""Artifact Registry service layer."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from typing import Any

from .models import GeneratedArtifact
from .repository import ArtifactRepository
from .types import ArtifactStatus


class ArtifactStateTransitionError(ValueError):
    """Raised when an artifact lifecycle transition is not allowed."""


class ArtifactRegistryService:
    """Coordinates artifact metadata creation and lifecycle transitions."""

    _ALLOWED_TRANSITIONS = {
        (ArtifactStatus.PENDING, ArtifactStatus.AVAILABLE),
        (ArtifactStatus.PENDING, ArtifactStatus.FAILED),
        (ArtifactStatus.AVAILABLE, ArtifactStatus.SUPERSEDED),
    }

    def __init__(self, repository: ArtifactRepository) -> None:
        self._repository = repository

    def create_artifact(self, **fields: Any) -> GeneratedArtifact:
        artifact = GeneratedArtifact(**fields)
        return self._repository.add(artifact)

    def get_artifact(self, artifact_id: str) -> GeneratedArtifact:
        return self._repository.get(artifact_id)

    def list_by_experiment(self, experiment_id: str) -> list[GeneratedArtifact]:
        return self._repository.list_by_experiment(experiment_id)

    def mark_available(self, artifact_id: str, **updates: Any) -> GeneratedArtifact:
        return self._transition(artifact_id, ArtifactStatus.AVAILABLE, **updates)

    def mark_failed(self, artifact_id: str, **updates: Any) -> GeneratedArtifact:
        return self._transition(artifact_id, ArtifactStatus.FAILED, **updates)

    def mark_superseded(self, artifact_id: str, **updates: Any) -> GeneratedArtifact:
        return self._transition(artifact_id, ArtifactStatus.SUPERSEDED, **updates)

    def _transition(
        self,
        artifact_id: str,
        next_status: ArtifactStatus,
        **updates: Any,
    ) -> GeneratedArtifact:
        current = self._repository.get(artifact_id)
        transition = (current.status, next_status)

        if transition not in self._ALLOWED_TRANSITIONS:
            raise ArtifactStateTransitionError(
                f"Artifact transition {current.status.value!r} -> {next_status.value!r} is not allowed."
            )

        updated = replace(
            current,
            **updates,
            status=next_status,
            updated_at=datetime.now(timezone.utc),
        )
        return self._repository.update(updated)

