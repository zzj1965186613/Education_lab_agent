import sys
from pathlib import Path
import tempfile
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.knowledge import (  # noqa: E402
    FrontmatterError,
    InMemoryKnowledgeRepository,
    KnowledgeDocument,
    KnowledgeIngestionError,
    KnowledgeIngestionService,
    chunk_markdown_sections,
    parse_frontmatter,
    sha256_normalized_text,
)


VALID_MARKDOWN = """---
title: "Test Knowledge"
topic: "test_topic"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "draft_review_required"
source_type: "curated_teaching_note"
---

# Test Knowledge

## Overview

Useful overview text.

## Details

More detail text.
"""


def write_file(path: Path, content: str = VALID_MARKDOWN) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class FrontmatterParsingTests(unittest.TestCase):
    def test_parse_valid_frontmatter(self):
        parsed = parse_frontmatter(VALID_MARKDOWN)

        self.assertEqual("Test Knowledge", parsed.metadata["title"])
        self.assertEqual("muon_lifetime", parsed.metadata["experiment_type"])
        self.assertIn("## Overview", parsed.body)

    def test_parse_frontmatter_preserves_colons_in_value(self):
        content = VALID_MARKDOWN.replace('"Test Knowledge"', '"Test: Knowledge"')

        parsed = parse_frontmatter(content)

        self.assertEqual("Test: Knowledge", parsed.metadata["title"])

    def test_parse_frontmatter_ignores_comment_lines(self):
        content = VALID_MARKDOWN.replace('title: "Test Knowledge"', '# comment\ntitle: "Test Knowledge"')

        parsed = parse_frontmatter(content)

        self.assertEqual("Test Knowledge", parsed.metadata["title"])

    def test_reject_missing_frontmatter(self):
        with self.assertRaises(FrontmatterError):
            parse_frontmatter("# Missing\n\n## Section\n\nText.")

    def test_reject_missing_required_metadata(self):
        content = VALID_MARKDOWN.replace('topic: "test_topic"\n', "")

        with self.assertRaises(FrontmatterError) as caught:
            parse_frontmatter(content)

        self.assertIn("topic", str(caught.exception))

    def test_reject_unsupported_status(self):
        content = VALID_MARKDOWN.replace("draft_review_required", "unreviewed")

        with self.assertRaises(FrontmatterError) as caught:
            parse_frontmatter(content)

        self.assertIn("unreviewed", str(caught.exception))

    def test_reject_empty_content_after_frontmatter(self):
        content = """---
title: "Empty"
topic: "test_topic"
experiment_type: "muon_lifetime"
teaching_level: "undergraduate"
language: "en"
version: "1.0"
status: "approved"
source_type: "curated_teaching_note"
---
"""

        with self.assertRaises(FrontmatterError):
            parse_frontmatter(content)


class MarkdownChunkingTests(unittest.TestCase):
    def test_chunks_preserve_section_titles(self):
        parsed = parse_frontmatter(VALID_MARKDOWN)
        chunks = chunk_markdown_sections(parsed.body)

        self.assertEqual(["Overview", "Details"], [chunk.section_title for chunk in chunks])
        self.assertEqual("Useful overview text.", chunks[0].chunk_text)

    def test_chunks_ignore_frontmatter(self):
        parsed = parse_frontmatter(VALID_MARKDOWN)
        chunks = chunk_markdown_sections(parsed.body)

        self.assertNotIn("title:", chunks[0].chunk_text)
        self.assertNotIn("---", chunks[0].chunk_text)

    def test_checksum_is_stable_across_line_endings(self):
        lf_content = "Line 1\nLine 2\n"
        crlf_content = "Line 1\r\nLine 2\r\n"

        self.assertEqual(
            sha256_normalized_text(lf_content),
            sha256_normalized_text(crlf_content),
        )


class KnowledgeIngestionServiceTests(unittest.TestCase):
    def test_ingest_one_knowledge_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_root = Path(temp_dir) / "knowledge"
            source_file = write_file(source_root / "experiments" / "test.md")
            repository = InMemoryKnowledgeRepository()
            service = KnowledgeIngestionService(repository)

            document = service.ingest_file(source_file, source_root)

            self.assertIsInstance(document, KnowledgeDocument)
            self.assertEqual("knowledge/experiments/test.md", document.source_path)
            self.assertEqual([document], repository.list_documents())
            self.assertEqual(2, len(repository.list_chunks()))

    def test_ingest_full_knowledge_directory(self):
        repository = InMemoryKnowledgeRepository()
        service = KnowledgeIngestionService(repository)

        documents = service.ingest_directory(PROJECT_ROOT / "knowledge")
        chunks = repository.list_chunks()

        self.assertEqual(12, len(documents))
        self.assertGreaterEqual(len(chunks), 80)
        self.assertTrue(all(chunk.metadata["source_path"].startswith("knowledge/") for chunk in chunks))

    def test_chunks_include_required_metadata(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_root = Path(temp_dir) / "knowledge"
            source_file = write_file(source_root / "physics" / "test.md")
            repository = InMemoryKnowledgeRepository()
            service = KnowledgeIngestionService(repository)

            service.ingest_file(source_file, source_root)
            chunk_metadata = repository.list_chunks()[0].metadata

            for key in (
                "source_path",
                "topic",
                "experiment_type",
                "language",
                "version",
                "teaching_level",
                "status",
                "source_type",
            ):
                with self.subTest(key=key):
                    self.assertIn(key, chunk_metadata)

    def test_non_markdown_file_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_root = Path(temp_dir) / "knowledge"
            source_file = write_file(source_root / "bad.txt")
            service = KnowledgeIngestionService()

            with self.assertRaises(KnowledgeIngestionError):
                service.ingest_file(source_file, source_root)

    def test_path_outside_source_root_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_root = Path(temp_dir) / "knowledge"
            source_root.mkdir()
            outside_file = write_file(Path(temp_dir) / "outside.md")
            service = KnowledgeIngestionService()

            with self.assertRaises(KnowledgeIngestionError):
                service.ingest_file(outside_file, source_root)

    def test_list_chunks_by_experiment_filters_correctly(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_root = Path(temp_dir) / "knowledge"
            muon_file = write_file(source_root / "muon.md")
            other_content = VALID_MARKDOWN.replace("muon_lifetime", "other_experiment")
            other_file = write_file(source_root / "other.md", other_content)
            repository = InMemoryKnowledgeRepository()
            service = KnowledgeIngestionService(repository)

            service.ingest_file(muon_file, source_root)
            service.ingest_file(other_file, source_root)

            chunks = repository.list_chunks_by_experiment("muon_lifetime")

            self.assertEqual(2, len(chunks))
            self.assertTrue(all(chunk.metadata["experiment_type"] == "muon_lifetime" for chunk in chunks))

    def test_reingesting_document_replaces_chunks_for_that_document(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_root = Path(temp_dir) / "knowledge"
            source_file = write_file(source_root / "test.md")
            repository = InMemoryKnowledgeRepository()
            service = KnowledgeIngestionService(repository)

            service.ingest_file(source_file, source_root)
            source_file.write_text(VALID_MARKDOWN.replace("## Details", "## Revised"), encoding="utf-8")
            service.ingest_file(source_file, source_root)

            self.assertEqual(1, len(repository.list_documents()))
            self.assertEqual(["Overview", "Revised"], [chunk.section_title for chunk in repository.list_chunks()])


if __name__ == "__main__":
    unittest.main()
