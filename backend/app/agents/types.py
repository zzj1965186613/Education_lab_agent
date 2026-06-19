"""Agent orchestration enum definitions."""

from enum import Enum


class AgentGenerationStatus(str, Enum):
    QUEUED_FOR_TASK_206 = "queued_for_task_206"


class AgentPlanStepStatus(str, Enum):
    COMPLETED = "completed"
    QUEUED = "queued"
    DEFERRED = "deferred"


class KnowledgeReviewStatus(str, Enum):
    APPROVED = "approved"
    DRAFT_REVIEW_REQUIRED = "draft_review_required"
