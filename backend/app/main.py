"""FastAPI entrypoint for the KIET AI Assistant backend.

Run locally with:
    uvicorn app.main:app --reload --port 8000
"""
from fastapi import Depends, FastAPI

from app.middleware.auth import require_admin, require_any_authenticated
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    admins as admins_api,
    auth as auth_api,
    chat,
    chats,
    dashboard,
    documents,
    health,
    settings as settings_api,
    status as status_api,
    students as students_api,
)
from app.middleware.auth import require_super_admin
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.db import mongo_available
from app.services.auth_service import bootstrap_super_admin

setup_logging()
log = get_logger(__name__)
settings = get_settings()

app = FastAPI(
    title="KIET AI Assistant API",
    version="1.2.0",
    description=(
        "Production RAG assistant grounded in college documents. "
        "Auth: JWT + RBAC. Metadata & chats: MongoDB. Embeddings: ChromaDB. LLM: Gemini."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(auth_api.router)
_admin_dep = [Depends(require_admin)]
_auth_dep = [Depends(require_any_authenticated)]

app.include_router(status_api.router, tags=["status"], dependencies=_admin_dep)
app.include_router(dashboard.router, tags=["dashboard"], dependencies=_admin_dep)
app.include_router(documents.router, tags=["documents"], dependencies=_admin_dep)
app.include_router(settings_api.router, tags=["settings"], dependencies=_admin_dep)
app.include_router(chat.router, tags=["chat"], dependencies=_auth_dep)
app.include_router(chats.router, dependencies=_auth_dep)
app.include_router(admins_api.router, dependencies=[Depends(require_super_admin)])
app.include_router(students_api.router, dependencies=_admin_dep)


@app.on_event("startup")
def _startup_diagnostics() -> None:
    ok, err = mongo_available()
    if ok:
        log.info("MongoDB: connected (%s)", settings.mongodb_db)
        # Ensure per-user chat isolation indexes exist (idempotent).
        try:
            from app.repositories import chats as _chats_repo
            from app.repositories import messages as _messages_repo
            _chats_repo.ensure_indexes()
            _messages_repo.ensure_indexes()
        except Exception as e:  # noqa: BLE001
            log.warning("Chat index bootstrap skipped: %s", e)
    else:
        log.warning("MongoDB: NOT CONNECTED — %s", err)
    if not settings.gemini_api_key:
        log.warning("GEMINI_API_KEY missing — /chat will return 503 until configured.")
    if not settings.jwt_secret:
        log.warning("JWT_SECRET missing — /auth/login will return 503 until configured.")
    bootstrap_super_admin()


@app.get("/")
def root() -> dict:
    return {"name": "KIET AI Assistant API", "version": "1.3.0", "docs": "/docs"}
