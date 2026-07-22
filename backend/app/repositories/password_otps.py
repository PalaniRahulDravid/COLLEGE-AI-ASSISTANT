"""Password OTP repository — handles creation, expiration, attempt counting, and reset token sessions for password recovery."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from app.db import get_db

COLLECTION = "password_otps"
OTP_TTL_MINUTES = 5
RESET_TOKEN_TTL_MINUTES = 10
RESEND_COOLDOWN_SECONDS = 60
MAX_ATTEMPTS = 5


def ensure_indexes() -> None:
    db = get_db()
    db[COLLECTION].create_index("email")
    db[COLLECTION].create_index("userId")
    db[COLLECTION].create_index("resetToken")
    db[COLLECTION].create_index("expiresAt")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def can_resend(email: str) -> tuple[bool, int]:
    """Check if 60-second cooldown has passed since last OTP requested for this email.
    Returns (can_resend: bool, cooldown_remaining_seconds: int).
    """
    db = get_db()
    email_norm = _normalize_email(email)
    latest = db[COLLECTION].find_one(
        {"email": email_norm},
        sort=[("createdAt", -1)],
    )
    if not latest:
        return True, 0

    elapsed = (_now() - latest["createdAt"].replace(tzinfo=timezone.utc)).total_seconds()
    if elapsed < RESEND_COOLDOWN_SECONDS:
        remaining = int(RESEND_COOLDOWN_SECONDS - elapsed)
        return False, max(1, remaining)

    return True, 0


def create_otp(user_id: str, email: str, role: str) -> dict[str, Any]:
    """Invalidates any previous active OTPs for the email, then generates a new 6-digit numeric OTP."""
    db = get_db()
    email_norm = _normalize_email(email)
    now = _now()

    # Invalidate all prior unused OTPs for this email
    db[COLLECTION].update_many(
        {"email": email_norm, "used": False},
        {"$set": {"used": True, "invalidatedAt": now}},
    )

    # Generate secure 6-digit OTP (100000 - 999999)
    otp_val = str(secrets.randbelow(900000) + 100000)

    doc = {
        "otp": otp_val,
        "email": email_norm,
        "userId": user_id,
        "role": role,
        "attempts": 0,
        "used": False,
        "resetToken": None,
        "resetTokenUsed": False,
        "createdAt": now,
        "expiresAt": now + timedelta(minutes=OTP_TTL_MINUTES),
        "resetTokenExpiresAt": None,
    }
    db[COLLECTION].insert_one(doc)
    doc.pop("_id", None)
    return doc


def verify_otp(email: str, otp_code: str) -> tuple[bool, str, str | None]:
    """Verify an active OTP for an email.
    Returns (success: bool, message: str, reset_token: str | None).
    """
    db = get_db()
    email_norm = _normalize_email(email)
    otp_code = otp_code.strip()
    now = _now()

    doc = db[COLLECTION].find_one(
        {"email": email_norm, "used": False},
        sort=[("createdAt", -1)],
    )

    if not doc:
        return False, "OTP has expired or is invalid. Please request a new OTP.", None

    doc_expiry = doc["expiresAt"].replace(tzinfo=timezone.utc)
    if doc_expiry < now:
        db[COLLECTION].update_one({"_id": doc["_id"]}, {"$set": {"used": True}})
        return False, "OTP has expired. Please request a new OTP.", None

    attempts = doc.get("attempts", 0)
    if attempts >= MAX_ATTEMPTS:
        db[COLLECTION].update_one({"_id": doc["_id"]}, {"$set": {"used": True}})
        return False, "Maximum verification attempts exceeded. Please request a new OTP.", None

    # Check OTP match
    if doc["otp"] != otp_code:
        new_attempts = attempts + 1
        db[COLLECTION].update_one(
            {"_id": doc["_id"]},
            {"$set": {"attempts": new_attempts}},
        )
        if new_attempts >= MAX_ATTEMPTS:
            db[COLLECTION].update_one({"_id": doc["_id"]}, {"$set": {"used": True}})
            return False, "Invalid OTP. Maximum attempts reached. Please request a new OTP.", None
        remaining = MAX_ATTEMPTS - new_attempts
        return False, f"Invalid OTP. {remaining} attempt{'s' if remaining > 1 else ''} remaining.", None

    # OTP match! Generate temporary reset token session
    reset_token = secrets.token_urlsafe(32)
    reset_expiry = now + timedelta(minutes=RESET_TOKEN_TTL_MINUTES)
    db[COLLECTION].update_one(
        {"_id": doc["_id"]},
        {
            "$set": {
                "used": True,
                "verifiedAt": now,
                "resetToken": reset_token,
                "resetTokenUsed": False,
                "resetTokenExpiresAt": reset_expiry,
            }
        },
    )

    return True, "OTP verified successfully.", reset_token


def get_valid_reset_session(reset_token: str) -> dict[str, Any] | None:
    """Retrieves an active password reset session token."""
    if not reset_token:
        return None
    db = get_db()
    doc = db[COLLECTION].find_one({
        "resetToken": reset_token,
        "resetTokenUsed": False,
    })
    if not doc:
        return None

    reset_expiry = doc.get("resetTokenExpiresAt")
    if not reset_expiry or reset_expiry.replace(tzinfo=timezone.utc) < _now():
        return None

    doc.pop("_id", None)
    return doc


def mark_reset_session_used(reset_token: str) -> None:
    """Marks the password reset session token as consumed."""
    db = get_db()
    db[COLLECTION].update_one(
        {"resetToken": reset_token},
        {"$set": {"resetTokenUsed": True, "updatedAt": _now()}},
    )
