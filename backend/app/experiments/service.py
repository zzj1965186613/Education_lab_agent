"""Experiment project service layer."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from secrets import token_urlsafe
from typing import Any, Mapping

from ..auth import Operation, PermissionService, ProjectAccessContext, ResourceType, User

from .models import Experiment, ExperimentValidationError
from .repository import ExperimentRepository
from .types import (
    ExperimentStatus,
    ExperimentType,
    REOPENABLE_EXPERIMENT_STATUSES,
    TERMINAL_EXPERIMENT_STATUSES,
)


class ExperimentStateTransitionError(ValueError):
    """Raised when an experiment lifecycle transition is not allowed."""


class ExperimentService:
    """Coordinates experiment project creation and lifecycle transitions."""

    _ALLOWED_TRANSITIONS = {
        (ExperimentStatus.DRAFT, ExperimentStatus.GENERATING_DESIGN),
        (ExperimentStatus.GENERATING_DESIGN, ExperimentStatus.DESIGN_READY),
        (ExperimentStatus.DESIGN_READY, ExperimentStatus.DATASET_UPLOADED),
        (ExperimentStatus.DATASET_UPLOADED, ExperimentStatus.ANALYSIS_RUNNING),
        (ExperimentStatus.ANALYSIS_RUNNING, ExperimentStatus.ANALYSIS_READY),
        (ExperimentStatus.ANALYSIS_READY, ExperimentStatus.REPORT_READY),
        (ExperimentStatus.REPORT_READY, ExperimentStatus.PPT_READY),
    }

    def __init__(self, repository: ExperimentRepository) -> None:
        self._repository = repository

    def create(
        self,
        *,
        owner_id: str,
        title: str,
        input_prompt: str,
        experiment_type: ExperimentType | str = ExperimentType.MUON_LIFETIME,
        id: str | None = None,
    ) -> Experiment:
        experiment = Experiment(
            id=id or self._generate_experiment_id(),
            owner_id=owner_id,
            title=title,
            experiment_type=experiment_type,
            status=ExperimentStatus.DRAFT,
            input_prompt=input_prompt,
        )
        return self._repository.add(experiment)

    def get(self, experiment_id: str) -> Experiment:
        return self._repository.get(experiment_id)

    def list_by_owner(self, owner_id: str) -> list[Experiment]:
        return self._repository.list_by_owner(owner_id)

    def update_status(
        self,
        experiment_id: str,
        status: ExperimentStatus | str,
        **updates: Any,
    ) -> Experiment:
        next_status = self._coerce_status(status)
        current = self._repository.get(experiment_id)

        if current.status in TERMINAL_EXPERIMENT_STATUSES:
            raise ExperimentStateTransitionError(
                f"Terminal experiment {experiment_id} cannot be transitioned."
            )

        if next_status in {ExperimentStatus.ARCHIVED, ExperimentStatus.FAILED}:
            return self._replace(current, status=next_status, **updates)

        transition = (current.status, next_status)
        if transition not in self._ALLOWED_TRANSITIONS:
            raise ExperimentStateTransitionError(
                f"Experiment transition {current.status.value!r} -> {next_status.value!r} is not allowed."
            )

        return self._replace(current, status=next_status, **updates)

    def reopen(self, experiment_id: str) -> Experiment:
        current = self._repository.get(experiment_id)
        if current.status not in REOPENABLE_EXPERIMENT_STATUSES:
            raise ExperimentStateTransitionError("Only archived or failed experiments can be reopened.")

        return self._replace(current, status=ExperimentStatus.DRAFT)

    def _replace(self, current: Experiment, **updates: Any) -> Experiment:
        updated = replace(
            current,
            **updates,
            updated_at=datetime.now(timezone.utc),
        )
        return self._repository.update(updated)

    def _generate_experiment_id(self) -> str:
        return f"exp_{token_urlsafe(16)}"

    @staticmethod
    def _coerce_status(value: ExperimentStatus | str) -> ExperimentStatus:
        try:
            return ExperimentStatus(value)
        except ValueError as exc:
            raise ExperimentValidationError(f"Unsupported experiment status: {value!r}") from exc


class ExperimentProjectService:
    """Permission-aware compatibility service for experiment projects."""

    def __init__(
        self,
        repository: ExperimentRepository,
        permissions: PermissionService | None = None,
    ) -> None:
        self._repository = repository
        self._experiments = ExperimentService(repository)
        self._permissions = permissions or PermissionService()

    def create_project(
        self,
        *,
        actor: User,
        title: str,
        input_prompt: str,
        experiment_type: ExperimentType | str = ExperimentType.MUON_LIFETIME,
        status: ExperimentStatus | str = ExperimentStatus.DRAFT,
        id: str | None = None,
        participant_ids: frozenset[str] | set[str] | tuple[str, ...] = frozenset(),
        participant_roles: Mapping[str, str] | None = None,
        generated_design_json: Mapping[str, Any] | None = None,
        knowledge_refs: tuple[Mapping[str, Any], ...] = (),
    ) -> Experiment:
        self._permissions.require_permission(
            ResourceType.EXPERIMENT,
            Operation.CREATE,
            actor,
        )
        project = Experiment(
            id=id or f"exp_{token_urlsafe(16)}",
            owner_id=actor.id,
            title=title,
            experiment_type=experiment_type,
            status=status,
            input_prompt=input_prompt,
            generated_design_json=generated_design_json,
            knowledge_refs=knowledge_refs,
            participant_ids=frozenset(participant_ids),
            participant_roles=participant_roles or {},
        )
        if project.status != ExperimentStatus.DRAFT:
            raise ExperimentValidationError("New experiment projects must start in draft status.")

        return self._repository.add(project)

    def get_project(self, experiment_id: str, *, actor: User) -> Experiment:
        project = self._repository.get(experiment_id)
        self._require_project_permission(project, Operation.READ, actor)
        return project

    def list_projects(
        self,
        *,
        actor: User,
        status: ExperimentStatus | str | None = None,
        experiment_type: ExperimentType | str | None = None,
    ) -> list[Experiment]:
        expected_status = ExperimentService._coerce_status(status) if status is not None else None
        expected_type = self._coerce_experiment_type(experiment_type) if experiment_type is not None else None
        projects = []
        for project in self._repository.list_accessible_to(actor.id):
            if expected_status is not None and project.status != expected_status:
                continue
            if expected_type is not None and project.experiment_type != expected_type:
                continue
            if self._can_access_project(project, Operation.READ, actor):
                projects.append(project)
        return projects

    def update_status(
        self,
        experiment_id: str,
        status: ExperimentStatus | str,
        *,
        actor: User,
        **updates: Any,
    ) -> Experiment:
        next_status = ExperimentService._coerce_status(status)
        project = self._repository.get(experiment_id)
        operation = Operation.DELETE_ARCHIVE if next_status == ExperimentStatus.ARCHIVED else Operation.UPDATE
        self._require_project_permission(project, operation, actor)
        return self._experiments.update_status(experiment_id, next_status, **updates)

    def reopen_project(self, experiment_id: str, *, actor: User) -> Experiment:
        project = self._repository.get(experiment_id)
        self._require_project_permission(project, Operation.UPDATE, actor)
        return self._experiments.reopen(experiment_id)

    def _require_project_permission(
        self,
        project: Experiment,
        operation: Operation,
        actor: User,
    ) -> None:
        self._permissions.require_permission(
            ResourceType.EXPERIMENT,
            operation,
            actor,
            self._access_context(project),
        )

    def _can_access_project(
        self,
        project: Experiment,
        operation: Operation,
        actor: User,
    ) -> bool:
        return self._permissions.can_perform(
            ResourceType.EXPERIMENT,
            operation,
            actor,
            self._access_context(project),
        )

    def _access_context(self, project: Experiment) -> ProjectAccessContext:
        return ProjectAccessContext(
            experiment_id=project.id,
            owner_id=project.owner_id,
            participant_ids=project.participant_ids,
            participant_roles=project.participant_roles,
        )

    @staticmethod
    def _coerce_experiment_type(value: ExperimentType | str) -> ExperimentType:
        try:
            return ExperimentType(value)
        except ValueError as exc:
            raise ExperimentValidationError(f"Unsupported experiment_type: {value!r}") from exc


ExperimentProjectStateTransitionError = ExperimentStateTransitionError
