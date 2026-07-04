from fastapi import APIRouter, HTTPException

from app.core.logging import get_logger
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

    return ChatResponse(
        reply=result.answer,
        citations=[CitationModel(**c.__dict__) for c in result.citations],
        retrieval_ms=result.retrieval_ms,
        generation_ms=result.generation_ms,
        query=payload.message,
    )
