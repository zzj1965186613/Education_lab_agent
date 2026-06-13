"""Authentication and authorization enum definitions."""

from enum import Enum


class UserRole(str, Enum):
    INSTRUCTOR = "instructor"
    TEACHING_ASSISTANT = "teaching_assistant"
    STUDENT = "student"
    LAB_ADMINISTRATOR = "lab_administrator"
    KNOWLEDGE_CURATOR = "knowledge_curator"
    SYSTEM_ADMINISTRATOR = "system_administrator"


MVP_ENABLED_ROLES = frozenset(
    {
        UserRole.INSTRUCTOR,
        UserRole.TEACHING_ASSISTANT,
    }
)

DEFERRED_ROLES = frozenset({UserRole.STUDENT})

RESERVED_ROLES = frozenset(
    {
        UserRole.LAB_ADMINISTRATOR,
        UserRole.KNOWLEDGE_CURATOR,
        UserRole.SYSTEM_ADMINISTRATOR,
    }
)


class ResourceType(str, Enum):
    EXPERIMENT = "experiment"
    DATASET = "dataset"
    ANALYSIS_JOB = "analysis_job"
    JOB = "job"
    GENERATED_ARTIFACT = "generated_artifact"
    REPORT = "report"
    KNOWLEDGE_DOCUMENT = "knowledge_document"
    AUDIT_LOG = "audit_log"


class Operation(str, Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE_ARCHIVE = "delete/archive"
    UPLOAD = "upload"
    DOWNLOAD = "download"
    GENERATE_DESIGN = "generate_design"
    RUN_ANALYSIS = "run_analysis"
    GENERATE_REPORT = "generate_report"
    GENERATE_PPT = "generate_ppt"
    CANCEL_JOB = "cancel_job"


def coerce_user_role(value: UserRole | str) -> UserRole:
    try:
        return UserRole(value)
    except ValueError as exc:
        raise ValueError(f"Unsupported user role: {value!r}") from exc


def coerce_resource_type(value: ResourceType | str) -> ResourceType:
    try:
        return ResourceType(value)
    except ValueError as exc:
        raise ValueError(f"Unsupported resource type: {value!r}") from exc


def coerce_operation(value: Operation | str) -> Operation:
    try:
        return Operation(value)
    except ValueError as exc:
        raise ValueError(f"Unsupported operation: {value!r}") from exc
