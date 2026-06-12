# Sample CSV Fixtures

This directory contains small, readable CSV fixtures for TASK-106. They are documentation fixtures for future deterministic analysis tests. No SciPy analysis has been run against these files yet.

Authoritative fixture and tolerance rules are defined in [../docs/11_SAMPLE_DATA_AND_FIT_BASELINE.md](../docs/11_SAMPLE_DATA_AND_FIT_BASELINE.md).

| File | Format | Expected state | Purpose |
| --- | --- | --- | --- |
| `valid_muon_lifetime_counts.csv` | Counts | Valid | Primary future fitting baseline with manually designed exponential decay shape. |
| `valid_muon_lifetime_events.csv` | Events | Valid | Event-time input for deterministic histogram generation. |
| `boundary_time_ns_counts.csv` | Counts with nanosecond units | Valid after unit conversion | Boundary fixture for `time_ns` to `time_us` mapping. |
| `invalid_missing_required_column.csv` | Invalid | Validation failure | Missing recognized time column. |
| `invalid_malformed_rows.csv` | Invalid | Validation failure | Contains malformed and invalid numeric cells. |
| `sparse_or_poor_fit.csv` | Counts | Validation may pass; fitting should fail or warn | Sparse, non-monotonic data for poor-fit diagnostics. |

Usage notes:

- Keep fixtures small and manually inspectable.
- Do not treat the fit targets as SciPy-validated values until the future Analysis Service runs them.
- Event-format data must be binned before fitting.
- Invalid fixtures should not start analysis jobs.
- Paths should be referenced as project-relative paths such as `samples/valid_muon_lifetime_counts.csv`.
