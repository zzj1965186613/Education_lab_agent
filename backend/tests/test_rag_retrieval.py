import sys
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.knowledge import InMemoryKnowledgeRepository, KnowledgeChunk, KnowledgeIngestionService  # noqa: E402
from backend.app.rag import (  # noqa: E402
    DEFAULT_ALLOWED_STATUSES,
    DRAFT_REVIEW_REQUIRED_STATUSES,
    RagRetrievalService,
    RetrievalQuery,
    RetrievalValidationError,
    build_development_draft_retrieval_query,
)


def make_chunk(
    chunk_id: str,
    source_path: str,
    section_title: str,
    chunk_text: str,
    *,
    experiment_type: str = "muon_lifetime",
    topic: str = "muon_decay",
    language: str = "en",
    version: str = "1.0",
    status: str = "approved",
) -> KnowledgeChunk:
    return KnowledgeChunk(
        id=chunk_id,
        document_id="kdoc_testdocument",
        section_title=section_title,
        chunk_text=chunk_text,
        metadata={
            "source_path": source_path,
            "title": "Test Document",
            "topic": topic,
            "experiment_type": experiment_type,
            "language": language,
            "version": version,
            "status": status,
            "source_type": "curated_teaching_note",
        },
        version=version,
    )


def service_with_chunks(chunks: list[KnowledgeChunk]) -> RagRetrievalService:
    repository = InMemoryKnowledgeRepository()
    repository.save_chunks(chunks)
    return RagRetrievalService(repository)


def service_with_current_knowledge() -> RagRetrievalService:
    repository = InMemoryKnowledgeRepository()
    KnowledgeIngestionService(repository).ingest_directory(PROJECT_ROOT / "knowledge")
    return RagRetrievalService(repository)


class RagRetrievalTests(unittest.TestCase):
    def test_retrieves_relevant_muon_lifetime_chunks(self):
        service = service_with_current_knowledge()

        results = service.retrieve(
            RetrievalQuery(
                query_text="muon lifetime exponential decay",
                experiment_type="muon_lifetime",
                allowed_statuses=("draft_review_required",),
                top_k=5,
            )
        )

        self.assertGreater(len(results), 0)
        self.assertLessEqual(len(results), 5)
        combined = " ".join(result.section_title + " " + result.chunk_text for result in results).casefold()
        self.assertIn("muon", combined)
        self.assertTrue(all(result.score > 0 for result in results))

    def test_experiment_type_filter(self):
        service = service_with_chunks(
            [
                make_chunk(
                    "chunk_muonmatch",
                    "knowledge/muon.md",
                    "Muon",
                    "Shared detector lifetime text.",
                    experiment_type="muon_lifetime",
                ),
                make_chunk(
                    "chunk_othermatch",
                    "knowledge/other.md",
                    "Other",
                    "Shared detector lifetime text.",
                    experiment_type="other_experiment",
                ),
            ]
        )

        results = service.retrieve(RetrievalQuery(query_text="shared", experiment_type="muon_lifetime"))

        self.assertEqual(["knowledge/muon.md"], [result.source_path for result in results])

    def test_topic_filter(self):
        service = service_with_current_knowledge()

        results = service.retrieve(
            RetrievalQuery(
                query_text="exponential decay",
                topic="exponential_decay",
                allowed_statuses=("draft_review_required",),
                top_k=10,
            )
        )

        self.assertGreater(len(results), 0)
        self.assertTrue(all(result.metadata["topic"] == "exponential_decay" for result in results))

    def test_language_filter(self):
        service = service_with_chunks(
            [
                make_chunk("chunk_enmatch", "knowledge/en.md", "English", "Muon lifetime.", language="en"),
                make_chunk("chunk_zhmatch", "knowledge/zh.md", "Chinese", "Muon lifetime.", language="zh"),
            ]
        )

        results = service.retrieve(RetrievalQuery(query_text="muon", language="zh"))

        self.assertEqual(["zh"], [result.metadata["language"] for result in results])

    def test_version_filter(self):
        service = service_with_chunks(
            [
                make_chunk("chunk_v1match", "knowledge/v1.md", "Version One", "Muon lifetime.", version="1.0"),
                make_chunk("chunk_v2match", "knowledge/v2.md", "Version Two", "Muon lifetime.", version="2.0"),
            ]
        )

        results = service.retrieve(RetrievalQuery(query_text="muon", version="2.0"))

        self.assertEqual(["2.0"], [result.metadata["version"] for result in results])

    def test_status_filter_requires_explicit_draft(self):
        service = service_with_current_knowledge()
        default_results = service.retrieve(RetrievalQuery(query_text="muon lifetime", top_k=3))

        draft_results = service.retrieve(
            RetrievalQuery(
                query_text="muon lifetime",
                allowed_statuses=("draft_review_required",),
                top_k=3,
            )
        )

        self.assertEqual([], default_results)
        self.assertGreater(len(draft_results), 0)
        self.assertTrue(all(result.metadata["status"] == "draft_review_required" for result in draft_results))

    def test_default_status_policy_is_approved_only(self):
        query = RetrievalQuery(query_text="muon lifetime")

        self.assertEqual(("approved",), DEFAULT_ALLOWED_STATUSES)
        self.assertEqual(DEFAULT_ALLOWED_STATUSES, query.allowed_statuses)
        self.assertFalse(query.includes_draft_review_required)

    def test_development_draft_helper_is_explicit_draft_only(self):
        service = service_with_current_knowledge()
        query = build_development_draft_retrieval_query(
            query_text="muon lifetime",
            experiment_type="muon_lifetime",
            top_k=3,
        )

        results = service.retrieve(query)

        self.assertEqual(DRAFT_REVIEW_REQUIRED_STATUSES, query.allowed_statuses)
        self.assertTrue(query.includes_draft_review_required)
        self.assertGreater(len(results), 0)
        self.assertTrue(all(result.metadata["status"] == "draft_review_required" for result in results))

    def test_development_draft_helper_preserves_knowledge_refs(self):
        service = service_with_current_knowledge()
        query = build_development_draft_retrieval_query(
            query_text="muon",
            experiment_type="muon_lifetime",
            top_k=1,
        )

        result = service.retrieve(query)[0]

        self.assertEqual(result.chunk_id, result.knowledge_ref.knowledge_chunk_id)
        self.assertEqual(result.source_path, result.knowledge_ref.source_path)
        self.assertEqual(result.section_title, result.knowledge_ref.section_title)
        self.assertEqual(result.metadata["version"], result.knowledge_ref.version)

    def test_development_draft_helper_filters_out_approved_chunks(self):
        service = service_with_chunks(
            [
                make_chunk("chunk_approved", "knowledge/approved.md", "Approved", "Shared muon lifetime text."),
                make_chunk(
                    "chunk_draft",
                    "knowledge/draft.md",
                    "Draft",
                    "Shared muon lifetime text.",
                    status="draft_review_required",
                ),
            ]
        )

        default_results = service.retrieve(RetrievalQuery(query_text="shared"))
        draft_results = service.retrieve(build_development_draft_retrieval_query(query_text="shared"))

        self.assertEqual(["approved"], [result.metadata["status"] for result in default_results])
        self.assertEqual(["draft_review_required"], [result.metadata["status"] for result in draft_results])

    def test_top_k_limits_results(self):
        service = service_with_current_knowledge()

        results = service.retrieve(
            RetrievalQuery(
                query_text="muon",
                allowed_statuses=("draft_review_required",),
                top_k=2,
            )
        )

        self.assertEqual(2, len(results))

    def test_invalid_top_k_is_rejected(self):
        with self.assertRaises(RetrievalValidationError):
            RetrievalQuery(query_text="muon", top_k=0)

    def test_empty_query_requires_explicit_filter_only_mode(self):
        with self.assertRaises(RetrievalValidationError):
            RetrievalQuery(query_text="", allowed_statuses=("draft_review_required",))

        query = RetrievalQuery(
            query_text="",
            experiment_type="muon_lifetime",
            allowed_statuses=("draft_review_required",),
            allow_filter_only=True,
        )

        self.assertTrue(query.allow_filter_only)

    def test_filter_only_query_returns_filtered_chunks(self):
        service = service_with_current_knowledge()

        results = service.retrieve(
            RetrievalQuery(
                query_text="",
                topic="poisson_statistics",
                allowed_statuses=("draft_review_required",),
                top_k=4,
                allow_filter_only=True,
            )
        )

        self.assertGreater(len(results), 0)
        self.assertTrue(all(result.metadata["topic"] == "poisson_statistics" for result in results))
        self.assertTrue(all(result.score == 0 for result in results))

    def test_stable_tied_score_ordering(self):
        service = service_with_chunks(
            [
                make_chunk("chunk_bbb", "knowledge/zeta.md", "B Section", "Identical match text."),
                make_chunk("chunk_aaa", "knowledge/alpha.md", "A Section", "Identical match text."),
                make_chunk("chunk_ccc", "knowledge/alpha.md", "B Section", "Identical match text."),
            ]
        )

        results = service.retrieve(RetrievalQuery(query_text="identical"))

        self.assertEqual(
            [
                ("knowledge/alpha.md", "A Section"),
                ("knowledge/alpha.md", "B Section"),
                ("knowledge/zeta.md", "B Section"),
            ],
            [(result.source_path, result.section_title) for result in results],
        )

    def test_every_result_has_knowledge_ref(self):
        service = service_with_current_knowledge()

        result = service.retrieve(
            RetrievalQuery(
                query_text="muon",
                allowed_statuses=("draft_review_required",),
                top_k=1,
            )
        )[0]

        self.assertEqual(result.chunk_id, result.knowledge_ref.knowledge_chunk_id)
        self.assertEqual(result.source_path, result.knowledge_ref.source_path)
        self.assertEqual(result.section_title, result.knowledge_ref.section_title)
        self.assertEqual(result.metadata["version"], result.knowledge_ref.version)

    def test_result_preserves_chunk_text(self):
        chunk = make_chunk(
            "chunk_preserve",
            "knowledge/preserve.md",
            "Preserve",
            "Keep this exact chunk text.",
        )
        service = service_with_chunks([chunk])

        result = service.retrieve(RetrievalQuery(query_text="exact"))[0]

        self.assertEqual(chunk.chunk_text, result.chunk_text)


if __name__ == "__main__":
    unittest.main()
