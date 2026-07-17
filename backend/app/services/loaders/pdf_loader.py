from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from .base import LoadedChunk, clean_text

# ---------------------------------------------------------------------------
# Heading heuristics — a line is treated as a heading if it:
#   (a) is entirely upper-case (and at least 3 chars), OR
#   (b) is short (≤ 70 chars) and ends without normal sentence punctuation
# ---------------------------------------------------------------------------
_RE_UPPER = re.compile(r"^[A-Z0-9 \t\-\/:&,\.]{3,}$")
_RE_SHORT_HEADING = re.compile(r"^.{3,70}$")
_SENTENCE_ENDINGS = {".", "?", "!", ";", ","}

# Detect table-like lines: two or more consecutive whitespace-separated tokens
# with a gap of ≥ 3 spaces (common in PDF text extraction of tables).
_RE_TABLE_ROW = re.compile(r"\S.*?   +\S")


def _is_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) < 3:
        return False
    if _RE_UPPER.match(stripped):
        return True
    if _RE_SHORT_HEADING.match(stripped) and stripped[-1] not in _SENTENCE_ENDINGS:
        # Treat short lines that don't end with sentence punctuation as headings
        # only if they appear to be title-case or all-caps words.
        words = stripped.split()
        if len(words) <= 7 and all(w[0].isupper() or w.isupper() for w in words if w.isalpha()):
            return True
    return False


def _convert_table_line(line: str) -> str:
    """Convert a whitespace-tabulated table line to 'Col1: Val1 | Col2: Val2' form.

    This is a best-effort heuristic for PDF-extracted tables that use
    multiple spaces as column separators.
    """
    # Split on 3+ spaces
    cells = [c.strip() for c in re.split(r"   +", line.strip()) if c.strip()]
    if len(cells) >= 2:
        return " | ".join(cells)
    return line


def load_pdf(path: Path) -> list[LoadedChunk]:
    try:
        reader = PdfReader(str(path))
    except (PdfReadError, OSError) as e:
        raise ValueError(f"Corrupted or invalid PDF: {path.name}") from e

    upload_ts = datetime.now(timezone.utc).isoformat()
    chunks: list[LoadedChunk] = []
    para_no = 0
    current_heading = ""

    for page_no, page in enumerate(reader.pages, start=1):
        try:
            raw = page.extract_text() or ""
        except Exception:  # noqa: BLE001
            raw = ""

        lines = raw.split("\n")
        # Group lines into semantic paragraphs within the page.
        # A paragraph boundary is: blank line OR a detected heading line.
        buffer: list[str] = []

        def _flush_buffer() -> None:
            nonlocal para_no
            block = clean_text(" ".join(buffer))
            if block:
                para_no += 1
                chunks.append(
                    LoadedChunk(
                        text=block,
                        metadata={
                            "document_name": path.name,
                            "page_number": page_no,
                            "paragraph_number": para_no,
                            "section_heading": current_heading,
                            "upload_timestamp": upload_ts,
                            "source_type": "pdf",
                        },
                    )
                )
            buffer.clear()

        for line in lines:
            stripped = line.strip()

            # Blank line → flush current paragraph
            if not stripped:
                _flush_buffer()
                continue

            # Table-like line → convert then add to buffer
            if _RE_TABLE_ROW.search(stripped):
                stripped = _convert_table_line(stripped)

            # Heading line → flush, update section, emit heading as its own chunk
            if _is_heading(stripped):
                _flush_buffer()
                current_heading = stripped
                # Emit the heading itself as a standalone chunk so it is
                # always retrievable even when the section body is long.
                para_no += 1
                chunks.append(
                    LoadedChunk(
                        text=stripped,
                        metadata={
                            "document_name": path.name,
                            "page_number": page_no,
                            "paragraph_number": para_no,
                            "section_heading": current_heading,
                            "upload_timestamp": upload_ts,
                            "source_type": "pdf",
                        },
                    )
                )
                continue

            buffer.append(stripped)

        # Flush remaining buffer at end of each page
        _flush_buffer()

    return chunks
