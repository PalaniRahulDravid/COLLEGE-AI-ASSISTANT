from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.db import MongoUnavailable
from app.repositories import chats as chats_repo
from app.repositories import messages as messages_repo
from app.schemas import (
    ChatSessionModel,
    ChatSessionsResponse,
    MessageModel,
    MessagesResponse,
    RenameChatRequest,
)

router = APIRouter(prefix="/chats", tags=["chats"])


def _mongo_error() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail="MongoDB is not available. Set MONGODB_URI in backend/.env.",
    )


@router.get("", response_model=ChatSessionsResponse)
def list_chats() -> ChatSessionsResponse:
    try:
        sessions = chats_repo.list_sessions()
    except MongoUnavailable:
        raise _mongo_error()
    return ChatSessionsResponse(sessions=[ChatSessionModel(**s) for s in sessions])


@router.post("", response_model=ChatSessionModel)
def create_chat() -> ChatSessionModel:
    try:
        s = chats_repo.create_session()
    except MongoUnavailable:
        raise _mongo_error()
    return ChatSessionModel(**s)


@router.get("/{chat_id}/messages", response_model=MessagesResponse)
def list_chat_messages(chat_id: str) -> MessagesResponse:
    try:
        msgs = messages_repo.list_messages(chat_id)
    except MongoUnavailable:
        raise _mongo_error()
    return MessagesResponse(messages=[MessageModel(**m) for m in msgs])


@router.patch("/{chat_id}", response_model=ChatSessionModel)
def rename_chat(chat_id: str, body: RenameChatRequest) -> ChatSessionModel:
    try:
        chats_repo.rename_session(chat_id, body.title)
        s = chats_repo.get_session(chat_id)
    except MongoUnavailable:
        raise _mongo_error()
    if not s:
        raise HTTPException(status_code=404, detail="Chat not found")
    return ChatSessionModel(**s)


@router.delete("/{chat_id}")
def delete_chat(chat_id: str) -> dict:
    try:
        deleted = chats_repo.delete_session(chat_id)
    except MongoUnavailable:
        raise _mongo_error()
    if not deleted:
        raise HTTPException(status_code=404, detail="Chat not found")
    return {"deleted": chat_id}


@router.delete("/{chat_id}/messages")
def clear_chat_messages(chat_id: str) -> dict:
    try:
        removed = messages_repo.clear_messages(chat_id)
    except MongoUnavailable:
        raise _mongo_error()
    return {"cleared": removed}
