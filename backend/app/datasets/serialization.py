"""Serialization helpers for dataset upload API responses."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..jobs import JobRecord
from .models import DatasetMetadata
from .service import DatasetUploadResult


def serialize_dataset_metadata(dataset: DatasetMetadata) -> dict[str, Any]:
    return {
        "dataset_id": dataset.id,
        "experiment_id": dataset.experiment_id,
        "uploader_id": dataset.uploader_id,
        "filename": dataset.filename,
        "raw_artifact_id": dataset.raw_artifact_id,
        "cleaned_artifact_id": dataset.cleaned_artifact_id,
        "validation_result_artifact_id": dataset.validation_result_artifact_id,
        "schema": dataset.schema,
        "row_count": dataset.row_count,
        "analysis_status": dataset.analysis_status.value,
        "created_at": _serialize_datetime(dataset.created_at),
    }


def serialize_job(job: JobRecord) -> dict[str, Any]:
    return {
        "job_id": job.id,
        "job_type": job.job_type.value,
        "status": job.status.value,
        "experiment_id": job.experiment_id,
        "dataset_id": job.dataset_id,
        "requested_by": job.requested_by,
        "input_json": dict(job.input_json),
        "output_artifact_ids": list(job.output_artifact_ids),
        "error": None if job.error is None else job.error.__dict__,
        "idempotency_key": job.idempotency_key,
        "attempt_count": job.attempt_count,
        "max_attempts": job.max_attempts,
        "created_at": _serialize_datetime(job.created_at),
        "started_at": _serialize_datetime(job.started_at),
        "completed_at": _serialize_datetime(job.completed_at),
        "canceled_at": _serialize_datetime(job.canceled_at),
    }


def serialize_upload_result(result: DatasetUploadResult) -> dict[str, Any]:
    payload = serialize_dataset_metadata(result.dataset)
    payload["validation_job"] = serialize_job(result.validation_job)
    return payload


def _serialize_datetime(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()

