"""RAG retrieval service over ingested knowledge chunks."""

from __future__ import annotations

from backend.app.knowledge import KnowledgeChunk, KnowledgeRepository

from .models import KnowledgeRef, RetrievalQuery, RetrievalResult
from .scoring import score_chunk


class RagRetrievalService:
    """Retrieves citation-ready knowledge chunks from a repository."""

    def __init__(self, repository: KnowledgeRepository) -> None:
        self.repository = repository

    def retrieve(self, query: RetrievalQuery) -> list[RetrievalResult]:
        candidates = [
            chunk
            for chunk in self.repository.list_chunks()
            if self._matches_metadata_filters(chunk, query)
        ]

        scored_results = [
            self._build_result(chunk, score_chunk(query.query_text, chunk))
            for chunk in candidates
        ]

        if query.query_text:
            scored_results = [result for result in scored_results if result.score > 0]

        scored_results.sort(
            key=lambda result: (
                -result.score,
                result.source_path,
                result.section_title,
                result.chunk_id,
            )
        )
        return scored_results[: query.top_k]

    def _matches_metadata_filters(self, chunk: KnowledgeChunk, query: RetrievalQuery) -> bool:
        metadata = chunk.metadata
        if metadata.get("status") not in query.allowed_statuses:
            return False
        if query.experiment_type is not None and metadata.get("experiment_type") != query.experiment_type:
            return False
        if query.topic is not None and metadata.get("topic") != query.topic:
            return False
        if query.language is not None and metadata.get("language") != query.language:
            return False
        if query.version is not None and metadata.get("version") != query.version:
            return False

        return True

    def _build_result(self, chunk: KnowledgeChunk, score: float) -> RetrievalResult:
        source_path = self._metadata_string(chunk, "source_path")
        version = self._metadata_string(chunk, "version") or chunk.version
        knowledge_ref = KnowledgeRef(
            knowledge_chunk_id=chunk.id,
            source_path=source_path,
            section_title=chunk.section_title,
            version=version,
        )
        return RetrievalResult(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            source_path=source_path,
            section_title=chunk.section_title,
            chunk_text=chunk.chunk_text,
            score=score,
            metadata=chunk.metadata,
            knowledge_ref=knowledge_ref,
        )

    @staticmethod
    def _metadata_string(chunk: KnowledgeChunk, key: str) -> str:
        value = chunk.metadata.get(key)
        return value if isinstance(value, str) else ""
