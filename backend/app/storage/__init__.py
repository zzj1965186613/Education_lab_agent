"""Provider-neutral object storage abstraction."""

from .checksum import sha256_bytes, sha256_file
from .keys import (
    ObjectKeyValidationError,
    analysis_chart_key,
    analysis_diagnostics_key,
    analysis_result_key,
    cleaned_dataset_key,
    ppt_key,
    raw_dataset_key,
    report_key,
    validate_object_key,
)
from .local import LocalObjectStorageProvider
from .models import ObjectMetadata, ObjectMetadataValidationError
from .provider import ObjectNotFoundError, ObjectStorageError, ObjectStorageProvider

__all__ = [
    "LocalObjectStorageProvider",
    "ObjectKeyValidationError",
    "ObjectMetadata",
    "ObjectMetadataValidationError",
    "ObjectNotFoundError",
    "ObjectStorageError",
    "ObjectStorageProvider",
    "analysis_chart_key",
    "analysis_diagnostics_key",
    "analysis_result_key",
    "cleaned_dataset_key",
    "ppt_key",
    "raw_dataset_key",
    "report_key",
    "sha256_bytes",
    "sha256_file",
    "validate_object_key",
]
