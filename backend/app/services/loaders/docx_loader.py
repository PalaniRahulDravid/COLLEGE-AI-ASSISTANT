from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.opc.exceptions import PackageNotFoundError

from .base import LoadedChunk, clean_text

# ---------------------------------------------------------------------------
# Heading style names recognised by python-docx.
# We treat any paragraph whose style name starts with one of these tokens
# as a section-heading boundary.
# ---------------------------------------------------------------------------
_HEADING_STYLE_PREFIXES = (
    "heading",
    "title",
    "subtitle",
)

# List-item style names — these are kept together within their section.
_LIST_STYLE_PREFIXES = (
    "list",
)


def _is_heading_style(style_name: str) -> bool:
    name = (style_name or "").lower()
    return any(name.startswith(p) for p in _HEADING_STYLE_PREFIXES)


def _is_list_style(style_name: str) -> bool:
    name = (style_name or "").lower()
    return any(name.startswith(p) for p in _LIST_STYLE_PREFIXES)


def load_docx(path: Path) -> list[LoadedChunk]:
    try:
        doc = Document(str(path))
    except PackageNotFoundError as e:
        raise ValueError(f"Corrupted or invalid DOCX: {path.name}") from e

    upload_ts = datetime.now(timezone.utc).isoformat()
    chunks: list[LoadedChunk] = []
    para_no = 0

    # ── Paragraph walk with heading-aware section grouping ────────────────
    # Strategy:
    #   • When a Heading paragraph is encountered → flush current buffer,
    #     start a new section under this heading.
    #   • Non-heading paragraphs accumulate in a buffer until the next
    #     heading or end-of-document.
    #   • The buffer is emitted as ONE LoadedChunk per section, keeping
    #     rules, policies, and bullet lists intact and semantically cohesive.

    current_heading: str = ""
    buffer: list[str] = []

    def _flush(heading: str) -> None:
        nonlocal para_no
        text = clean_text("\n".join(buffer))
        if text:
            para_no += 1
            chunks.append(
                LoadedChunk(
                    text=text,
                    metadata={
                        "document_name": path.name,
                        "paragraph_number": para_no,
                        "section_heading": heading,
                        "upload_timestamp": upload_ts,
                        "source_type": "docx",
                    },
                )
            )
        buffer.clear()

    for para in doc.paragraphs:
        style_name = para.style.name if para.style else ""
        text = clean_text(para.text or "")

        if not text:
            continue

        if _is_heading_style(style_name):
            # Flush whatever was buffered under the previous heading
            _flush(current_heading)
            # Update the active heading
            current_heading = text
            # Emit the heading itself as a standalone chunk so it is
            # searchable even if the section body is long.
            para_no += 1
            chunks.append(
                LoadedChunk(
                    text=text,
                    metadata={
                        "document_name": path.name,
                        "paragraph_number": para_no,
                        "section_heading": text,
                        "upload_timestamp": upload_ts,
                        "source_type": "docx",
                    },
                )
            )
        else:
            # Normal paragraph or list item — accumulate in buffer
            buffer.append(text)

    # Flush final section
    _flush(current_heading)

    # ── Tables ────────────────────────────────────────────────────────────
    # Each table row becomes its own LoadedChunk (consistent with previous
    # behaviour; tables are not accumulated into sections because they are
    # already self-contained).
    for t_idx, table in enumerate(doc.tables, start=1):
        for r_idx, row in enumerate(table.rows, start=1):
            cells = [clean_text(c.text) for c in row.cells]
            row_text = " | ".join(c for c in cells if c)
            if not row_text:
                continue
            para_no += 1
            chunks.append(
                LoadedChunk(
                    text=row_text,
                    metadata={
                        "document_name": path.name,
                        "paragraph_number": para_no,
                        "table_index": t_idx,
                        "row_index": r_idx,
                        "section_heading": current_heading,
                        "upload_timestamp": upload_ts,
                        "source_type": "docx-table",
                    },
                )
            )

    return chunks
