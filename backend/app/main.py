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
import threading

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

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

app.add_middleware(SecurityHeadersMiddleware)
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
def _warmup_embedder() -> None:
    """Background target: trigger the lazy singleton so it is ready before the first user request.

    Design notes
    ------------
    * This function contains ZERO loading logic.  It delegates entirely to
      ``get_embedder()``, which owns the double-checked locking singleton.
    * If ``get_embedder()`` is called simultaneously by this thread and by an
      incoming request, the existing ``threading.Lock`` in ``embedder.py``
      ensures exactly ONE ``Embedder`` instance is ever created.  No duplicate
      locking is needed here.
    * Any exception is caught, logged, and swallowed.  The application
      continues running; the lazy singleton will initialise on the first
      real request as a fallback.
    * The thread is started as a daemon so it never blocks Uvicorn shutdown.
    """
    from app.services.embeddings import get_embedder  # local import keeps module-level clean

    log.info("Background embedding warm-up started...")
    try:
        embedder = get_embedder()
        if embedder is not None:
            log.info(
                "Embedding model loaded successfully (dim=%d). "
                "Background embedding warm-up completed.",
                embedder.dim,
            )
        else:
            # Defensive: get_embedder() should never return None, but guard anyway.
            log.warning(
                "Background warm-up: get_embedder() returned None — "
                "lazy loading will initialise the model on first request."
            )
    except Exception as exc:  # noqa: BLE001
        log.warning(
            "Background warm-up failed: %s — "
            "lazy loading will initialise the model on first request.",
            exc,
        )


@app.on_event("startup")
def _startup_diagnostics() -> None:
    log.info("=" * 60)
    log.info("Application Starting — KIET AI Assistant v1.3.0")
    log.info("=" * 60)

    # ── Storage paths — critical for Render Persistent Disk verification ──
    log.info("Storage configuration:")
    log.info("  DATA_DIR          = %s", settings.data_dir)
    log.info("  DOCUMENTS_DIR     = %s", settings.documents_dir)
    log.info("  CHROMA_PERSIST_DIR= %s", settings.chroma_persist_dir)
    from pathlib import Path
    for label, p in [
        ("documents", settings.documents_dir),
        ("chroma", settings.chroma_persist_dir),
    ]:
        resolved = Path(p)
        if resolved.exists():
            log.info("  [OK]  %s dir exists: %s", label, resolved)
        else:
            log.warning("  [MISS] %s dir missing (will be created): %s", label, resolved)

    # ── MongoDB ──────────────────────────────────────────────────────────

    ok, err = mongo_available()
    if ok:
        log.info("MongoDB: Connected (%s)", settings.mongodb_db)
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

    # ── Embedding Model ────────────────────────────────────────────────
    # NOT pre-loaded inline.  A daemon background thread will call
    # get_embedder() after startup completes (see end of this handler).
    # The lazy singleton remains the single source of truth; the thread
    # is purely an optimisation — if it fails the singleton still works.
    log.info(
        "Embedding Model: background warm-up scheduled (%s)",
        settings.embedding_model,
    )

    # ── ChromaDB ─────────────────────────────────────────────────────────
    # Pre-warm so the collection is opened once and reused for all requests.
    try:
        from app.services.vectordb import get_vector_store
        store = get_vector_store()
        log.info(
            "ChromaDB: Ready (%s, %d items)",
            settings.chroma_collection,
            store.count(),
        )
    except Exception as e:  # noqa: BLE001
        log.warning("ChromaDB: FAILED to pre-load — %s", e)

    # ── Gemini ───────────────────────────────────────────────────────────
    if not settings.gemini_api_key:
        log.warning("Gemini: NOT CONFIGURED — GEMINI_API_KEY missing, /chat will return 503")
    else:
        try:
            from app.services.llm.gemini import _model as _gemini_model
            _gemini_model()
            log.info("Gemini: Ready (%s)", settings.gemini_model)
        except Exception as e:  # noqa: BLE001
            log.warning("Gemini: FAILED to pre-load — %s", e)

    # ── Auth ─────────────────────────────────────────────────────────────
    if not settings.jwt_secret:
        log.warning("Auth: JWT_SECRET missing — /auth/login will return 503")

    # ── SMTP / Email ──────────────────────────────────────────────────────
    # Logs all SMTP config fields (credentials masked) so production failures
    # can be diagnosed immediately from Railway logs without guessing:
    #   smtp_configured() = False  → env vars missing in Railway dashboard
    #   category=AUTH_FAILURE      → wrong Gmail App Password (SMTP 535)
    #   category=NETWORK_FAILURE   → port 587 blocked / DNS failure
    from app.services.email import service as _email_svc
    _email_svc.smtp_diagnostic()

    bootstrap_super_admin()
    log.info("Application Ready — accepting requests")

    # ── Background embedding warm-up ──────────────────────────────────
    # Launched AFTER 'Application Ready' so startup time is unaffected.
    # daemon=True: the thread never prevents a clean Uvicorn shutdown.
    t = threading.Thread(
        target=_warmup_embedder,
        name="embedding-warmup",
        daemon=True,
    )
    t.start()


@app.get("/")
def root() -> dict:
    return {"name": "KIET AI Assistant API", "version": "1.3.0", "docs": "/docs"}
