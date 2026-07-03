from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


@router.post("/chat")
def chat(payload: ChatRequest) -> dict:
    # Phase 2: retrieve top-k chunks from ChromaDB, prompt Gemini, return cited answer.
    return {
        "reply": (
            "This is a placeholder response. Once the RAG pipeline is wired up, "
            "answers will be grounded in your uploaded documents with citations."
        ),
        "citations": [],
        "query": payload.message,
    }
