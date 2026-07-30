"""Universal Password Recovery Service — role-agnostic 6-digit OTP & reset token management.

Security Decision (Internal College System)
--------------------------------------------
This service intentionally returns HTTP 404 when a forgot-password or resend-otp request
is made for an email address that does not belong to any registered account.

In public-facing SaaS systems the standard practice is to return HTTP 200 (generic success)
for ALL emails to prevent user enumeration attacks (OWASP). However, KIET AI Assistant is
an INTERNAL COLLEGE SYSTEM with a closed, known user population. Enumeration risk is
negligible in this context, and UX clarity takes priority.

Login (/auth/login) continues to return a generic 401 for all failures — user existence
is never leaked during authentication. Only the password-recovery flow exposes 404.

Future maintainers: do NOT revert this to silent 200 unless the system is exposed to
the public internet, at which point the enumeration risk model must be re-evaluated.
"""
from __future__ import annotations

import re
from datetime import timezone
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
    """Request a 6-digit OTP for password recovery.

    Returns HTTP 404 when the email does not belong to any registered account.
    This is intentional for the KIET internal college system — see module docstring.

    Logging contract:
    - Logs user_found=True/False at lookup time
    - Logs OTP creation with expiry metadata (never the OTP value itself)
    - Logs email dispatch status
    - Never logs: OTP value, password hash, JWT, reset token, or any secret
    """
    _ensure_indexes()
    norm = _normalize_email(email)
    if not norm or not EMAIL_RE.match(norm):
        raise RecoveryServiceError("A valid email address is required.", 422)

    user, repo_type, user_id = _resolve_user(norm)

    # ── Unknown email: return 404 (intentional — see module docstring) ──────
    if not user or not user_id:
        log.warning(
            "[recovery] OTP requested | email=%s | user_found=False | action=rejected",
            norm,
        )
        raise RecoveryServiceError("No account found with this email.", 404)

    role = user.get("role", "STUDENT")
    log.info(
        "[recovery] OTP requested | email=%s | user_found=True | role=%s | repo=%s",
        norm, role, repo_type,
    )

    # ── Cooldown check (only reached for known users) ────────────────────────
    can_send, remaining = otps_repo.can_resend(norm)
    if not can_send:
        raise RecoveryServiceError(
            f"Please wait {remaining} seconds before requesting a new OTP.", 429
        )

    name = user.get("name") or user.get("fullName") or norm
    otp_doc = otps_repo.create_otp(user_id, norm, role)

    # ── Structured OTP creation log — expiry metadata, never OTP value ───────
    expires_at = otp_doc.get("expiresAt")
    expires_in_seconds = otps_repo.OTP_TTL_MINUTES * 60
    expires_at_str = (
        expires_at.replace(tzinfo=timezone.utc).isoformat()
        if expires_at and not expires_at.tzinfo
        else (expires_at.isoformat() if expires_at else "unknown")
    )
    log.info(
        "[recovery] OTP created | email=%s | user_id=%s | role=%s | "
        "expires_at=%s | expires_in=%d seconds",
        norm, user_id, role, expires_at_str, expires_in_seconds,
    )

    # ── Schedule OTP email after DB persistence ──────────────────────────────
    bg = background_tasks is not None
    admin_service._send_or_bg(
        background_tasks,
        email_service.send_password_otp,
        to_email=norm,
        otp=otp_doc["otp"],
        name=name,
        expires_minutes=otps_repo.OTP_TTL_MINUTES,
    )
    log.info(
        "[recovery] OTP email dispatched | email=%s | bg_task=%s",
        norm, bg,
    )

    return {"status": "otp_sent_if_account_exists", "email": norm}


def resend_otp(
    email: str,
    background_tasks: BackgroundTasks | None = None,
) -> dict[str, Any]:
    """Resends a new OTP enforcing the 60-second cooldown.

    User-existence check is performed BEFORE the cooldown check to avoid
    unnecessary MongoDB roundtrips for non-existent emails.

    Returns HTTP 404 when the email does not belong to any registered account.
    This is intentional — see module docstring.
    """
    _ensure_indexes()
    norm = _normalize_email(email)
    if not norm or not EMAIL_RE.match(norm):
        raise RecoveryServiceError("A valid email address is required.", 422)

    # ── Unknown email: reject immediately, before any DB cooldown check ──────
    user, repo_type, user_id = _resolve_user(norm)
    if not user or not user_id:
        log.warning(
            "[recovery] OTP resend requested | email=%s | user_found=False | action=rejected",
            norm,
        )
        raise RecoveryServiceError("No account found with this email.", 404)

    role = user.get("role", "STUDENT")
    log.info(
        "[recovery] OTP resend requested | email=%s | user_found=True | role=%s | repo=%s",
        norm, role, repo_type,
    )

    # ── Cooldown check (only reached for known users) ────────────────────────
    can_send, remaining = otps_repo.can_resend(norm)
    if not can_send:
        raise RecoveryServiceError(
            f"Please wait {remaining} seconds before requesting a new OTP.", 429
        )

    name = user.get("name") or user.get("fullName") or norm
    otp_doc = otps_repo.create_otp(user_id, norm, role)

    # ── Structured OTP creation log — expiry metadata, never OTP value ───────
    expires_at = otp_doc.get("expiresAt")
    expires_in_seconds = otps_repo.OTP_TTL_MINUTES * 60
    expires_at_str = (
        expires_at.replace(tzinfo=timezone.utc).isoformat()
        if expires_at and not expires_at.tzinfo
        else (expires_at.isoformat() if expires_at else "unknown")
    )
    log.info(
        "[recovery] OTP created | email=%s | user_id=%s | role=%s | "
        "expires_at=%s | expires_in=%d seconds",
        norm, user_id, role, expires_at_str, expires_in_seconds,
    )

    bg = background_tasks is not None
    admin_service._send_or_bg(
        background_tasks,
        email_service.send_password_otp,
        to_email=norm,
        otp=otp_doc["otp"],
        name=name,
        expires_minutes=otps_repo.OTP_TTL_MINUTES,
    )
    log.info(
        "[recovery] OTP email dispatched | email=%s | bg_task=%s",
        norm, bg,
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
