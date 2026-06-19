import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.agents import (  # noqa: E402
    EXPERIMENT_DESIGN_REQUIRED_SECTIONS,
    EXPERIMENT_DESIGN_SCHEMA_VERSION,
    AgentGenerationMetadata,
    ExperimentDesignOutputService,
    ExperimentDesignValidationError,
    KnowledgeReviewStatus,
)
from backend.app.experiments import (  # noqa: E402
    Experiment,
    ExperimentStatus,
    ExperimentType,
    InMemoryExperimentProjectRepository,
)


BASE_KNOWLEDGE_REF = {
    "knowledge_chunk_id": "chunk_design_muon_principles",
    "source_path": "knowledge/physics/muon_decay.md",
    "section_title": "Muon decay",
    "version": "1.0",
}


def design_sections(**overrides):
    sections = {
        "objectives": ["Measure the muon lifetime from detector event timing."],
        "principles": ["Muon decay follows an exponential lifetime distribution."],
        "equipment": ["Scintillator detector", "Timing electronics"],
        "procedures": ["Collect timing intervals and bin them for analysis."],
        "precautions": ["Verify high-voltage settings before data collection."],
        "data_processing_plan": ["Fit the decay histogram after background checks."],
        "error_analysis_guidance": ["Discuss counting statistics and timing calibration uncertainty."],
        "report_outline": ["Objective", "Method", "Results", "Discussion"],
        "ppt_outline": ["Motivation", "Setup", "Analysis", "Conclusion"],
    }
    sections.update(overrides)
    return sections


def generation_metadata(*, review_status="approved", knowledge_refs=None, knowledge_ref_statuses=None):
    refs = tuple(dict(ref) for ref in (knowledge_refs or (BASE_KNOWLEDGE_REF,)))
    statuses = knowledge_ref_statuses
    if statuses is None:
        statuses = {
            ref["knowledge_chunk_id"]: ref.get("status", review_status)
            for ref in refs
        }
    metadata = {
        "schema_version": "agent_orchestration_plan.v1",
        "experiment_id": "exp_design_output_001",
        "requested_by": "usr_design_owner",
        "prompt": "Design a muon lifetime experiment.",
        "retrieval": {
            "experiment_type": "muon_lifetime",
            "review_status": review_status,
            "knowledge_ref_statuses": statuses,
        },
        "knowledge_refs": [dict(ref) for ref in refs],
        "generation_status": "queued_for_task_206",
        "generation_plan": (),
    }
    return AgentGenerationMetadata(
        job_id="job_generate_design_contract_001",
        experiment_id="exp_design_output_001",
        requested_by="usr_design_owner",
        generation_status="queued_for_task_206",
        generation_plan=(),
        knowledge_refs=refs,
        metadata=metadata,
    )


class ExperimentDesignOutputTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryExperimentProjectRepository()
        self.repository.add(
            Experiment(
                id="exp_design_output_001",
                owner_id="usr_design_owner",
                title="Muon Lifetime Measurement",
                experiment_type=ExperimentType.MUON_LIFETIME,
                status=ExperimentStatus.DRAFT,
                input_prompt="Design a muon lifetime experiment.",
            )
        )
        self.service = ExperimentDesignOutputService(self.repository)

    def test_schema_validation_accepts_required_sections(self):
        design = self.service.build_from_generation_metadata(
            generation_metadata=generation_metadata(),
            sections=design_sections(),
            teaching_level="undergraduate",
        )
        payload = design.to_dict()

        self.assertEqual(EXPERIMENT_DESIGN_SCHEMA_VERSION, payload["schema_version"])
        self.assertEqual("exp_design_output_001", payload["experiment_id"])
        self.assertEqual("muon_lifetime", payload["experiment_type"])
        self.assertEqual("undergraduate", payload["teaching_level"])
        self.assertEqual("approved", payload["review_status"])
        self.assertEqual(EXPERIMENT_DESIGN_REQUIRED_SECTIONS, tuple(payload["sections"]))
        self.assertEqual(BASE_KNOWLEDGE_REF, payload["knowledge_refs"][0])
        self.assertEqual("Experiment Design Agent", payload["generated_by"]["agent"])

    def test_required_sections_are_enforced(self):
        sections = design_sections()
        del sections["precautions"]

        with self.assertRaises(ExperimentDesignValidationError) as context:
            self.service.build_from_generation_metadata(
                generation_metadata=generation_metadata(),
                sections=sections,
            )

        self.assertIn("precautions", str(context.exception))

    def test_knowledge_refs_are_preserved_when_attached_to_experiment(self):
        knowledge_ref = {
            **BASE_KNOWLEDGE_REF,
            "status": "approved",
            "citation_label": "Muon decay source",
        }
        design = self.service.build_from_generation_metadata(
            generation_metadata=generation_metadata(knowledge_refs=(knowledge_ref,)),
            sections=design_sections(),
        )

        updated = self.service.attach_to_experiment(design)

        self.assertEqual([knowledge_ref], updated.generated_design_json["knowledge_refs"])
        self.assertEqual((knowledge_ref,), updated.knowledge_refs)
        self.assertEqual(design.to_dict(), updated.generated_design_json)

    def test_draft_review_required_status_propagates_from_task_205_metadata(self):
        draft_ref = {
            **BASE_KNOWLEDGE_REF,
            "knowledge_chunk_id": "chunk_design_muon_draft",
        }
        design = self.service.build_from_generation_metadata(
            generation_metadata=generation_metadata(
                review_status="draft_review_required",
                knowledge_refs=(draft_ref,),
                knowledge_ref_statuses={"chunk_design_muon_draft": "draft_review_required"},
            ),
            sections=design_sections(),
        )

        self.assertEqual(KnowledgeReviewStatus.DRAFT_REVIEW_REQUIRED, design.review_status)
        self.assertEqual("draft_review_required", design.to_dict()["review_status"])

    def test_validate_mapping_rejects_invalid_schema_shape(self):
        valid = self.service.build_from_generation_metadata(
            generation_metadata=generation_metadata(),
            sections=design_sections(),
        ).to_dict()
        invalid = dict(valid)
        invalid["knowledge_refs"] = [{"knowledge_chunk_id": "chunk_missing_citation_fields"}]

        with self.assertRaises(ExperimentDesignValidationError):
            self.service.validate(invalid)

    def test_contract_does_not_generate_csv_report_or_ppt_artifacts(self):
        design = self.service.build_from_generation_metadata(
            generation_metadata=generation_metadata(),
            sections=design_sections(),
        )
        updated = self.service.attach_to_experiment(design)
        payload = updated.generated_design_json

        self.assertIsInstance(payload["sections"]["report_outline"], list)
        self.assertIsInstance(payload["sections"]["ppt_outline"], list)
        self.assertNotEqual([], payload["sections"]["report_outline"])
        self.assertNotEqual([], payload["sections"]["ppt_outline"])
        for forbidden_key in (
            "csv_artifact_id",
            "report_artifact_id",
            "report_file_path",
            "ppt_artifact_id",
            "ppt_file_path",
            "output_artifact_ids",
        ):
            self.assertNotIn(forbidden_key, payload)
            self.assertNotIn(forbidden_key, payload["metadata"])


if __name__ == "__main__":
    unittest.main()
