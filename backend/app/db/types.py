"""Database table identifiers for the schema baseline."""

from enum import Enum


class TableName(str, Enum):
    USERS = "users"
    EXPERIMENTS = "experiments"
    EXPERIMENT_PARTICIPANTS = "experiment_participants"
    DATASETS = "datasets"
    JOBS = "jobs"
    ANALYSIS_JOBS = "analysis_jobs"
    REPORTS = "reports"
    GENERATED_ARTIFACTS = "generated_artifacts"
    KNOWLEDGE_DOCUMENTS = "knowledge_documents"
    KNOWLEDGE_CHUNKS = "knowledge_chunks"
    AUDIT_LOGS = "audit_logs"

