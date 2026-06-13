"""Knowledge ingestion service for Markdown sources."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Mapping

from .frontmatter import ParsedMarkdown, parse_frontmatter
from .markdown import chunk_markdown_sections, normalize_markdown_content, sha256_normalized_text
from .models import KnowledgeChunk, KnowledgeDocument
from .repository import InMemoryKnowledgeRepository, KnowledgeRepository


class KnowledgeIngestionError(ValueError):
    """Raised when knowledge ingestion cannot safely process an input."""


class KnowledgeIngestionService:
    """Parses Markdown knowledge files into in-memory document/chunk records."""

    def __init__(self, repository: KnowledgeRepository | None = None) -> None:
        self.repository = repository or InMemoryKnowledgeRepository()

    def ingest_file(self, path: str | Path, source_root: str | Path) -> KnowledgeDocument:
        resolved_file, resolved_root = self._resolve_markdown_file(path, source_root)
        raw_content = resolved_file.read_text(encoding="utf-8")
        normalized_content = normalize_markdown_content(raw_content)
        parsed = parse_frontmatter(normalized_content)
        source_path = self._source_path(resolved_file, resolved_root)
        checksum = sha256_normalized_text(normalized_content)

        document = self._build_document(source_path, checksum, parsed.metadata)
        chunks = self._build_chunks(document, parsed)

        self.repository.save_document(document)
        self.repository.save_chunks(chunks)
        return document

    def ingest_directory(self, source_root: str | Path) -> list[KnowledgeDocument]:
        root = Path(source_root).resolve()
        if not root.exists() or not root.is_dir():
            raise KnowledgeIngestionError(f"source_root must be an existing directory: {source_root}")

        documents: list[KnowledgeDocument] = []
        for path in sorted(root.rglob("*.md")):
            documents.append(self.ingest_file(path, root))

        return documents

    def _build_document(
        self,
        source_path: str,
        checksum: str,
        metadata: Mapping[str, str],
    ) -> KnowledgeDocument:
        return KnowledgeDocument(
            id=_document_id(source_path),
            source_path=source_path,
            title=metadata["title"],
            topic=metadata["topic"],
            experiment_type=metadata["experiment_type"],
            language=metadata["language"],
            version=metadata["version"],
            checksum=checksum,
            metadata=dict(metadata),
        )

    def _build_chunks(
        self,
        document: KnowledgeDocument,
        parsed: ParsedMarkdown,
    ) -> list[KnowledgeChunk]:
        chunk_metadata = {
            "source_path": document.source_path,
            "title": document.title,
            "topic": document.topic,
            "experiment_type": document.experiment_type,
            "language": document.language,
            "version": document.version,
            "teaching_level": parsed.metadata["teaching_level"],
            "status": parsed.metadata["status"],
            "source_type": parsed.metadata["source_type"],
        }

        chunks: list[KnowledgeChunk] = []
        for index, section in enumerate(chunk_markdown_sections(parsed.body), start=1):
            chunks.append(
                KnowledgeChunk(
                    id=_chunk_id(document.id, index, section.section_title),
                    document_id=document.id,
                    section_title=section.section_title,
                    chunk_text=section.chunk_text,
                    metadata=chunk_metadata,
                    version=document.version,
                )
            )

        if not chunks:
            raise KnowledgeIngestionError(f"No non-empty Markdown sections found in {document.source_path}")

        return chunks

    def _resolve_markdown_file(
        self,
        path: str | Path,
        source_root: str | Path,
    ) -> tuple[Path, Path]:
        root = Path(source_root).resolve()
        file_path = Path(path).resolve()

        if not root.exists() or not root.is_dir():
            raise KnowledgeIngestionError(f"source_root must be an existing directory: {source_root}")
        if not file_path.exists() or not file_path.is_file():
            raise KnowledgeIngestionError(f"Knowledge source file does not exist: {path}")
        if file_path.suffix.lower() != ".md":
            raise KnowledgeIngestionError("Knowledge ingestion only supports Markdown .md files.")

        try:
            file_path.relative_to(root)
        except ValueError as exc:
            raise KnowledgeIngestionError("Knowledge source file must be inside source_root.") from exc

        return file_path, root

    @staticmethod
    def _source_path(file_path: Path, source_root: Path) -> str:
        relative_path = file_path.relative_to(source_root).as_posix()
        if source_root.name:
            return f"{source_root.name}/{relative_path}"

        return relative_path


def _document_id(source_path: str) -> str:
    digest = hashlib.sha256(source_path.encode("utf-8")).hexdigest()[:16]
    return f"kdoc_{digest}"


def _chunk_id(document_id: str, index: int, section_title: str) -> str:
    digest = hashlib.sha256(f"{document_id}:{index}:{section_title}".encode("utf-8")).hexdigest()[:16]
    return f"chunk_{digest}"
