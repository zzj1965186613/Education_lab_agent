"""Authentication and MVP RBAC foundation."""

from .models import ProjectAccessContext, User, UserValidationError
from .passwords import PasswordHashError, hash_password, verify_password
from .permissions import PermissionDeniedError, PermissionService, SystemExecutionContext
from .repository import (
    DuplicateUserEmailError,
    InMemoryUserRepository,
    UserNotFoundError,
    UserRepository,
)
from .service import AuthService
from .types import (
    DEFERRED_ROLES,
    MVP_ENABLED_ROLES,
    RESERVED_ROLES,
    Operation,
    ResourceType,
    UserRole,
)

__all__ = [
    "AuthService",
    "DEFERRED_ROLES",
    "DuplicateUserEmailError",
    "InMemoryUserRepository",
    "MVP_ENABLED_ROLES",
    "Operation",
    "PasswordHashError",
    "PermissionDeniedError",
    "PermissionService",
    "ProjectAccessContext",
    "RESERVED_ROLES",
    "ResourceType",
    "SystemExecutionContext",
    "User",
    "UserNotFoundError",
    "UserRepository",
    "UserRole",
    "UserValidationError",
    "hash_password",
    "verify_password",
]
