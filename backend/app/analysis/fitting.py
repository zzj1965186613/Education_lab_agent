"""Deterministic exponential fitting for muon lifetime histograms."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence


EXPONENTIAL_FIT_SCHEMA_VERSION = "lifetime_exponential_fit.v1"
EXPONENTIAL_FIT_ENGINE_VERSION = "standard_library_log_linear_grid.v1"
DEFAULT_MINIMUM_FIT_BINS = 10
DEFAULT_MINIMUM_TOTAL_COUNTS = 50.0
DEFAULT_MAX_REDUCED_CHI_SQUARE = 5.0
CONFIDENCE_95_Z = 1.96


class LifetimeFitError(ValueError):
    """Raised when histogram data cannot produce an authoritative fit."""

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
class _FitData:
    times_us: tuple[float, ...]
    counts: tuple[float, ...]
    source_format: str | None
    total_counts: float


@dataclass(frozen=True)
class _FitCandidate:
    amplitude: float
    lifetime: float
    background: float
    chi_square: float
    fitted_counts: tuple[float, ...]
    residuals: tuple[float, ...]
    normalized_residuals: tuple[float, ...]


def build_lifetime_exponential_fit(
    histogram: Mapping[str, Any],
    *,
    parameters: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Fit an exponential decay model to deterministic histogram data.

    The implementation intentionally uses only the Python standard library so
    TASK-306 validation can run in the current no-install backend environment.
    The result schema is isolated from the solver so a SciPy curve_fit backend
    can replace the numerical core later without changing persisted payloads.
    """

    params = dict(parameters or {})
    fit_data = _fit_data_from_histogram(histogram)
    fit_data = _apply_fit_range(fit_data, params)
    background_enabled = _background_enabled(params)
    parameter_count = 3 if background_enabled else 2
    minimum_fit_bins = _positive_int_parameter(
        params,
        "minimum_fit_bins",
        DEFAULT_MINIMUM_FIT_BINS,
    )
    minimum_total_counts = _positive_float_parameter(
        params,
        "minimum_total_counts",
        DEFAULT_MINIMUM_TOTAL_COUNTS,
    )
    max_reduced_chi_square = _positive_float_parameter(
        params,
        "max_reduced_chi_square",
        DEFAULT_MAX_REDUCED_CHI_SQUARE,
    )

    _validate_fit_data(
        fit_data,
        minimum_fit_bins=minimum_fit_bins,
        minimum_total_counts=minimum_total_counts,
        parameter_count=parameter_count,
    )

    candidate = (
        _fit_with_background(fit_data)
        if background_enabled
        else _fit_without_background(fit_data)
    )
    degrees_of_freedom = len(fit_data.counts) - parameter_count
    reduced_chi_square = candidate.chi_square / degrees_of_freedom
    if reduced_chi_square > max_reduced_chi_square:
        raise LifetimeFitError(
            "POOR_FIT_QUALITY",
            "The exponential fit quality is too poor to publish.",
            (
                "Reduced chi-square "
                f"{_format_float(reduced_chi_square)} exceeds "
                f"{_format_float(max_reduced_chi_square)}."
            ),
            metadata={
                "reduced_chi_square": _json_float(reduced_chi_square),
                "max_reduced_chi_square": _json_float(max_reduced_chi_square),
                "degrees_of_freedom": degrees_of_freedom,
            },
        )

    covariance_matrix = _covariance_matrix(
        fit_data,
        candidate,
        background_enabled=background_enabled,
    )
    standard_errors = _standard_errors(covariance_matrix)
    lifetime_interval = [
        _json_float(candidate.lifetime - (CONFIDENCE_95_Z * standard_errors[1])),
        _json_float(candidate.lifetime + (CONFIDENCE_95_Z * standard_errors[1])),
    ]
    diagnostic_codes = ["OK"]

    fit = {
        "schema_version": EXPONENTIAL_FIT_SCHEMA_VERSION,
        "fit_engine_version": EXPONENTIAL_FIT_ENGINE_VERSION,
        "model": (
            "exponential_decay_with_background"
            if background_enabled
            else "exponential_decay"
        ),
        "background_enabled": background_enabled,
        "parameter_order": (
            ["amplitude", "lifetime", "background"]
            if background_enabled
            else ["amplitude", "lifetime"]
        ),
        "fit_range": {
            "min": _json_float(min(fit_data.times_us)),
            "max": _json_float(max(fit_data.times_us)),
            "unit": "microsecond",
        },
        "bin_count": len(fit_data.counts),
        "total_counts": _json_float(fit_data.total_counts),
        "amplitude": {
            "value": _json_float(candidate.amplitude),
            "standard_error": _json_float(standard_errors[0]),
            "unit": "counts",
        },
        "lifetime": {
            "value": _json_float(candidate.lifetime),
            "standard_error": _json_float(standard_errors[1]),
            "confidence_interval": lifetime_interval,
            "confidence_interval_95": lifetime_interval,
            "unit": "microsecond",
        },
        "background": {
            "value": _json_float(candidate.background),
            "standard_error": _json_float(standard_errors[2]) if background_enabled else 0.0,
            "unit": "counts",
            "fixed": not background_enabled,
        },
        "covariance_matrix": _json_matrix(covariance_matrix),
    }
    fit_quality = {
        "chi_square": _json_float(candidate.chi_square),
        "reduced_chi_square": _json_float(reduced_chi_square),
        "degrees_of_freedom": degrees_of_freedom,
        "diagnostic_codes": diagnostic_codes,
        "fit_quality_label": "good" if reduced_chi_square <= 2.5 else "warning",
    }

    return {
        "fit": fit,
        "fit_quality": fit_quality,
        "residuals": [_json_float(value) for value in candidate.residuals],
        "normalized_residuals": [
            _json_float(value) for value in candidate.normalized_residuals
        ],
        "fitted_counts": [_json_float(value) for value in candidate.fitted_counts],
        "diagnostic_codes": diagnostic_codes,
    }


def _fit_data_from_histogram(histogram: Mapping[str, Any]) -> _FitData:
    counts_raw = histogram.get("counts")
    times_raw = histogram.get("bin_starts_us")
    if not isinstance(times_raw, list) or not times_raw:
        times_raw = histogram.get("bin_centers_us")

    if not isinstance(counts_raw, list) or not isinstance(times_raw, list):
        raise LifetimeFitError(
            "FIT_INPUT_INVALID",
            "Histogram data is incomplete for exponential fitting.",
            "histogram.counts and histogram.bin_starts_us or bin_centers_us must be lists.",
        )
    if len(counts_raw) != len(times_raw):
        raise LifetimeFitError(
            "FIT_INPUT_INVALID",
            "Histogram data is incomplete for exponential fitting.",
            "Histogram time and count arrays must have the same length.",
            metadata={"time_count": len(times_raw), "count_count": len(counts_raw)},
        )

    times = tuple(
        _coerce_finite_float(value, field_name="time_us", index=index)
        for index, value in enumerate(times_raw)
    )
    counts = tuple(
        _coerce_finite_float(value, field_name="count", index=index)
        for index, value in enumerate(counts_raw)
    )
    source_format = histogram.get("source_format")
    return _FitData(
        times_us=times,
        counts=counts,
        source_format=None if source_format is None else str(source_format),
        total_counts=sum(counts),
    )


def _apply_fit_range(fit_data: _FitData, parameters: Mapping[str, Any]) -> _FitData:
    min_time = _optional_float_parameter(parameters, "fit_min_time_us")
    max_time = _optional_float_parameter(parameters, "fit_max_time_us")
    if min_time is None and max_time is None:
        return fit_data
    if min_time is not None and max_time is not None and min_time > max_time:
        raise LifetimeFitError(
            "FIT_RANGE_INVALID",
            "The requested fit range is invalid.",
            "fit_min_time_us must be less than or equal to fit_max_time_us.",
            metadata={"fit_min_time_us": min_time, "fit_max_time_us": max_time},
        )

    selected_times: list[float] = []
    selected_counts: list[float] = []
    for time_us, count in zip(fit_data.times_us, fit_data.counts):
        if min_time is not None and time_us < min_time:
            continue
        if max_time is not None and time_us > max_time:
            continue
        selected_times.append(time_us)
        selected_counts.append(count)

    return _FitData(
        times_us=tuple(selected_times),
        counts=tuple(selected_counts),
        source_format=fit_data.source_format,
        total_counts=sum(selected_counts),
    )


def _validate_fit_data(
    fit_data: _FitData,
    *,
    minimum_fit_bins: int,
    minimum_total_counts: float,
    parameter_count: int,
) -> None:
    if len(fit_data.counts) < minimum_fit_bins:
        raise LifetimeFitError(
            "INSUFFICIENT_BINS",
            "Dataset has too few populated bins for reliable fitting.",
            (
                f"Expected at least {minimum_fit_bins} bins; "
                f"got {len(fit_data.counts)}."
            ),
            metadata={
                "minimum_fit_bins": minimum_fit_bins,
                "actual_bins": len(fit_data.counts),
                "source_format": fit_data.source_format,
            },
        )

    degrees_of_freedom = len(fit_data.counts) - parameter_count
    if degrees_of_freedom < 1:
        raise LifetimeFitError(
            "INSUFFICIENT_BINS",
            "Dataset has too few populated bins for reliable fitting.",
            (
                f"Expected more bins than fitted parameters; got "
                f"{len(fit_data.counts)} bins and {parameter_count} parameters."
            ),
            metadata={
                "actual_bins": len(fit_data.counts),
                "parameter_count": parameter_count,
            },
        )

    if fit_data.total_counts < minimum_total_counts:
        raise LifetimeFitError(
            "LOW_TOTAL_COUNTS",
            "Dataset has too few total counts for reliable exponential fitting.",
            (
                f"Expected at least {_format_float(minimum_total_counts)} total counts; "
                f"got {_format_float(fit_data.total_counts)}."
            ),
            metadata={
                "minimum_total_counts": _json_float(minimum_total_counts),
                "actual_total_counts": _json_float(fit_data.total_counts),
            },
        )

    for index, count in enumerate(fit_data.counts):
        if count <= 0:
            raise LifetimeFitError(
                "FIT_NONPOSITIVE_COUNTS",
                "Exponential fitting requires positive counts in every fitted bin.",
                f"Nonpositive count at fitted bin index {index}: {_format_float(count)}.",
                metadata={"index": index, "actual": _json_float(count)},
            )

    for index in range(len(fit_data.times_us) - 1):
        if fit_data.times_us[index + 1] <= fit_data.times_us[index]:
            raise LifetimeFitError(
                "FIT_NON_MONOTONIC_TIME",
                "Fitted histogram bins must be ordered by increasing time.",
                f"Time at index {index + 1} is not greater than index {index}.",
                metadata={"index": index + 1},
            )


def _fit_without_background(fit_data: _FitData) -> _FitCandidate:
    candidate = _candidate_for_background(fit_data, 0.0)
    if candidate is None:
        raise LifetimeFitError(
            "FIT_DID_NOT_CONVERGE",
            "The exponential fit did not converge.",
            "The log-linear decay fit could not produce positive amplitude and lifetime.",
        )
    return candidate


def _fit_with_background(fit_data: _FitData) -> _FitCandidate:
    minimum_count = min(fit_data.counts)
    upper_bound = minimum_count - max(1.0e-9, minimum_count * 1.0e-9)
    if upper_bound <= 0:
        raise LifetimeFitError(
            "FIT_NONPOSITIVE_COUNTS",
            "Exponential fitting requires positive counts in every fitted bin.",
            "The minimum count does not permit a nonnegative background estimate.",
            metadata={"minimum_count": _json_float(minimum_count)},
        )

    grid_size = 120
    grid_candidates: list[tuple[float, _FitCandidate]] = []
    for index in range(grid_size + 1):
        background = upper_bound * index / grid_size
        candidate = _candidate_for_background(fit_data, background)
        if candidate is not None:
            grid_candidates.append((background, candidate))

    if not grid_candidates:
        raise LifetimeFitError(
            "FIT_DID_NOT_CONVERGE",
            "The exponential fit did not converge.",
            "No valid background candidate produced a decaying exponential fit.",
        )

    best_index = min(
        range(len(grid_candidates)),
        key=lambda index: grid_candidates[index][1].chi_square,
    )
    best_background, best_candidate = grid_candidates[best_index]
    if best_index == 0:
        lower = 0.0
        upper = grid_candidates[min(1, len(grid_candidates) - 1)][0]
    elif best_index == len(grid_candidates) - 1:
        lower = grid_candidates[best_index - 1][0]
        upper = upper_bound
    else:
        lower = grid_candidates[best_index - 1][0]
        upper = grid_candidates[best_index + 1][0]

    golden_ratio = (math.sqrt(5.0) - 1.0) / 2.0
    left = upper - golden_ratio * (upper - lower)
    right = lower + golden_ratio * (upper - lower)
    left_candidate = _candidate_for_background(fit_data, left)
    right_candidate = _candidate_for_background(fit_data, right)

    for _ in range(80):
        left_chi = math.inf if left_candidate is None else left_candidate.chi_square
        right_chi = math.inf if right_candidate is None else right_candidate.chi_square
        if left_chi <= right_chi:
            upper = right
            right = left
            right_candidate = left_candidate
            left = upper - golden_ratio * (upper - lower)
            left_candidate = _candidate_for_background(fit_data, left)
        else:
            lower = left
            left = right
            left_candidate = right_candidate
            right = lower + golden_ratio * (upper - lower)
            right_candidate = _candidate_for_background(fit_data, right)

    for candidate in (left_candidate, right_candidate):
        if candidate is not None and candidate.chi_square < best_candidate.chi_square:
            best_candidate = candidate
            best_background = candidate.background

    final_candidate = _candidate_for_background(fit_data, best_background)
    if final_candidate is None:
        return best_candidate
    return final_candidate


def _candidate_for_background(fit_data: _FitData, background: float) -> _FitCandidate | None:
    adjusted_counts = [count - background for count in fit_data.counts]
    if any(value <= 0 for value in adjusted_counts):
        return None

    log_counts = [math.log(value) for value in adjusted_counts]
    weights = [
        (adjusted * adjusted) / max(count, 1.0)
        for adjusted, count in zip(adjusted_counts, fit_data.counts)
    ]
    regression = _weighted_linear_regression(fit_data.times_us, log_counts, weights)
    if regression is None:
        return None

    intercept, slope = regression
    if slope >= -1.0e-12:
        return None

    amplitude = math.exp(intercept)
    lifetime = -1.0 / slope
    if not all(math.isfinite(value) and value > 0 for value in (amplitude, lifetime)):
        return None

    fitted_counts = tuple(
        amplitude * math.exp(-time_us / lifetime) + background
        for time_us in fit_data.times_us
    )
    if not all(math.isfinite(value) and value > 0 for value in fitted_counts):
        return None

    residuals = tuple(
        observed - fitted
        for observed, fitted in zip(fit_data.counts, fitted_counts)
    )
    normalized_residuals = tuple(
        residual / math.sqrt(max(observed, 1.0))
        for observed, residual in zip(fit_data.counts, residuals)
    )
    chi_square = sum(value * value for value in normalized_residuals)
    if not math.isfinite(chi_square):
        return None

    return _FitCandidate(
        amplitude=amplitude,
        lifetime=lifetime,
        background=background,
        chi_square=chi_square,
        fitted_counts=fitted_counts,
        residuals=residuals,
        normalized_residuals=normalized_residuals,
    )


def _weighted_linear_regression(
    x_values: Sequence[float],
    y_values: Sequence[float],
    weights: Sequence[float],
) -> tuple[float, float] | None:
    sum_weight = sum(weights)
    sum_x = sum(weight * x for weight, x in zip(weights, x_values))
    sum_y = sum(weight * y for weight, y in zip(weights, y_values))
    sum_xx = sum(weight * x * x for weight, x in zip(weights, x_values))
    sum_xy = sum(
        weight * x * y
        for weight, x, y in zip(weights, x_values, y_values)
    )
    denominator = (sum_weight * sum_xx) - (sum_x * sum_x)
    if abs(denominator) < 1.0e-12:
        return None
    slope = ((sum_weight * sum_xy) - (sum_x * sum_y)) / denominator
    intercept = (sum_y - (slope * sum_x)) / sum_weight
    if not math.isfinite(intercept) or not math.isfinite(slope):
        return None
    return intercept, slope


def _covariance_matrix(
    fit_data: _FitData,
    candidate: _FitCandidate,
    *,
    background_enabled: bool,
) -> list[list[float]]:
    parameter_count = 3 if background_enabled else 2
    normal_matrix = [[0.0 for _ in range(parameter_count)] for _ in range(parameter_count)]
    for time_us, observed in zip(fit_data.times_us, fit_data.counts):
        exponential = math.exp(-time_us / candidate.lifetime)
        row = [
            exponential,
            candidate.amplitude * exponential * time_us / (candidate.lifetime * candidate.lifetime),
        ]
        if background_enabled:
            row.append(1.0)
        weight = 1.0 / max(observed, 1.0)
        for left in range(parameter_count):
            for right in range(parameter_count):
                normal_matrix[left][right] += row[left] * weight * row[right]

    try:
        covariance = _invert_matrix(normal_matrix)
    except ValueError as exc:
        raise LifetimeFitError(
            "COVARIANCE_UNAVAILABLE",
            "Fit uncertainty could not be estimated for this dataset.",
            str(exc),
        ) from exc

    if not all(
        math.isfinite(value)
        for row in covariance
        for value in row
    ):
        raise LifetimeFitError(
            "COVARIANCE_UNAVAILABLE",
            "Fit uncertainty could not be estimated for this dataset.",
            "Covariance matrix contains a non-finite value.",
        )
    return covariance


def _standard_errors(covariance_matrix: Sequence[Sequence[float]]) -> tuple[float, float, float]:
    diagonal = [row[index] for index, row in enumerate(covariance_matrix)]
    if any(value < 0 or not math.isfinite(value) for value in diagonal):
        raise LifetimeFitError(
            "COVARIANCE_UNAVAILABLE",
            "Fit uncertainty could not be estimated for this dataset.",
            "Covariance matrix diagonal must be finite and nonnegative.",
        )
    errors = [math.sqrt(value) for value in diagonal]
    if len(errors) == 2:
        errors.append(0.0)
    return (errors[0], errors[1], errors[2])


def _invert_matrix(matrix: Sequence[Sequence[float]]) -> list[list[float]]:
    size = len(matrix)
    augmented = [
        list(row) + [1.0 if index == identity else 0.0 for identity in range(size)]
        for index, row in enumerate(matrix)
    ]

    for column in range(size):
        pivot_row = max(range(column, size), key=lambda row: abs(augmented[row][column]))
        pivot_value = augmented[pivot_row][column]
        if abs(pivot_value) < 1.0e-12:
            raise ValueError("Fit covariance matrix is singular.")
        if pivot_row != column:
            augmented[column], augmented[pivot_row] = augmented[pivot_row], augmented[column]

        pivot_value = augmented[column][column]
        for index in range(size * 2):
            augmented[column][index] /= pivot_value

        for row in range(size):
            if row == column:
                continue
            factor = augmented[row][column]
            for index in range(size * 2):
                augmented[row][index] -= factor * augmented[column][index]

    return [row[size:] for row in augmented]


def _background_enabled(parameters: Mapping[str, Any]) -> bool:
    if "background_enabled" in parameters:
        return _coerce_bool(parameters["background_enabled"], field_name="background_enabled")
    if "fit_background" in parameters:
        return _coerce_bool(parameters["fit_background"], field_name="fit_background")
    return True


def _coerce_bool(value: Any, *, field_name: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes", "y"}:
            return True
        if normalized in {"false", "0", "no", "n"}:
            return False
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    raise LifetimeFitError(
        "FIT_PARAMETER_INVALID",
        "An exponential fit parameter is invalid.",
        f"{field_name} must be a boolean value.",
        metadata={"parameter": field_name, "actual": value},
    )


def _positive_int_parameter(
    parameters: Mapping[str, Any],
    name: str,
    default: int,
) -> int:
    raw_value = parameters.get(name, default)
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as exc:
        raise LifetimeFitError(
            "FIT_PARAMETER_INVALID",
            "An exponential fit parameter is invalid.",
            f"{name} must be a positive integer.",
            metadata={"parameter": name, "actual": raw_value},
        ) from exc
    if value <= 0:
        raise LifetimeFitError(
            "FIT_PARAMETER_INVALID",
            "An exponential fit parameter is invalid.",
            f"{name} must be a positive integer.",
            metadata={"parameter": name, "actual": raw_value},
        )
    return value


def _positive_float_parameter(
    parameters: Mapping[str, Any],
    name: str,
    default: float,
) -> float:
    value = _coerce_finite_float(parameters.get(name, default), field_name=name, index=None)
    if value <= 0:
        raise LifetimeFitError(
            "FIT_PARAMETER_INVALID",
            "An exponential fit parameter is invalid.",
            f"{name} must be greater than zero.",
            metadata={"parameter": name, "actual": parameters.get(name, default)},
        )
    return value


def _optional_float_parameter(parameters: Mapping[str, Any], name: str) -> float | None:
    if name not in parameters or parameters[name] is None or parameters[name] == "":
        return None
    return _coerce_finite_float(parameters[name], field_name=name, index=None)


def _coerce_finite_float(value: Any, *, field_name: str, index: int | None) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise LifetimeFitError(
            "FIT_NUMERIC_PARSE_FAILED",
            "The histogram contains a value that cannot be used for fitting.",
            f"Could not parse {field_name} value {value!r}.",
            metadata={"field": field_name, "index": index, "actual": value},
        ) from exc
    if not math.isfinite(parsed):
        raise LifetimeFitError(
            "FIT_NUMERIC_PARSE_FAILED",
            "The histogram contains a non-finite value that cannot be used for fitting.",
            f"Non-finite {field_name} value: {value!r}.",
            metadata={"field": field_name, "index": index, "actual": value},
        )
    return parsed


def _json_matrix(matrix: Sequence[Sequence[float]]) -> list[list[float]]:
    return [[_json_float(value) for value in row] for row in matrix]


def _json_float(value: float) -> float:
    rounded = float(f"{value:.12g}")
    if rounded == 0:
        return 0.0
    return rounded


def _format_float(value: float) -> str:
    return f"{_json_float(value):g}"
