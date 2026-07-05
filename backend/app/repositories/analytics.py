"""Lightweight analytics event log."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app.db import get_db


COLLECTION = "analytics"


def record_event(event_type: str, payload: dict[str, Any] | None = None) -> None:
    db = get_db()
    db[COLLECTION].insert_one(
        {
            "type": event_type,
            "payload": payload or {},
            "timestamp": datetime.now(timezone.utc),
        }
    )


def summarize() -> dict[str, Any]:
    """Aggregate averages and counts for the dashboard."""
    db = get_db()
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)

    def _avg(field: str) -> float:
        agg = list(
            db[COLLECTION].aggregate(
                [
                    {"$match": {"type": "chat", f"payload.{field}": {"$gt": 0}}},
                    {"$group": {"_id": None, "avg": {"$avg": f"$payload.{field}"}}},
                ]
            )
        )
        return round(float(agg[0]["avg"]), 2) if agg else 0.0

    def _count(event_type: str, since: datetime | None = None) -> int:
        q: dict[str, Any] = {"type": event_type}
        if since:
            q["timestamp"] = {"$gte": since}
        return db[COLLECTION].count_documents(q)

    return {
        "chats7d": _count("chat", week_ago),
        "uploads7d": _count("upload", week_ago),
        "avgRetrievalMs": _avg("retrievalMs"),
        "avgGenerationMs": _avg("generationMs"),
    }


def daily_query_volume(days: int = 7) -> list[dict[str, Any]]:
    db = get_db()
    since = datetime.now(timezone.utc) - timedelta(days=days)
    agg = list(
        db[COLLECTION].aggregate(
            [
                {"$match": {"type": "chat", "timestamp": {"$gte": since}}},
                {
                    "$group": {
                        "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$timestamp"}},
                        "count": {"$sum": 1},
                    }
                },
                {"$sort": {"_id": 1}},
            ]
        )
    )
    return [{"date": r["_id"], "count": int(r["count"])} for r in agg]
