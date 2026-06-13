"""Knowledge repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import KnowledgeChunk, KnowledgeDocument


class KnowledgeRepository(Protocol):
    """Storage-independent repository for ingested knowledge records."""

    def save_document(self, document: KnowledgeDocument) -> KnowledgeDocument:
        """Persist or replace a knowledge document."""

    def save_chunks(self, chunks: list[KnowledgeChunk]) -> list[KnowledgeChunk]:
        """Persist or replace chunk records."""

    def list_documents(self) -> list[KnowledgeDocument]:
        """List documents in insertion order."""

    def list_chunks(self) -> list[KnowledgeChunk]:
        """List chunks in insertion order."""

    def list_chunks_by_experiment(self, experiment_type: str) -> list[KnowledgeChunk]:
        """List chunks for an experiment type in insertion order."""


class InMemoryKnowledgeRepository:
    """In-memory repository for tests and early ingestion validation."""

    def __init__(self) -> None:
        self._documents: dict[str, KnowledgeDocument] = {}
        self._document_order: list[str] = []
        self._chunks: dict[str, KnowledgeChunk] = {}
        self._chunk_order: list[str] = []

    def save_document(self, document: KnowledgeDocument) -> KnowledgeDocument:
        if document.id not in self._documents:
            self._document_order.append(document.id)

        self._documents[document.id] = document
        return document

    def save_chunks(self, chunks: list[KnowledgeChunk]) -> list[KnowledgeChunk]:
        document_ids = {chunk.document_id for chunk in chunks}
        if document_ids:
            self._remove_chunks_for_documents(document_ids)

        for chunk in chunks:
            if chunk.id not in self._chunks:
                self._chunk_order.append(chunk.id)
            self._chunks[chunk.id] = chunk

        return list(chunks)

    def list_documents(self) -> list[KnowledgeDocument]:
        return [self._documents[document_id] for document_id in self._document_order]

    def list_chunks(self) -> list[KnowledgeChunk]:
        return [self._chunks[chunk_id] for chunk_id in self._chunk_order]

    def list_chunks_by_experiment(self, experiment_type: str) -> list[KnowledgeChunk]:
        return [
            chunk
            for chunk in self.list_chunks()
            if chunk.metadata.get("experiment_type") == experiment_type
        ]

    def _remove_chunks_for_documents(self, document_ids: set[str]) -> None:
        retained_order: list[str] = []
        for chunk_id in self._chunk_order:
            chunk = self._chunks[chunk_id]
            if chunk.document_id in document_ids:
                del self._chunks[chunk_id]
            else:
                retained_order.append(chunk_id)

        self._chunk_order = retained_order
