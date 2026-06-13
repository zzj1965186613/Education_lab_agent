"""Markdown normalization and semantic chunking helpers."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re


HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


@dataclass(frozen=True)
class MarkdownSection:
    section_title: str
    chunk_text: str


def normalize_markdown_content(content: str) -> str:
    """Normalize content so checksums are stable across line endings."""

    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in normalized.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()

    if not lines:
        return ""

    return "\n".join(lines) + "\n"


def sha256_normalized_text(content: str) -> str:
    normalized = normalize_markdown_content(content)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def chunk_markdown_sections(body: str) -> list[MarkdownSection]:
    """Chunk Markdown body by semantic headings at level 2 or deeper."""

    normalized_body = normalize_markdown_content(body)
    sections: list[MarkdownSection] = []
    current_title: str | None = None
    current_lines: list[str] = []
    in_fenced_block = False

    for line in normalized_body.splitlines():
        if line.strip().startswith("```"):
            in_fenced_block = not in_fenced_block

        heading = None if in_fenced_block else HEADING_PATTERN.match(line)
        if heading is not None and len(heading.group(1)) >= 2:
            _append_section(sections, current_title, current_lines)
            current_title = _clean_heading_title(heading.group(2))
            current_lines = []
            continue

        if current_title is not None:
            current_lines.append(line)

    _append_section(sections, current_title, current_lines)
    return sections


def _append_section(
    sections: list[MarkdownSection],
    section_title: str | None,
    lines: list[str],
) -> None:
    if section_title is None:
        return

    chunk_text = "\n".join(lines).strip()
    if not chunk_text:
        return

    sections.append(MarkdownSection(section_title=section_title, chunk_text=chunk_text))


def _clean_heading_title(raw_title: str) -> str:
    return raw_title.strip().strip("#").strip()
