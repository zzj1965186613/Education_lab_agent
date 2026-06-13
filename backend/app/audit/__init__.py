"""Operational audit/event log foundation."""

from .models import AuditEvent, AuditEventValidationError, SECRET_METADATA_KEYS
from .repository import (
    AuditEventConflictError,
    AuditEventNotFoundError,
    AuditLogRepository,
    InMemoryAuditLogRepository,
)
from .service import AuditLogService
from .types import AuditAction, AuditTargetType

__all__ = [
    "AuditAction",
    "AuditEvent",
    "AuditEventConflictError",
    "AuditEventNotFoundError",
    "AuditEventValidationError",
    "AuditLogRepository",
    "AuditLogService",
    "AuditTargetType",
    "InMemoryAuditLogRepository",
    "SECRET_METADATA_KEYS",
]
