"""Analysis job execution service."""

from __future__ import annotations

import csv
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from io import StringIO
import json
from typing import Any, Mapping, Sequence
from uuid import uuid4

from ..artifacts import ArtifactRegistryService, ArtifactStatus, ArtifactType, GeneratedArtifact
from ..datasets import DatasetAnalysisStatus
from ..datasets.models import DatasetMetadata
from ..datasets.repository import DatasetRepository
from ..jobs import JobError, JobRecord, JobService, JobStatus, JobType
from ..storage import (
    ObjectStorageError,
    ObjectStorageProvider,
    analysis_chart_key,
    analysis_diagnostics_key,
    analysis_result_key,
)
from .charts import (
    LIFETIME_HISTOGRAM_CHART_TYPE,
    LifetimeHistogramChart,
    LifetimeHistogramError,
    build_lifetime_histogram,
    build_lifetime_histogram_chart,
)
from .fitting import LifetimeFitError, build_lifetime_exponential_fit
from .models import AnalysisJobRecord
from .repository import AnalysisJobRepository


ANALYSIS_RESULT_SCHEMA_VERSION = "1.0"
ANALYSIS_DIAGNOSTICS_SCHEMA_VERSION = "1.0"
ANALYSIS_SERVICE_VERSION = "analysis_histogram_fit.v1"
ANALYSIS_JSON_CONTENT_TYPE = "application/json"


class AnalysisJobExecutionError(ValueError):
    """Raised when an analysis job cannot be executed."""

    def __init__(
        self,
        error_code: str,
        user_message: str,
        developer_message: str | None = None,
        *,
        error_type: str = "analysis_execution",
        source_artifact_ids: Sequence[str] = (),
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        self.error_code = error_code
        self.user_message = user_message
        self.developer_message = developer_message or user_message
        self.error_type = error_type
        self.source_artifact_ids = tuple(source_artifact_ids)
        self.metadata = dict(metadata or {})
        super().__init__(self.developer_message)

    def to_job_error(self, *, diagnostics_artifact_id: str | None = None) -> JobError:
        metadata = dict(self.metadata)
        if diagnostics_artifact_id is not None:
            metadata["diagnostics_artifact_id"] = diagnostics_artifact_id

        return JobError(
            error_type=self.error_type,
            error_code=self.error_code,
            user_message=self.user_message,
            developer_message=self.developer_message,
            source_artifact_ids=self.source_artifact_ids,
            metadata=metadata,
        )


@dataclass(frozen=True)
class QueuedAnalysisJob:
    """Return value for analysis job enqueue requests."""

    analysis_job: AnalysisJobRecord
    job: JobRecord


@dataclass(frozen=True)
class AnalysisExecutionResult:
    """Return value after one analysis job execution attempt."""

    analysis_job: AnalysisJobRecord
    job: JobRecord
    result_artifact: GeneratedArtifact | None = None
    chart_artifacts: tuple[GeneratedArtifact, ...] = ()
    diagnostics_artifact: GeneratedArtifact | None = None


class AnalysisJobExecutionService:
    """Queues and executes analysis jobs through histogram, chart, and fit outputs.

    TASK-306 adds deterministic exponential fitting and uncertainty estimation
    to the existing TASK-304/TASK-305 analysis execution path. Report
    generation, PPT export, API routes, frontend behavior, and database
    persistence are later tasks.
    """

    def __init__(
        self,
        *,
        datasets: DatasetRepository,
        artifacts: ArtifactRegistryService,
        jobs: JobService,
        analysis_jobs: AnalysisJobRepository,
        storage: ObjectStorageProvider,
    ) -> None:
        self._datasets = datasets
        self._artifacts = artifacts
        self._jobs = jobs
        self._analysis_jobs = analysis_jobs
        self._storage = storage

    def queue_analysis(
        self,
        dataset_id: str,
        *,
        requested_by: str,
        idempotency_key: str,
        parameters: Mapping[str, Any] | None = None,
        job_id: str | None = None,
        analysis_job_id: str | None = None,
        result_artifact_id: str | None = None,
        diagnostics_artifact_id: str | None = None,
        histogram_chart_artifact_id: str | None = None,
    ) -> QueuedAnalysisJob:
        """Create or return an idempotent queued analysis job."""

        dataset = self._datasets.get(dataset_id)
        existing_job = self._find_existing_job(
            dataset,
            requested_by=requested_by,
            idempotency_key=idempotency_key,
        )
        if existing_job is not None:
            existing_analysis_job = self._analysis_jobs.find_by_job_id(existing_job.id)
            if existing_analysis_job is None:
                raise AnalysisJobExecutionError(
                    "ANALYSIS_JOB_METADATA_MISSING",
                    "The existing analysis job metadata could not be found.",
                    f"Generic job {existing_job.id} has no analysis job metadata.",
                    metadata={"job_id": existing_job.id},
                )
            return QueuedAnalysisJob(analysis_job=existing_analysis_job, job=existing_job)

        self._ensure_dataset_can_be_queued(dataset)
        self._ensure_no_active_analysis_job(dataset)
        cleaned_artifact = self._artifacts.get_artifact(dataset.cleaned_artifact_id or "")
        self._ensure_cleaned_artifact_ready(dataset, cleaned_artifact)

        resolved_job_id = job_id or _new_id("job")
        resolved_analysis_job_id = analysis_job_id or _new_id("anjob")
        resolved_parameters = dict(parameters or {})
        input_json = {
            "dataset_id": dataset.id,
            "cleaned_artifact_id": cleaned_artifact.id,
            "parameters": resolved_parameters,
            "analysis_job_id": resolved_analysis_job_id,
            "result_artifact_id": result_artifact_id or _new_id("art"),
            "diagnostics_artifact_id": diagnostics_artifact_id or _new_id("art"),
            "histogram_chart_artifact_id": histogram_chart_artifact_id or _new_id("art"),
        }

        job = self._jobs.create_job(
            id=resolved_job_id,
            job_type=JobType.ANALYZE_DATASET,
            status=JobStatus.QUEUED,
            experiment_id=dataset.experiment_id,
            dataset_id=dataset.id,
            requested_by=requested_by,
            input_json=input_json,
            output_artifact_ids=(),
            error=None,
            idempotency_key=idempotency_key,
            attempt_count=0,
            max_attempts=1,
        )
        analysis_job = self._analysis_jobs.add(
            AnalysisJobRecord(
                id=resolved_analysis_job_id,
                job_id=job.id,
                experiment_id=dataset.experiment_id,
                dataset_id=dataset.id,
                status=JobStatus.QUEUED,
                parameters=resolved_parameters,
                results_artifact_id=None,
                chart_artifact_ids=(),
                diagnostics_artifact_id=None,
            )
        )
        self._set_dataset_status(dataset.id, DatasetAnalysisStatus.ANALYSIS_QUEUED)
        return QueuedAnalysisJob(analysis_job=analysis_job, job=job)

    def execute_next(self) -> AnalysisExecutionResult | None:
        """Claim and execute the next queued `analyze_dataset` job."""

        claimed = self._jobs.claim_next_queued(JobType.ANALYZE_DATASET)
        if claimed is None:
            return None

        return self._execute_claimed_job(claimed)

    def _execute_claimed_job(self, job: JobRecord) -> AnalysisExecutionResult:
        analysis_job = self._analysis_jobs.find_by_job_id(job.id)
        if analysis_job is None:
            execution_error = AnalysisJobExecutionError(
                "ANALYSIS_JOB_METADATA_MISSING",
                "Analysis job metadata is missing.",
                f"Generic job {job.id} was claimed without analysis job metadata.",
                metadata={"job_id": job.id},
            )
            failed_job = self._jobs.mark_failed(job.id, execution_error.to_job_error())
            raise AnalysisJobExecutionError(
                execution_error.error_code,
                execution_error.user_message,
                execution_error.developer_message,
                metadata={"job_status": failed_job.status.value},
            )

        running_analysis_job = self._analysis_jobs.update(
            replace(analysis_job, status=JobStatus.RUNNING)
        )

        try:
            self._set_dataset_status(job.dataset_id or "", DatasetAnalysisStatus.ANALYSIS_RUNNING)
            result_payload, source_artifact_ids, chart_outputs = self._build_result_payload(
                job,
                running_analysis_job,
            )
            chart_artifacts = tuple(
                self._persist_chart_artifact(
                    job,
                    running_analysis_job,
                    chart_output,
                    source_artifact_ids,
                )
                for chart_output in chart_outputs
            )
            result_payload = _payload_with_chart_artifacts(result_payload, chart_artifacts)
            result_artifact = self._persist_result_artifact(
                job,
                running_analysis_job,
                result_payload,
                source_artifact_ids,
            )
            chart_artifact_ids = tuple(artifact.id for artifact in chart_artifacts)
            succeeded_job = self._jobs.mark_succeeded(job.id, [result_artifact.id, *chart_artifact_ids])
            completed_analysis_job = self._analysis_jobs.update(
                replace(
                    running_analysis_job,
                    status=JobStatus.SUCCEEDED,
                    results_artifact_id=result_artifact.id,
                    chart_artifact_ids=chart_artifact_ids,
                    completed_at=succeeded_job.completed_at,
                )
            )
            self._set_dataset_status(job.dataset_id or "", DatasetAnalysisStatus.ANALYSIS_READY)
            return AnalysisExecutionResult(
                analysis_job=completed_analysis_job,
                job=succeeded_job,
                result_artifact=result_artifact,
                chart_artifacts=chart_artifacts,
            )
        except Exception as exc:
            return self._fail_job(job, running_analysis_job, exc)

    def _fail_job(
        self,
        job: JobRecord,
        analysis_job: AnalysisJobRecord,
        exc: Exception,
    ) -> AnalysisExecutionResult:
        execution_error = _coerce_execution_error(exc)
        diagnostics_artifact: GeneratedArtifact | None = None
        diagnostics_error: Exception | None = None

        try:
            diagnostics_artifact = self._persist_diagnostics_artifact(job, analysis_job, execution_error)
        except Exception as artifact_exc:  # pragma: no cover - defensive fallback for storage failures.
            diagnostics_error = artifact_exc

        diagnostics_artifact_id = diagnostics_artifact.id if diagnostics_artifact is not None else None
        job_error = execution_error.to_job_error(diagnostics_artifact_id=diagnostics_artifact_id)
        if diagnostics_error is not None:
            job_error = JobError(
                error_type=job_error.error_type,
                error_code=job_error.error_code,
                user_message=job_error.user_message,
                developer_message=(
                    f"{job_error.developer_message} Diagnostics persistence also failed: {diagnostics_error}"
                ),
                source_artifact_ids=job_error.source_artifact_ids,
                metadata={
                    **dict(job_error.metadata),
                    "diagnostics_persistence_error": str(diagnostics_error),
                },
            )

        failed_job = self._jobs.mark_failed(job.id, job_error)
        completed_analysis_job = self._analysis_jobs.update(
            replace(
                analysis_job,
                status=JobStatus.FAILED,
                diagnostics_artifact_id=diagnostics_artifact_id,
                completed_at=failed_job.completed_at,
            )
        )
        if job.dataset_id is not None:
            self._set_dataset_status(job.dataset_id, DatasetAnalysisStatus.ANALYSIS_FAILED)

        return AnalysisExecutionResult(
            analysis_job=completed_analysis_job,
            job=failed_job,
            diagnostics_artifact=diagnostics_artifact,
        )

    def _find_existing_job(
        self,
        dataset: DatasetMetadata,
        *,
        requested_by: str,
        idempotency_key: str,
    ) -> JobRecord | None:
        for job in self._jobs.list_by_experiment(dataset.experiment_id):
            if (
                job.job_type == JobType.ANALYZE_DATASET
                and job.dataset_id == dataset.id
                and job.requested_by == requested_by
                and job.idempotency_key == idempotency_key
            ):
                return job
        return None

    def _ensure_dataset_can_be_queued(self, dataset: DatasetMetadata) -> None:
        if dataset.cleaned_artifact_id is None:
            raise AnalysisJobExecutionError(
                "CLEANED_DATASET_REQUIRED",
                "A cleaned dataset is required before analysis can run.",
                f"Dataset {dataset.id} has no cleaned_artifact_id.",
                source_artifact_ids=(dataset.raw_artifact_id,),
                metadata={"dataset_id": dataset.id},
            )

        if dataset.analysis_status != DatasetAnalysisStatus.VALIDATED:
            raise AnalysisJobExecutionError(
                "DATASET_NOT_READY_FOR_ANALYSIS",
                "Only validated cleaned datasets can be analyzed.",
                f"Dataset {dataset.id} analysis_status is {dataset.analysis_status.value!r}.",
                source_artifact_ids=(dataset.cleaned_artifact_id,),
                metadata={"dataset_id": dataset.id, "analysis_status": dataset.analysis_status.value},
            )

    def _ensure_no_active_analysis_job(self, dataset: DatasetMetadata) -> None:
        active_statuses = {JobStatus.QUEUED, JobStatus.RUNNING}
        active_jobs = [
            analysis_job
            for analysis_job in self._analysis_jobs.list_by_dataset(dataset.id)
            if analysis_job.status in active_statuses
        ]
        if active_jobs:
            raise AnalysisJobExecutionError(
                "ANALYSIS_JOB_IN_PROGRESS",
                "An analysis job is already queued or running for this dataset.",
                f"Dataset {dataset.id} already has active analysis job {active_jobs[0].id}.",
                source_artifact_ids=(dataset.cleaned_artifact_id or dataset.raw_artifact_id,),
                metadata={"analysis_job_id": active_jobs[0].id},
            )

    def _ensure_cleaned_artifact_ready(
        self,
        dataset: DatasetMetadata,
        artifact: GeneratedArtifact,
    ) -> None:
        if artifact.artifact_type != ArtifactType.CLEANED_DATASET_CSV:
            raise AnalysisJobExecutionError(
                "CLEANED_DATASET_REQUIRED",
                "The analysis input artifact must be a cleaned dataset CSV.",
                f"Artifact {artifact.id} has type {artifact.artifact_type.value!r}.",
                source_artifact_ids=(artifact.id,),
                metadata={"artifact_type": artifact.artifact_type.value},
            )

        if artifact.status != ArtifactStatus.AVAILABLE or artifact.storage_uri is None:
            raise AnalysisJobExecutionError(
                "CLEANED_DATASET_UNAVAILABLE",
                "The cleaned dataset artifact is not available for analysis.",
                f"Artifact {artifact.id} status is {artifact.status.value!r}.",
                source_artifact_ids=(artifact.id,),
                metadata={"artifact_status": artifact.status.value, "dataset_id": dataset.id},
            )

    def _build_result_payload(
        self,
        job: JobRecord,
        analysis_job: AnalysisJobRecord,
    ) -> tuple[dict[str, Any], tuple[str, ...], tuple[LifetimeHistogramChart, ...]]:
        dataset = self._datasets.get(job.dataset_id or "")
        cleaned_artifact_id = dataset.cleaned_artifact_id
        if cleaned_artifact_id is None:
            raise AnalysisJobExecutionError(
                "CLEANED_DATASET_REQUIRED",
                "A cleaned dataset is required before analysis can run.",
                f"Dataset {dataset.id} has no cleaned_artifact_id during execution.",
                source_artifact_ids=(dataset.raw_artifact_id,),
                metadata={"dataset_id": dataset.id},
            )

        cleaned_artifact = self._artifacts.get_artifact(cleaned_artifact_id)
        self._ensure_cleaned_artifact_ready(dataset, cleaned_artifact)
        try:
            cleaned_bytes = self._storage.get_bytes(cleaned_artifact.storage_uri or "")
        except ObjectStorageError as exc:
            raise AnalysisJobExecutionError(
                "ANALYSIS_INPUT_UNAVAILABLE",
                "The cleaned dataset artifact could not be read.",
                str(exc),
                source_artifact_ids=(cleaned_artifact.id,),
                metadata={
                    "dataset_id": dataset.id,
                    "cleaned_artifact_id": cleaned_artifact.id,
                    "storage_uri": cleaned_artifact.storage_uri,
                },
            ) from exc

        headers, row_count = _read_cleaned_csv_shape(cleaned_bytes, source_artifact_id=cleaned_artifact.id)
        schema = dict(dataset.schema or {})
        histogram, histogram_chart = self._build_histogram_outputs(
            cleaned_bytes,
            cleaned_artifact_id=cleaned_artifact.id,
            source_format=None if schema.get("source_format") is None else str(schema.get("source_format")),
            analysis_job=analysis_job,
            job=job,
        )
        fit_outputs = self._build_fit_outputs(
            histogram,
            cleaned_artifact_id=cleaned_artifact.id,
            analysis_job=analysis_job,
        )
        source_artifact_ids = tuple(
            artifact_id
            for artifact_id in (
                dataset.raw_artifact_id,
                cleaned_artifact.id,
                dataset.validation_result_artifact_id,
            )
            if artifact_id is not None
        )
        completed_at = datetime.now(timezone.utc)
        payload = {
            "schema_version": ANALYSIS_RESULT_SCHEMA_VERSION,
            "analysis_job_id": analysis_job.id,
            "job_id": job.id,
            "experiment_id": dataset.experiment_id,
            "dataset_id": dataset.id,
            "raw_dataset_artifact_id": dataset.raw_artifact_id,
            "cleaned_dataset_artifact_id": cleaned_artifact.id,
            "validation_result_artifact_id": dataset.validation_result_artifact_id,
            "analysis_service_version": ANALYSIS_SERVICE_VERSION,
            "status": "succeeded",
            "parameters": dict(analysis_job.parameters),
            "source_format": schema.get("source_format"),
            "dataset_summary": {
                "row_count": row_count,
                "column_count": len(headers),
                "columns": headers,
                "row_count_cleaned": schema.get("row_count_cleaned"),
            },
            "histogram": histogram,
            "fit": fit_outputs["fit"],
            "fit_quality": fit_outputs["fit_quality"],
            "residuals": fit_outputs["residuals"],
            "normalized_residuals": fit_outputs["normalized_residuals"],
            "fitted_counts": fit_outputs["fitted_counts"],
            "diagnostic_codes": fit_outputs["diagnostic_codes"],
            "inputs": {
                "cleaned_dataset": {
                    "artifact_id": cleaned_artifact.id,
                    "storage_uri": cleaned_artifact.storage_uri,
                    "checksum_sha256": cleaned_artifact.checksum_sha256,
                    "content_type": cleaned_artifact.content_type,
                },
                "source_artifact_ids": list(source_artifact_ids),
            },
            "execution": {
                "completed_at": completed_at.isoformat(),
                "notes": "TASK-306 records deterministic exponential fit results and uncertainty estimates.",
            },
            "chart_artifact_ids": [],
            "charts": [],
            "deferred_task_outputs": ["TASK-307 analysis result API and review UI"],
        }
        return payload, source_artifact_ids, (histogram_chart,)

    def _build_histogram_outputs(
        self,
        cleaned_bytes: bytes,
        *,
        cleaned_artifact_id: str,
        source_format: str | None,
        analysis_job: AnalysisJobRecord,
        job: JobRecord,
    ) -> tuple[dict[str, Any], LifetimeHistogramChart]:
        try:
            histogram = build_lifetime_histogram(
                cleaned_bytes,
                source_format=source_format,
                parameters=analysis_job.parameters,
            )
            chart = build_lifetime_histogram_chart(
                histogram,
                analysis_job_id=analysis_job.id,
                job_id=job.id,
                dataset_id=analysis_job.dataset_id,
            )
        except LifetimeHistogramError as exc:
            raise AnalysisJobExecutionError(
                exc.error_code,
                exc.user_message,
                exc.developer_message,
                error_type="analysis_histogram",
                source_artifact_ids=(cleaned_artifact_id,),
                metadata={
                    **dict(exc.metadata),
                    "cleaned_artifact_id": cleaned_artifact_id,
                },
            ) from exc
        return histogram, chart

    def _build_fit_outputs(
        self,
        histogram: Mapping[str, Any],
        *,
        cleaned_artifact_id: str,
        analysis_job: AnalysisJobRecord,
    ) -> dict[str, Any]:
        try:
            return build_lifetime_exponential_fit(
                histogram,
                parameters=analysis_job.parameters,
            )
        except LifetimeFitError as exc:
            raise AnalysisJobExecutionError(
                exc.error_code,
                exc.user_message,
                exc.developer_message,
                error_type="analysis_fit",
                source_artifact_ids=(cleaned_artifact_id,),
                metadata={
                    **dict(exc.metadata),
                    "cleaned_artifact_id": cleaned_artifact_id,
                },
            ) from exc

    def _persist_result_artifact(
        self,
        job: JobRecord,
        analysis_job: AnalysisJobRecord,
        payload: Mapping[str, Any],
        source_artifact_ids: tuple[str, ...],
    ) -> GeneratedArtifact:
        artifact_id = str(job.input_json.get("result_artifact_id") or _new_id("art"))
        object_key = analysis_result_key(job.experiment_id, analysis_job.id)
        return self._persist_json_artifact(
            artifact_id=artifact_id,
            artifact_type=ArtifactType.ANALYSIS_RESULT_JSON,
            object_key=object_key,
            filename="analysis_result.json",
            schema_version=ANALYSIS_RESULT_SCHEMA_VERSION,
            job=job,
            source_artifact_ids=source_artifact_ids,
            payload=payload,
            metadata={
                "schema_version": ANALYSIS_RESULT_SCHEMA_VERSION,
                "analysis_job_id": analysis_job.id,
                "job_id": job.id,
                "result_kind": "analysis_execution_summary",
            },
        )

    def _persist_chart_artifact(
        self,
        job: JobRecord,
        analysis_job: AnalysisJobRecord,
        chart: LifetimeHistogramChart,
        source_artifact_ids: tuple[str, ...],
    ) -> GeneratedArtifact:
        artifact_id = str(job.input_json.get("histogram_chart_artifact_id") or _new_id("art"))
        object_key = analysis_chart_key(job.experiment_id, analysis_job.id, chart.filename)
        try:
            object_metadata = self._storage.put_bytes(
                object_key,
                chart.payload,
                chart.content_type,
            )
        except ObjectStorageError as exc:
            raise AnalysisJobExecutionError(
                "ANALYSIS_CHART_PERSISTENCE_FAILED",
                "The histogram chart artifact could not be stored.",
                str(exc),
                source_artifact_ids=source_artifact_ids,
                metadata={"analysis_job_id": analysis_job.id, "object_key": object_key},
            ) from exc

        return self._artifacts.create_artifact(
            id=artifact_id,
            artifact_type=ArtifactType.CHART_SVG,
            status=ArtifactStatus.AVAILABLE,
            experiment_id=job.experiment_id,
            dataset_id=job.dataset_id,
            job_id=job.id,
            created_by=job.requested_by,
            storage_uri=object_metadata.object_key,
            content_type=object_metadata.content_type,
            filename=chart.filename,
            byte_size=object_metadata.byte_size,
            checksum_sha256=object_metadata.checksum_sha256,
            schema_version=None,
            template_version=None,
            source_artifact_ids=source_artifact_ids,
            metadata={
                **dict(chart.metadata),
                "artifact_type": ArtifactType.CHART_SVG.value,
                "analysis_job_id": analysis_job.id,
                "chart_type": LIFETIME_HISTOGRAM_CHART_TYPE,
            },
        )

    def _persist_diagnostics_artifact(
        self,
        job: JobRecord,
        analysis_job: AnalysisJobRecord,
        execution_error: AnalysisJobExecutionError,
    ) -> GeneratedArtifact:
        artifact_id = str(job.input_json.get("diagnostics_artifact_id") or _new_id("art"))
        object_key = analysis_diagnostics_key(job.experiment_id, analysis_job.id)
        payload = {
            "schema_version": ANALYSIS_DIAGNOSTICS_SCHEMA_VERSION,
            "analysis_job_id": analysis_job.id,
            "job_id": job.id,
            "experiment_id": job.experiment_id,
            "dataset_id": job.dataset_id,
            "status": "failed",
            "parameters": dict(analysis_job.parameters),
            "error": {
                "error_type": execution_error.error_type,
                "error_code": execution_error.error_code,
                "user_message": execution_error.user_message,
                "developer_message": execution_error.developer_message,
                "source_artifact_ids": list(execution_error.source_artifact_ids),
                "metadata": dict(execution_error.metadata),
            },
            "execution": {
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "notes": "TASK-304 persisted failure diagnostics for the analysis job.",
            },
        }
        return self._persist_json_artifact(
            artifact_id=artifact_id,
            artifact_type=ArtifactType.ANALYSIS_DIAGNOSTICS_JSON,
            object_key=object_key,
            filename="analysis_diagnostics.json",
            schema_version=ANALYSIS_DIAGNOSTICS_SCHEMA_VERSION,
            job=job,
            source_artifact_ids=execution_error.source_artifact_ids,
            payload=payload,
            metadata={
                "schema_version": ANALYSIS_DIAGNOSTICS_SCHEMA_VERSION,
                "analysis_job_id": analysis_job.id,
                "job_id": job.id,
                "error_code": execution_error.error_code,
            },
        )

    def _persist_json_artifact(
        self,
        *,
        artifact_id: str,
        artifact_type: ArtifactType,
        object_key: str,
        filename: str,
        schema_version: str,
        job: JobRecord,
        source_artifact_ids: tuple[str, ...],
        payload: Mapping[str, Any],
        metadata: Mapping[str, Any],
    ) -> GeneratedArtifact:
        payload_bytes = json.dumps(payload, sort_keys=True, indent=2).encode("utf-8")
        object_metadata = self._storage.put_bytes(
            object_key,
            payload_bytes,
            ANALYSIS_JSON_CONTENT_TYPE,
        )
        return self._artifacts.create_artifact(
            id=artifact_id,
            artifact_type=artifact_type,
            status=ArtifactStatus.AVAILABLE,
            experiment_id=job.experiment_id,
            dataset_id=job.dataset_id,
            job_id=job.id,
            created_by=job.requested_by,
            storage_uri=object_metadata.object_key,
            content_type=object_metadata.content_type,
            filename=filename,
            byte_size=object_metadata.byte_size,
            checksum_sha256=object_metadata.checksum_sha256,
            schema_version=schema_version,
            template_version=None,
            source_artifact_ids=source_artifact_ids,
            metadata=metadata,
        )

    def _set_dataset_status(self, dataset_id: str, status: DatasetAnalysisStatus) -> DatasetMetadata:
        dataset = self._datasets.get(dataset_id)
        return self._datasets.update(
            replace(
                dataset,
                analysis_status=status,
                updated_at=datetime.now(timezone.utc),
            )
        )


def _read_cleaned_csv_shape(cleaned_bytes: bytes, *, source_artifact_id: str) -> tuple[list[str], int]:
    try:
        text = cleaned_bytes.decode("utf-8-sig")
        rows = list(csv.reader(StringIO(text), strict=True))
    except (UnicodeDecodeError, csv.Error) as exc:
        raise AnalysisJobExecutionError(
            "CLEANED_DATASET_PARSE_FAILED",
            "The cleaned dataset could not be parsed for analysis.",
            str(exc),
            source_artifact_ids=(source_artifact_id,),
        ) from exc

    if not rows or not any(cell.strip() for cell in rows[0]):
        raise AnalysisJobExecutionError(
            "CLEANED_DATASET_EMPTY",
            "The cleaned dataset does not contain a header row.",
            "Cleaned CSV was empty or missing headers.",
            source_artifact_ids=(source_artifact_id,),
        )

    headers = [cell.strip() for cell in rows[0]]
    expected_width = len(headers)
    row_count = 0
    for row_number, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != expected_width:
            raise AnalysisJobExecutionError(
                "CLEANED_DATASET_ROW_MISMATCH",
                "The cleaned dataset contains a row that does not match the header.",
                f"Row {row_number} has {len(row)} columns; expected {expected_width}.",
                source_artifact_ids=(source_artifact_id,),
                metadata={"row_number": row_number},
            )
        row_count += 1

    return headers, row_count


def _payload_with_chart_artifacts(
    payload: Mapping[str, Any],
    chart_artifacts: tuple[GeneratedArtifact, ...],
) -> dict[str, Any]:
    updated = dict(payload)
    updated["chart_artifact_ids"] = [artifact.id for artifact in chart_artifacts]
    updated["charts"] = [
        {
            "artifact_id": artifact.id,
            "artifact_type": artifact.artifact_type.value,
            "chart_type": artifact.metadata.get("chart_type"),
            "storage_uri": artifact.storage_uri,
            "content_type": artifact.content_type,
            "filename": artifact.filename,
            "byte_size": artifact.byte_size,
            "checksum_sha256": artifact.checksum_sha256,
            "metadata": dict(artifact.metadata),
        }
        for artifact in chart_artifacts
    ]
    return updated


def _coerce_execution_error(exc: Exception) -> AnalysisJobExecutionError:
    if isinstance(exc, AnalysisJobExecutionError):
        return exc

    return AnalysisJobExecutionError(
        "ANALYSIS_EXECUTION_FAILED",
        "The analysis job failed before results could be produced.",
        str(exc),
        metadata={"exception_type": type(exc).__name__},
    )


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"
