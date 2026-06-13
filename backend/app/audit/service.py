"""Audit log service foundation."""

from __future__ import annotations

from secrets import token_hex
from typing import Any, Mapping

from .models import AuditEvent
from .repository import AuditLogRepository
from .types import AuditAction, AuditTargetType


class AuditLogService:
    """Coordinates audit event creation and lookup."""

    def __init__(self, repository: AuditLogRepository) -> None:
        self._repository = repository

    def record_event(
        self,
        *,
        action: AuditAction | str,
        target_type: AuditTargetType | str,
        target_id: str | None,
        actor_id: str | None = None,
        id: str | None = None,
        experiment_id: str | None = None,
        dataset_id: str | None = None,
        job_id: str | None = None,
        artifact_id: str | None = None,
        request_id: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            id=id or self._generate_event_id(),
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            experiment_id=experiment_id,
            dataset_id=dataset_id,
            job_id=job_id,
            artifact_id=artifact_id,
            request_id=request_id,
            metadata={} if metadata is None else metadata,
        )
        return self._repository.add(event)

    def get_event(self, event_id: str) -> AuditEvent:
        return self._repository.get(event_id)

    def list_by_actor(self, actor_id: str) -> list[AuditEvent]:
        return self._repository.list_by_actor(actor_id)

    def list_by_target(self, target_type: AuditTargetType | str, target_id: str) -> list[AuditEvent]:
        return self._repository.list_by_target(target_type, target_id)

    def list_by_experiment(self, experiment_id: str) -> list[AuditEvent]:
        return self._repository.list_by_experiment(experiment_id)

    def record_permission_denied(
        self,
        *,
        actor_id: str | None,
        resource: str,
        operation: str,
        target_type: AuditTargetType | str,
        target_id: str | None,
        experiment_id: str | None = None,
        request_id: str | None = None,
        reason: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> AuditEvent:
        event_metadata = dict(metadata or {})
        event_metadata.update(
            {
                "resource": resource,
                "operation": operation,
            }
        )
        if reason is not None:
            event_metadata["reason"] = reason

        return self.record_event(
            action=AuditAction.PERMISSION_DENIED,
            target_type=target_type,
            target_id=target_id,
            actor_id=actor_id,
            experiment_id=experiment_id,
            request_id=request_id,
            metadata=event_metadata,
        )

    def record_job_event(
        self,
        *,
        action: AuditAction | str,
        job_id: str,
        actor_id: str | None,
        experiment_id: str,
        dataset_id: str | None = None,
        request_id: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> AuditEvent:
        return self.record_event(
            action=action,
            target_type=AuditTargetType.JOB,
            target_id=job_id,
            actor_id=actor_id,
            experiment_id=experiment_id,
            dataset_id=dataset_id,
            job_id=job_id,
            request_id=request_id,
            metadata=metadata,
        )

    def record_artifact_download(
        self,
        *,
        artifact_id: str,
        actor_id: str,
        experiment_id: str,
        dataset_id: str | None = None,
        job_id: str | None = None,
        request_id: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> AuditEvent:
        return self.record_event(
            action=AuditAction.ARTIFACT_DOWNLOADED,
            target_type=AuditTargetType.GENERATED_ARTIFACT,
            target_id=artifact_id,
            actor_id=actor_id,
            experiment_id=experiment_id,
            dataset_id=dataset_id,
            job_id=job_id,
            artifact_id=artifact_id,
            request_id=request_id,
            metadata=metadata,
        )

    def _generate_event_id(self) -> str:
        return f"aud_{token_hex(16)}"
