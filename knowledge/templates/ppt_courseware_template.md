---
title: "Muon Lifetime PPT Courseware Template"
topic: "ppt_courseware_template"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "template"
---

# Muon Lifetime PPT Courseware Template

## Template Purpose

This source defines the MVP slide outline for generated muon lifetime courseware. It is content guidance for future PPTX generation, not a `python-pptx` implementation.

Generated slides must use stored design content, knowledge references, chart artifacts, and analysis values from `analysis_result_json`.

## Slide 1: Title

Content:

- Experiment name.
- Course or lab name when available.
- Instructor or teaching assistant context when available.

Speaker note prompt:

- Explain that the experiment connects particle physics, detectors, statistics, and scientific reporting.

## Slide 2: Learning Objectives

Content:

- Identify the physical meaning of muon lifetime.
- Describe the detector and timing workflow.
- Interpret lifetime histograms and exponential fits.
- Discuss uncertainty and residuals.

## Slide 3: Cosmic-Ray Muon Context

Content:

- Cosmic-ray muons as a natural lab source.
- Atmospheric origin at a qualitative level.
- Detector selection and trigger logic.

Review required: add local detector rate or geometry values only from local documentation.

## Slide 4: Muon Decay Concept

Content:

- Muons are unstable particles.
- Individual decay times are random.
- Large samples follow an exponential distribution.

Formula:

```text
N(t) = A * exp(-t / tau)
```

## Slide 5: Apparatus Overview

Content:

- Scintillator detector.
- Photomultiplier or photosensor.
- Timing electronics or TDC.
- Data acquisition computer.

Use local apparatus images or diagrams only when approved and available.

## Slide 6: Procedure

Content:

- Configure acquisition.
- Collect raw data.
- Export CSV.
- Validate columns and units.
- Run deterministic analysis.

## Slide 7: Data Format

Content:

- Counts format: `time_us,count`.
- Events format: `event_time_us`.
- Microseconds are canonical for MVP output.
- Invalid or ambiguous data should block analysis.

## Slide 8: Histogram and Fit

Content:

- Show lifetime histogram chart artifact.
- Show exponential fit overlay when available.
- State model with optional background:

```text
N(t) = A * exp(-t / tau) + B
```

Do not calculate or redraw chart data in the PPT generator.

## Slide 9: Uncertainty and Residuals

Content:

- Counting data fluctuate statistically.
- Residuals compare data to model.
- Fit uncertainty must come from the Analysis Service.
- Diagnostic warnings should be discussed.

## Slide 10: Common Quality Issues

Content:

- Missing required columns.
- Wrong time unit.
- Too few events.
- Poor fit convergence.
- Background-dominated data.
- Apparatus configuration mismatch.

## Slide 11: Discussion Questions

Prompts:

- What feature of the histogram determines the lifetime?
- Why might a background term be needed?
- What would residual patterns suggest?
- When should a result be treated as inconclusive?

## Slide 12: Summary

Content:

- Muon lifetime is inferred from many decay-time measurements.
- Detector and timing choices shape the selected dataset.
- Deterministic analysis produces the authoritative result.
- Scientific conclusions must include uncertainty and diagnostics.

## References Slide

Include:

- Knowledge source references.
- Local equipment documentation.
- Particle Data Group review source when exact reference values are used.

## Review Checklist

- No numerical value is calculated in slide generation.
- Charts come from artifact IDs.
- Apparatus-specific claims are reviewed.
- Diagnostic warnings are not hidden.
