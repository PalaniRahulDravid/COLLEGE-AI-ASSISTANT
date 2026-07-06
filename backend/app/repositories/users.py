"""User repository — MongoDB persistence for authentication."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.db import get_db

COLLECTION = "users"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _serialize(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if not doc:
        return None
    doc = dict(doc)
    doc.pop("_id", None)
    doc.pop("passwordHash", None)
    return doc


def ensure_indexes() -> None:
    db = get_db()
    db[COLLECTION].create_index("email", unique=True)
    db[COLLECTION].create_index("userId", unique=True)


def get_by_email(email: str) -> dict[str, Any] | None:
    db = get_db()
    return db[COLLECTION].find_one({"email": _normalize_email(email)})


def get_by_id(user_id: str) -> dict[str, Any] | None:
    db = get_db()
    return _serialize(db[COLLECTION].find_one({"userId": user_id}))


def create_user(
    *,
    name: str,
    email: str,
    password_hash: str,
    role: str,
    department: str | None = None,
    is_active: bool = True,
) -> dict[str, Any]:
    db = get_db()
    now = _now()
    doc = {
        "userId": str(uuid4()),
        "name": name.strip(),
        "email": _normalize_email(email),
        "passwordHash": password_hash,
        "role": role,
        "department": department or "",
        "isActive": is_active,
        "lastLogin": None,
        "createdAt": now,
        "updatedAt": now,
    }
    db[COLLECTION].insert_one(doc)
    return _serialize(doc)  # type: ignore[return-value]


def update_last_login(user_id: str) -> None:
    db = get_db()
    db[COLLECTION].update_one(
        {"userId": user_id},
        {"$set": {"lastLogin": _now(), "updatedAt": _now()}},
    )


def count_by_role(role: str) -> int:
    db = get_db()
    return db[COLLECTION].count_documents({"role": role})
