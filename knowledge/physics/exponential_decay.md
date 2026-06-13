---
title: "Exponential Decay Model and Fit Interpretation"
topic: "exponential_decay"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "curated_teaching_note"
---

# Exponential Decay Model and Fit Interpretation

## Model

The MVP muon lifetime analysis uses an exponential decay model with an optional constant background:

```text
N(t) = A * exp(-t / tau)
N(t) = A * exp(-t / tau) + B
```

`A` is the amplitude, `tau` is the lifetime parameter, and `B` is a constant background level. The background term is useful when random coincidences or non-decay events contribute approximately uniformly over the fit window.

## Histogram Inputs

The model is fitted to a lifetime histogram. For counts-format CSV files, the input rows already represent histogram bins. For events-format CSV files, timestamps must be deterministically binned before fitting.

The Analysis Service should record:

- Bin edges and centers.
- Counts per bin.
- Bin width.
- Fit range.
- Whether background was enabled.
- Source dataset and validation artifact IDs.

## Fit Outputs

Fit outputs should include:

- Fitted amplitude.
- Fitted lifetime.
- Optional fitted background.
- Covariance matrix.
- Standard error for each parameter.
- Confidence interval for the lifetime.
- Residuals and normalized residuals.
- Chi-square and reduced chi-square when defined.
- Diagnostic codes.

## Residual Interpretation

Residuals show the difference between observed counts and model-predicted counts. Random scatter around zero is expected. Systematic patterns can indicate an unsuitable fit range, missing background term, detector effects, or data quality problems.

Residual plots should be interpreted with caution for low-count bins because counting fluctuations are larger when counts are small.

## Fit-Quality Discussion

A reduced chi-square near 1 is often treated as a sign that the model and uncertainty estimates are plausible, but this rule is not absolute. Very low counts, correlated errors, wrong uncertainty assumptions, or excluded systematic effects can make the metric misleading.

The report should describe fit quality using both numerical diagnostics and visual residual inspection.

## Deterministic Computation Boundary

The agent, frontend, report generator, and PPT generator must not compute fitted values or adjust their precision. They may only quote values from `analysis_result_json` or chart metadata created by the deterministic Analysis Service.

## References / Review Sources

- Standard statistics texts covering least-squares fitting.
- Particle physics laboratory notes on exponential lifetime measurements.
- TASK-106 sample data and tolerance baseline.
