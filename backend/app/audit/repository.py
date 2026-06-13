"""Audit log repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import AuditEvent
from .types import AuditTargetType, coerce_audit_target_type


class AuditEventNotFoundError(LookupError):
    """Raised when an audit event id does not exist."""


class AuditEventConflictError(ValueError):
    """Raised when an audit event id already exists."""


class AuditLogRepository(Protocol):
    """Storage-independent audit log repository."""

    def add(self, event: AuditEvent) -> AuditEvent:
        """Persist an event."""
        ...

    def get(self, event_id: str) -> AuditEvent:
        """Return an event by id."""
        ...

    def list_by_actor(self, actor_id: str) -> list[AuditEvent]:
        """List events in insertion order for an actor."""
        ...

    def list_by_target(self, target_type: AuditTargetType | str, target_id: str) -> list[AuditEvent]:
        """List events in insertion order for a target."""
        ...

    def list_by_experiment(self, experiment_id: str) -> list[AuditEvent]:
        """List events in insertion order for an experiment."""
        ...


class InMemoryAuditLogRepository:
    """In-memory append-only repository for tests and early validation.

    This repository is intentionally not a production persistence layer and is
    not documented as thread-safe.
    """

    def __init__(self) -> None:
        self._events: dict[str, AuditEvent] = {}
        self._event_order: list[str] = []

    def add(self, event: AuditEvent) -> AuditEvent:
        if event.id in self._events:
            raise AuditEventConflictError(f"Audit event already exists: {event.id}")

        self._events[event.id] = event
        self._event_order.append(event.id)
        return event

    def get(self, event_id: str) -> AuditEvent:
        try:
            return self._events[event_id]
        except KeyError as exc:
            raise AuditEventNotFoundError(f"Audit event not found: {event_id}") from exc

    def list_by_actor(self, actor_id: str) -> list[AuditEvent]:
        return [
            event
            for event in self._iter_events()
            if event.actor_id == actor_id
        ]

    def list_by_target(self, target_type: AuditTargetType | str, target_id: str) -> list[AuditEvent]:
        coerced_target_type = coerce_audit_target_type(target_type)
        return [
            event
            for event in self._iter_events()
            if event.target_type == coerced_target_type and event.target_id == target_id
        ]

    def list_by_experiment(self, experiment_id: str) -> list[AuditEvent]:
        return [
            event
            for event in self._iter_events()
            if event.experiment_id == experiment_id
        ]

    def _iter_events(self) -> list[AuditEvent]:
        return [self._events[event_id] for event_id in self._event_order]
