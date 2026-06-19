"""Dataset upload domain foundation."""

from .models import DatasetMetadata, DatasetUploadMetadata, DatasetValidationError
from .cleaning import (
    CLEANED_DATASET_SCHEMA_VERSION,
    CleanedDatasetResult,
    DatasetCleaningError,
    DatasetCleaningService,
)
from .repository import (
    DatasetConflictError,
    DatasetNotFoundError,
    DatasetRepository,
    InMemoryDatasetRepository,
)
from .serialization import (
    serialize_dataset_metadata,
    serialize_job,
    serialize_upload_result,
)
from .service import (
    ALLOWED_CSV_CONTENT_TYPES,
    DEFAULT_MAX_UPLOAD_BYTES,
    DatasetUploadError,
    DatasetUploadResult,
    DatasetUploadService,
    parse_upload_metadata,
)
from .types import DatasetAnalysisStatus
from .validation import (
    CSV_VALIDATION_SCHEMA_VERSION,
    CsvColumnSchema,
    CsvValidationIssue,
    CsvValidationResult,
    validate_csv_bytes,
)

__all__ = [
    "ALLOWED_CSV_CONTENT_TYPES",
    "CLEANED_DATASET_SCHEMA_VERSION",
    "CSV_VALIDATION_SCHEMA_VERSION",
    "CleanedDatasetResult",
    "CsvColumnSchema",
    "CsvValidationIssue",
    "CsvValidationResult",
    "DEFAULT_MAX_UPLOAD_BYTES",
    "DatasetAnalysisStatus",
    "DatasetCleaningError",
    "DatasetCleaningService",
    "DatasetConflictError",
    "DatasetMetadata",
    "DatasetNotFoundError",
    "DatasetRepository",
    "DatasetUploadError",
    "DatasetUploadMetadata",
    "DatasetUploadResult",
    "DatasetUploadService",
    "DatasetValidationError",
    "InMemoryDatasetRepository",
    "parse_upload_metadata",
    "serialize_dataset_metadata",
    "serialize_job",
    "serialize_upload_result",
    "validate_csv_bytes",
]
