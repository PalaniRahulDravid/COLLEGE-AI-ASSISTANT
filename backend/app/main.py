"""FastAPI entrypoint for the College AI Assistant backend.

Run locally with:
    uvicorn app.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    chat,
    dashboard,
    documents,
    health,
    settings as settings_api,
    status as status_api,
)
from app.core.config import get_settings
from app.core.logging import setup_logging

setup_logging()
settings = get_settings()

app = FastAPI(
    title="College AI Assistant API",
    version="1.0.0",
    description="RAG-powered college knowledge assistant (DOCX + XLSX, ChromaDB, Gemini).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(status_api.router, tags=["status"])
app.include_router(dashboard.router, tags=["dashboard"])
app.include_router(documents.router, tags=["documents"])
app.include_router(chat.router, tags=["chat"])
app.include_router(settings_api.router, tags=["settings"])


@app.get("/")
def root() -> dict:
    return {"name": "College AI Assistant API", "version": "1.0.0", "docs": "/docs"}
