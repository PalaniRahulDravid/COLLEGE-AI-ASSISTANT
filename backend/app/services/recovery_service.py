"""Universal Password Recovery Service — role-agnostic 6-digit OTP & reset token management."""
from __future__ import annotations

import re
from typing import Any

from fastapi import BackgroundTasks

from app.core.logging import get_logger
from app.core.security import hash_password
from app.repositories import admin_activity as audit
from app.repositories import password_otps as otps_repo
from app.repositories import students as students_repo
from app.repositories import users as users_repo
from app.services import admin_service
from app.services.email import service as email_service
from app.services.password_gen import PasswordPolicyError, validate_password

log = get_logger(__name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RecoveryServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _ensure_indexes() -> None:
    try:
        otps_repo.ensure_indexes()
        users_repo.ensure_indexes()
        students_repo.ensure_indexes()
    except Exception as e:  # noqa: BLE001
        log.warning("OTP recovery index check skipped: %s", e)


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _resolve_user(email: str) -> tuple[dict[str, Any], str, str] | tuple[None, None, None]:
    """Find user across all registered collections by email.
    Returns (user_doc, repo_type, user_id).
    """
    norm = _normalize_email(email)
    user = users_repo.get_by_email(norm)
    if user:
        return user, "users", user["userId"]

    student = students_repo.get_by_email(norm)
    if student:
        return student, "students", student["studentId"]

    return None, None, None


def request_otp(
    email: str,
    background_tasks: BackgroundTasks | None = None,
) -> dict[str, Any]:
    """Universal OTP request endpoint logic. Never leaks email existence."""
    _ensure_indexes()
    norm = _normalize_email(email)
    if not norm or not EMAIL_RE.match(norm):
        raise RecoveryServiceError("A valid email address is required.", 422)

    user, repo_type, user_id = _resolve_user(norm)
    if not user or not user_id:
        # Generic response to prevent email enumeration
        return {"status": "otp_sent_if_account_exists", "email": norm}

    can_send, remaining = otps_repo.can_resend(norm)
    if not can_send:
        raise RecoveryServiceError(
            f"Please wait {remaining} seconds before requesting a new OTP.", 429
        )

    name = user.get("name") or user.get("fullName") or norm
    role = user.get("role", "STUDENT")
    otp_doc = otps_repo.create_otp(user_id, norm, role)

    # Schedule OTP email after DB persistence
    admin_service._send_or_bg(
        background_tasks,
        email_service.send_password_otp,
        to_email=norm,
        otp=otp_doc["otp"],
        name=name,
        expires_minutes=otps_repo.OTP_TTL_MINUTES,
    )

    return {"status": "otp_sent_if_account_exists", "email": norm}


def resend_otp(
    email: str,
    background_tasks: BackgroundTasks | None = None,
) -> dict[str, Any]:
    """Resends a new OTP enforcing the 60-second cooldown."""
    _ensure_indexes()
    norm = _normalize_email(email)
    if not norm or not EMAIL_RE.match(norm):
        raise RecoveryServiceError("A valid email address is required.", 422)

    can_send, remaining = otps_repo.can_resend(norm)
    if not can_send:
        raise RecoveryServiceError(
            f"Please wait {remaining} seconds before requesting a new OTP.", 429
        )

    user, repo_type, user_id = _resolve_user(norm)
    if user and user_id:
        name = user.get("name") or user.get("fullName") or norm
        role = user.get("role", "STUDENT")
        otp_doc = otps_repo.create_otp(user_id, norm, role)
        admin_service._send_or_bg(
            background_tasks,
            email_service.send_password_otp,
            to_email=norm,
            otp=otp_doc["otp"],
            name=name,
            expires_minutes=otps_repo.OTP_TTL_MINUTES,
        )

    return {"status": "otp_resent", "cooldownRemaining": 60}


def verify_otp(email: str, otp_code: str) -> dict[str, Any]:
    """Verifies a 6-digit OTP and returns a short-lived reset session token."""
    _ensure_indexes()
    norm = _normalize_email(email)
    otp_code = (otp_code or "").strip()

    if not norm or not EMAIL_RE.match(norm):
        raise RecoveryServiceError("A valid email address is required.", 422)
    if not otp_code or len(otp_code) != 6 or not otp_code.isdigit():
        raise RecoveryServiceError("OTP must be a 6-digit number.", 422)

    success, msg, reset_token = otps_repo.verify_otp(norm, otp_code)
    if not success or not reset_token:
        raise RecoveryServiceError(msg, 400)

    return {"status": "otp_verified", "resetToken": reset_token}


def reset_password_with_token(
    reset_token: str,
    new_password: str,
    confirm_password: str,
    background_tasks: BackgroundTasks | None = None,
) -> dict[str, str]:
    """Consumes a verified OTP reset session token and updates the user's password."""
    _ensure_indexes()
    if not reset_token:
        raise RecoveryServiceError("Reset session token is missing.", 400)
    if new_password != confirm_password:
        raise RecoveryServiceError("New password and confirmation do not match.", 422)

    session = otps_repo.get_valid_reset_session(reset_token)
    if not session:
        raise RecoveryServiceError(
            "Reset session token is invalid or expired. Please request a new OTP.", 400
        )

    try:
        validate_password(new_password)
    except PasswordPolicyError as e:
        raise RecoveryServiceError(str(e), 422)

    user_id = session["userId"]
    email = session["email"]
    new_hash = hash_password(new_password)

    # Perform password update on the target collection
    if students_repo.get_by_id(user_id):
        students_repo.set_password(user_id, new_hash, must_change=False)
    else:
        users_repo.set_password(user_id, new_hash, must_change=False)

    otps_repo.mark_reset_session_used(reset_token)

    audit.log_action(
        action=audit.ACTION_PASSWORD_CHANGED,
        actor_user_id=user_id,
        actor_email=email,
        target_user_id=user_id,
        target_email=email,
        metadata={"via": "otp_reset_session"},
    )

    # Send confirmation notice
    admin_service._send_or_bg(
        background_tasks,
        email_service.send_password_changed_notice,
        to_email=email,
        name=email,
    )

    return {"status": "password_reset"}
