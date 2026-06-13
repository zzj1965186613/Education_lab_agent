---
title: "Time-to-Digital Converter"
topic: "time_to_digital_converter"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "curated_teaching_note"
---

# Time-to-Digital Converter

## Role in the Experiment

A time-to-digital converter, or TDC, measures time intervals between electronic signals. In a muon lifetime experiment, it can record the delay between a candidate stopping signal and a later decay signal.

## Teaching Explanation

The TDC converts time information into digital values that can be exported for analysis. The output may be individual event times or binned counts, depending on the acquisition system.

## Key Configuration Concepts

Important configuration choices include:

- Start and stop signal definitions.
- Timing window.
- Time resolution.
- Channel mapping.
- Trigger logic.
- Output unit and data format.

Review required: exact channel names, timing resolution, dead time, calibration factors, and exported column meanings must be verified from the local acquisition configuration.

## Data Quality Considerations

TDC-related issues can include:

- Wrong start or stop channel mapping.
- Timing window too short for the expected decay distribution.
- Timing window so long that background dominates.
- Unit mismatch between exported data and analysis configuration.
- Dead time or multiple-hit behavior not described to students.

## Report Guidance

Reports should state the timing unit, acquisition window, and column mapping used for analysis. If the system detects unit conversion, the report should cite the validation artifact rather than deriving the conversion independently.

## References / Review Sources

- Local acquisition-system manual.
- TDC or digitizer vendor documentation.
- Laboratory configuration notes for the muon lifetime setup.
