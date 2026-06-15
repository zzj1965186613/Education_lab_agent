"""Experiment project enum definitions.

These values mirror the MVP experiment project fields documented in
``docs/02_TECH_SPEC.md``.
"""

from enum import Enum


class ExperimentStatus(str, Enum):
    DRAFT = "draft"
    GENERATING_DESIGN = "generating_design"
    DESIGN_READY = "design_ready"
    DATASET_UPLOADED = "dataset_uploaded"
    ANALYSIS_RUNNING = "analysis_running"
    ANALYSIS_READY = "analysis_ready"
    REPORT_READY = "report_ready"
    PPT_READY = "ppt_ready"
    ARCHIVED = "archived"
    FAILED = "failed"


class ExperimentType(str, Enum):
    MUON_LIFETIME = "muon_lifetime"


TERMINAL_EXPERIMENT_STATUSES = frozenset(
    {
        ExperimentStatus.ARCHIVED,
        ExperimentStatus.FAILED,
    }
)

REOPENABLE_EXPERIMENT_STATUSES = TERMINAL_EXPERIMENT_STATUSES
