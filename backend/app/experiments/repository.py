"""Experiment project repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import Experiment


class ExperimentNotFoundError(LookupError):
    """Raised when an experiment id does not exist."""


class ExperimentConflictError(ValueError):
    """Raised when an experiment id already exists."""


class ExperimentRepository(Protocol):
    """Storage-independent experiment project repository."""

    def add(self, experiment: Experiment) -> Experiment:
        """Persist a new experiment project."""

    def get(self, experiment_id: str) -> Experiment:
        """Return an experiment project by id."""

    def update(self, experiment: Experiment) -> Experiment:
        """Replace an existing experiment project."""

    def list_all(self) -> list[Experiment]:
        """List all experiment projects in repository order."""

    def list_by_owner(self, owner_id: str) -> list[Experiment]:
        """List experiment projects owned by a user."""

    def list_accessible_to(self, user_id: str) -> list[Experiment]:
        """List projects where the user is owner or participant."""


class InMemoryExperimentRepository:
    """In-memory repository for unit tests and early service validation."""

    def __init__(self) -> None:
        self._experiments: dict[str, Experiment] = {}

    def add(self, experiment: Experiment) -> Experiment:
        if experiment.id in self._experiments:
            raise ExperimentConflictError(f"Experiment already exists: {experiment.id}")

        self._experiments[experiment.id] = experiment
        return experiment

    def get(self, experiment_id: str) -> Experiment:
        try:
            return self._experiments[experiment_id]
        except KeyError as exc:
            raise ExperimentNotFoundError(f"Experiment not found: {experiment_id}") from exc

    def update(self, experiment: Experiment) -> Experiment:
        if experiment.id not in self._experiments:
            raise ExperimentNotFoundError(f"Experiment not found: {experiment.id}")

        self._experiments[experiment.id] = experiment
        return experiment

    def list_all(self) -> list[Experiment]:
        return list(self._experiments.values())

    def list_by_owner(self, owner_id: str) -> list[Experiment]:
        return [
            experiment
            for experiment in self._experiments.values()
            if experiment.owner_id == owner_id
        ]

    def list_accessible_to(self, user_id: str) -> list[Experiment]:
        return [
            experiment
            for experiment in self._experiments.values()
            if experiment.can_be_accessed_by(user_id)
        ]


InMemoryExperimentProjectRepository = InMemoryExperimentRepository
