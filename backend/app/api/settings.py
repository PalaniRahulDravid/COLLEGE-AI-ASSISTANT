from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter()


@router.get("/settings")
def read_settings() -> dict:
    s = get_settings()
    return {
        "embedding_model": s.embedding_model,
        "chunk_size": s.chunk_size,
        "chunk_overlap": s.chunk_overlap,
        "gemini_configured": bool(s.gemini_api_key),
    }
