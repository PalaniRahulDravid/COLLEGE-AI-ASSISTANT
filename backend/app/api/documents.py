from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import get_settings
from app.core.logging import get_logger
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

ALLOWED_EXT = {".docx", ".xlsx", ".xlsm"}


@router.post("/upload", response_model=UploadResponse)
async def upload(files: list[UploadFile] = File(...)) -> UploadResponse:
    settings = get_settings()
    docs_dir = Path(settings.documents_dir)
    docs_dir.mkdir(parents=True, exist_ok=True)

    results: list[UploadResult] = []
    for f in files:
        ext = Path(f.filename or "").suffix.lower()
        if ext not in ALLOWED_EXT:
            results.append(
                UploadResult(
                    filename=f.filename or "unknown",
                    status="rejected",
                    error=f"Unsupported extension {ext}. Allowed: {sorted(ALLOWED_EXT)}",
                )
            )
            continue

        target = docs_dir / Path(f.filename).name
        try:
            content = await f.read()
            if not content:
                raise ValueError("Empty file")
            target.write_bytes(content)
            log.info("Saved upload: %s (%d bytes)", target.name, len(content))
            result = ingest_document(target)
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
                UploadResult(filename=f.filename or "unknown", status="failed", error=str(e))
            )
        except Exception as e:  # noqa: BLE001
            log.exception("Upload failed for %s", f.filename)
            results.append(
                UploadResult(filename=f.filename or "unknown", status="failed", error=str(e))
            )

    return UploadResponse(uploaded=results)


@router.post("/index", response_model=IndexResponse)
def index_all() -> IndexResponse:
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
    return IndexResponse(indexed=indexed, total_chunks=total)


@router.get("/documents", response_model=DocumentsResponse)
def list_documents() -> DocumentsResponse:
    store = get_vector_store()
    docs = [DocumentInfo(name=d["name"], chunks=d["chunks"]) for d in store.list_documents()]
    return DocumentsResponse(documents=docs)


@router.delete("/documents/{name}")
def delete_document(name: str) -> dict:
    settings = get_settings()
    store = get_vector_store()
    removed = store.delete_by_document(name)
    path = Path(settings.documents_dir) / name
    if path.exists():
        path.unlink()
    return {"deleted": name, "chunks_removed": removed}
