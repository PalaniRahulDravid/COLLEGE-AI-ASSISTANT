from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db import MongoUnavailable
from app.repositories import analytics as analytics_repo
from app.repositories import documents as docs_repo
from app.schemas import (
    DocumentInfo,
    DocumentsResponse,
    IndexResponse,
    UploadResponse,
    UploadResult,
)
from app.services.rag import ingest_document, reindex_all
from app.services.vectordb import get_vector_store

router = APIRouter()
log = get_logger(__name__)

ALLOWED_EXT = {".docx", ".xlsx", ".xlsm", ".pdf"}
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB hard cap


def _mongo_error() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail="MongoDB is not available. Set MONGODB_URI in backend/.env.",
    )


def _storage_error(detail: str) -> HTTPException:
    return HTTPException(status_code=507, detail=detail)


@router.post("/upload", response_model=UploadResponse)
async def upload(files: list[UploadFile] = File(...)) -> UploadResponse:
    settings = get_settings()
    docs_dir = Path(settings.documents_dir)

    # Guard: ensure storage directory is accessible before processing any file.
    try:
        docs_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        log.error("Cannot create documents directory %s: %s", docs_dir, e)
        raise _storage_error(
            f"Storage directory unavailable: {docs_dir}. "
            "Check that the Render Persistent Disk is mounted and DATA_DIR is correct."
        )

    results: list[UploadResult] = []
    for f in files:
        name = Path(f.filename or "").name
        ext = Path(name).suffix.lower()

        # ── Extension check ────────────────────────────────────────────────
        if ext not in ALLOWED_EXT:
            results.append(
                UploadResult(
                    filename=name or "unknown",
                    status="rejected",
                    error=f"Unsupported extension {ext}. Allowed: {sorted(ALLOWED_EXT)}",
                )
            )
            continue

        target = docs_dir / name
        content: bytes = b""
        try:
            content = await f.read()

            # ── Empty file guard ───────────────────────────────────────────
            if not content:
                raise ValueError("Empty file — nothing to index.")

            # ── Size guard ─────────────────────────────────────────────────
            if len(content) > MAX_FILE_SIZE_BYTES:
                raise ValueError(
                    f"File too large ({len(content) // (1024*1024)} MB). "
                    f"Maximum allowed is {MAX_FILE_SIZE_BYTES // (1024*1024)} MB."
                )

            # ── Write to persistent disk ───────────────────────────────────
            target.write_bytes(content)
            log.info("Saved upload: %s (%d bytes) → %s", name, len(content), target)

            # ── Ingest into ChromaDB ───────────────────────────────────────
            # If this fails the disk file is rolled back (deleted) to avoid orphans.
            try:
                result = ingest_document(target)
            except Exception as ingest_err:
                # Rollback: remove the newly written file so disk and Chroma stay in sync.
                if target.exists():
                    try:
                        target.unlink()
                        log.warning(
                            "Rolled back disk file after ingest failure: %s", target.name
                        )
                    except OSError as unlink_err:
                        log.error("Rollback failed for %s: %s", target.name, unlink_err)
                raise ingest_err

            # ── Persist metadata in Mongo (best-effort; RAG succeeded) ─────
            try:
                docs_repo.upsert_document(
                    result.document_name,
                    document_type=ext.lstrip("."),
                    file_size=len(content),
                    chunk_count=result.chunks_created,
                    embedding_model=settings.embedding_model,
                )
                analytics_repo.record_event(
                    "upload",
                    {"filename": result.document_name, "chunks": result.chunks_created},
                )
            except MongoUnavailable as e:
                log.warning("Mongo unavailable — metadata not persisted: %s", e)

            results.append(
                UploadResult(
                    filename=result.document_name,
                    status="indexed",
                    chunks=result.chunks_created,
                )
            )
        except ValueError as e:
            log.error("Upload rejected for %s: %s", f.filename, e)
            results.append(
                UploadResult(filename=name or "unknown", status="failed", error=str(e))
            )
        except Exception as e:  # noqa: BLE001
            log.exception("Upload failed for %s", f.filename)
            results.append(
                UploadResult(filename=name or "unknown", status="failed", error=str(e))
            )

    return UploadResponse(uploaded=results)


@router.post("/index", response_model=IndexResponse)
def index_all() -> IndexResponse:
    settings = get_settings()
    docs_dir = Path(settings.documents_dir)

    if not docs_dir.exists():
        log.warning("Documents directory does not exist: %s — nothing to reindex", docs_dir)
        return IndexResponse(indexed=[], total_chunks=0)

    try:
        results = reindex_all()
    except Exception as e:  # noqa: BLE001
        log.exception("Reindex failed")
        raise HTTPException(status_code=500, detail=str(e))

    indexed = [
        UploadResult(filename=r.document_name, status="indexed", chunks=r.chunks_created)
        for r in results
    ]
    total = sum(r.chunks_created for r in results)

    # Sync Mongo metadata for reindexed files.
    for r in results:
        try:
            p = Path(settings.documents_dir) / r.document_name
            docs_repo.upsert_document(
                r.document_name,
                document_type=p.suffix.lstrip(".").lower(),
                file_size=p.stat().st_size if p.exists() else 0,
                chunk_count=r.chunks_created,
                embedding_model=settings.embedding_model,
            )
        except MongoUnavailable:
            break
        except Exception as e:  # noqa: BLE001
            log.warning("Metadata sync failed for %s: %s", r.document_name, e)

    return IndexResponse(indexed=indexed, total_chunks=total)


@router.get("/documents", response_model=DocumentsResponse)
def list_documents() -> DocumentsResponse:
    try:
        rows = docs_repo.list_documents()
    except MongoUnavailable:
        raise _mongo_error()
    return DocumentsResponse(documents=[DocumentInfo(**r) for r in rows])


@router.delete("/documents/{name}")
def delete_document(name: str) -> dict:
    settings = get_settings()
    store = get_vector_store()

    # 1. Remove embeddings from ChromaDB.
    removed = store.delete_by_document(name)
    log.info("Deleted %d Chroma chunks for document: %s", removed, name)

    # 2. Remove file from persistent disk.
    path = Path(settings.documents_dir) / name
    if path.exists():
        try:
            path.unlink()
            log.info("Deleted disk file: %s", path)
        except OSError as e:
            log.error("Failed to delete disk file %s: %s", path, e)

    # 3. Remove document metadata from MongoDB.
    try:
        docs_repo.delete_document(name)
    except MongoUnavailable:
        log.warning("Mongo unavailable — metadata not removed for %s", name)

    # 4. Remove upload analytics events for this document (prevent stale counters).
    try:
        from app.db import get_db
        db = get_db()
        deleted_events = db["analytics"].delete_many(
            {"type": "upload", "payload.filename": name}
        ).deleted_count
        if deleted_events:
            log.info("Removed %d analytics events for document: %s", deleted_events, name)
    except Exception as e:  # noqa: BLE001
        log.warning("Analytics cleanup skipped for %s: %s", name, e)

    return {"deleted": name, "chunks_removed": removed}

