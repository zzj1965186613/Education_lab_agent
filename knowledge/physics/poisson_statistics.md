---
title: "Poisson Counting Statistics"
topic: "poisson_statistics"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "curated_teaching_note"
---

# Poisson Counting Statistics

## Teaching Purpose

Muon lifetime data are count data. In many undergraduate treatments, the number of counts in a time bin is modeled with Poisson statistics when events are independent and rare over small intervals.

## Basic Ideas

For a Poisson process, the expected statistical spread in a count `N` is often approximated by:

```text
sigma_N = sqrt(N)
```

This approximation is most reliable when counts are not too small. Low-count bins require care because symmetric error approximations may be poor.

## Role in Fitting

Counting uncertainty affects the weighting of histogram bins in a fit. Bins with larger counts usually have larger absolute uncertainty but smaller relative uncertainty than bins with very small counts.

The Analysis Service should handle statistical assumptions consistently and record the method used for weights or uncertainties.

## Uncertainty in the Lifetime

The standard error of the fitted lifetime is derived from the fit and its covariance information. Students should not estimate lifetime uncertainty by visually reading the plot. The reported uncertainty must come from the deterministic analysis output.

## Common Failure Modes

- Too few total events for a stable fit.
- Empty or near-empty bins dominating residual interpretation.
- Treating `sqrt(N)` as exact for every count.
- Reporting too many significant digits.
- Comparing to a reference value without considering uncertainty and diagnostics.

Review required: final instructional wording for confidence intervals and goodness-of-fit thresholds should be checked by the course instructor.

## Report Guidance

Reports should explain:

- Why count data have statistical fluctuations.
- Which uncertainty convention the Analysis Service used.
- Whether the fit produced a usable covariance matrix.
- Whether diagnostic codes indicate low statistics or poor fit quality.

## References / Review Sources

- Standard undergraduate statistics references for Poisson counting.
- W. R. Leo, "Techniques for Nuclear and Particle Physics Experiments."
- Local laboratory notes on uncertainty reporting.
