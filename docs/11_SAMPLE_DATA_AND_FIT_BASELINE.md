# Educational Lab Agent - Sample Data and Fit Baseline

## 1. Document Purpose

This document defines the MVP CSV sample data conventions, fixture set, expected fitting output fields, and numeric tolerance policy for the future deterministic muon lifetime analysis module.

This is a documentation and sample-data baseline only. No SciPy fitting has been run for TASK-106. Any numerical values in this document are manually designed future acceptance targets, not already validated SciPy results.

Related documents:

- [01_PRD.md](01_PRD.md) defines the product requirement for repeatable CSV analysis.
- [02_TECH_SPEC.md](02_TECH_SPEC.md) defines the Analysis Service and SciPy-only computation boundary.
- [07_QUALITY_GATES.md](07_QUALITY_GATES.md) defines deterministic analysis quality gates.
- [08_TEST_STRATEGY.md](08_TEST_STRATEGY.md) defines future fixture-based test strategy.
- [10_API_CONTRACTS.md](10_API_CONTRACTS.md) defines CSV upload and analysis job API behavior.

## 2. Sample Data Location

TASK-106 sample files live under `samples/`.

The directory is intentionally separate from `tests/` because no test runner or implementation exists yet. Future implementation tasks may copy or reference these files from automated tests after the backend test framework is introduced.

## 3. CSV Format Conventions

### 3.1 Supported MVP Formats

MVP supports two conceptual CSV formats.

Counts format:

- Represents binned lifetime data.
- Required columns: `time_us`, `count`.
- `time_us` is the bin center in microseconds.
- `count` is the number of events in that bin.
- Counts format can be fitted directly after validation and optional unit normalization.

Events format:

- Represents individual event timestamps.
- Required column: `event_time_us`.
- Optional columns: `event_id`, `detector_id`, `channel`, `source`.
- Events format must be deterministically binned into counts before fitting.
- Event binning is allowed preprocessing before the SciPy fitting call.

### 3.2 Required and Optional Columns

Required columns by format:

| Format | Required columns | Notes |
| --- | --- | --- |
| Counts | `time_us`, `count` | Canonical MVP fitting input. |
| Events | `event_time_us` | Canonical event timestamp input. |

Optional columns:

| Column | Format | Purpose |
| --- | --- | --- |
| `count_uncertainty` | Counts | Optional externally provided count uncertainty. If absent, future service may derive Poisson weights from counts. |
| `bin_width_us` | Counts | Optional uniform bin width metadata when each row is a bin center. |
| `event_id` | Events | Stable event sequence or detector event ID. |
| `detector_id` | Events | Optional detector identifier. |
| `channel` | Events | Optional acquisition channel identifier. |
| `notes` | Either | User note. Not used in numerical computation. |

### 3.3 Unit Conventions

Canonical time unit is microseconds, represented by the suffix `_us`.

Accepted time column names for future mapping:

- `time_us`
- `event_time_us`
- `time_ns`
- `event_time_ns`
- `time_ms`
- `event_time_ms`

Unit conversion rules:

- `ns` to `us`: divide by 1000.
- `ms` to `us`: multiply by 1000.
- Columns without a unit suffix are ambiguous and must be rejected unless the user explicitly maps the unit.
- Mixed time units in one file are invalid for MVP.

### 3.4 Encoding, Delimiter, Size, and Row Constraints

MVP upload constraints:

| Constraint | MVP rule |
| --- | --- |
| Encoding | UTF-8 without BOM for accepted sample fixtures. UTF-8 BOM may be handled later with a warning, but is not part of these fixtures. |
| Delimiter | Comma is required for TASK-106 fixtures. Other delimiters may be detected later only if explicitly implemented. |
| File extension | `.csv`. |
| API upload size | 25 MB maximum from [10_API_CONTRACTS.md](10_API_CONTRACTS.md). |
| Fixture size | Small and readable; target under 2 KB each. |
| Header row | Required. |
| Counts rows for fitting | Recommended at least 10 populated bins. |
| Event rows for fitting | Recommended at least 30 events for the small MVP fixture, with higher counts required for production-quality fitting. |
| Maximum MVP analysis rows | 100,000 rows unless a later performance task changes the limit. |

If row count and file size conflict, both limits apply. The implementation should reject whichever limit is exceeded first and return a user-readable diagnostic.

## 4. Column Mapping Rules

Column mapping must be deterministic and explainable.

Preferred automatic mapping:

1. Exact canonical names: `time_us`, `event_time_us`, `count`.
2. Explicit unit aliases: `time_ns`, `event_time_ns`, `time_ms`, `event_time_ms`.
3. Common count aliases: `counts`, `n`, `events`.
4. User-provided mapping hints from the upload metadata.

Ambiguity rules:

- If both counts and events format appear valid, prefer counts format only when `count` or a count alias exists.
- If multiple possible time columns exist, require explicit user mapping.
- If no recognized time column exists, return `MISSING_REQUIRED_COLUMN`.
- If counts format lacks a count column, return `MISSING_REQUIRED_COLUMN`.
- If a required numeric column contains malformed values, return `MALFORMED_NUMERIC_VALUE`.

## 5. Sample Dataset Purposes

| File | Purpose | Expected validation state | Expected analysis state |
| --- | --- | --- | --- |
| `samples/valid_muon_lifetime_counts.csv` | Clean binned counts data with a designed exponential decay shape. | Pass. | Future primary fitting baseline. |
| `samples/valid_muon_lifetime_events.csv` | Individual event-time data for deterministic histogram creation. | Pass. | Future histogram baseline; fit may use low-statistics warning. |
| `samples/boundary_time_ns_counts.csv` | Valid counts data using nanosecond time units for unit conversion. | Pass after unit normalization. | Boundary validation fixture, not primary fit baseline. |
| `samples/invalid_missing_required_column.csv` | Missing recognized time column. | Fail. | No analysis job should run. |
| `samples/invalid_malformed_rows.csv` | Contains malformed and invalid numeric cells. | Fail. | No analysis job should run. |
| `samples/sparse_or_poor_fit.csv` | Structurally valid but too sparse and non-monotonic for reliable fitting. | Pass with warning or pass validation. | Analysis should fail gracefully or return poor-fit diagnostics without authoritative fit values. |

## 6. Fitting Model Specification

The future Analysis Service should support two MVP exponential models.

Without background:

```text
N(t) = A * exp(-t / tau)
```

With constant background:

```text
N(t) = A * exp(-t / tau) + B
```

Parameters:

| Parameter | Meaning | Unit |
| --- | --- | --- |
| `A` | Decay amplitude at `t = 0` before background. | counts |
| `tau` | Muon lifetime estimate. | microseconds |
| `B` | Constant background count per bin. | counts |

Default future baseline:

- Primary model for `valid_muon_lifetime_counts.csv`: constant background enabled.
- Manually designed target parameters: `A = 1200`, `tau = 2.2 us`, `B = 8`.
- These are design targets only. Future implementation must validate or revise them with SciPy before hard assertions are finalized.

Degrees of freedom:

- Without background: `dof = number_of_bins - 2`.
- With background: `dof = number_of_bins - 3`.
- Reduced chi-square means `chi_square / dof`.

## 7. Allowed Pre-SciPy Processing

The SciPy-backed Analysis Service is the only authoritative computation source for published numerical results.

Allowed before SciPy:

- CSV loading.
- Header normalization.
- Unit conversion into microseconds.
- Counts-format validation.
- Events-format binning into deterministic histogram bins.
- Removal or rejection of malformed rows according to the validation policy.
- Poisson weight preparation from counts when required by the SciPy fitting call.

TASK-303 implementation note: cleaned dataset artifact creation uses only the allowed preprocessing subset needed for canonical CSV storage. It writes counts fixtures as `time_us,count` and events fixtures as `event_time_us` plus supported optional event metadata, without performing histogramming, fitting, or published numerical analysis.

Not allowed outside the Analysis Service:

- Fitted parameter estimation.
- Covariance computation.
- Uncertainty estimation.
- Confidence interval computation.
- Chi-square or reduced chi-square computation.
- Residual computation.
- Fit-quality classification.
- Any agent, frontend, report, or PPT recalculation of CSV-derived numerical values.

If a value is not in `analysis_result_json`, it must be produced by a new deterministic analysis job.

## 8. Expected Analysis Output Fields

Future `analysis_result_json` for valid fitting should include these fields.

Histogram:

- `bin_edges_us`
- `bin_centers_us`
- `counts`
- `bin_width_us`
- `total_counts`
- `source_format`

Fit parameters:

- `amplitude.value`
- `amplitude.standard_error`
- `lifetime.value`
- `lifetime.standard_error`
- `background.value`
- `background.standard_error`

Covariance:

- `covariance_matrix`
- Matrix shape must match the fitted parameter count.

Uncertainty:

- Standard error for each fitted parameter.
- 95 percent confidence interval for `lifetime`.

Residuals:

- `residuals`
- `normalized_residuals`
- Length must match the number of fitted histogram bins.

Fit quality:

- `chi_square`
- `reduced_chi_square`
- `degrees_of_freedom`
- `diagnostic_codes`
- `fit_quality_label`

Diagnostic codes:

- `OK`
- `LOW_TOTAL_COUNTS`
- `INSUFFICIENT_BINS`
- `MALFORMED_NUMERIC_VALUE`
- `MISSING_REQUIRED_COLUMN`
- `INVALID_UNIT`
- `POOR_FIT_QUALITY`
- `FIT_DID_NOT_CONVERGE`
- `COVARIANCE_UNAVAILABLE`

## 9. Numeric Tolerance Policy

Tolerance checks must use explicit formulas.

Absolute tolerance:

```text
abs(expected - actual) <= absolute_tolerance
```

Relative tolerance:

```text
abs(expected - actual) / abs(expected) <= relative_tolerance
```

When both are supplied, future tests pass if either condition passes unless the test case states otherwise.

### 9.1 Primary Counts Fixture Targets

Targets for `valid_muon_lifetime_counts.csv` began as manually designed acceptance targets. TASK-306 now validates the primary fixture through the deterministic backend Analysis Service fit path; the measured values below remain inside the target tolerances.

| Field | Expected target | Tolerance | Notes |
| --- | --- | --- | --- |
| `row_count` | 21 | exact | Counts rows excluding header. |
| `histogram.total_counts` | 6022 | exact | Sum of the count column before any fit. |
| `histogram.counts` | Input `count` column | exact | Counts format should preserve bins. |
| `fit.lifetime.value` | 2.2 us | absolute 0.25 us or relative 12 percent | TASK-306 observed `2.19995902546`. |
| `fit.amplitude.value` | 1200 counts | relative 20 percent | TASK-306 observed `1199.68705438`. |
| `fit.background.value` | 8 counts | absolute 15 counts | TASK-306 observed `8.135584933`. |
| `fit.lifetime.standard_error` | positive and <= 0.35 us | upper-bound check | TASK-306 observed `0.0549943758152`. |
| `fit.lifetime.confidence_interval_95` | Contains `fit.lifetime.value` | structural check | TASK-306 observed `[2.09217004886, 2.30774800205]`. |
| `fit.covariance_matrix` | 3 by 3 for background model | exact shape | TASK-306 observed 3 by 3 covariance matrix. |
| `fit.residuals` | length 21 | exact length | TASK-306 observed 21 residuals. |
| `fit.reduced_chi_square` | <= 2.5 | upper-bound check | TASK-306 observed `0.00126340276414`. |
| `diagnostic_codes` | includes `OK` and no fatal code | exact inclusion/exclusion | TASK-306 observed `["OK"]`. |

### 9.2 Event Fixture Targets

Targets for `valid_muon_lifetime_events.csv`:

| Field | Expected target | Tolerance | Notes |
| --- | --- | --- | --- |
| `row_count` | 40 | exact | Event rows excluding header. |
| `source_format` | `events` | exact | Must be binned before fitting. |
| `histogram.total_counts` | 40 | exact | Event count after deterministic binning. |
| `histogram.bin_width_us` | 0.5 us default | exact if default binning is used | Future implementation may allow user override. |
| `diagnostic_codes` | may include `LOW_TOTAL_COUNTS` | exact allowed warning | Small fixture is for histogram path, not precision fitting. |

TASK-305 implementation note: histogram data is now produced deterministically from cleaned CSV artifacts. Counts-format datasets preserve the cleaned count values, and events-format datasets use fixed 0.5 us bins by default.

TASK-306 implementation note: exponential fit data is now persisted in `analysis_result_json` with covariance, standard errors, lifetime confidence interval, residuals, normalized residuals, fitted counts, chi-square metrics, and stable diagnostic codes. The current validation environment does not install SciPy, so the backend uses a deterministic standard-library fit engine (`standard_library_log_linear_grid.v1`) while preserving the documented result schema.

### 9.3 Boundary and Invalid Fixture Targets

| File | Expected diagnostic |
| --- | --- |
| `boundary_time_ns_counts.csv` | Pass validation after `time_ns` to `time_us` conversion. |
| `invalid_missing_required_column.csv` | `MISSING_REQUIRED_COLUMN`; no analysis job. |
| `invalid_malformed_rows.csv` | `MALFORMED_NUMERIC_VALUE`; no analysis job. |
| `sparse_or_poor_fit.csv` | Validation may pass, but analysis returns `INSUFFICIENT_BINS`, `LOW_TOTAL_COUNTS`, or `POOR_FIT_QUALITY`; no authoritative lifetime value. |

## 10. Validation Process for TASK-306 and Future Implementation

TASK-306 validation evidence from 2026-06-19:

- `python -m compileall backend/app` passed.
- `python -m unittest discover -s backend/tests` passed, 181 tests.

Before a future SciPy-backed replacement changes these targets:

1. Implement deterministic CSV parsing and analysis in the Analysis Service.
2. Run the primary counts fixture through the replacement fitting path.
3. Compare outputs with the manually designed targets and tolerance policy.
4. If replacement results are outside the current target range for defensible reasons, update this document and the fixture manifest in the same commit.
5. Record analysis service version, fit engine version, fit model, binning, and parameters in the expected result notes.

No agent, frontend component, report generator, or PPT generator may update expected numerical values.

## 11. Error Message Baseline

Future validation errors should identify the row, column, expected value, and actual value when safe.

Template:

```text
Invalid data at row {row_number}, column "{column_name}": {description}. Expected {expected}; got {actual}.
```

Examples:

- Missing required column: `Missing required column "time_us" or "event_time_us".`
- Malformed value: `Invalid data at row 3, column "count": non-numeric value. Expected integer count; got "abc".`
- Sparse fit: `Dataset has too few populated bins for reliable fitting. Expected at least 10 bins; got 5.`

## 12. Path and Platform Conventions

- Use project-relative paths such as `samples/valid_muon_lifetime_counts.csv`.
- Do not hardcode local absolute paths in docs, fixtures, or future tests.
- CSV fixtures use comma delimiters and LF line endings in Git.
- Future code should use path-safe APIs so Windows paths containing spaces remain valid.

## 13. TASK-106 Completion Checklist

- [x] CSV format conventions are defined.
- [x] Required and optional columns are defined for counts and events formats.
- [x] Unit conventions use microseconds as canonical output.
- [x] Encoding, delimiter, file-size, and row-count constraints are defined.
- [x] Column mapping rules are defined.
- [x] Valid, boundary, and invalid sample dataset purposes are defined.
- [x] Exponential decay fitting model with optional background is specified.
- [x] Expected analysis output fields are defined.
- [x] Numeric tolerance policy is defined.
- [x] The SciPy-only computation boundary is restated.
- [x] Sample CSV files and manifest are created under `samples/`.
