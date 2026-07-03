"""FastAPI entrypoint for the College AI Assistant backend.

Run locally with:
    uvicorn app.main:app --reload --port 8000

This is the scaffolding phase — endpoints return dummy JSON.
AI, RAG, embeddings, and ChromaDB integrations land in phase two.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, dashboard, documents, health, settings as settings_api
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="College AI Assistant API",
    version="1.0.0",
    description="Backend for the RAG-powered college knowledge assistant.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(dashboard.router, tags=["dashboard"])
app.include_router(documents.router, tags=["documents"])
app.include_router(chat.router, tags=["chat"])
app.include_router(settings_api.router, tags=["settings"])


@app.get("/")
def root() -> dict:
    return {
        "name": "College AI Assistant API",
        "version": "1.0.0",
        "docs": "/docs",
    }
