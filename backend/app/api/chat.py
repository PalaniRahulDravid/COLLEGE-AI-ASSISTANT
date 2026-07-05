from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.core.logging import get_logger
from app.db import MongoUnavailable
from app.repositories import analytics as analytics_repo
from app.repositories import chats as chats_repo
from app.repositories import messages as messages_repo
from app.schemas import ChatRequest, ChatResponse, CitationModel
from app.services.llm import GeminiError
from app.services.rag import answer_question

router = APIRouter()
log = get_logger(__name__)


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    try:
        result = answer_question(payload.message)
    except GeminiError as e:
        raise HTTPException(status_code=503, detail=f"LLM unavailable: {e}")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:  # noqa: BLE001
        log.exception("Chat failed")
        raise HTTPException(status_code=500, detail=str(e))

    citations = [CitationModel(**c.__dict__) for c in result.citations]

    # Persist to Mongo when configured — RAG still returns even if Mongo is down.
    chat_id = payload.chat_id
    try:
        if not chat_id:
            session = chats_repo.create_session(title=payload.message[:60])
            chat_id = session["chatId"]

        messages_repo.add_message(chat_id, role="user", content=payload.message)
        messages_repo.add_message(
            chat_id,
            role="assistant",
            content=result.answer,
            citations=[c.model_dump() for c in citations],
            retrieval_time=result.retrieval_ms,
            generation_time=result.generation_ms,
        )
        chats_repo.touch_session(
            chat_id,
            last_message=result.answer,
            title=payload.message[:60] if len(payload.message) else None,
        )
        analytics_repo.record_event(
            "chat",
            {
                "chatId": chat_id,
                "retrievalMs": result.retrieval_ms,
                "generationMs": result.generation_ms,
                "citations": len(citations),
            },
        )
    except MongoUnavailable as e:
        log.warning("Mongo unavailable — chat not persisted: %s", e)

    return ChatResponse(
        reply=result.answer,
        citations=citations,
        retrieval_ms=result.retrieval_ms,
        generation_ms=result.generation_ms,
        query=payload.message,
        chat_id=chat_id,
    )
