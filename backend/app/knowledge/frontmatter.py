"""Simple frontmatter parsing for Markdown knowledge sources."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


REQUIRED_METADATA_FIELDS = (
    "title",
    "topic",
    "experiment_type",
    "teaching_level",
    "language",
    "version",
    "status",
    "source_type",
)

ALLOWED_STATUSES = frozenset({"approved", "draft_review_required", "deprecated"})


class FrontmatterError(ValueError):
    """Raised when Markdown frontmatter violates the knowledge contract."""


@dataclass(frozen=True)
class ParsedMarkdown:
    metadata: dict[str, str]
    body: str


def parse_frontmatter(content: str) -> ParsedMarkdown:
    """Parse simple YAML-like frontmatter from Markdown content.

    This parser intentionally supports only the current knowledge-source shape:
    a leading ``---`` block containing ``key: value`` pairs. It is not a YAML
    parser and does not support nested structures or block scalars.
    """

    normalized = _normalize_line_endings(content)
    lines = normalized.split("\n")
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("Markdown knowledge files must start with frontmatter delimiter '---'.")

    closing_index = _find_closing_delimiter(lines)
    metadata = _parse_metadata_lines(lines[1:closing_index])
    validate_required_metadata(metadata)

    body = "\n".join(lines[closing_index + 1 :]).strip()
    if not body:
        raise FrontmatterError("Markdown knowledge files must contain body content after frontmatter.")

    return ParsedMarkdown(metadata=metadata, body=body)


def validate_required_metadata(metadata: Mapping[str, str]) -> None:
    missing_fields = [field for field in REQUIRED_METADATA_FIELDS if not metadata.get(field)]
    if missing_fields:
        raise FrontmatterError(f"Missing required frontmatter metadata: {', '.join(missing_fields)}")

    status = metadata["status"]
    if status not in ALLOWED_STATUSES:
        raise FrontmatterError(f"Unsupported knowledge status: {status!r}")


def _normalize_line_endings(content: str) -> str:
    return content.replace("\r\n", "\n").replace("\r", "\n")


def _find_closing_delimiter(lines: list[str]) -> int:
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return index

    raise FrontmatterError("Markdown frontmatter must end with delimiter '---'.")


def _parse_metadata_lines(lines: list[str]) -> dict[str, str]:
    metadata: dict[str, str] = {}
    for line_number, line in enumerate(lines, start=2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if ":" not in stripped:
            raise FrontmatterError(f"Malformed frontmatter line {line_number}: expected 'key: value'.")

        key, raw_value = stripped.split(":", 1)
        key = key.strip()
        value = _strip_quotes(raw_value.strip())
        if not key:
            raise FrontmatterError(f"Malformed frontmatter line {line_number}: key is empty.")
        if not value:
            raise FrontmatterError(f"Malformed frontmatter line {line_number}: value is empty.")
        if key in metadata:
            raise FrontmatterError(f"Duplicate frontmatter key: {key}")

        metadata[key] = value

    return metadata


def _strip_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]

    return value
