from fastapi import APIRouter

router = APIRouter()


@router.get("/dashboard")
def dashboard() -> dict:
    return {
        "documents": {"uploaded": 128, "indexed": 126, "pending": 2},
        "chunks": 14392,
        "sessions_today": 34,
        "config": {
            "embedding_model": "all-MiniLM-L6-v2",
            "vector_db": "ChromaDB",
            "llm": "Gemini 1.5 Flash",
        },
        "latency_ms": 1800,
    }
