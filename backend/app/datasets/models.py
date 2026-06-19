"""Dataset upload domain models and validation rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any, Mapping

from .types import DatasetAnalysisStatus


DATASET_ID_PATTERN = re.compile(r"^ds_[A-Za-z0-9][A-Za-z0-9_-]*$")


class DatasetValidationError(ValueError):
    """Raised when dataset metadata violates the contract."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _coerce_analysis_status(value: DatasetAnalysisStatus | str) -> DatasetAnalysisStatus:
    try:
        return DatasetAnalysisStatus(value)
    except ValueError as exc:
        raise DatasetValidationError(f"Unsupported dataset analysis_status: {value!r}") from exc


def _validate_required_string(field_name: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise DatasetValidationError(f"{field_name} is required.")


@dataclass(frozen=True)
class DatasetUploadMetadata:
    """Optional client-supplied metadata from the multipart upload contract."""

    original_filename: str | None = None
    column_mapping_hints: Mapping[str, Any] = field(default_factory=dict)
    notes: str | None = None

    def __post_init__(self) -> None:
        if self.original_filename is not None and not isinstance(self.original_filename, str):
            raise DatasetValidationError("original_filename must be a string when provided.")
        if not isinstance(self.column_mapping_hints, Mapping):
            raise DatasetValidationError("column_mapping_hints must be an object when provided.")
        if self.notes is not None and not isinstance(self.notes, str):
            raise DatasetValidationError("notes must be a string when provided.")

        object.__setattr__(self, "column_mapping_hints", dict(self.column_mapping_hints))

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if self.original_filename is not None:
            payload["original_filename"] = self.original_filename
        if self.column_mapping_hints:
            payload["column_mapping_hints"] = dict(self.column_mapping_hints)
        if self.notes is not None:
            payload["notes"] = self.notes
        return payload


@dataclass(frozen=True)
class DatasetMetadata:
    """Storage-independent dataset metadata.

    This object tracks upload and validation metadata only. It does not
    create cleaned artifacts, run analysis, or persist to a database.
    """

    id: str
    experiment_id: str
    uploader_id: str
    filename: str
    raw_artifact_id: str
    cleaned_artifact_id: str | None = None
    validation_result_artifact_id: str | None = None
    schema: Mapping[str, Any] | None = None
    row_count: int | None = None
    analysis_status: DatasetAnalysisStatus | str = DatasetAnalysisStatus.NOT_STARTED
    upload_metadata: Mapping[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        analysis_status = _coerce_analysis_status(self.analysis_status)
        schema = None if self.schema is None else dict(self.schema)

        object.__setattr__(self, "analysis_status", analysis_status)
        object.__setattr__(self, "schema", schema)
        object.__setattr__(self, "upload_metadata", dict(self.upload_metadata))

        if not DATASET_ID_PATTERN.fullmatch(self.id):
            raise DatasetValidationError(
                "Dataset id must use the 'ds_' prefix and contain only letters, "
                "numbers, underscores, or hyphens."
            )

        for field_name in ("experiment_id", "uploader_id", "filename", "raw_artifact_id"):
            _validate_required_string(field_name, getattr(self, field_name))

        for field_name in ("cleaned_artifact_id", "validation_result_artifact_id"):
            value = getattr(self, field_name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise DatasetValidationError(f"{field_name} must be a nonempty string when provided.")

        if self.row_count is not None and (not isinstance(self.row_count, int) or self.row_count < 0):
            raise DatasetValidationError("row_count must be a nonnegative integer when provided.")

        for field_name in ("created_at", "updated_at"):
            if not isinstance(getattr(self, field_name), datetime):
                raise DatasetValidationError(f"{field_name} must be a datetime.")
