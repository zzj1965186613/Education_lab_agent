---
title: "MVP Knowledge Base Index"
topic: "knowledge_index"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "index"
---

# MVP Knowledge Base Index

## Purpose

This directory contains curated Markdown source material for the MVP muon lifetime workflow. The files are designed for later RAG ingestion, semantic chunking, citation, and traceability. They are not embeddings, search indexes, API routes, or generated teaching outputs.

Each Markdown file uses the same frontmatter keys:

- `title`
- `topic`
- `experiment_type`
- `teaching_level`
- `language`
- `version`
- `status`
- `source_type`

`status: draft_review_required` means the content is suitable as an MVP seed but should still be reviewed by a physics instructor or knowledge curator before being treated as an approved institutional source.

## RAG Status Strategy

Production and reviewed generation paths must retrieve only `approved` knowledge. The RAG `RetrievalQuery` default enforces this by allowing only the `approved` status.

Development seed workflows may explicitly use `build_development_draft_retrieval_query` to retrieve `draft_review_required` chunks. Any design, report, or PPT content grounded in draft knowledge must remain review-required and must not be treated as approved teaching material.

Do not change these seed files to `approved` without a separate human review task. Future TASK-205 and TASK-206 callers should use the default approved-only query for reviewed generation and the development draft helper only when producing internal draft outputs.

## Source Layout

| Directory | Purpose |
| --- | --- |
| `knowledge/experiments/` | Experiment-level teaching workflow, objectives, procedure, and generation guidance. |
| `knowledge/physics/` | Physics concepts used by the experiment design, analysis explanation, report, and PPT agents. |
| `knowledge/equipment/` | Detector and acquisition system descriptions. |
| `knowledge/templates/` | Report and PPT content outlines for future template generation. |

## MVP Coverage Map

| Workflow need | Primary source files |
| --- | --- |
| Experiment objectives and procedure | `experiments/muon_lifetime.md` |
| Cosmic-ray muon context | `physics/cosmic_rays.md` |
| Muon decay and lifetime concept | `physics/muon_decay.md` |
| Exponential model and fitting interpretation | `physics/exponential_decay.md` |
| Counting statistics and uncertainty | `physics/poisson_statistics.md` |
| Detector and acquisition overview | `equipment/*.md` |
| Report structure | `templates/report_template.md` |
| PPT courseware structure | `templates/ppt_courseware_template.md` |

## Chunking Guidance

Future ingestion should chunk by semantic section headings. Keep frontmatter attached to each chunk as document metadata, and preserve the source file path, section title, version, status, topic, language, and experiment type.

Recommended chunking behavior:

- Treat each `##` section as a primary chunk candidate.
- Split long sections at `###` headings only when the section is too large.
- Preserve formulas as plain text near their explanatory text.
- Preserve "Review Required" notes with the section they qualify.
- Do not merge template-outline sections with physics-concept sections.

## Boundary Notes

- This directory does not implement RAG ingestion.
- This directory does not create vector embeddings.
- This directory does not implement knowledge search.
- Numerical analysis values in future reports and slides must come from `analysis_result_json`, not from these notes.

## References / Review Sources

- Particle Data Group review articles for muon properties and cosmic rays.
- W. R. Leo, "Techniques for Nuclear and Particle Physics Experiments."
- Glenn F. Knoll, "Radiation Detection and Measurement."
- Local laboratory manuals and equipment documentation for final apparatus-specific values.
