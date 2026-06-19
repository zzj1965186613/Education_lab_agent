"""Dataset CSV upload service."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Any, Mapping
from uuid import uuid4

from ..artifacts import ArtifactRegistryService, ArtifactStatus, ArtifactType, GeneratedArtifact
from ..auth import Operation, PermissionService, ProjectAccessContext, ResourceType, User
from ..experiments import ExperimentProjectService, ExperimentStatus
from ..jobs import JobRecord, JobService, JobStatus, JobType
from ..storage import ObjectStorageProvider, raw_dataset_key
from .models import DatasetMetadata, DatasetUploadMetadata, DatasetValidationError
from .repository import DatasetRepository
from .types import DatasetAnalysisStatus
from .validation import validate_csv_bytes


ALLOWED_CSV_CONTENT_TYPES = frozenset(
    {
        "text/csv",
        "application/csv",
        "application/vnd.ms-excel",
    }
)
DEFAULT_MAX_UPLOAD_BYTES = 25 * 1024 * 1024


class DatasetUploadError(ValueError):
    """Raised when an upload envelope violates the API contract."""

    def __init__(
        self,
        error_code: str,
        user_message: str,
        developer_message: str | None = None,
    ) -> None:
        self.error_code = error_code
        self.user_message = user_message
        self.developer_message = developer_message or user_message
        super().__init__(self.developer_message)


@dataclass(frozen=True)
class DatasetUploadResult:
    """Result returned after raw dataset storage and validation metadata creation."""

    dataset: DatasetMetadata
    raw_artifact: GeneratedArtifact
    validation_job: JobRecord


def parse_upload_metadata(metadata: str | Mapping[str, Any] | None) -> DatasetUploadMetadata:
    """Parse optional multipart metadata without interpreting CSV schema."""

    if metadata is None or metadata == "":
        return DatasetUploadMetadata()

    if isinstance(metadata, str):
        try:
            payload = json.loads(metadata)
        except json.JSONDecodeError as exc:
            raise DatasetUploadError(
                "METADATA_PARSE_ERROR",
                "Dataset metadata must be valid JSON.",
                f"Dataset metadata JSON parse failed: {exc}",
            ) from exc
    elif isinstance(metadata, Mapping):
        payload = dict(metadata)
    else:
        raise DatasetUploadError(
            "METADATA_PARSE_ERROR",
            "Dataset metadata must be a JSON object.",
            "Dataset metadata must be supplied as a JSON string or mapping.",
        )

    if not isinstance(payload, Mapping):
        raise DatasetUploadError(
            "METADATA_PARSE_ERROR",
            "Dataset metadata must be a JSON object.",
            "Dataset metadata JSON decoded to a non-object value.",
        )

    try:
        return DatasetUploadMetadata(
            original_filename=payload.get("original_filename"),
            column_mapping_hints=payload.get("column_mapping_hints") or {},
            notes=payload.get("notes"),
        )
    except DatasetValidationError as exc:
        raise DatasetUploadError(
            "METADATA_PARSE_ERROR",
            "Dataset metadata has an unsupported shape.",
            str(exc),
        ) from exc


class DatasetUploadService:
    """Coordinates raw CSV upload storage, validation metadata, and job creation."""

    def __init__(
        self,
        *,
        experiments: ExperimentProjectService,
        datasets: DatasetRepository,
        artifacts: ArtifactRegistryService,
        jobs: JobService,
        storage: ObjectStorageProvider,
        permissions: PermissionService | None = None,
        max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES,
    ) -> None:
        if max_upload_bytes < 1:
            raise ValueError("max_upload_bytes must be positive.")

        self._experiments = experiments
        self._datasets = datasets
        self._artifacts = artifacts
        self._jobs = jobs
        self._storage = storage
        self._permissions = permissions or PermissionService()
        self._max_upload_bytes = max_upload_bytes
        self._idempotency_results: dict[
            tuple[str, str, str],
            tuple[str, DatasetUploadResult],
        ] = {}

    def upload_csv_dataset(
        self,
        *,
        experiment_id: str,
        actor: User,
        file_bytes: bytes,
        filename: str,
        content_type: str,
        metadata: DatasetUploadMetadata | Mapping[str, Any] | str | None = None,
        idempotency_key: str | None = None,
        dataset_id: str | None = None,
        raw_artifact_id: str | None = None,
        validation_job_id: str | None = None,
    ) -> DatasetUploadResult:
        project = self._experiments.get_project(experiment_id, actor=actor)
        self._permissions.require_permission(
            ResourceType.DATASET,
            Operation.UPLOAD,
            actor,
            self._access_context(project),
        )

        upload_metadata = (
            metadata
            if isinstance(metadata, DatasetUploadMetadata)
            else parse_upload_metadata(metadata)
        )
        effective_filename = _storage_filename(upload_metadata.original_filename or filename)
        normalized_content_type = _normalize_csv_content_type(content_type)
        payload = _validate_upload_bytes(file_bytes, self._max_upload_bytes)
        idempotency_scope = _idempotency_scope(project.id, actor.id, idempotency_key)
        fingerprint = _upload_fingerprint(
            filename=effective_filename,
            content_type=normalized_content_type,
            payload=payload,
            metadata=upload_metadata.to_dict(),
        )
        if idempotency_scope is not None:
            existing = self._idempotency_results.get(idempotency_scope)
            if existing is not None:
                existing_fingerprint, existing_result = existing
                if existing_fingerprint != fingerprint:
                    raise DatasetUploadError(
                        "IDEMPOTENCY_KEY_REPLAY_CONFLICT",
                        "Idempotency-Key was reused with a different upload payload.",
                        "Dataset upload idempotency key replayed with different file or metadata.",
                    )
                return existing_result

        resolved_dataset_id = dataset_id or _new_id("ds")
        resolved_raw_artifact_id = raw_artifact_id or _new_id("art")
        resolved_validation_job_id = validation_job_id or _new_id("job")
        object_key = raw_dataset_key(project.id, resolved_dataset_id, effective_filename)

        if self._storage.exists(object_key):
            raise DatasetUploadError(
                "RAW_DATASET_ALREADY_EXISTS",
                "A raw dataset file already exists for this dataset.",
                f"Raw dataset object already exists: {object_key}",
            )

        object_metadata = self._storage.put_bytes(object_key, payload, normalized_content_type)
        validation_result = validate_csv_bytes(
            payload,
            column_mapping_hints=upload_metadata.column_mapping_hints,
        )
        validation_schema = validation_result.to_schema_dict()
        analysis_status = (
            DatasetAnalysisStatus.VALIDATED
            if validation_result.is_valid
            else DatasetAnalysisStatus.VALIDATION_FAILED
        )

        raw_artifact = self._artifacts.create_artifact(
            id=resolved_raw_artifact_id,
            artifact_type=ArtifactType.RAW_DATASET_CSV,
            status=ArtifactStatus.AVAILABLE,
            experiment_id=project.id,
            dataset_id=resolved_dataset_id,
            job_id=None,
            created_by=actor.id,
            storage_uri=object_metadata.object_key,
            content_type=object_metadata.content_type,
            filename=effective_filename,
            byte_size=object_metadata.byte_size,
            checksum_sha256=object_metadata.checksum_sha256,
            schema_version=None,
            template_version=None,
            source_artifact_ids=(),
            metadata=upload_metadata.to_dict(),
        )
        dataset = self._datasets.add(
            DatasetMetadata(
                id=resolved_dataset_id,
                experiment_id=project.id,
                uploader_id=actor.id,
                filename=effective_filename,
                raw_artifact_id=raw_artifact.id,
                cleaned_artifact_id=None,
                validation_result_artifact_id=None,
                schema=validation_schema,
                row_count=validation_result.row_count_raw,
                analysis_status=analysis_status,
                upload_metadata=upload_metadata.to_dict(),
            )
        )
        validation_job = self._jobs.create_job(
            id=resolved_validation_job_id,
            job_type=JobType.VALIDATE_DATASET,
            status=JobStatus.QUEUED,
            experiment_id=project.id,
            dataset_id=dataset.id,
            requested_by=actor.id,
            input_json={
                "dataset_id": dataset.id,
                "raw_artifact_id": raw_artifact.id,
                "storage_uri": raw_artifact.storage_uri,
                "filename": dataset.filename,
                "metadata": upload_metadata.to_dict(),
                "validation_status": validation_result.status,
                "validation_user_message": validation_result.user_message(),
            },
            output_artifact_ids=(),
            error=None,
            idempotency_key=idempotency_key,
            attempt_count=0,
            max_attempts=1,
        )

        if project.status == ExperimentStatus.DESIGN_READY:
            self._experiments.update_status(
                project.id,
                ExperimentStatus.DATASET_UPLOADED,
                actor=actor,
            )

        result = DatasetUploadResult(
            dataset=dataset,
            raw_artifact=raw_artifact,
            validation_job=validation_job,
        )
        if idempotency_scope is not None:
            self._idempotency_results[idempotency_scope] = (fingerprint, result)

        return result

    @staticmethod
    def _access_context(project: Any) -> ProjectAccessContext:
        return ProjectAccessContext(
            experiment_id=project.id,
            owner_id=project.owner_id,
            participant_ids=project.participant_ids,
            participant_roles=project.participant_roles,
        )


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def _storage_filename(filename: str) -> str:
    if not isinstance(filename, str):
        raise DatasetUploadError("INVALID_FILE_TYPE", "A CSV filename is required.")

    normalized = filename.replace("\\", "/").split("/")[-1].strip()
    if not normalized or normalized in {".", ".."}:
        raise DatasetUploadError("INVALID_FILE_TYPE", "A CSV filename is required.")

    if not normalized.lower().endswith(".csv"):
        raise DatasetUploadError(
            "INVALID_FILE_TYPE",
            "Only .csv dataset uploads are supported.",
            f"Unsupported dataset filename: {filename!r}",
        )

    return normalized


def _normalize_csv_content_type(content_type: str) -> str:
    if not isinstance(content_type, str):
        raise DatasetUploadError("UNSUPPORTED_MEDIA_TYPE", "CSV upload content type is required.")

    normalized = content_type.split(";", 1)[0].strip().lower()
    if normalized not in ALLOWED_CSV_CONTENT_TYPES:
        raise DatasetUploadError(
            "UNSUPPORTED_MEDIA_TYPE",
            "Unsupported CSV upload content type.",
            f"Unsupported CSV upload content type: {content_type!r}",
        )

    return normalized


def _validate_upload_bytes(file_bytes: bytes, max_upload_bytes: int) -> bytes:
    if not isinstance(file_bytes, (bytes, bytearray)):
        raise DatasetUploadError(
            "VALIDATION_ERROR",
            "CSV upload bytes are required.",
            "file_bytes must be bytes.",
        )

    payload = bytes(file_bytes)
    if len(payload) > max_upload_bytes:
        raise DatasetUploadError(
            "FILE_TOO_LARGE",
            "CSV upload exceeds the configured size limit.",
            f"Upload size {len(payload)} exceeds limit {max_upload_bytes}.",
        )

    return payload


def _idempotency_scope(
    experiment_id: str,
    actor_id: str,
    idempotency_key: str | None,
) -> tuple[str, str, str] | None:
    if idempotency_key is None:
        return None

    if not isinstance(idempotency_key, str) or not idempotency_key.strip():
        raise DatasetUploadError(
            "IDEMPOTENCY_KEY_REQUIRED",
            "Idempotency-Key is required for dataset upload.",
            "idempotency_key must be a nonempty string when provided.",
        )

    return (experiment_id, actor_id, idempotency_key)


def _upload_fingerprint(
    *,
    filename: str,
    content_type: str,
    payload: bytes,
    metadata: Mapping[str, Any],
) -> str:
    fingerprint_payload = {
        "filename": filename,
        "content_type": content_type,
        "payload_sha256": sha256(payload).hexdigest(),
        "metadata": dict(metadata),
    }
    canonical = json.dumps(
        fingerprint_payload,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return sha256(canonical).hexdigest()
