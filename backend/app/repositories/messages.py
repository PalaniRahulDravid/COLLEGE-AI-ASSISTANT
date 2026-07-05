"""Message repository."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.db import get_db


COLLECTION = "messages"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def add_message(
    chat_id: str,
    *,
    role: str,
    content: str,
    citations: list[dict[str, Any]] | None = None,
    retrieval_time: int | None = None,
    generation_time: int | None = None,
    token_usage: dict[str, Any] | None = None,
) -> dict[str, Any]:
    db = get_db()
    msg = {
        "messageId": str(uuid.uuid4()),
        "chatId": chat_id,
        "role": role,
        "content": content,
        "citations": citations or [],
        "retrievalTime": retrieval_time,
        "generationTime": generation_time,
        "tokenUsage": token_usage or {},
        "timestamp": _now(),
    }
    db[COLLECTION].insert_one(msg)
    msg.pop("_id", None)
    return msg


def list_messages(chat_id: str) -> list[dict[str, Any]]:
    db = get_db()
    return list(db[COLLECTION].find({"chatId": chat_id}, {"_id": 0}).sort("timestamp", 1))


def clear_messages(chat_id: str) -> int:
    db = get_db()
    return db[COLLECTION].delete_many({"chatId": chat_id}).deleted_count


def count_messages() -> int:
    db = get_db()
    return db[COLLECTION].count_documents({})
