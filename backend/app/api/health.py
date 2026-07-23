from fastapi import APIRouter, Response
from app.core.config import get_settings
from app.db import mongo_available

router = APIRouter()


@router.get("/health")
def liveness() -> dict:
    """Liveness probe — returns HTTP 200 if the process is running."""
    settings = get_settings()
    return {
        "status": "ok",
        "version": "1.3.0",
        "env": settings.app_env,
    }


@router.get("/health/ready")
@router.get("/ready")
def readiness(response: Response) -> dict:
    """Readiness probe — verifies core services (MongoDB, ChromaDB, Gemini)."""
    settings = get_settings()
    mongo_ok, mongo_err = mongo_available()

    chroma_ok = False
    chroma_count = 0
    try:
        from app.services.vectordb import get_vector_store
        store = get_vector_store()
        chroma_count = store.count()
        chroma_ok = True
    except Exception as e:  # noqa: BLE001
        chroma_err = str(e)

    gemini_ok = bool(settings.gemini_api_key)

    is_ready = mongo_ok and chroma_ok and gemini_ok

    if not is_ready:
        response.status_code = 503

    return {
        "status": "ready" if is_ready else "unhealthy",
        "mongodb": {"connected": mongo_ok, "error": mongo_err},
        "chromadb": {"ready": chroma_ok, "item_count": chroma_count},
        "gemini": {"configured": gemini_ok},
    }

