from pathlib import Path

from fastapi import APIRouter

from app.core.config import get_settings
from app.services.vectordb import get_vector_store

router = APIRouter()


@router.get("/dashboard")
def dashboard() -> dict:
    settings = get_settings()
    store = get_vector_store()
    documents = store.list_documents()
    on_disk = sum(
        1 for f in Path(settings.documents_dir).glob("*") if f.suffix.lower() in {".docx", ".xlsx", ".xlsm"}
    )
    return {
        "documents": {
            "uploaded": on_disk,
            "indexed": len(documents),
            "pending": max(0, on_disk - len(documents)),
        },
        "chunks": store.count(),
        "sessions_today": 0,
        "config": {
            "embedding_model": settings.embedding_model,
            "vector_db": "ChromaDB",
            "llm": settings.gemini_model,
        },
        "latency_ms": 0,
    }
