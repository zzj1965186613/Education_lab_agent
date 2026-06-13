---
title: "Muon Lifetime Report Template"
topic: "report_template"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "template"
---

# Muon Lifetime Report Template

## Template Purpose

This source defines the MVP report structure for a generated muon lifetime experiment report. It is content guidance for future report generation, not a DOCX template implementation.

The final report must use numerical values only from validated analysis artifacts, especially `analysis_result_json` and chart artifact metadata.

## Title and Metadata

Include:

- Experiment title.
- Course or lab section when available.
- Author or group fields when available.
- Experiment date and report date when available.
- Dataset ID and analysis job ID.
- Template version and knowledge source version.

## Abstract or Summary

Summarize the experiment purpose, measured quantity, dataset type, fitted model, and main result. If analysis diagnostics are not `OK`, state that the result requires review.

## Objectives

List concise objectives:

- Measure or estimate the muon lifetime from decay-time data.
- Build and interpret a lifetime histogram.
- Fit an exponential decay model.
- Discuss statistical uncertainty and fit quality.

## Principles

Explain:

- Cosmic-ray muon origin at a teaching level.
- Muon decay and lifetime concept.
- Exponential decay model.
- Optional background term.
- Counting statistics and uncertainty.

Use knowledge references from the physics source files.

## Apparatus

Describe the detector and acquisition system using approved equipment knowledge. Mark apparatus-specific settings as review required unless they come from local documentation.

## Procedure

Include:

- Detector and acquisition check.
- Data collection.
- Raw CSV export.
- Upload and validation.
- Deterministic analysis.
- Report generation from stored artifacts.

## Data and Validation

State:

- CSV format: counts or events.
- Required columns and units.
- Row count.
- Validation status.
- Cleaning or unit conversion decisions.
- Validation artifact ID.

Do not infer missing values in the report.

## Analysis Method

State the fitted model:

```text
N(t) = A * exp(-t / tau) + B
```

Only include parameter values, uncertainty, covariance-derived standard errors, confidence intervals, residuals, chi-square, and reduced chi-square if they are present in `analysis_result_json`.

## Results

Include:

- Lifetime histogram chart.
- Fit overlay chart.
- Residual plot when available.
- Fitted lifetime and uncertainty.
- Fit-quality diagnostics.
- Diagnostic codes.

Do not recompute rounded values in the report generator. Use display values returned by the Analysis Service when available.

## Discussion

Discuss:

- Whether residuals show systematic trends.
- Whether reduced chi-square is plausible.
- Whether low statistics or background affects confidence.
- Whether the measured value is consistent with a reviewed reference value within uncertainty.

If diagnostics indicate poor fit quality, explain the limitation rather than forcing agreement.

## Conclusion

Restate the result and its uncertainty if valid. If not valid, state the reason the analysis is inconclusive and identify the next recommended action.

## References

Include knowledge references and any local apparatus documentation used by the generated report.

## Review Checklist

- All numerical values come from analysis artifacts.
- Every chart references an artifact ID.
- Apparatus-specific claims have local documentation or are marked review required.
- Diagnostic warnings are visible.
- The conclusion does not overstate agreement with reference values.
