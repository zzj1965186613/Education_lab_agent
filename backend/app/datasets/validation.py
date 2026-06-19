"""CSV validation and schema detection for uploaded datasets."""

from __future__ import annotations

import codecs
import csv
from dataclasses import dataclass
from io import StringIO
from typing import Any, Mapping


CSV_VALIDATION_SCHEMA_VERSION = "csv_validation.v1"
SUPPORTED_DELIMITER = ","
MAX_VALIDATION_ROWS = 100_000

TIME_COLUMNS: Mapping[str, tuple[str, str]] = {
    "time_us": ("time", "us"),
    "time_ns": ("time", "ns"),
    "time_ms": ("time", "ms"),
    "event_time_us": ("event_time", "us"),
    "event_time_ns": ("event_time", "ns"),
    "event_time_ms": ("event_time", "ms"),
}
COUNT_COLUMNS = frozenset({"count", "counts", "n", "events"})
OPTIONAL_NUMERIC_COLUMNS = frozenset({"count_uncertainty", "bin_width_us"})
OPTIONAL_COLUMN_ROLES: Mapping[str, tuple[str, str | None]] = {
    "count_uncertainty": ("count_uncertainty", None),
    "bin_width_us": ("bin_width", "us"),
    "event_id": ("event_id", None),
    "detector_id": ("detector_id", None),
    "channel": ("channel", None),
    "source": ("source", None),
    "notes": ("notes", None),
}
HINT_ROLE_KEYS: Mapping[str, str] = {
    "time": "time",
    "time_column": "time",
    "event_time": "event_time",
    "event_time_column": "event_time",
    "count": "count",
    "count_column": "count",
}


@dataclass(frozen=True)
class CsvValidationIssue:
    """User-readable CSV validation issue."""

    severity: str
    code: str
    message: str
    row: int | None = None
    column: str | None = None
    expected: str | None = None
    actual: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
        }
        if self.row is not None:
            payload["row"] = self.row
        if self.column is not None:
            payload["column"] = self.column
        if self.expected is not None:
            payload["expected"] = self.expected
        if self.actual is not None:
            payload["actual"] = self.actual
        return payload


@dataclass(frozen=True)
class CsvColumnSchema:
    """Detected column metadata persisted in dataset schema JSON."""

    name: str
    index: int
    detected_type: str
    mapped_role: str | None = None
    unit: str | None = None
    required: bool = False
    missing_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": self.name,
            "index": self.index,
            "detected_type": self.detected_type,
            "required": self.required,
            "missing_count": self.missing_count,
        }
        if self.mapped_role is not None:
            payload["mapped_role"] = self.mapped_role
        if self.unit is not None:
            payload["unit"] = self.unit
        return payload


@dataclass(frozen=True)
class CsvValidationResult:
    """Complete validation result for one uploaded CSV payload."""

    status: str
    detected_encoding: str
    detected_delimiter: str
    row_count_raw: int
    column_count: int
    source_format: str
    columns: tuple[CsvColumnSchema, ...]
    issues: tuple[CsvValidationIssue, ...]

    @property
    def is_valid(self) -> bool:
        return self.status in {"valid", "valid_with_warnings"}

    @property
    def errors(self) -> tuple[CsvValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "error")

    @property
    def warnings(self) -> tuple[CsvValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "warning")

    def user_message(self) -> str:
        if self.errors:
            return f"CSV validation failed. {self.errors[0].message}"
        if self.warnings:
            return f"CSV validation passed with warnings. {self.warnings[0].message}"
        return "CSV validation passed."

    def to_schema_dict(self) -> dict[str, Any]:
        return {
            "schema_version": CSV_VALIDATION_SCHEMA_VERSION,
            "status": self.status,
            "is_valid": self.is_valid,
            "source_format": self.source_format,
            "detected_encoding": self.detected_encoding,
            "detected_delimiter": self.detected_delimiter,
            "row_count_raw": self.row_count_raw,
            "row_count_cleaned": None,
            "column_count": self.column_count,
            "columns": [column.to_dict() for column in self.columns],
            "issues": [issue.to_dict() for issue in self.issues],
            "user_message": self.user_message(),
        }


def validate_csv_bytes(
    file_bytes: bytes | bytearray,
    *,
    column_mapping_hints: Mapping[str, Any] | None = None,
    max_rows: int = MAX_VALIDATION_ROWS,
) -> CsvValidationResult:
    """Validate CSV bytes and infer the documented MVP dataset schema."""

    issues: list[CsvValidationIssue] = []
    payload = bytes(file_bytes)
    if not payload:
        issues.append(
            CsvValidationIssue(
                severity="error",
                code="EMPTY_FILE",
                message="CSV file is empty. Expected a header row and at least one data row.",
                expected="non-empty CSV file",
                actual="0 bytes",
            )
        )
        return _result("utf-8", SUPPORTED_DELIMITER, 0, (), "unknown", issues)

    text, encoding = _decode_payload(payload, issues)
    delimiter = _detect_delimiter(text, issues)
    rows = _parse_rows(text, delimiter, issues)
    if not rows:
        issues.append(
            CsvValidationIssue(
                severity="error",
                code="MISSING_HEADER",
                message="CSV header row is required.",
                expected="header row",
                actual="none",
            )
        )
        return _result(encoding, delimiter, 0, (), "unknown", issues)

    headers = [_clean_header(cell) for cell in rows[0]]
    if not any(headers):
        issues.append(
            CsvValidationIssue(
                severity="error",
                code="MISSING_HEADER",
                message="CSV header row is required.",
                expected="named columns",
                actual="blank header row",
            )
        )
        return _result(encoding, delimiter, 0, (), "unknown", issues)

    _validate_headers(headers, issues)
    normalized_rows = _normalize_data_rows(rows[1:], len(headers), issues, max_rows)
    row_count_raw = len(normalized_rows)
    if row_count_raw == 0:
        issues.append(
            CsvValidationIssue(
                severity="error",
                code="EMPTY_DATASET",
                message="CSV file has no data rows. Expected at least one populated data row.",
                expected="at least one data row",
                actual="0 data rows",
            )
        )

    schema_detection = _detect_schema(headers, column_mapping_hints or {}, issues)
    columns = _profile_columns(headers, normalized_rows, schema_detection)
    _validate_required_values(normalized_rows, schema_detection, issues)
    _validate_optional_values(normalized_rows, schema_detection, issues)
    return _result(encoding, delimiter, row_count_raw, columns, schema_detection.source_format, issues)


def _decode_payload(
    payload: bytes,
    issues: list[CsvValidationIssue],
) -> tuple[str, str]:
    if payload.startswith(codecs.BOM_UTF8):
        issues.append(
            CsvValidationIssue(
                severity="warning",
                code="UTF8_BOM_DETECTED",
                message="CSV file uses a UTF-8 BOM. UTF-8 without BOM is preferred for sample fixtures.",
                expected="UTF-8 without BOM",
                actual="UTF-8 BOM",
            )
        )
        return payload.decode("utf-8-sig"), "utf-8-sig"

    try:
        return payload.decode("utf-8"), "utf-8"
    except UnicodeDecodeError as exc:
        issues.append(
            CsvValidationIssue(
                severity="error",
                code="INVALID_ENCODING",
                message="CSV file is not valid UTF-8. Save the file as UTF-8 and upload it again.",
                expected="UTF-8",
                actual=f"decode error at byte {exc.start}",
            )
        )
        return payload.decode("latin-1", errors="replace"), "latin-1"


def _detect_delimiter(text: str, issues: list[CsvValidationIssue]) -> str:
    sample_lines = [line for line in text.splitlines() if line.strip()][:100]
    if not sample_lines:
        return SUPPORTED_DELIMITER

    sample = "\n".join(sample_lines)
    try:
        detected = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
    except csv.Error:
        detected = _score_delimiter(sample_lines)

    if detected != SUPPORTED_DELIMITER:
        display = "\\t" if detected == "\t" else detected
        issues.append(
            CsvValidationIssue(
                severity="error",
                code="INVALID_DELIMITER",
                message=f'CSV delimiter must be comma ",". Detected "{display}".',
                expected=",",
                actual=display,
            )
        )

    return detected


def _score_delimiter(lines: list[str]) -> str:
    best_delimiter = SUPPORTED_DELIMITER
    best_score = (-1, -1)
    for delimiter in (",", ";", "\t"):
        counts = [line.count(delimiter) for line in lines]
        rows_with_delimiter = sum(1 for count in counts if count > 0)
        consistent_count = max((counts.count(count), count) for count in set(counts))[0]
        score = (rows_with_delimiter, consistent_count)
        if score > best_score:
            best_score = score
            best_delimiter = delimiter
    return best_delimiter


def _parse_rows(
    text: str,
    delimiter: str,
    issues: list[CsvValidationIssue],
) -> list[list[str]]:
    try:
        return list(csv.reader(StringIO(text), delimiter=delimiter, strict=True))
    except csv.Error as exc:
        issues.append(
            CsvValidationIssue(
                severity="error",
                code="MALFORMED_CSV",
                message=f"CSV could not be parsed: {exc}.",
                expected="well-formed CSV quoting and rows",
                actual=str(exc),
            )
        )
        return []


def _clean_header(value: str) -> str:
    return value.lstrip("\ufeff").strip()


def _validate_headers(headers: list[str], issues: list[CsvValidationIssue]) -> None:
    seen: dict[str, int] = {}
    for index, header in enumerate(headers):
        if not header:
            issues.append(
                CsvValidationIssue(
                    severity="error",
                    code="EMPTY_COLUMN_NAME",
                    message=f"Column {index + 1} has an empty header name.",
                    expected="non-empty column name",
                    actual="blank",
                )
            )
            continue

        normalized = _normalize_name(header)
        if normalized in seen:
            issues.append(
                CsvValidationIssue(
                    severity="error",
                    code="DUPLICATE_COLUMN",
                    message=f'Duplicate column "{header}" is not allowed.',
                    column=header,
                    expected="unique column names",
                    actual=header,
                )
            )
        seen[normalized] = index


def _normalize_data_rows(
    data_rows: list[list[str]],
    column_count: int,
    issues: list[CsvValidationIssue],
    max_rows: int,
) -> list[tuple[int, list[str]]]:
    normalized_rows: list[tuple[int, list[str]]] = []
    for row_number, row in enumerate(data_rows, start=2):
        if not any(cell.strip() for cell in row):
            issues.append(
                CsvValidationIssue(
                    severity="warning",
                    code="EMPTY_ROW",
                    message=f"Row {row_number} is empty and was skipped.",
                    row=row_number,
                    expected="populated data row",
                    actual="empty row",
                )
            )
            continue

        if len(row) != column_count:
            issues.append(
                CsvValidationIssue(
                    severity="error",
                    code="INVALID_ROW_LENGTH",
                    message=(
                        f"Row {row_number} has {len(row)} columns but the header has "
                        f"{column_count} columns."
                    ),
                    row=row_number,
                    expected=f"{column_count} columns",
                    actual=f"{len(row)} columns",
                )
            )

        normalized = list(row[:column_count])
        if len(normalized) < column_count:
            normalized.extend([""] * (column_count - len(normalized)))
        normalized_rows.append((row_number, normalized))

        if len(normalized_rows) > max_rows:
            issues.append(
                CsvValidationIssue(
                    severity="error",
                    code="ROW_LIMIT_EXCEEDED",
                    message=f"CSV exceeds the maximum validation row count of {max_rows}.",
                    expected=f"at most {max_rows} rows",
                    actual=f"more than {max_rows} rows",
                )
            )
            break

    return normalized_rows


@dataclass(frozen=True)
class _MappedColumn:
    index: int
    name: str
    role: str
    unit: str | None


@dataclass(frozen=True)
class _SchemaDetection:
    source_format: str
    required_columns: Mapping[int, _MappedColumn]
    mapped_columns: Mapping[int, _MappedColumn]


def _detect_schema(
    headers: list[str],
    hints: Mapping[str, Any],
    issues: list[CsvValidationIssue],
) -> _SchemaDetection:
    mapped_columns = _documented_column_mapping(headers)
    mapped_columns.update(_hinted_column_mapping(headers, hints, issues))

    time_columns = [
        column
        for column in mapped_columns.values()
        if column.role in {"time", "event_time"}
    ]
    count_columns = [
        column
        for column in mapped_columns.values()
        if column.role == "count"
    ]
    selected_time = _select_time_column(time_columns, issues)
    selected_count = count_columns[0] if count_columns else None

    required_columns: dict[int, _MappedColumn] = {}
    source_format = "unknown"
    if selected_count is not None and selected_time is not None:
        source_format = "counts"
        required_columns[selected_time.index] = _MappedColumn(
            selected_time.index,
            selected_time.name,
            "time",
            selected_time.unit,
        )
        required_columns[selected_count.index] = selected_count
    elif selected_count is not None and selected_time is None:
        _add_missing_time_issue(issues)
    elif selected_time is not None and selected_time.role == "event_time":
        source_format = "events"
        required_columns[selected_time.index] = selected_time
    elif selected_time is not None:
        issues.append(
            CsvValidationIssue(
                severity="error",
                code="MISSING_REQUIRED_COLUMN",
                message='Missing required column "count" for counts-format data.',
                column="count",
                expected='column "count" or supported count alias',
                actual="not found",
            )
        )
    else:
        _add_missing_time_issue(issues)

    return _SchemaDetection(
        source_format=source_format,
        required_columns=required_columns,
        mapped_columns=mapped_columns,
    )


def _documented_column_mapping(headers: list[str]) -> dict[int, _MappedColumn]:
    mapped: dict[int, _MappedColumn] = {}
    for index, header in enumerate(headers):
        normalized = _normalize_name(header)
        if normalized in TIME_COLUMNS:
            role, unit = TIME_COLUMNS[normalized]
            mapped[index] = _MappedColumn(index, header, role, unit)
        elif normalized in COUNT_COLUMNS:
            mapped[index] = _MappedColumn(index, header, "count", None)
        elif normalized in OPTIONAL_COLUMN_ROLES:
            role, unit = OPTIONAL_COLUMN_ROLES[normalized]
            mapped[index] = _MappedColumn(index, header, role, unit)
    return mapped


def _hinted_column_mapping(
    headers: list[str],
    hints: Mapping[str, Any],
    issues: list[CsvValidationIssue],
) -> dict[int, _MappedColumn]:
    by_name = {_normalize_name(header): (index, header) for index, header in enumerate(headers)}
    mapped: dict[int, _MappedColumn] = {}
    if not isinstance(hints, Mapping):
        return mapped

    for hint_key, role in HINT_ROLE_KEYS.items():
        value = hints.get(hint_key)
        if not isinstance(value, str) or not value.strip():
            continue

        resolved = by_name.get(_normalize_name(value))
        if resolved is None:
            issues.append(
                CsvValidationIssue(
                    severity="warning",
                    code="UNKNOWN_MAPPING_HINT",
                    message=f'Column mapping hint "{hint_key}" references missing column "{value}".',
                    column=value,
                    expected="existing CSV column",
                    actual="not found",
                )
            )
            continue

        index, header = resolved
        unit = _unit_from_column_name(header)
        if role in {"time", "event_time"} and unit is None:
            hinted_unit = hints.get("time_unit")
            unit = hinted_unit if hinted_unit in {"us", "ns", "ms"} else None
            if unit is None:
                issues.append(
                    CsvValidationIssue(
                        severity="error",
                        code="INVALID_UNIT",
                        message=(
                            f'Column mapping hint "{hint_key}" points to "{header}", '
                            "but the time unit is not explicit."
                        ),
                        column=header,
                        expected="time column with _us, _ns, or _ms suffix, or time_unit hint",
                        actual=header,
                    )
                )
        mapped[index] = _MappedColumn(index, header, role, unit)

    return mapped


def _select_time_column(
    time_columns: list[_MappedColumn],
    issues: list[CsvValidationIssue],
) -> _MappedColumn | None:
    if not time_columns:
        return None

    if len(time_columns) == 1:
        return time_columns[0]

    units = {column.unit for column in time_columns}
    code = "MIXED_TIME_UNITS" if len(units) > 1 else "AMBIGUOUS_TIME_COLUMN"
    issues.append(
        CsvValidationIssue(
            severity="error",
            code=code,
            message="Multiple time columns were detected. Provide a column mapping hint to choose one.",
            expected="one time column",
            actual=", ".join(column.name for column in time_columns),
        )
    )
    return time_columns[0]


def _add_missing_time_issue(issues: list[CsvValidationIssue]) -> None:
    issues.append(
        CsvValidationIssue(
            severity="error",
            code="MISSING_REQUIRED_COLUMN",
            message='Missing required column "time_us" or "event_time_us".',
            expected='one supported time column such as "time_us" or "event_time_us"',
            actual="not found",
        )
    )


def _profile_columns(
    headers: list[str],
    rows: list[tuple[int, list[str]]],
    schema_detection: _SchemaDetection,
) -> tuple[CsvColumnSchema, ...]:
    profiles: list[CsvColumnSchema] = []
    for index, header in enumerate(headers):
        values = [row[index] for _, row in rows]
        mapped = schema_detection.mapped_columns.get(index)
        profiles.append(
            CsvColumnSchema(
                name=header,
                index=index,
                detected_type=_detect_type(values),
                mapped_role=None if mapped is None else mapped.role,
                unit=None if mapped is None else mapped.unit,
                required=index in schema_detection.required_columns,
                missing_count=sum(1 for value in values if not value.strip()),
            )
        )
    return tuple(profiles)


def _detect_type(values: list[str]) -> str:
    populated = [value.strip() for value in values if value.strip()]
    if not populated:
        return "empty"

    if all(_is_integer(value) for value in populated):
        return "integer"
    if all(_is_float(value) for value in populated):
        return "float"
    return "string"


def _validate_required_values(
    rows: list[tuple[int, list[str]]],
    schema_detection: _SchemaDetection,
    issues: list[CsvValidationIssue],
) -> None:
    for row_number, row in rows:
        for column in schema_detection.required_columns.values():
            value = row[column.index].strip()
            if not value:
                issues.append(
                    CsvValidationIssue(
                        severity="error",
                        code="MISSING_VALUE",
                        message=(
                            f'Invalid data at row {row_number}, column "{column.name}": '
                            "missing required value."
                        ),
                        row=row_number,
                        column=column.name,
                        expected=_expected_for_role(column.role),
                        actual="blank",
                    )
                )
                continue

            if column.role in {"time", "event_time"}:
                parsed = _parse_float(value)
                if parsed is None:
                    issues.append(_malformed_numeric_issue(row_number, column.name, value, "numeric time value"))
                elif parsed < 0:
                    issues.append(
                        CsvValidationIssue(
                            severity="error",
                            code="INVALID_NUMERIC_VALUE",
                            message=(
                                f'Invalid data at row {row_number}, column "{column.name}": '
                                "time value must be nonnegative."
                            ),
                            row=row_number,
                            column=column.name,
                            expected="nonnegative time value",
                            actual=value,
                        )
                    )
            elif column.role == "count":
                parsed_count = _parse_int(value)
                if parsed_count is None:
                    issues.append(_malformed_numeric_issue(row_number, column.name, value, "integer count"))
                elif parsed_count < 0:
                    issues.append(
                        CsvValidationIssue(
                            severity="error",
                            code="INVALID_NUMERIC_VALUE",
                            message=(
                                f'Invalid data at row {row_number}, column "{column.name}": '
                                "count must be nonnegative."
                            ),
                            row=row_number,
                            column=column.name,
                            expected="nonnegative integer count",
                            actual=value,
                        )
                    )


def _validate_optional_values(
    rows: list[tuple[int, list[str]]],
    schema_detection: _SchemaDetection,
    issues: list[CsvValidationIssue],
) -> None:
    optional_numeric_columns = [
        column
        for column in schema_detection.mapped_columns.values()
        if _normalize_name(column.name) in OPTIONAL_NUMERIC_COLUMNS
    ]
    for row_number, row in rows:
        for column in optional_numeric_columns:
            value = row[column.index].strip()
            if not value:
                issues.append(
                    CsvValidationIssue(
                        severity="warning",
                        code="MISSING_VALUE",
                        message=(
                            f'Row {row_number}, column "{column.name}" is blank. '
                            "Optional numeric value was not provided."
                        ),
                        row=row_number,
                        column=column.name,
                        expected="numeric value or omitted column",
                        actual="blank",
                    )
                )
            elif _parse_float(value) is None:
                issues.append(
                    CsvValidationIssue(
                        severity="warning",
                        code="MALFORMED_NUMERIC_VALUE",
                        message=(
                            f'Row {row_number}, column "{column.name}" has a non-numeric '
                            "optional value."
                        ),
                        row=row_number,
                        column=column.name,
                        expected="numeric value",
                        actual=value,
                    )
                )


def _malformed_numeric_issue(
    row_number: int,
    column_name: str,
    value: str,
    expected: str,
) -> CsvValidationIssue:
    return CsvValidationIssue(
        severity="error",
        code="MALFORMED_NUMERIC_VALUE",
        message=(
            f'Invalid data at row {row_number}, column "{column_name}": '
            f"non-numeric value. Expected {expected}; got {value!r}."
        ),
        row=row_number,
        column=column_name,
        expected=expected,
        actual=value,
    )


def _expected_for_role(role: str) -> str:
    if role in {"time", "event_time"}:
        return "numeric time value"
    if role == "count":
        return "nonnegative integer count"
    return "value"


def _unit_from_column_name(column_name: str) -> str | None:
    normalized = _normalize_name(column_name)
    for suffix in ("_us", "_ns", "_ms"):
        if normalized.endswith(suffix):
            return suffix[1:]
    return None


def _normalize_name(value: str) -> str:
    return value.strip().lower()


def _is_integer(value: str) -> bool:
    return _parse_int(value) is not None


def _is_float(value: str) -> bool:
    return _parse_float(value) is not None


def _parse_int(value: str) -> int | None:
    try:
        if value.strip() != str(int(value.strip())):
            return None
        return int(value.strip())
    except ValueError:
        return None


def _parse_float(value: str) -> float | None:
    try:
        return float(value.strip())
    except ValueError:
        return None


def _result(
    encoding: str,
    delimiter: str,
    row_count_raw: int,
    columns: tuple[CsvColumnSchema, ...],
    source_format: str,
    issues: list[CsvValidationIssue],
) -> CsvValidationResult:
    status = "valid"
    if any(issue.severity == "error" for issue in issues):
        status = "invalid"
    elif any(issue.severity == "warning" for issue in issues):
        status = "valid_with_warnings"

    return CsvValidationResult(
        status=status,
        detected_encoding=encoding,
        detected_delimiter=delimiter,
        row_count_raw=row_count_raw,
        column_count=len(columns),
        source_format=source_format,
        columns=columns,
        issues=tuple(issues),
    )
