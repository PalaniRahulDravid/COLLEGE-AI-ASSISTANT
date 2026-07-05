"""Chat session repository."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.db import get_db


COLLECTION = "chat_sessions"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def create_session(title: str = "New chat") -> dict[str, Any]:
    db = get_db()
    now = _now()
    session = {
        "chatId": str(uuid.uuid4()),
        "title": title,
        "createdAt": now,
        "updatedAt": now,
        "lastMessage": "",
        "messageCount": 0,
    }
    db[COLLECTION].insert_one(session)
    session.pop("_id", None)
    return session


def list_sessions() -> list[dict[str, Any]]:
    db = get_db()
    return list(db[COLLECTION].find({}, {"_id": 0}).sort("updatedAt", -1))


def get_session(chat_id: str) -> dict[str, Any] | None:
    db = get_db()
    return db[COLLECTION].find_one({"chatId": chat_id}, {"_id": 0})


def rename_session(chat_id: str, title: str) -> int:
    db = get_db()
    return db[COLLECTION].update_one(
        {"chatId": chat_id}, {"$set": {"title": title, "updatedAt": _now()}}
    ).modified_count


def delete_session(chat_id: str) -> int:
    db = get_db()
    db.messages.delete_many({"chatId": chat_id})
    return db[COLLECTION].delete_one({"chatId": chat_id}).deleted_count


def touch_session(chat_id: str, *, last_message: str, title: str | None = None) -> None:
    db = get_db()
    update: dict[str, Any] = {
        "updatedAt": _now(),
        "lastMessage": last_message[:200],
    }
    if title is not None:
        update["title"] = title[:80]
    db[COLLECTION].update_one({"chatId": chat_id}, {"$set": update, "$inc": {"messageCount": 1}})


def count_sessions() -> int:
    db = get_db()
    return db[COLLECTION].count_documents({})
