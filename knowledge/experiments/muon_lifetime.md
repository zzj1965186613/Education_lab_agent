---
title: "Muon Lifetime Measurement"
topic: "experiment_design"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "curated_teaching_note"
---

# Muon Lifetime Measurement

## Experiment Overview

The muon lifetime experiment measures the time interval between a detected stopping muon and its later decay signal. In a teaching laboratory, the experiment links particle physics, detector signals, statistical counting, exponential decay, and uncertainty analysis.

The MVP workflow should generate a complete experiment package for instructors and teaching assistants: objectives, background principles, equipment overview, procedure, data processing plan, report outline, and PPT outline.

## Learning Objectives

Students should be able to:

- Explain why cosmic-ray muons can be used in a teaching laboratory.
- Describe how scintillation detectors, photomultiplier tubes, and timing electronics produce event timestamps.
- Interpret a lifetime histogram as a statistical sample of decay times.
- Fit an exponential decay model with an optional constant background term.
- Distinguish fitted lifetime, uncertainty, residuals, and fit-quality diagnostics.
- Write a concise scientific report that separates measured results from interpretation.

## Background Principles

Muon decay is commonly modeled as a random decay process with a constant probability per unit time for an individual muon. For a population of stopped muons, the expected count rate decreases approximately exponentially with time.

For the MVP teaching workflow, the key model is:

```text
N(t) = A * exp(-t / tau) + B
```

where `A` is the initial signal amplitude, `tau` is the lifetime parameter, and `B` is an optional constant background. Exact accepted muon lifetime constants should be reviewed against the Particle Data Group before being used as institutional reference values.

## Equipment Overview

Typical teaching setups include:

- Scintillator material that emits light when charged particles deposit energy.
- Photomultiplier tubes or equivalent photosensors that convert faint scintillation light into electrical pulses.
- Coincidence or trigger logic that selects candidate stopping and decay events.
- Time-to-digital conversion or digitizer hardware that records timing intervals.
- A data acquisition computer that exports event or binned-count data.

Review required: the exact detector geometry, channel naming, trigger logic, voltage settings, and calibration procedure depend on the local apparatus.

## Procedure Outline

1. Inspect the detector, acquisition electronics, and safety state with instructor supervision.
2. Confirm the acquisition configuration, trigger settings, timing window, and output format.
3. Collect a short test run to verify signals, event rate, and timestamp units.
4. Collect the teaching dataset for a defined acquisition duration.
5. Export the raw data as CSV without manual editing.
6. Upload the CSV to the system and preserve the raw file as an immutable artifact.
7. Validate columns, units, row count, malformed rows, and expected data format.
8. Run deterministic analysis to create histogram, fit, residual, and diagnostic artifacts.
9. Review fit quality and decide whether a rerun or revised fit range is needed.
10. Generate a report and PPT only from validated design and analysis artifacts.

## Data Processing Guidance

The MVP accepts two conceptual data formats:

- Counts format: `time_us,count`
- Events format: `event_time_us`

Counts-format data already represents binned lifetime data. Events-format data must be binned deterministically before fitting. Microseconds are the canonical time unit for MVP outputs. If input data uses nanoseconds or milliseconds, conversion must be performed by the deterministic Analysis Service and recorded in the validation artifact.

Agents, report templates, PPT templates, and frontend components must not compute histograms, fitted parameters, residuals, chi-square values, confidence intervals, or uncertainty. They may only explain values produced by the Analysis Service.

## Quality Issues and Diagnostics

Common issues include:

- Missing required columns.
- Ambiguous or missing time units.
- Malformed numeric rows.
- Sparse data with too few populated time bins.
- Non-monotonic or background-dominated count trends.
- Acquisition settings that produce too narrow or too wide a time window.
- Poor fit convergence or unavailable covariance estimates.

The system should report these as user-readable diagnostics and should not present an authoritative lifetime value when fitting fails.

## Expected Generated Content

Experiment design output should include:

- Objectives.
- Principles.
- Equipment list.
- Procedure and precautions.
- Data-processing plan.
- Error-analysis guidance.
- Report outline.
- PPT outline.
- Knowledge references.

## References / Review Sources

- Particle Data Group review articles on muon properties.
- Local muon lifetime laboratory manual.
- Equipment vendor or laboratory documentation for detector and acquisition details.
