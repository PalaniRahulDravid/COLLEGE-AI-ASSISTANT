from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter()


@router.get("/settings")
def read_settings() -> dict:
    s = get_settings()
    return {
        "embedding_model": s.embedding_model,
        "llm_model": s.gemini_model,
        "chunk_size": s.chunk_size,
        "chunk_overlap": s.chunk_overlap,
        "top_k": s.top_k,
        "gemini_configured": bool(s.gemini_api_key),
        "vector_db": "ChromaDB",
        "chroma_persist_dir": s.chroma_persist_dir,
    }
