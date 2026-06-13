---
title: "Muon Decay and Lifetime"
topic: "muon_decay"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "curated_teaching_note"
---

# Muon Decay and Lifetime

## Concept

A muon is an unstable lepton. In a simplified undergraduate treatment, the decay time of an individual stopped muon is random, but a large sample follows a predictable statistical distribution. The lifetime parameter describes the characteristic time scale of that distribution.

The accepted free positive muon lifetime is about 2.2 microseconds. Review required: use a current Particle Data Group value when an exact reference value is needed for grading, calibration, or published material.

## Decay-Time Distribution

For an ideal sample with no background, the expected number of undecayed muons decreases as:

```text
N(t) = N0 * exp(-t / tau)
```

For a histogram of observed decay times, the fitted model often uses:

```text
counts(t) = A * exp(-t / tau) + B
```

where `B` represents an optional approximately constant background contribution.

## Measurement Interpretation

The fitted lifetime is not the time of one event. It is a parameter inferred from many events. A single short or long event does not prove the lifetime; the full distribution and fit quality matter.

The measured result should be reported with uncertainty and compared to a reference value only after checking data quality, fit range, residuals, and diagnostic codes.

## Positive and Negative Muon Notes

In matter, positive and negative muons can have different effective behavior because negative muons may be captured by nuclei. A teaching setup may not distinguish charge event-by-event. Review required: local instruction should state whether the measured value is treated as a positive muon lifetime approximation, an effective lifetime, or an apparatus-specific teaching result.

## Reporting Guidance

Reports should:

- State the fitted model.
- State whether a background term was used.
- Report the fitted lifetime with uncertainty.
- Discuss fit quality using residuals and reduced chi-square when available.
- Avoid claiming agreement with a reference value when diagnostics indicate a poor fit.

## References / Review Sources

- Particle Data Group review articles on leptons and muon properties.
- Local laboratory manual for the apparatus-specific interpretation of stopped muon samples.
