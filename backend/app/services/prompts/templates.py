"""Prompt templates for grounded RAG generation.

build_rag_prompt() now accepts an optional query_type parameter so that
the system instructions can be tailored to the nature of the question:

  - "aggregate"  → instruct Gemini to count every item exactly
  - "listing"    → instruct Gemini to list every item without omitting any
  - "lookup"     → instruct Gemini to return the complete record for the match
  - "policy"     → default; be concise and factual (original behaviour)
"""
from __future__ import annotations

from app.services.vectordb.store import RetrievedChunk

NO_ANSWER = "I couldn't find this information in the uploaded college documents."

# ---------------------------------------------------------------------------
# Query-type-specific instruction blocks appended after the shared rules.
# ---------------------------------------------------------------------------
_INSTRUCTIONS_AGGREGATE = """\
- The context contains structured data records. COUNT every matching record.
- Do NOT estimate or approximate. Return the EXACT number from the context.
- After stating the count, you may briefly list all matching names if they fit.
- Do NOT say "approximately" or "around". Give the precise number."""

_INSTRUCTIONS_LISTING = """\
- The context contains structured data records. LIST EVERY matching record.
- Do NOT summarize, abbreviate, or omit any item. Return the COMPLETE list.
- Format each record on its own line for readability.
- If the list is long, still include every single entry — do not truncate."""

_INSTRUCTIONS_LOOKUP = """\
- Find the exact record that matches the query.
- Return ALL available fields for the matched record (name, roll number, branch, etc.).
- Do NOT guess or infer values not present in the context."""

_INSTRUCTIONS_POLICY = """\
- Be concise, factual, and helpful.
- If the context contains a rule list or policy, return it in full — never omit items.
- Never summarize a numbered or bulleted list; reproduce it completely."""

_TYPE_INSTRUCTIONS: dict[str, str] = {
    "aggregate": _INSTRUCTIONS_AGGREGATE,
    "listing": _INSTRUCTIONS_LISTING,
    "lookup": _INSTRUCTIONS_LOOKUP,
    "policy": _INSTRUCTIONS_POLICY,
}


def _format_source_tag(meta: dict) -> str:
    doc = meta.get("document_name", "unknown")
    sheet = meta.get("sheet_name")
    para = meta.get("paragraph_number")
    section = meta.get("section_heading")
    parts = [f"document={doc}"]
    if sheet:
        parts.append(f"sheet={sheet}")
    if section:
        parts.append(f"section={section}")
    if para is not None:
        parts.append(f"paragraph={para}")
    return ", ".join(parts)


def build_rag_prompt(
    question: str,
    contexts: list[RetrievedChunk],
    *,
    query_type: str = "policy",
) -> str:
    """Build the full RAG prompt for Gemini.

    Args:
        question:   The user's question (already normalized by the pipeline).
        contexts:   Retrieved and filtered chunks from ChromaDB.
        query_type: One of "aggregate", "listing", "lookup", "policy".
                    Defaults to "policy" for backward compatibility.
    """
    context_blocks = []
    for i, c in enumerate(contexts, start=1):
        tag = _format_source_tag(c.metadata)
        context_blocks.append(f"[Source {i} | {tag}]\n{c.text}")
    context_str = "\n\n".join(context_blocks) if context_blocks else "(no context available)"

    # Pick the instruction block for this query type; fall back to policy.
    type_instructions = _TYPE_INSTRUCTIONS.get(query_type, _INSTRUCTIONS_POLICY)

    return f"""You are a college information assistant. Answer STRICTLY using the provided context from official college documents.

Context:
{context_str}

Question:
{question}

Instructions:
- Answer ONLY using facts present in the Context above.
- Do NOT use outside knowledge, assumptions, or general training data.
- If the Context does not contain the answer, reply with EXACTLY this sentence and nothing else:
  {NO_ANSWER}
- If the context contains Excel row records, treat those records as the definitive ground truth.
- Write your answer as clean, natural language ONLY.
- NEVER include source references, citations, or tags of any kind inside your answer.
- Do NOT write anything like "(Source 1 | document=...)", "[Source 1]", "(Source: file.pdf)", or "document=..." in your answer.
- Citations are shown to the user separately — your answer text must contain ZERO citation markup.
- Do not fabricate document names, numbers, dates, or policies.
{type_instructions}

Answer:"""
