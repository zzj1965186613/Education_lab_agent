"""Knowledge ingestion foundation."""

from .frontmatter import ALLOWED_STATUSES, FrontmatterError, REQUIRED_METADATA_FIELDS, parse_frontmatter
from .ingestion import KnowledgeIngestionError, KnowledgeIngestionService
from .markdown import MarkdownSection, chunk_markdown_sections, normalize_markdown_content, sha256_normalized_text
from .models import KnowledgeChunk, KnowledgeDocument, KnowledgeValidationError
from .repository import (
    InMemoryKnowledgeRepository,
    KnowledgeRepository,
)

__all__ = [
    "ALLOWED_STATUSES",
    "FrontmatterError",
    "InMemoryKnowledgeRepository",
    "KnowledgeChunk",
    "KnowledgeDocument",
    "KnowledgeIngestionError",
    "KnowledgeIngestionService",
    "KnowledgeRepository",
    "KnowledgeValidationError",
    "MarkdownSection",
    "REQUIRED_METADATA_FIELDS",
    "chunk_markdown_sections",
    "normalize_markdown_content",
    "parse_frontmatter",
    "sha256_normalized_text",
]
