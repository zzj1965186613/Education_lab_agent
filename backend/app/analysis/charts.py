"""Deterministic lifetime histogram data and static SVG chart rendering."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from html import escape
from io import StringIO
from typing import Any, Mapping, Sequence


HISTOGRAM_SCHEMA_VERSION = "lifetime_histogram.v1"
CHART_SCHEMA_VERSION = "lifetime_histogram_chart.v1"
CHART_SERVICE_VERSION = "static_svg_chart.v1"
LIFETIME_HISTOGRAM_CHART_NAME = "lifetime_histogram.svg"
LIFETIME_HISTOGRAM_CHART_TYPE = "lifetime_histogram"
SVG_CONTENT_TYPE = "image/svg+xml"
DEFAULT_EVENT_BIN_WIDTH_US = Decimal("0.5")


class LifetimeHistogramError(ValueError):
    """Raised when cleaned dataset bytes cannot produce a histogram."""

    def __init__(
        self,
        error_code: str,
        user_message: str,
        developer_message: str | None = None,
        *,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        self.error_code = error_code
        self.user_message = user_message
        self.developer_message = developer_message or user_message
        self.metadata = dict(metadata or {})
        super().__init__(self.developer_message)


@dataclass(frozen=True)
class LifetimeHistogramChart:
    """Chart bytes plus metadata generated from histogram data."""

    filename: str
    content_type: str
    payload: bytes
    metadata: Mapping[str, Any]


def build_lifetime_histogram(
    cleaned_bytes: bytes,
    *,
    source_format: str | None,
    parameters: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build deterministic lifetime histogram data from a cleaned CSV artifact."""

    headers, rows = _read_cleaned_rows(cleaned_bytes)
    normalized_source_format = _resolve_source_format(headers, source_format)
    if normalized_source_format == "counts":
        return _build_counts_histogram(headers, rows)
    if normalized_source_format == "events":
        return _build_events_histogram(headers, rows, parameters or {})

    raise LifetimeHistogramError(
        "HISTOGRAM_UNSUPPORTED_SOURCE_FORMAT",
        "The cleaned dataset format is not supported for histogram generation.",
        f"Unsupported source_format: {source_format!r}.",
        metadata={"source_format": source_format},
    )


def build_lifetime_histogram_chart(
    histogram: Mapping[str, Any],
    *,
    analysis_job_id: str,
    job_id: str,
    dataset_id: str,
) -> LifetimeHistogramChart:
    """Render a deterministic static SVG chart for a lifetime histogram."""

    payload = render_lifetime_histogram_svg(histogram).encode("utf-8")
    metadata = {
        "schema_version": CHART_SCHEMA_VERSION,
        "chart_service_version": CHART_SERVICE_VERSION,
        "chart_type": LIFETIME_HISTOGRAM_CHART_TYPE,
        "analysis_job_id": analysis_job_id,
        "job_id": job_id,
        "dataset_id": dataset_id,
        "histogram_schema_version": histogram.get("schema_version"),
        "source_format": histogram.get("source_format"),
        "bin_count": histogram.get("bin_count"),
        "total_counts": histogram.get("total_counts"),
        "bin_width_us": histogram.get("bin_width_us"),
        "deterministic": True,
    }
    return LifetimeHistogramChart(
        filename=LIFETIME_HISTOGRAM_CHART_NAME,
        content_type=SVG_CONTENT_TYPE,
        payload=payload,
        metadata=metadata,
    )


def render_lifetime_histogram_svg(histogram: Mapping[str, Any]) -> str:
    """Return an SVG bar chart for a previously computed histogram."""

    counts = histogram.get("counts")
    centers = histogram.get("bin_centers_us")
    if not isinstance(counts, list) or not counts:
        raise LifetimeHistogramError(
            "HISTOGRAM_CHART_EMPTY",
            "Histogram chart generation requires at least one bin.",
            "histogram.counts must be a nonempty list.",
        )
    if not isinstance(centers, list) or len(centers) != len(counts):
        raise LifetimeHistogramError(
            "HISTOGRAM_CHART_INVALID",
            "Histogram chart data is incomplete.",
            "histogram.bin_centers_us must match histogram.counts length.",
        )

    safe_counts = [_coerce_chart_count(value, index) for index, value in enumerate(counts)]
    width = 800
    height = 480
    margin_left = 76
    margin_right = 32
    margin_top = 58
    margin_bottom = 76
    plot_width = width - margin_left - margin_right
    plot_height = height - margin_top - margin_bottom
    max_count = max(max(safe_counts), 1)
    slot_width = plot_width / len(safe_counts)
    bar_gap = min(4.0, slot_width * 0.18)
    bar_width = max(1.0, slot_width - bar_gap)
    axis_x = margin_left
    axis_y = margin_top + plot_height
    title = "Muon Lifetime Histogram"
    x_label = "Time (us)"
    y_label = "Counts"

    bars: list[str] = []
    for index, count in enumerate(safe_counts):
        bar_height = (count / max_count) * plot_height
        x = margin_left + (index * slot_width) + (bar_gap / 2)
        y = axis_y - bar_height
        bars.append(
            '<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            'fill="#2f6f9f" stroke="#1f4e73" stroke-width="1" />'.format(
                x=_fmt_svg_number(x),
                y=_fmt_svg_number(y),
                width=_fmt_svg_number(bar_width),
                height=_fmt_svg_number(bar_height),
            )
        )

    x_ticks = _chart_ticks(centers)
    tick_nodes = []
    for index, label in x_ticks:
        x = margin_left + (index * slot_width) + (slot_width / 2)
        tick_nodes.append(
            '<line x1="{x}" y1="{axis_y}" x2="{x}" y2="{tick_y}" stroke="#333333" />'
            '<text x="{x}" y="{text_y}" text-anchor="middle" font-size="12">{label}</text>'.format(
                x=_fmt_svg_number(x),
                axis_y=_fmt_svg_number(axis_y),
                tick_y=_fmt_svg_number(axis_y + 6),
                text_y=_fmt_svg_number(axis_y + 24),
                label=escape(_format_axis_label(label)),
            )
        )

    y_ticks = []
    for tick in _count_ticks(max_count):
        y = axis_y - ((tick / max_count) * plot_height)
        y_ticks.append(
            '<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#e0e6eb" />'
            '<text x="{text_x}" y="{text_y}" text-anchor="end" font-size="12">{label}</text>'.format(
                x1=_fmt_svg_number(margin_left),
                x2=_fmt_svg_number(width - margin_right),
                y=_fmt_svg_number(y),
                text_x=_fmt_svg_number(margin_left - 10),
                text_y=_fmt_svg_number(y + 4),
                label=str(tick),
            )
        )

    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">'.format(
                width=width,
                height=height,
            ),
            f"<title id=\"title\">{escape(title)}</title>",
            '<desc id="desc">Deterministic static histogram chart generated from the cleaned dataset artifact.</desc>',
            '<rect width="100%" height="100%" fill="#ffffff" />',
            '<text x="{x}" y="32" text-anchor="middle" font-size="20" font-family="Arial, sans-serif" font-weight="700">{title}</text>'.format(
                x=_fmt_svg_number(width / 2),
                title=escape(title),
            ),
            '<g font-family="Arial, sans-serif" fill="#1f2933">',
            *y_ticks,
            '<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="#333333" stroke-width="1.5" />'.format(
                x=_fmt_svg_number(axis_x),
                y1=_fmt_svg_number(margin_top),
                y2=_fmt_svg_number(axis_y),
            ),
            '<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#333333" stroke-width="1.5" />'.format(
                x1=_fmt_svg_number(axis_x),
                x2=_fmt_svg_number(width - margin_right),
                y=_fmt_svg_number(axis_y),
            ),
            *bars,
            *tick_nodes,
            '<text x="{x}" y="{y}" text-anchor="middle" font-size="14">{label}</text>'.format(
                x=_fmt_svg_number(margin_left + plot_width / 2),
                y=_fmt_svg_number(height - 22),
                label=escape(x_label),
            ),
            '<text x="20" y="{y}" text-anchor="middle" font-size="14" transform="rotate(-90 20 {y})">{label}</text>'.format(
                y=_fmt_svg_number(margin_top + plot_height / 2),
                label=escape(y_label),
            ),
            "</g>",
            "</svg>",
        ]
    )


def _read_cleaned_rows(cleaned_bytes: bytes) -> tuple[list[str], list[dict[str, str]]]:
    try:
        text = cleaned_bytes.decode("utf-8-sig")
        reader = csv.DictReader(StringIO(text))
        headers = [str(header or "").strip() for header in (reader.fieldnames or [])]
        rows = [
            {str(key or "").strip(): str(value or "").strip() for key, value in row.items()}
            for row in reader
            if any(str(value or "").strip() for value in row.values())
        ]
    except (UnicodeDecodeError, csv.Error) as exc:
        raise LifetimeHistogramError(
            "HISTOGRAM_CSV_PARSE_FAILED",
            "The cleaned dataset could not be parsed for histogram generation.",
            str(exc),
        ) from exc

    if not headers:
        raise LifetimeHistogramError(
            "HISTOGRAM_CSV_EMPTY",
            "The cleaned dataset does not contain histogram input columns.",
            "Cleaned CSV was empty or missing a header row.",
        )
    if not rows:
        raise LifetimeHistogramError(
            "HISTOGRAM_EMPTY",
            "The cleaned dataset does not contain rows for histogram generation.",
            "Cleaned CSV has headers but no populated data rows.",
        )
    return headers, rows


def _resolve_source_format(headers: Sequence[str], source_format: str | None) -> str:
    if source_format in {"counts", "events"}:
        return source_format
    header_set = set(headers)
    if {"time_us", "count"}.issubset(header_set):
        return "counts"
    if "event_time_us" in header_set:
        return "events"
    raise LifetimeHistogramError(
        "HISTOGRAM_REQUIRED_COLUMNS_MISSING",
        "The cleaned dataset does not include supported histogram columns.",
        "Expected time_us/count or event_time_us columns.",
        metadata={"columns": list(headers), "source_format": source_format},
    )


def _build_counts_histogram(headers: Sequence[str], rows: Sequence[Mapping[str, str]]) -> dict[str, Any]:
    _require_columns(headers, ("time_us", "count"))
    times = [_parse_decimal(row.get("time_us", ""), row_number=index + 2, column="time_us") for index, row in enumerate(rows)]
    counts = [_parse_count(row.get("count", ""), row_number=index + 2) for index, row in enumerate(rows)]
    _ensure_nonnegative_decimals(times, column="time_us")
    _ensure_positive_bin_order(times)
    widths = _counts_bin_widths(headers, rows, times)
    starts = times
    ends = [time + width for time, width in zip(times, widths)]
    centers = [time + (width / Decimal("2")) for time, width in zip(times, widths)]
    return _histogram_payload(
        source_format="counts",
        starts=starts,
        ends=ends,
        centers=centers,
        widths=widths,
        counts=counts,
        parameters={"binning": "input_counts"},
    )


def _build_events_histogram(
    headers: Sequence[str],
    rows: Sequence[Mapping[str, str]],
    parameters: Mapping[str, Any],
) -> dict[str, Any]:
    _require_columns(headers, ("event_time_us",))
    event_times = [
        _parse_decimal(row.get("event_time_us", ""), row_number=index + 2, column="event_time_us")
        for index, row in enumerate(rows)
    ]
    _ensure_nonnegative_decimals(event_times, column="event_time_us")
    bin_width = _event_bin_width(parameters)
    max_time = max(event_times)
    max_bin_index = int(max_time // bin_width)
    counts = [0 for _ in range(max_bin_index + 1)]
    for event_time in event_times:
        counts[int(event_time // bin_width)] += 1

    starts = [bin_width * index for index in range(len(counts))]
    ends = [start + bin_width for start in starts]
    centers = [start + (bin_width / Decimal("2")) for start in starts]
    return _histogram_payload(
        source_format="events",
        starts=starts,
        ends=ends,
        centers=centers,
        widths=[bin_width for _ in counts],
        counts=counts,
        parameters={"binning": "fixed_width", "bin_width_us": _decimal_json(bin_width)},
    )


def _histogram_payload(
    *,
    source_format: str,
    starts: Sequence[Decimal],
    ends: Sequence[Decimal],
    centers: Sequence[Decimal],
    widths: Sequence[Decimal],
    counts: Sequence[int],
    parameters: Mapping[str, Any],
) -> dict[str, Any]:
    uniform_width = widths[0] if all(width == widths[0] for width in widths) else None
    total_counts = sum(counts)
    return {
        "schema_version": HISTOGRAM_SCHEMA_VERSION,
        "histogram_type": LIFETIME_HISTOGRAM_CHART_TYPE,
        "source_format": source_format,
        "time_unit": "us",
        "bin_count": len(counts),
        "total_counts": total_counts,
        "bin_width_us": None if uniform_width is None else _decimal_json(uniform_width),
        "bin_starts_us": [_decimal_json(value) for value in starts],
        "bin_ends_us": [_decimal_json(value) for value in ends],
        "bin_centers_us": [_decimal_json(value) for value in centers],
        "bin_widths_us": [_decimal_json(value) for value in widths],
        "counts": list(counts),
        "parameters": dict(parameters),
    }


def _require_columns(headers: Sequence[str], required: Sequence[str]) -> None:
    missing = [column for column in required if column not in headers]
    if missing:
        raise LifetimeHistogramError(
            "HISTOGRAM_REQUIRED_COLUMNS_MISSING",
            "The cleaned dataset does not include supported histogram columns.",
            f"Missing required columns: {', '.join(missing)}.",
            metadata={"missing_columns": missing, "columns": list(headers)},
        )


def _counts_bin_widths(
    headers: Sequence[str],
    rows: Sequence[Mapping[str, str]],
    times: Sequence[Decimal],
) -> list[Decimal]:
    if "bin_width_us" in headers and any(row.get("bin_width_us", "").strip() for row in rows):
        widths = [
            _parse_decimal(row.get("bin_width_us", ""), row_number=index + 2, column="bin_width_us")
            for index, row in enumerate(rows)
        ]
        _ensure_positive_decimals(widths, column="bin_width_us")
        return widths

    if len(times) == 1:
        return [DEFAULT_EVENT_BIN_WIDTH_US]

    widths = [times[index + 1] - times[index] for index in range(len(times) - 1)]
    _ensure_positive_decimals(widths, column="time_us interval")
    widths.append(widths[-1])
    return widths


def _event_bin_width(parameters: Mapping[str, Any]) -> Decimal:
    candidate = parameters.get("histogram_bin_width_us", parameters.get("bin_width_us", DEFAULT_EVENT_BIN_WIDTH_US))
    width = _parse_decimal(candidate, row_number=None, column="histogram_bin_width_us")
    if width <= 0:
        raise LifetimeHistogramError(
            "HISTOGRAM_INVALID_PARAMETER",
            "Histogram bin width must be greater than zero.",
            f"Invalid histogram bin width: {candidate!r}.",
            metadata={"parameter": "histogram_bin_width_us", "actual": candidate},
        )
    return width


def _parse_decimal(value: Any, *, row_number: int | None, column: str) -> Decimal:
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise LifetimeHistogramError(
            "HISTOGRAM_NUMERIC_PARSE_FAILED",
            "The cleaned dataset contains a value that cannot be used for histogram generation.",
            f"Could not parse {column} value {value!r}.",
            metadata={"row_number": row_number, "column": column, "actual": value},
        ) from exc
    if not parsed.is_finite():
        raise LifetimeHistogramError(
            "HISTOGRAM_NUMERIC_PARSE_FAILED",
            "The cleaned dataset contains a non-finite histogram value.",
            f"Non-finite {column} value: {value!r}.",
            metadata={"row_number": row_number, "column": column, "actual": value},
        )
    return parsed


def _parse_count(value: Any, *, row_number: int) -> int:
    try:
        count = int(str(value).strip())
    except ValueError as exc:
        raise LifetimeHistogramError(
            "HISTOGRAM_NUMERIC_PARSE_FAILED",
            "The cleaned dataset contains a count value that cannot be used for histogram generation.",
            f"Could not parse count value {value!r}.",
            metadata={"row_number": row_number, "column": "count", "actual": value},
        ) from exc
    if count < 0:
        raise LifetimeHistogramError(
            "HISTOGRAM_INVALID_VALUE",
            "Histogram counts must be nonnegative.",
            f"Negative count at row {row_number}: {count}.",
            metadata={"row_number": row_number, "column": "count", "actual": count},
        )
    return count


def _ensure_nonnegative_decimals(values: Sequence[Decimal], *, column: str) -> None:
    for value in values:
        if value < 0:
            raise LifetimeHistogramError(
                "HISTOGRAM_INVALID_VALUE",
                "Histogram time values must be nonnegative.",
                f"Negative {column} value: {_format_decimal(value)}.",
                metadata={"column": column, "actual": _decimal_json(value)},
            )


def _ensure_positive_decimals(values: Sequence[Decimal], *, column: str) -> None:
    for value in values:
        if value <= 0:
            raise LifetimeHistogramError(
                "HISTOGRAM_INVALID_VALUE",
                "Histogram bin widths must be positive.",
                f"Nonpositive {column} value: {_format_decimal(value)}.",
                metadata={"column": column, "actual": _decimal_json(value)},
            )


def _ensure_positive_bin_order(times: Sequence[Decimal]) -> None:
    for index in range(len(times) - 1):
        if times[index + 1] <= times[index]:
            raise LifetimeHistogramError(
                "HISTOGRAM_NON_MONOTONIC_BINS",
                "Histogram bins must be ordered by increasing time.",
                f"Row {index + 3} time_us is not greater than row {index + 2}.",
                metadata={"row_number": index + 3, "column": "time_us"},
            )


def _coerce_chart_count(value: Any, index: int) -> int:
    if not isinstance(value, int) or value < 0:
        raise LifetimeHistogramError(
            "HISTOGRAM_CHART_INVALID",
            "Histogram chart counts must be nonnegative integers.",
            f"Invalid chart count at index {index}: {value!r}.",
            metadata={"index": index, "actual": value},
        )
    return value


def _chart_ticks(values: Sequence[Any]) -> list[tuple[int, Any]]:
    if len(values) <= 1:
        return [(0, values[0])]
    midpoint = len(values) // 2
    return [(0, values[0]), (midpoint, values[midpoint]), (len(values) - 1, values[-1])]


def _count_ticks(max_count: int) -> list[int]:
    if max_count <= 4:
        return list(range(0, max_count + 1))
    midpoint = max_count // 2
    return [0, midpoint, max_count]


def _format_axis_label(value: Any) -> str:
    try:
        return _format_decimal(Decimal(str(value)))
    except InvalidOperation:
        return str(value)


def _decimal_json(value: Decimal) -> int | float:
    if value == value.to_integral_value():
        return int(value)
    return float(_format_decimal(value))


def _format_decimal(value: Decimal) -> str:
    normalized = value.normalize()
    if normalized == 0:
        return "0"
    formatted = format(normalized, "f")
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted


def _fmt_svg_number(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")
