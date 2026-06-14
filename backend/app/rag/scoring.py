"""Deterministic keyword scoring for early RAG retrieval."""

from __future__ import annotations

from collections import Counter
import re
from typing import Mapping

from backend.app.knowledge import KnowledgeChunk


TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_]+")
PHRASE_BOOST = 5.0
TERM_MATCH_WEIGHT = 2.0
SECTION_TITLE_WEIGHT = 3.0
DOCUMENT_TITLE_WEIGHT = 1.5
TOPIC_WEIGHT = 1.0


def normalize_text(value: str) -> str:
    """Normalize text for deterministic matching."""

    return value.casefold()


def tokenize(value: str) -> tuple[str, ...]:
    """Tokenize ASCII-oriented teaching text without external NLP dependencies."""

    return tuple(match.group(0).casefold() for match in TOKEN_PATTERN.finditer(value))


def score_chunk(query_text: str, chunk: KnowledgeChunk) -> float:
    """Score a chunk with exact token matching plus phrase and metadata boosts."""

    normalized_query = normalize_text(query_text.strip())
    query_tokens = tokenize(normalized_query)
    if not normalized_query or not query_tokens:
        return 0.0

    text_tokens = Counter(tokenize(chunk.chunk_text))
    score = sum(text_tokens[token] * TERM_MATCH_WEIGHT for token in query_tokens)

    if normalized_query in normalize_text(chunk.chunk_text):
        score += PHRASE_BOOST

    score += _metadata_token_boost(query_tokens, chunk.section_title, SECTION_TITLE_WEIGHT)
    score += _metadata_token_boost(query_tokens, _metadata_value(chunk.metadata, "title"), DOCUMENT_TITLE_WEIGHT)
    score += _metadata_token_boost(query_tokens, _metadata_value(chunk.metadata, "topic"), TOPIC_WEIGHT)

    return float(score)


def _metadata_token_boost(query_tokens: tuple[str, ...], value: str, weight: float) -> float:
    metadata_tokens = set(tokenize(value))
    if not metadata_tokens:
        return 0.0

    return sum(weight for token in set(query_tokens) if token in metadata_tokens)


def _metadata_value(metadata: Mapping[str, object], key: str) -> str:
    value = metadata.get(key)
    return value if isinstance(value, str) else ""
