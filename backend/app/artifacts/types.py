"""Artifact Registry enum definitions.

These values mirror the artifact types and lifecycle states documented in
``docs/02_TECH_SPEC.md``.
"""

from enum import Enum


class ArtifactType(str, Enum):
    RAW_DATASET_CSV = "raw_dataset_csv"
    CLEANED_DATASET_CSV = "cleaned_dataset_csv"
    VALIDATION_RESULT_JSON = "validation_result_json"
    EXPERIMENT_DESIGN_JSON = "experiment_design_json"
    ANALYSIS_RESULT_JSON = "analysis_result_json"
    ANALYSIS_DIAGNOSTICS_JSON = "analysis_diagnostics_json"
    CHART_PNG = "chart_png"
    CHART_SVG = "chart_svg"
    REPORT_CONTENT_JSON = "report_content_json"
    REPORT_DOCX = "report_docx"
    REPORT_PDF = "report_pdf"
    PPT_SLIDE_MODEL_JSON = "ppt_slide_model_json"
    PPTX = "pptx"
    JOB_LOG_JSON = "job_log_json"


class ArtifactStatus(str, Enum):
    PENDING = "pending"
    AVAILABLE = "available"
    SUPERSEDED = "superseded"
    FAILED = "failed"
    DELETED = "deleted"


JSON_ARTIFACT_TYPES = frozenset(
    {
        ArtifactType.VALIDATION_RESULT_JSON,
        ArtifactType.EXPERIMENT_DESIGN_JSON,
        ArtifactType.ANALYSIS_RESULT_JSON,
        ArtifactType.ANALYSIS_DIAGNOSTICS_JSON,
        ArtifactType.REPORT_CONTENT_JSON,
        ArtifactType.PPT_SLIDE_MODEL_JSON,
        ArtifactType.JOB_LOG_JSON,
    }
)

FILE_ARTIFACT_TYPES = frozenset(set(ArtifactType) - JSON_ARTIFACT_TYPES)

