"""End-to-end RAG orchestration.

Ingest: load → clean → chunk → embed → upsert into Chroma.
Answer: normalize query → classify type → dynamic top-k retrieve →
        score filter → build typed prompt → Gemini → cite sources.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.chunker import chunk_loaded
from app.services.embeddings import get_embedder
from app.services.llm import GeminiError, generate_answer
from app.services.loaders import load_document
from app.services.prompts import NO_ANSWER, build_rag_prompt
from app.services.vectordb import get_vector_store
from app.services.vectordb.store import RetrievedChunk

log = get_logger(__name__)

# Below this retrieval similarity we treat the corpus as "no relevant match".
MIN_SCORE = 0.25

# Hard cap: never retrieve more than this many chunks in one query.
# Prevents runaway on huge collections while still covering large Excel sheets.
_TOP_K_HARD_CAP = 500

# ---------------------------------------------------------------------------
# Regex patterns to strip any source-citation markup the LLM might echo back.
# These are belt-and-suspenders; the prompt already forbids them.
# Pattern A: [Source N | ...] or [Source N]
_RE_BRACKET_SOURCE = re.compile(r"\s*\[Source\s+[^\]]*\]\s*", re.IGNORECASE)
# Pattern B: (Source N | ...) or (Source: file.pdf) or (Source N)
_RE_PAREN_SOURCE = re.compile(r"\s*\(Source[^)]*\)\s*", re.IGNORECASE)
# Pattern C: orphaned metadata fragments like "document=x.pdf" or "paragraph=3"
_RE_META_FRAGMENT = re.compile(
    r"\s*(?:document|sheet|paragraph|section)=[^\s,;)\]]+\s*", re.IGNORECASE
)

# ---------------------------------------------------------------------------
# Query normalisation — abbreviation / synonym expansion table.
# Keys are lowercase; values are their canonical expanded forms.
# Applied BEFORE embedding so that abbreviation variants land in the same
# neighbourhood as the full terms used in indexed document text.
# ---------------------------------------------------------------------------
_SYNONYMS: dict[str, str] = {
    # CRT variants
    "crt": "CRT Campus Recruitment Training",
    "campus recruitment training": "CRT Campus Recruitment Training",
    "campus recruitment": "CRT Campus Recruitment Training",
    "recruitment training": "CRT Campus Recruitment Training",
    "interested for crt": "CRT willing",
    "interested in crt": "CRT willing",
    "ready for crt": "CRT willing",
    "willing for crt": "CRT willing",
    "crt interested": "CRT willing",
    "crt willing": "CRT willing",
    # Hosteler variants
    "hosteller": "Hosteler",
    "hostelite": "Hosteler",
    "hostel student": "Hosteler",
    "hostel students": "Hosteler",
    # Day scholar variants
    "day scholar": "Day Scholar",
    "day scholars": "Day Scholar",
    "day-scholar": "Day Scholar",
    "ds": "Day Scholar",
}

# ---------------------------------------------------------------------------
# Query type detection — keyword sets for each type.
# ---------------------------------------------------------------------------
_AGGREGATE_PATTERNS = re.compile(
    r"\b(how many|count\b|total number|total count|total of|how much)\b",
    re.IGNORECASE,
)
_LISTING_PATTERNS = re.compile(
    r"\b(list all|give me all|show all|all students|all records|all entries"
    r"|give all|fetch all|display all|enumerate)\b",
    re.IGNORECASE,
)
# Roll-number pattern: digits-letter-digits common in Indian colleges (e.g. 23B21A4501)
_ROLL_PATTERN = re.compile(r"\b\d{2}[A-Za-z]\d{2}[A-Za-z]\d{4}\b")


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------
@dataclass
class IngestResult:
    document_name: str
    chunks_created: int
    duration_ms: int


@dataclass
class Citation:
    document_name: str
    sheet_name: str | None
    paragraph_number: int | None
    score: float


@dataclass
class AnswerResult:
    answer: str
    citations: list[Citation]
    retrieval_ms: int
    generation_ms: int


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------

def _normalize_query(question: str) -> str:
    """Expand abbreviations and normalise synonyms in the query.

    This is done at the *character* level using a simple longest-match
    replacement so that multi-word synonyms take priority over single-word
    ones.  The original casing of the rest of the query is preserved.
    """
    lower = question.lower()

    # Try multi-word matches first (longest first to avoid partial matches)
    for phrase in sorted(_SYNONYMS, key=len, reverse=True):
        if phrase in lower:
            canonical = _SYNONYMS[phrase]
            # Replace case-insensitively while keeping the surrounding text
            pattern = re.compile(re.escape(phrase), re.IGNORECASE)
            question = pattern.sub(canonical, question)
            lower = question.lower()

    return question.strip()


def _detect_query_type(question: str) -> str:
    """Classify the query into one of four types.

    Returns: "aggregate" | "listing" | "lookup" | "policy"

    Priority:
        1. aggregate — "how many", "count", "total"
        2. listing   — "list all", "show all", "give me all"
        3. lookup    — specific name / roll number / single-record retrieval
        4. policy    — default catch-all
    """
    if _AGGREGATE_PATTERNS.search(question):
        return "aggregate"
    if _LISTING_PATTERNS.search(question):
        return "listing"
    # Lookup signals: roll-number pattern OR explicit "roll number" phrase
    if _ROLL_PATTERN.search(question):
        return "lookup"
    if re.search(r"\broll\s+number\b", question, re.IGNORECASE):
        return "lookup"
    # Name heuristic: detect ≥ 2 proper-name-like words.
    # Covers both Title-Case ("Nunna Karthik") and ALL-CAPS ("NUNNA KARTHIK").
    name_words = re.findall(
        r"\b(?:[A-Z][a-z]{1,}|[A-Z]{2,})\b",
        question,
    )
    # Exclude common sentence-starter words that are not names
    _STOPWORDS = {
        "What", "What's", "Which", "Where", "When", "Why", "How", "Who", "Whose",
        "Is", "Are", "Was", "Were", "Can", "Could", "Do", "Does", "Did",
        "Give", "List", "Show", "Find", "Tell", "Get", "Fetch",
        "The", "This", "That", "These", "Those", "A", "An",
        "CRT", "AI", "DS", "OR", "AND",
    }
    name_candidates = [w for w in name_words if w not in _STOPWORDS]
    if len(name_candidates) >= 2:
        return "lookup"
    return "policy"


def _compute_top_k(query_type: str) -> int:
    """Return the appropriate top_k for the given query type."""
    settings = get_settings()
    mapping = {
        "aggregate": settings.top_k_aggregate,
        "listing": settings.top_k_listing,
        "lookup": settings.top_k_lookup,
        "policy": settings.top_k_policy,
    }
    raw = mapping.get(query_type, settings.top_k)
    return min(raw, _TOP_K_HARD_CAP)


def _compute_max_tokens(query_type: str) -> int:
    """Return the Gemini max_output_tokens budget for the given query type."""
    if query_type in ("aggregate", "listing"):
        return 2048
    return 1024


# ---------------------------------------------------------------------------
# Ingestion
# ---------------------------------------------------------------------------

def ingest_document(path: str | Path) -> IngestResult:
    settings = get_settings()
    p = Path(path)
    log.info("Ingesting document: %s", p.name)
    t0 = time.perf_counter()

    loaded = load_document(p)
    if not loaded:
        raise ValueError(f"Document is empty: {p.name}")

    chunks = chunk_loaded(
        loaded, chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap
    )
    if not chunks:
        raise ValueError(f"No chunks produced from: {p.name}")
    log.info("Chunked %s → %d chunks", p.name, len(chunks))

    embedder = get_embedder()
    embeddings = embedder.embed([c.text for c in chunks])
    log.info("Embedded %d chunks", len(embeddings))

    store = get_vector_store()
    store.delete_by_document(p.name)  # replace-on-reingest
    store.add(
        ids=[c.id for c in chunks],
        embeddings=embeddings,
        documents=[c.text for c in chunks],
        metadatas=[_sanitize_meta(c.metadata) for c in chunks],
    )
    dur = int((time.perf_counter() - t0) * 1000)
    log.info("Indexed %s in %dms", p.name, dur)
    return IngestResult(document_name=p.name, chunks_created=len(chunks), duration_ms=dur)


def reindex_all() -> list[IngestResult]:
    settings = get_settings()
    docs_dir = Path(settings.documents_dir)
    results: list[IngestResult] = []
    for f in sorted(docs_dir.glob("*")):
        if f.suffix.lower() not in {".docx", ".xlsx", ".xlsm", ".pdf"}:
            continue
        try:
            results.append(ingest_document(f))
        except Exception as e:  # noqa: BLE001
            log.error("Failed to index %s: %s", f.name, e)
    return results


# ---------------------------------------------------------------------------
# Answer
# ---------------------------------------------------------------------------

def answer_question(question: str) -> AnswerResult:
    settings = get_settings()
    question = (question or "").strip()
    if not question:
        raise ValueError("Question is empty.")

    embedder = get_embedder()
    store = get_vector_store()

    # ── Step 1: Normalize query ───────────────────────────────────────────
    normalized = _normalize_query(question)
    if normalized != question:
        log.info("Query normalized: %r → %r", question, normalized)

    # ── Step 2: Detect query type & compute retrieval parameters ──────────
    query_type = _detect_query_type(normalized)
    top_k = _compute_top_k(query_type)
    max_tokens = _compute_max_tokens(query_type)
    log.info(
        "Query type=%s | top_k=%d | max_tokens=%d | query=%r",
        query_type, top_k, max_tokens, normalized,
    )

    # ── Step 3: Embed (use normalized query for better synonym alignment) ─
    t0 = time.perf_counter()
    # Cap top_k to collection size to avoid Chroma errors on small collections
    collection_size = store.count()
    effective_top_k = min(top_k, collection_size) if collection_size > 0 else top_k
    if effective_top_k == 0:
        return AnswerResult(
            answer=NO_ANSWER, citations=[], retrieval_ms=0, generation_ms=0
        )

    q_vec = embedder.embed_one(normalized)
    retrieved = store.query(q_vec, top_k=effective_top_k)
    retrieval_ms = int((time.perf_counter() - t0) * 1000)

    # ── Step 4: Diagnostic logging ────────────────────────────────────────
    if retrieved:
        scores = [c.score for c in retrieved]
        doc_names = list({c.metadata.get("document_name", "?") for c in retrieved})
        context_chars = sum(len(c.text) for c in retrieved)
        log.info(
            "Retrieved %d chunks in %dms | score_range=[%.3f, %.3f] | "
            "docs=%s | context_chars=%d",
            len(retrieved),
            retrieval_ms,
            min(scores),
            max(scores),
            doc_names,
            context_chars,
        )
    else:
        log.info("Retrieved 0 chunks in %dms", retrieval_ms)

    # ── Step 5: Score filter ──────────────────────────────────────────────
    relevant = [c for c in retrieved if c.score >= MIN_SCORE]
    log.info(
        "After score filter (>= %.2f): %d/%d chunks pass",
        MIN_SCORE, len(relevant), len(retrieved),
    )

    if not relevant:
        return AnswerResult(
            answer=NO_ANSWER, citations=[], retrieval_ms=retrieval_ms, generation_ms=0
        )

    # ── Step 6: Build prompt & generate ───────────────────────────────────
    prompt = build_rag_prompt(normalized, relevant, query_type=query_type)
    t1 = time.perf_counter()
    try:
        answer = generate_answer(prompt, max_tokens=max_tokens)
    except GeminiError as e:
        log.error("Gemini failure: %s", e)
        raise
    generation_ms = int((time.perf_counter() - t1) * 1000)
    log.info("Generated answer in %dms | query_type=%s", generation_ms, query_type)

    answer = _clean_answer(answer)

    if _is_no_answer(answer):
        return AnswerResult(
            answer=NO_ANSWER,
            citations=[],
            retrieval_ms=retrieval_ms,
            generation_ms=generation_ms,
        )

    result = AnswerResult(
        answer=answer,
        citations=[_to_citation(c) for c in relevant],
        retrieval_ms=retrieval_ms,
        generation_ms=generation_ms,
    )
    log.info(
        "Chat completed: retrieve=%dms generate=%dms citations=%d query_type=%s",
        retrieval_ms,
        generation_ms,
        len(result.citations),
        query_type,
    )
    return result


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clean_answer(text: str) -> str:
    """Strip all source-citation markup the LLM may have emitted."""
    cleaned = _RE_BRACKET_SOURCE.sub(" ", text)
    cleaned = _RE_PAREN_SOURCE.sub(" ", cleaned)
    cleaned = _RE_META_FRAGMENT.sub(" ", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


def _is_no_answer(text: str) -> bool:
    t = text.strip().lower().rstrip(".")
    return t == NO_ANSWER.lower().rstrip(".")


def _to_citation(c: RetrievedChunk) -> Citation:
    m = c.metadata or {}
    return Citation(
        document_name=m.get("document_name", "unknown"),
        sheet_name=m.get("sheet_name"),
        paragraph_number=m.get("paragraph_number"),
        score=round(c.score, 4),
    )


def _sanitize_meta(meta: dict) -> dict:
    """Chroma metadata values must be str/int/float/bool."""
    out: dict = {}
    for k, v in meta.items():
        if v is None:
            continue
        if isinstance(v, (str, int, float, bool)):
            out[k] = v
        else:
            out[k] = str(v)
    return out
