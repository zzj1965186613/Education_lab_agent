"""Cleaned dataset artifact creation for validated CSV uploads."""

from __future__ import annotations

import codecs
import csv
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from io import StringIO
from typing import Any, Mapping
from uuid import uuid4

from ..artifacts import ArtifactRegistryService, ArtifactStatus, ArtifactType, GeneratedArtifact
from ..storage import ObjectStorageProvider, cleaned_dataset_key
from .models import DatasetMetadata
from .repository import DatasetRepository
from .types import DatasetAnalysisStatus


CLEANED_DATASET_SCHEMA_VERSION = "cleaned_dataset.v1"
CLEANED_DATASET_CONTENT_TYPE = "text/csv"


class DatasetCleaningError(ValueError):
    """Raised when a cleaned dataset artifact cannot be created."""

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
class CleanedDatasetResult:
    """Result returned after cleaned dataset bytes and metadata are persisted."""

    dataset: DatasetMetadata
    cleaned_artifact: GeneratedArtifact


@dataclass(frozen=True)
class _CleanedColumn:
    source_name: str
    output_name: str
    source_index: int
    role: str
    unit: str | None
    detected_type: str


class DatasetCleaningService:
    """Creates cleaned CSV artifacts from validated raw dataset uploads."""

    def __init__(
        self,
        *,
        datasets: DatasetRepository,
        artifacts: ArtifactRegistryService,
        storage: ObjectStorageProvider,
    ) -> None:
        self._datasets = datasets
        self._artifacts = artifacts
        self._storage = storage

    def create_cleaned_dataset(
        self,
        dataset_id: str,
        *,
        cleaned_artifact_id: str | None = None,
        created_by: str | None = None,
    ) -> CleanedDatasetResult:
        """Create or return the cleaned CSV artifact for a validated dataset."""

        dataset = self._datasets.get(dataset_id)
        if dataset.cleaned_artifact_id is not None:
            return CleanedDatasetResult(
                dataset=dataset,
                cleaned_artifact=self._artifacts.get_artifact(dataset.cleaned_artifact_id),
            )

        schema = _validated_schema(dataset)
        raw_artifact = self._artifacts.get_artifact(dataset.raw_artifact_id)
        raw_bytes = self._storage.get_bytes(raw_artifact.storage_uri or "")
        cleaned_bytes, cleaning_metadata = _build_cleaned_csv(raw_bytes, schema)
        object_key = cleaned_dataset_key(dataset.experiment_id, dataset.id)

        if self._storage.exists(object_key):
            raise DatasetCleaningError(
                "CLEANED_DATASET_ALREADY_EXISTS",
                "A cleaned dataset file already exists for this dataset.",
                f"Cleaned dataset object already exists: {object_key}",
            )

        object_metadata = self._storage.put_bytes(
            object_key,
            cleaned_bytes,
            CLEANED_DATASET_CONTENT_TYPE,
        )
        artifact_id = cleaned_artifact_id or _new_id("art")
        metadata = {
            "schema_version": CLEANED_DATASET_SCHEMA_VERSION,
            "dataset_id": dataset.id,
            "raw_artifact_id": dataset.raw_artifact_id,
            "validation_result_artifact_id": dataset.validation_result_artifact_id,
            "validation_schema_version": schema.get("schema_version"),
            "validation_status": schema.get("status"),
            "source_format": schema.get("source_format"),
            "row_count_raw": schema.get("row_count_raw"),
            "row_count_cleaned": cleaning_metadata["row_count_cleaned"],
            "cleaned_columns": cleaning_metadata["cleaned_columns"],
            "dropped_columns": cleaning_metadata["dropped_columns"],
        }

        cleaned_artifact = self._artifacts.create_artifact(
            id=artifact_id,
            artifact_type=ArtifactType.CLEANED_DATASET_CSV,
            status=ArtifactStatus.AVAILABLE,
            experiment_id=dataset.experiment_id,
            dataset_id=dataset.id,
            job_id=None,
            created_by=created_by or dataset.uploader_id,
            storage_uri=object_metadata.object_key,
            content_type=object_metadata.content_type,
            filename="cleaned.csv",
            byte_size=object_metadata.byte_size,
            checksum_sha256=object_metadata.checksum_sha256,
            schema_version=None,
            template_version=None,
            source_artifact_ids=(dataset.raw_artifact_id,),
            metadata=metadata,
        )

        updated_schema = _schema_with_cleaning_metadata(
            schema,
            cleaned_artifact_id=cleaned_artifact.id,
            row_count_cleaned=cleaning_metadata["row_count_cleaned"],
            cleaning_metadata=metadata,
        )
        updated_dataset = self._datasets.update(
            replace(
                dataset,
                cleaned_artifact_id=cleaned_artifact.id,
                schema=updated_schema,
                row_count=cleaning_metadata["row_count_cleaned"],
                updated_at=datetime.now(timezone.utc),
            )
        )
        return CleanedDatasetResult(
            dataset=updated_dataset,
            cleaned_artifact=cleaned_artifact,
        )


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def _validated_schema(dataset: DatasetMetadata) -> dict[str, Any]:
    if not isinstance(dataset.schema, Mapping):
        raise DatasetCleaningError(
            "CSV_VALIDATION_REQUIRED",
            "Dataset validation metadata is required before cleaning.",
            f"Dataset {dataset.id} has no validation schema metadata.",
        )

    schema = dict(dataset.schema)
    if schema.get("is_valid") is not True or schema.get("status") not in {"valid", "valid_with_warnings"}:
        raise DatasetCleaningError(
            "CSV_VALIDATION_FAILED",
            "Invalid CSV datasets cannot produce cleaned artifacts.",
            f"Dataset {dataset.id} validation status is {schema.get('status')!r}.",
        )

    if dataset.analysis_status != DatasetAnalysisStatus.VALIDATED:
        raise DatasetCleaningError(
            "CSV_VALIDATION_REQUIRED",
            "Only validated datasets can be cleaned.",
            f"Dataset {dataset.id} analysis_status is {dataset.analysis_status.value!r}.",
        )

    source_format = schema.get("source_format")
    if source_format not in {"counts", "events"}:
        raise DatasetCleaningError(
            "UNSUPPORTED_CSV_SCHEMA",
            "Dataset schema is not supported for cleaned artifact creation.",
            f"Unsupported source_format: {source_format!r}.",
        )

    return schema


def _build_cleaned_csv(raw_bytes: bytes, schema: Mapping[str, Any]) -> tuple[bytes, dict[str, Any]]:
    text = _decode_raw_bytes(raw_bytes, str(schema.get("detected_encoding") or "utf-8"))
    delimiter = str(schema.get("detected_delimiter") or ",")
    rows = list(csv.reader(StringIO(text), delimiter=delimiter, strict=True))
    if not rows:
        raise DatasetCleaningError(
            "RAW_CSV_MISMATCH",
            "Raw CSV bytes do not contain the validated header.",
            "Raw CSV bytes were empty during cleaning.",
        )

    headers = [cell.lstrip("\ufeff").strip() for cell in rows[0]]
    selected_columns = _selected_columns(schema)
    cleaned_rows = _cleaned_rows(rows[1:], headers, selected_columns)
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow([column.output_name for column in selected_columns])
    writer.writerows(cleaned_rows)
    payload = output.getvalue().encode("utf-8")
    metadata = {
        "row_count_cleaned": len(cleaned_rows),
        "cleaned_columns": [
            {
                "source_name": column.source_name,
                "output_name": column.output_name,
                "mapped_role": column.role,
                "source_unit": column.unit,
                "detected_type": column.detected_type,
            }
            for column in selected_columns
        ],
        "dropped_columns": [
            header
            for index, header in enumerate(headers)
            if index not in {column.source_index for column in selected_columns}
        ],
    }
    return payload, metadata


def _decode_raw_bytes(raw_bytes: bytes, encoding: str) -> str:
    if encoding == "utf-8-sig" or raw_bytes.startswith(codecs.BOM_UTF8):
        return raw_bytes.decode("utf-8-sig")
    return raw_bytes.decode("utf-8")


def _selected_columns(schema: Mapping[str, Any]) -> tuple[_CleanedColumn, ...]:
    columns = schema.get("columns")
    if not isinstance(columns, list):
        raise DatasetCleaningError(
            "UNSUPPORTED_CSV_SCHEMA",
            "Dataset validation metadata does not include column schema.",
            "schema.columns must be a list.",
        )

    source_format = schema.get("source_format")
    selected: list[_CleanedColumn] = []
    for column in columns:
        if not isinstance(column, Mapping):
            continue

        role = column.get("mapped_role")
        output_name = _output_name_for_column(role, column.get("unit"), source_format)
        if output_name is None:
            continue

        selected.append(
            _CleanedColumn(
                source_name=str(column.get("name") or ""),
                output_name=output_name,
                source_index=int(column.get("index")),
                role=str(role),
                unit=None if column.get("unit") is None else str(column.get("unit")),
                detected_type=str(column.get("detected_type") or "string"),
            )
        )

    required_outputs = {"time_us", "count"} if source_format == "counts" else {"event_time_us"}
    actual_outputs = {column.output_name for column in selected}
    missing = sorted(required_outputs - actual_outputs)
    if missing:
        raise DatasetCleaningError(
            "UNSUPPORTED_CSV_SCHEMA",
            "Dataset validation metadata is missing required cleaned columns.",
            f"Missing cleaned output columns: {', '.join(missing)}.",
        )

    return tuple(sorted(selected, key=lambda column: _output_column_order(source_format, column.output_name)))


def _output_column_order(source_format: Any, output_name: str) -> tuple[int, str]:
    if source_format == "counts":
        order = {
            "time_us": 0,
            "count": 1,
            "count_uncertainty": 2,
            "bin_width_us": 3,
        }
        return (order.get(output_name, 99), output_name)
    if source_format == "events":
        order = {
            "event_time_us": 0,
            "event_id": 1,
            "detector_id": 2,
            "channel": 3,
            "source": 4,
            "notes": 5,
        }
        return (order.get(output_name, 99), output_name)
    return (99, output_name)


def _output_name_for_column(
    role: Any,
    unit: Any,
    source_format: Any,
) -> str | None:
    if source_format == "counts":
        if role == "time":
            return "time_us"
        if role == "count":
            return "count"
        if role == "count_uncertainty":
            return "count_uncertainty"
        if role == "bin_width":
            return "bin_width_us"
    elif source_format == "events":
        if role == "event_time":
            return "event_time_us"
        if role in {"event_id", "detector_id", "channel", "source", "notes"}:
            return str(role)
    return None


def _cleaned_rows(
    rows: list[list[str]],
    headers: list[str],
    selected_columns: tuple[_CleanedColumn, ...],
) -> list[list[str]]:
    cleaned_rows: list[list[str]] = []
    for raw_row in rows:
        if not any(cell.strip() for cell in raw_row):
            continue
        if len(raw_row) != len(headers):
            raise DatasetCleaningError(
                "RAW_CSV_MISMATCH",
                "Raw CSV rows no longer match the validated schema.",
                f"Expected {len(headers)} columns; found {len(raw_row)}.",
            )

        cleaned_rows.append([_clean_cell(raw_row[column.source_index], column) for column in selected_columns])
    return cleaned_rows


def _clean_cell(value: str, column: _CleanedColumn) -> str:
    stripped = value.strip()
    if column.role in {"time", "event_time"}:
        return _normalize_time_to_us(stripped, column.unit)
    if column.role == "count":
        return str(int(stripped))
    if column.role in {"count_uncertainty", "bin_width"} and stripped:
        return _format_decimal(_parse_decimal(stripped))
    return stripped


def _normalize_time_to_us(value: str, unit: str | None) -> str:
    parsed = _parse_decimal(value)
    if unit == "ns":
        parsed = parsed / Decimal("1000")
    elif unit == "ms":
        parsed = parsed * Decimal("1000")
    elif unit not in {"us", None}:
        raise DatasetCleaningError(
            "UNSUPPORTED_CSV_SCHEMA",
            "Dataset time unit is not supported for cleaning.",
            f"Unsupported time unit: {unit!r}.",
        )
    return _format_decimal(parsed)


def _parse_decimal(value: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation as exc:
        raise DatasetCleaningError(
            "RAW_CSV_MISMATCH",
            "Raw CSV values no longer match the validated numeric schema.",
            f"Could not parse decimal value: {value!r}.",
        ) from exc


def _format_decimal(value: Decimal) -> str:
    normalized = value.normalize()
    formatted = format(normalized, "f")
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted or "0"


def _schema_with_cleaning_metadata(
    schema: Mapping[str, Any],
    *,
    cleaned_artifact_id: str,
    row_count_cleaned: int,
    cleaning_metadata: Mapping[str, Any],
) -> dict[str, Any]:
    updated = dict(schema)
    updated["cleaned_dataset_artifact_id"] = cleaned_artifact_id
    updated["row_count_cleaned"] = row_count_cleaned
    updated["cleaning"] = dict(cleaning_metadata)
    return updated
