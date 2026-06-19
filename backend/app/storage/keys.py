"""Object key validation and construction helpers."""

from __future__ import annotations

from pathlib import PurePosixPath, PureWindowsPath
import re


WINDOWS_DRIVE_PATTERN = re.compile(r"^[A-Za-z]:")


class ObjectKeyValidationError(ValueError):
    """Raised when an object key is unsafe or unsupported."""


def validate_object_key(object_key: str) -> str:
    """Validate and return a storage object key.

    Object keys are provider-neutral identifiers. They must be relative keys
    using forward slashes, never local filesystem paths.
    """

    if not isinstance(object_key, str):
        raise ObjectKeyValidationError("object_key must be a string.")

    if object_key == "":
        raise ObjectKeyValidationError("object_key must not be empty.")

    if object_key.strip() != object_key:
        raise ObjectKeyValidationError("object_key must not contain leading or trailing whitespace.")

    if "\\" in object_key:
        raise ObjectKeyValidationError("object_key must use forward slashes, not backslashes.")

    if object_key.startswith("/"):
        raise ObjectKeyValidationError("object_key must not start with a slash.")

    if WINDOWS_DRIVE_PATTERN.match(object_key):
        raise ObjectKeyValidationError("object_key must not use a Windows drive-letter path.")

    if PureWindowsPath(object_key).is_absolute() or PurePosixPath(object_key).is_absolute():
        raise ObjectKeyValidationError("object_key must not be an absolute filesystem path.")

    if ".." in object_key:
        raise ObjectKeyValidationError("object_key must not contain parent directory traversal.")

    parts = object_key.split("/")
    if any(part == "" for part in parts):
        raise ObjectKeyValidationError("object_key must not contain empty path segments.")

    if any(part == "." for part in parts):
        raise ObjectKeyValidationError("object_key must not contain current-directory path segments.")

    return object_key


def _validate_object_key_part(name: str, value: str) -> str:
    if not isinstance(value, str) or value == "":
        raise ObjectKeyValidationError(f"{name} must not be empty.")

    if value.strip() != value:
        raise ObjectKeyValidationError(f"{name} must not contain leading or trailing whitespace.")

    if "/" in value or "\\" in value:
        raise ObjectKeyValidationError(f"{name} must not contain path separators.")

    if ".." in value or value == ".":
        raise ObjectKeyValidationError(f"{name} must not contain traversal markers.")

    if WINDOWS_DRIVE_PATTERN.match(value):
        raise ObjectKeyValidationError(f"{name} must not use a Windows drive-letter path.")

    return value


def raw_dataset_key(experiment_id: str, dataset_id: str, filename: str) -> str:
    return validate_object_key(
        "experiments/{experiment_id}/datasets/raw/{dataset_id}/{filename}".format(
            experiment_id=_validate_object_key_part("experiment_id", experiment_id),
            dataset_id=_validate_object_key_part("dataset_id", dataset_id),
            filename=_validate_object_key_part("filename", filename),
        )
    )


def cleaned_dataset_key(experiment_id: str, dataset_id: str) -> str:
    return validate_object_key(
        "experiments/{experiment_id}/datasets/cleaned/{dataset_id}/cleaned.csv".format(
            experiment_id=_validate_object_key_part("experiment_id", experiment_id),
            dataset_id=_validate_object_key_part("dataset_id", dataset_id),
        )
    )


def analysis_chart_key(experiment_id: str, analysis_job_id: str, chart_name: str) -> str:
    return validate_object_key(
        "experiments/{experiment_id}/analysis/{analysis_job_id}/charts/{chart_name}".format(
            experiment_id=_validate_object_key_part("experiment_id", experiment_id),
            analysis_job_id=_validate_object_key_part("analysis_job_id", analysis_job_id),
            chart_name=_validate_object_key_part("chart_name", chart_name),
        )
    )


def analysis_result_key(experiment_id: str, analysis_job_id: str) -> str:
    return validate_object_key(
        "experiments/{experiment_id}/analysis/{analysis_job_id}/analysis_result.json".format(
            experiment_id=_validate_object_key_part("experiment_id", experiment_id),
            analysis_job_id=_validate_object_key_part("analysis_job_id", analysis_job_id),
        )
    )


def analysis_diagnostics_key(experiment_id: str, analysis_job_id: str) -> str:
    return validate_object_key(
        "experiments/{experiment_id}/analysis/{analysis_job_id}/diagnostics.json".format(
            experiment_id=_validate_object_key_part("experiment_id", experiment_id),
            analysis_job_id=_validate_object_key_part("analysis_job_id", analysis_job_id),
        )
    )


def report_key(experiment_id: str, report_id: str, export_format: str, filename: str) -> str:
    return validate_object_key(
        "experiments/{experiment_id}/reports/{report_id}/{export_format}/{filename}".format(
            experiment_id=_validate_object_key_part("experiment_id", experiment_id),
            report_id=_validate_object_key_part("report_id", report_id),
            export_format=_validate_object_key_part("export_format", export_format),
            filename=_validate_object_key_part("filename", filename),
        )
    )


def ppt_key(experiment_id: str, report_id: str, filename: str) -> str:
    return validate_object_key(
        "experiments/{experiment_id}/ppt/{report_id}/{filename}".format(
            experiment_id=_validate_object_key_part("experiment_id", experiment_id),
            report_id=_validate_object_key_part("report_id", report_id),
            filename=_validate_object_key_part("filename", filename),
        )
    )
