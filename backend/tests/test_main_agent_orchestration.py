import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.agents import (  # noqa: E402
    DEFERRED_AGENT_CAPABILITIES,
    DESIGN_GENERATION_PLAN_STEPS,
    AgentOrchestrationValidationError,
    InMemoryAgentGenerationMetadataRepository,
    MainAgentOrchestrator,
)
from backend.app.auth import (  # noqa: E402
    AuthService,
    InMemoryUserRepository,
    PermissionDeniedError,
    UserRole,
)
from backend.app.experiments import (  # noqa: E402
    ExperimentProjectService,
    InMemoryExperimentProjectRepository,
)
from backend.app.jobs import InMemoryJobRepository, JobService, JobStatus, JobType  # noqa: E402
from backend.app.knowledge import InMemoryKnowledgeRepository, KnowledgeChunk  # noqa: E402
from backend.app.rag import RagRetrievalService  # noqa: E402


def make_chunk(
    chunk_id,
    source_path,
    section_title,
    text,
    *,
    status="approved",
    topic="muon_decay",
):
    return KnowledgeChunk(
        id=chunk_id,
        document_id="kdoc_agent_orchestration",
        section_title=section_title,
        chunk_text=text,
        metadata={
            "source_path": source_path,
            "title": "Agent Test Knowledge",
            "topic": topic,
            "experiment_type": "muon_lifetime",
            "language": "en",
            "version": "1.0",
            "status": status,
            "source_type": "curated_teaching_note",
        },
        version="1.0",
    )


class MainAgentOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.auth = AuthService(InMemoryUserRepository())
        self.owner = self.auth.create_user(
            id="usr_agent_owner",
            email="agent-owner@example.edu",
            name="Agent Owner",
            role=UserRole.INSTRUCTOR,
            password="owner-password",
        )
        self.ta = self.auth.create_user(
            id="usr_agent_ta",
            email="agent-ta@example.edu",
            name="Agent Teaching Assistant",
            role=UserRole.TEACHING_ASSISTANT,
            password="ta-password",
        )
        self.outsider = self.auth.create_user(
            id="usr_agent_outsider",
            email="agent-outsider@example.edu",
            name="Agent Outsider",
            role=UserRole.INSTRUCTOR,
            password="outsider-password",
        )
        self.student = self.auth.create_user(
            id="usr_agent_student",
            email="agent-student@example.edu",
            name="Agent Student",
            role=UserRole.STUDENT,
            password="student-password",
        )

        self.experiment_repository = InMemoryExperimentProjectRepository()
        self.experiments = ExperimentProjectService(self.experiment_repository)
        self.project = self.experiments.create_project(
            actor=self.owner,
            id="exp_agent_muon_001",
            title="Muon Lifetime Measurement",
            input_prompt="Design a muon lifetime experiment.",
            participant_ids=frozenset({self.ta.id, self.student.id}),
        )

        self.job_repository = InMemoryJobRepository()
        self.jobs = JobService(self.job_repository)
        self.generation_metadata = InMemoryAgentGenerationMetadataRepository()

        knowledge_repository = InMemoryKnowledgeRepository()
        knowledge_repository.save_chunks(
            [
                make_chunk(
                    "chunk_agent_approved",
                    "knowledge/approved.md",
                    "Approved Muon Lifetime",
                    "Muon lifetime design uses exponential decay and detector timing.",
                    status="approved",
                ),
                make_chunk(
                    "chunk_agent_draft",
                    "knowledge/draft.md",
                    "Draft Muon Lifetime",
                    "Muon lifetime design uses exponential decay and detector timing.",
                    status="draft_review_required",
                ),
            ]
        )
        self.retrieval = RagRetrievalService(knowledge_repository)
        self.orchestrator = MainAgentOrchestrator(
            experiments=self.experiment_repository,
            jobs=self.jobs,
            retrieval=self.retrieval,
            generation_metadata=self.generation_metadata,
        )

    def plan(self, **overrides):
        fields = {
            "actor": self.owner,
            "experiment_id": self.project.id,
            "prompt": "Muon lifetime exponential decay detector timing.",
            "options": {"audience": "undergraduate", "sections": ["setup", "safety"]},
            "idempotency_key": "idem-agent-generate-design-001",
        }
        fields.update(overrides)
        return self.orchestrator.plan_design_generation(**fields)

    def test_default_plan_retrieves_approved_knowledge_only(self):
        result = self.plan()

        self.assertEqual(["approved"], list(result.metadata["retrieval"]["allowed_statuses"]))
        self.assertEqual(
            {"chunk_agent_approved": "approved"},
            result.metadata["retrieval"]["knowledge_ref_statuses"],
        )
        self.assertEqual(
            ("chunk_agent_approved",),
            tuple(ref["knowledge_chunk_id"] for ref in result.knowledge_refs),
        )
        self.assertEqual(result.knowledge_refs, tuple(result.job.input_json["knowledge_refs"]))

    def test_explicit_draft_retrieval_helper_returns_draft_review_required_context(self):
        with self.assertRaises(AgentOrchestrationValidationError):
            self.orchestrator.retrieve_approved_knowledge(
                actor=self.owner,
                experiment_id=self.project.id,
                prompt="muon lifetime",
                retrieval_settings={"allowed_statuses": ("draft_review_required",)},
            )

        context = self.orchestrator.retrieve_development_draft_knowledge(
            actor=self.owner,
            experiment_id=self.project.id,
            prompt="muon lifetime",
        )

        self.assertTrue(context.explicit_draft_helper_used)
        self.assertEqual("draft_review_required", context.review_status)
        self.assertEqual(("draft_review_required",), context.query.allowed_statuses)
        self.assertEqual(
            ("chunk_agent_draft",),
            tuple(ref["knowledge_chunk_id"] for ref in context.knowledge_refs),
        )

    def test_generate_design_job_is_created_and_idempotent_replay_reuses_existing_job(self):
        first = self.plan()
        second = self.plan(prompt="A replay with different prompt text.")

        self.assertEqual(first.job, second.job)
        self.assertEqual(1, len(self.job_repository.list_all()))
        self.assertEqual(JobType.GENERATE_DESIGN, first.job.job_type)
        self.assertEqual(JobStatus.QUEUED, first.job.status)
        self.assertEqual("Muon lifetime exponential decay detector timing.", second.metadata["prompt"])

    def test_permission_denied_for_non_participant_and_deferred_student_role(self):
        for actor in (self.outsider, self.student):
            with self.subTest(actor=actor.id):
                with self.assertRaises(PermissionDeniedError):
                    self.plan(actor=actor, idempotency_key=f"idem-denied-{actor.id}")

        self.assertEqual([], self.job_repository.list_all())

    def test_generation_plan_and_status_are_deterministic(self):
        result = self.plan(options={"zeta": 3, "alpha": {"b": 2, "a": 1}})

        self.assertEqual("queued_for_task_206", result.generation_status)
        self.assertEqual(DESIGN_GENERATION_PLAN_STEPS, result.generation_plan)
        self.assertEqual("TASK-206", result.metadata["deferred_task"])
        self.assertEqual(
            {"alpha": {"a": 1, "b": 2}, "zeta": 3},
            result.metadata["options"],
        )
        self.assertEqual(result.metadata, result.job.input_json)

    def test_generation_metadata_is_persisted_by_job_id(self):
        result = self.plan()

        metadata = self.orchestrator.get_generation_metadata(result.job_id)

        self.assertEqual(result.job_id, metadata.job_id)
        self.assertEqual(self.project.id, metadata.experiment_id)
        self.assertEqual(self.owner.id, metadata.requested_by)
        self.assertEqual(result.generation_status, metadata.generation_status)
        self.assertEqual(result.generation_plan, metadata.generation_plan)
        self.assertEqual(result.knowledge_refs, metadata.knowledge_refs)
        self.assertEqual(result.metadata, metadata.metadata)
        self.assertEqual(
            [result.job_id],
            [record.job_id for record in self.orchestrator.list_generation_metadata(self.project.id)],
        )

    def test_no_llm_csv_report_or_ppt_generation_occurs(self):
        result = self.plan()
        project_after_plan = self.experiment_repository.get(self.project.id)

        self.assertEqual(DEFERRED_AGENT_CAPABILITIES, result.deferred_capabilities)
        self.assertIn("llm_generation", result.deferred_capabilities)
        self.assertIn("csv_analysis", result.deferred_capabilities)
        self.assertIn("report_generation", result.deferred_capabilities)
        self.assertIn("ppt_generation", result.deferred_capabilities)
        self.assertIsNone(result.metadata["final_design_content"])
        self.assertIsNone(project_after_plan.generated_design_json)
        self.assertEqual((), result.job.output_artifact_ids)
        self.assertIsNone(result.job.error)
        self.assertEqual(
            [JobType.GENERATE_DESIGN],
            [job.job_type for job in self.job_repository.list_all()],
        )


if __name__ == "__main__":
    unittest.main()
