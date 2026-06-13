"""MVP permission checks aligned with the RBAC matrix."""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import ProjectAccessContext, User
from .types import (
    MVP_ENABLED_ROLES,
    Operation,
    ResourceType,
    coerce_operation,
    coerce_resource_type,
)


class PermissionDeniedError(PermissionError):
    """Structured RBAC failure for future API error mapping."""

    error_code = "FORBIDDEN"

    def __init__(
        self,
        *,
        resource: ResourceType,
        operation: Operation,
        user_id: str | None,
        reason: str,
    ) -> None:
        self.resource = resource
        self.operation = operation
        self.user_id = user_id
        self.reason = reason
        super().__init__(reason)

    def to_error_details(self) -> dict[str, str | None]:
        return {
            "resource": self.resource.value,
            "operation": self.operation.value,
            "user_id": self.user_id,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class SystemExecutionContext:
    """Narrow system actor context for already-authorized jobs."""

    job_id: str
    experiment_id: str
    requested_by: str
    allowed_resource_operations: frozenset[tuple[ResourceType, Operation]] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        for field_name in ("job_id", "experiment_id", "requested_by"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value:
                raise ValueError(f"{field_name} is required for system execution context.")

        allowed_pairs = frozenset(
            (coerce_resource_type(resource), coerce_operation(operation))
            for resource, operation in self.allowed_resource_operations
        )
        if not allowed_pairs:
            raise ValueError("allowed_resource_operations is required for system execution context.")
        object.__setattr__(self, "allowed_resource_operations", allowed_pairs)

    def allows(self, resource: ResourceType, operation: Operation) -> bool:
        return (resource, operation) in self.allowed_resource_operations


class PermissionService:
    """Deny-by-default MVP RBAC evaluator."""

    _GLOBAL_ALLOWED = frozenset(
        {
            (ResourceType.EXPERIMENT, Operation.CREATE),
            (ResourceType.KNOWLEDGE_DOCUMENT, Operation.READ),
        }
    )

    _PROJECT_ACCESS_ALLOWED = frozenset(
        {
            (ResourceType.EXPERIMENT, Operation.READ),
            (ResourceType.EXPERIMENT, Operation.UPDATE),
            (ResourceType.EXPERIMENT, Operation.GENERATE_DESIGN),
            (ResourceType.EXPERIMENT, Operation.GENERATE_REPORT),
            (ResourceType.EXPERIMENT, Operation.GENERATE_PPT),
            (ResourceType.DATASET, Operation.READ),
            (ResourceType.DATASET, Operation.UPDATE),
            (ResourceType.DATASET, Operation.UPLOAD),
            (ResourceType.DATASET, Operation.DOWNLOAD),
            (ResourceType.DATASET, Operation.RUN_ANALYSIS),
            (ResourceType.ANALYSIS_JOB, Operation.READ),
            (ResourceType.ANALYSIS_JOB, Operation.RUN_ANALYSIS),
            (ResourceType.ANALYSIS_JOB, Operation.CANCEL_JOB),
            (ResourceType.JOB, Operation.READ),
            (ResourceType.JOB, Operation.CANCEL_JOB),
            (ResourceType.GENERATED_ARTIFACT, Operation.READ),
            (ResourceType.GENERATED_ARTIFACT, Operation.DOWNLOAD),
            (ResourceType.REPORT, Operation.READ),
            (ResourceType.REPORT, Operation.UPDATE),
            (ResourceType.REPORT, Operation.DOWNLOAD),
            (ResourceType.REPORT, Operation.GENERATE_REPORT),
            (ResourceType.AUDIT_LOG, Operation.READ),
        }
    )

    _OWNER_ONLY = frozenset(
        {
            (ResourceType.EXPERIMENT, Operation.DELETE_ARCHIVE),
            (ResourceType.DATASET, Operation.DELETE_ARCHIVE),
            (ResourceType.GENERATED_ARTIFACT, Operation.DELETE_ARCHIVE),
            (ResourceType.REPORT, Operation.DELETE_ARCHIVE),
        }
    )

    def can_access_experiment(self, user: User, context: ProjectAccessContext) -> bool:
        if user.role not in MVP_ENABLED_ROLES:
            return False
        return self._is_owner(user, context) or self._is_participant(user, context)

    def can_perform(
        self,
        resource: ResourceType | str,
        operation: Operation | str,
        user: User | None,
        context: ProjectAccessContext | SystemExecutionContext | None = None,
    ) -> bool:
        resource_type = coerce_resource_type(resource)
        operation_type = coerce_operation(operation)

        if isinstance(context, SystemExecutionContext):
            return user is None and context.allows(resource_type, operation_type)

        if user is None or user.role not in MVP_ENABLED_ROLES:
            return False

        if (resource_type, operation_type) in self._GLOBAL_ALLOWED:
            return True

        if not isinstance(context, ProjectAccessContext):
            return False

        if (resource_type, operation_type) in self._OWNER_ONLY:
            return self._is_owner(user, context)

        if (resource_type, operation_type) not in self._PROJECT_ACCESS_ALLOWED:
            return False

        if resource_type == ResourceType.GENERATED_ARTIFACT and operation_type == Operation.DOWNLOAD:
            if context.artifact_status is not None and context.artifact_status != "available":
                return False

        return self.can_access_experiment(user, context)

    def require_permission(
        self,
        resource: ResourceType | str,
        operation: Operation | str,
        user: User | None,
        context: ProjectAccessContext | SystemExecutionContext | None = None,
    ) -> None:
        resource_type = coerce_resource_type(resource)
        operation_type = coerce_operation(operation)
        if self.can_perform(resource_type, operation_type, user, context):
            return

        raise PermissionDeniedError(
            resource=resource_type,
            operation=operation_type,
            user_id=user.id if user is not None else None,
            reason="User or system context is not authorized for this operation.",
        )

    def _is_owner(self, user: User, context: ProjectAccessContext) -> bool:
        return context.owner_id == user.id

    def _is_participant(self, user: User, context: ProjectAccessContext) -> bool:
        if user.id in context.participant_ids:
            return True

        participant_role = context.participant_roles.get(user.id)
        return participant_role == user.role
