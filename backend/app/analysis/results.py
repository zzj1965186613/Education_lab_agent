"""Persisted analysis result retrieval for review surfaces."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from typing import Any, Mapping

from ..artifacts import ArtifactNotFoundError, ArtifactRegistryService, ArtifactStatus, ArtifactType, GeneratedArtifact
from ..jobs import JobNotFoundError, JobRecord, JobService
from ..storage import ObjectNotFoundError, ObjectStorageError, ObjectStorageProvider
from .models import ANALYSIS_JOB_ID_PATTERN, AnalysisJobRecord
from .repository import AnalysisJobNotFoundError, AnalysisJobRepository


ANALYSIS_RESULT_REVIEW_SCHEMA_VERSION = "analysis_result_review.v1"
CHART_ARTIFACT_TYPES = frozenset({ArtifactType.CHART_PNG, ArtifactType.CHART_SVG})


class AnalysisResultRetrievalError(ValueError):
    """Raised when a persisted analysis result cannot be returned."""

    def __init__(
        self,
        error_code: str,
        user_message: str,
        developer_message: str | None = None,
        *,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        self.error_code = error_code
        self.user_message = user_message
        self.developer_message = developer_message or user_message
        self.details = dict(details or {})
        super().__init__(self.developer_message)


@dataclass(frozen=True)
class PersistedAnalysisResult:
    """Resolved analysis result and associated metadata for the review UI."""

    analysis_job: AnalysisJobRecord
    job: JobRecord
    result_artifact: GeneratedArtifact
    analysis_result_json: Mapping[str, Any]
    chart_artifacts: tuple[GeneratedArtifact, ...]


class AnalysisResultReviewService:
    """Loads persisted analysis results without recomputing analysis outputs."""

    def __init__(
        self,
        *,
        analysis_jobs: AnalysisJobRepository,
        jobs: JobService,
        artifacts: ArtifactRegistryService,
        storage: ObjectStorageProvider,
    ) -> None:
        self._analysis_jobs = analysis_jobs
        self._jobs = jobs
        self._artifacts = artifacts
        self._storage = storage

    def get_persisted_result(self, analysis_job_id: str) -> PersistedAnalysisResult:
        """Return the stored result JSON and chart artifact metadata."""

        if not ANALYSIS_JOB_ID_PATTERN.fullmatch(analysis_job_id):
            raise AnalysisResultRetrievalError(
                "INVALID_ANALYSIS_JOB_ID",
                "The analysis job id is invalid.",
                "analysis_job_id must start with 'anjob_' and use API-safe id characters.",
                details={"analysis_job_id": analysis_job_id},
            )

        try:
            analysis_job = self._analysis_jobs.get(analysis_job_id)
        except AnalysisJobNotFoundError as exc:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_JOB_NOT_FOUND",
                "The analysis job was not found.",
                str(exc),
                details={"analysis_job_id": analysis_job_id},
            ) from exc

        try:
            job = self._jobs.get_job(analysis_job.job_id)
        except JobNotFoundError as exc:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_JOB_RECORD_MISSING",
                "The generic job metadata for this analysis result was not found.",
                str(exc),
                details={"analysis_job_id": analysis_job.id, "job_id": analysis_job.job_id},
            ) from exc

        if analysis_job.results_artifact_id is None:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_RESULT_NOT_READY",
                "The analysis result is not available yet.",
                f"Analysis job {analysis_job.id} has status {analysis_job.status.value!r}.",
                details={
                    "analysis_job_id": analysis_job.id,
                    "status": analysis_job.status.value,
                    "diagnostics_artifact_id": analysis_job.diagnostics_artifact_id,
                },
            )

        result_artifact = self._get_artifact(
            analysis_job.results_artifact_id,
            missing_code="ANALYSIS_RESULT_ARTIFACT_NOT_FOUND",
            missing_message="The analysis result artifact metadata was not found.",
        )
        self._validate_result_artifact(analysis_job, result_artifact)
        analysis_result_json = self._read_result_json(result_artifact)

        chart_artifacts = tuple(
            self._validated_chart_artifact(analysis_job, artifact_id)
            for artifact_id in analysis_job.chart_artifact_ids
        )

        return PersistedAnalysisResult(
            analysis_job=analysis_job,
            job=job,
            result_artifact=result_artifact,
            analysis_result_json=analysis_result_json,
            chart_artifacts=chart_artifacts,
        )

    def build_response(self, analysis_job_id: str) -> dict[str, Any]:
        """Build the API response payload for a persisted analysis result."""

        persisted = self.get_persisted_result(analysis_job_id)
        return {
            "schema_version": ANALYSIS_RESULT_REVIEW_SCHEMA_VERSION,
            "analysis_job": serialize_analysis_job_metadata(persisted.analysis_job),
            "job": serialize_job_metadata(persisted.job),
            "result_artifact": serialize_artifact_metadata(persisted.result_artifact),
            "analysis_result_json": dict(persisted.analysis_result_json),
            "chart_artifacts": [
                serialize_artifact_metadata(artifact)
                for artifact in persisted.chart_artifacts
            ],
        }

    def _get_artifact(
        self,
        artifact_id: str,
        *,
        missing_code: str,
        missing_message: str,
    ) -> GeneratedArtifact:
        try:
            return self._artifacts.get_artifact(artifact_id)
        except ArtifactNotFoundError as exc:
            raise AnalysisResultRetrievalError(
                missing_code,
                missing_message,
                str(exc),
                details={"artifact_id": artifact_id},
            ) from exc

    def _validate_result_artifact(
        self,
        analysis_job: AnalysisJobRecord,
        artifact: GeneratedArtifact,
    ) -> None:
        if artifact.artifact_type != ArtifactType.ANALYSIS_RESULT_JSON:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_RESULT_ARTIFACT_INVALID",
                "The linked result artifact is not an analysis result JSON artifact.",
                f"Artifact {artifact.id} has type {artifact.artifact_type.value!r}.",
                details={"artifact_id": artifact.id, "artifact_type": artifact.artifact_type.value},
            )

        if artifact.status != ArtifactStatus.AVAILABLE or artifact.storage_uri is None:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_RESULT_ARTIFACT_UNAVAILABLE",
                "The analysis result artifact is not available.",
                f"Artifact {artifact.id} has status {artifact.status.value!r}.",
                details={"artifact_id": artifact.id, "status": artifact.status.value},
            )

        if artifact.job_id != analysis_job.job_id:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_RESULT_ARTIFACT_MISMATCH",
                "The analysis result artifact does not belong to this analysis job.",
                f"Artifact {artifact.id} is linked to job {artifact.job_id!r}.",
                details={
                    "analysis_job_id": analysis_job.id,
                    "artifact_id": artifact.id,
                    "artifact_job_id": artifact.job_id,
                },
            )

    def _read_result_json(self, artifact: GeneratedArtifact) -> Mapping[str, Any]:
        try:
            payload_bytes = self._storage.get_bytes(artifact.storage_uri or "")
        except ObjectNotFoundError as exc:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_RESULT_OBJECT_NOT_FOUND",
                "The analysis result JSON object was not found.",
                str(exc),
                details={"artifact_id": artifact.id, "storage_uri": artifact.storage_uri},
            ) from exc
        except ObjectStorageError as exc:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_RESULT_STORAGE_ERROR",
                "The analysis result JSON object could not be read.",
                str(exc),
                details={"artifact_id": artifact.id, "storage_uri": artifact.storage_uri},
            ) from exc

        try:
            decoded = payload_bytes.decode("utf-8")
            payload = json.loads(decoded)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_RESULT_JSON_INVALID",
                "The analysis result JSON object could not be parsed.",
                str(exc),
                details={"artifact_id": artifact.id},
            ) from exc

        if not isinstance(payload, dict):
            raise AnalysisResultRetrievalError(
                "ANALYSIS_RESULT_JSON_INVALID",
                "The analysis result JSON object has an invalid shape.",
                "analysis_result_json must be a JSON object.",
                details={"artifact_id": artifact.id},
            )

        return payload

    def _validated_chart_artifact(
        self,
        analysis_job: AnalysisJobRecord,
        artifact_id: str,
    ) -> GeneratedArtifact:
        artifact = self._get_artifact(
            artifact_id,
            missing_code="ANALYSIS_CHART_ARTIFACT_NOT_FOUND",
            missing_message="A chart artifact linked to the analysis result was not found.",
        )
        if artifact.artifact_type not in CHART_ARTIFACT_TYPES:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_CHART_ARTIFACT_INVALID",
                "The linked chart artifact has an invalid type.",
                f"Artifact {artifact.id} has type {artifact.artifact_type.value!r}.",
                details={"artifact_id": artifact.id, "artifact_type": artifact.artifact_type.value},
            )
        if artifact.status != ArtifactStatus.AVAILABLE:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_CHART_ARTIFACT_UNAVAILABLE",
                "The linked chart artifact is not available.",
                f"Artifact {artifact.id} has status {artifact.status.value!r}.",
                details={"artifact_id": artifact.id, "status": artifact.status.value},
            )
        if artifact.job_id != analysis_job.job_id:
            raise AnalysisResultRetrievalError(
                "ANALYSIS_CHART_ARTIFACT_MISMATCH",
                "The linked chart artifact does not belong to this analysis job.",
                f"Artifact {artifact.id} is linked to job {artifact.job_id!r}.",
                details={
                    "analysis_job_id": analysis_job.id,
                    "artifact_id": artifact.id,
                    "artifact_job_id": artifact.job_id,
                },
            )
        return artifact


def serialize_analysis_job_metadata(analysis_job: AnalysisJobRecord) -> dict[str, Any]:
    """Serialize analysis job metadata using API field names."""

    return {
        "analysis_job_id": analysis_job.id,
        "job_id": analysis_job.job_id,
        "experiment_id": analysis_job.experiment_id,
        "dataset_id": analysis_job.dataset_id,
        "status": analysis_job.status.value,
        "parameters": dict(analysis_job.parameters),
        "results_artifact_id": analysis_job.results_artifact_id,
        "chart_artifact_ids": list(analysis_job.chart_artifact_ids),
        "diagnostics_artifact_id": analysis_job.diagnostics_artifact_id,
        "created_at": _isoformat(analysis_job.created_at),
        "completed_at": _optional_isoformat(analysis_job.completed_at),
    }


def serialize_artifact_metadata(artifact: GeneratedArtifact) -> dict[str, Any]:
    """Serialize Artifact Registry metadata for API responses."""

    return {
        "artifact_id": artifact.id,
        "artifact_type": artifact.artifact_type.value,
        "status": artifact.status.value,
        "experiment_id": artifact.experiment_id,
        "dataset_id": artifact.dataset_id,
        "job_id": artifact.job_id,
        "created_by": artifact.created_by,
        "storage_uri": artifact.storage_uri,
        "filename": artifact.filename,
        "content_type": artifact.content_type,
        "byte_size": artifact.byte_size,
        "checksum_sha256": artifact.checksum_sha256,
        "schema_version": artifact.schema_version,
        "template_version": artifact.template_version,
        "source_artifact_ids": list(artifact.source_artifact_ids),
        "metadata": dict(artifact.metadata),
        "created_at": _isoformat(artifact.created_at),
        "updated_at": _isoformat(artifact.updated_at),
    }


def serialize_job_metadata(job: JobRecord) -> dict[str, Any]:
    """Serialize generic job metadata for the analysis result endpoint."""

    return {
        "job_id": job.id,
        "job_type": job.job_type.value,
        "status": job.status.value,
        "experiment_id": job.experiment_id,
        "dataset_id": job.dataset_id,
        "requested_by": job.requested_by,
        "input_json": dict(job.input_json),
        "output_artifact_ids": list(job.output_artifact_ids),
        "error": None if job.error is None else {
            "error_type": job.error.error_type,
            "error_code": job.error.error_code,
            "user_message": job.error.user_message,
            "developer_message": job.error.developer_message,
            "source_artifact_ids": list(job.error.source_artifact_ids),
            "metadata": dict(job.error.metadata),
        },
        "idempotency_key": job.idempotency_key,
        "attempt_count": job.attempt_count,
        "max_attempts": job.max_attempts,
        "created_at": _isoformat(job.created_at),
        "started_at": _optional_isoformat(job.started_at),
        "completed_at": _optional_isoformat(job.completed_at),
        "canceled_at": _optional_isoformat(job.canceled_at),
    }


def _isoformat(value: datetime) -> str:
    return value.isoformat()


def _optional_isoformat(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()
