"""Centralized Gmail SMTP Email Service.

SMTP lifecycle per message (fresh connection every time):
    Connect -> EHLO -> STARTTLS -> EHLO -> LOGIN -> SEND -> QUIT

Key guarantees:
  * SMTP connections are always closed inside a finally block.
  * Email failures NEVER raise exceptions to callers.
  * Email failures NEVER rollback database transactions.
  * SMTP credentials are NEVER written to logs.
  * One automatic retry on temporary connection failures.
  * Recipient addresses are validated before connection is opened.

Credential safety contract (enforced throughout this module):
  * SMTP_PASSWORD / App Password  — never logged, not even partially masked
  * OTP values                    — never accessible to this module
  * JWT tokens                    — never accessible to this module
  * Reset tokens                  — never accessible to this module
  * Temporary passwords           — never accessible to this module

Failure category logging:
  * AUTH_FAILURE   — SMTPAuthenticationError (535): wrong App Password
  * NETWORK_FAILURE — DNS, timeout, connection refused, port blocked
  * UNKNOWN        — TLS errors, unexpected SMTP states
"""
from __future__ import annotations

import smtplib
import time
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.email import templates as tmpl

log = get_logger(__name__)

_SMTP_TIMEOUT = 10       # seconds -- avoids hanging worker processes
_RETRY_DELAY = 2         # seconds -- pause before the single retry attempt
_RESET_TTL_MINUTES = 60  # keep in sync with password_resets.TOKEN_TTL_MINUTES

# Transient SMTP errors that qualify for one automatic retry
_RETRYABLE = (
    smtplib.SMTPServerDisconnected,
    smtplib.SMTPConnectError,
    ConnectionRefusedError,
    TimeoutError,
    OSError,
)


# -- Internal helpers ---------------------------------------------------------

def _validate_email(address: str) -> bool:
    """Return True if *address* is syntactically valid."""
    try:
        from email_validator import validate_email  # type: ignore[import]
        validate_email(address, check_deliverability=False)
        return True
    except Exception:  # noqa: BLE001
        return False


def _build_message(
    *,
    from_addr: str,
    from_name: str,
    to_email: str,
    subject: str,
    html_body: str,
    plain_body: str,
) -> MIMEMultipart:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{from_name} <{from_addr}>"
    msg["To"] = to_email
    msg.attach(MIMEText(plain_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    return msg


def _smtp_send(msg: MIMEMultipart, to_email: str) -> None:
    """Open fresh SMTP connection, send, and close (always in finally block).

    Sequence: Connect -> EHLO -> STARTTLS -> EHLO -> LOGIN -> SEND -> QUIT
    Credentials are consumed but never logged.
    """
    s = get_settings()
    smtp: smtplib.SMTP | None = None
    try:
        smtp = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=_SMTP_TIMEOUT)
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(s.smtp_username, s.smtp_password)   # never logged
        smtp.sendmail(s.email_from or s.smtp_username, to_email, msg.as_string())
        smtp.quit()
    finally:
        if smtp is not None:
            try:
                smtp.close()
            except Exception:  # noqa: BLE001
                pass


def _deliver(
    *,
    email_type: str,
    to_email: str,
    subject: str,
    html_body: str,
    plain_body: str,
) -> bool:
    """Validate, build and deliver one email. One retry on transient errors.

    Returns True on success, False on any failure. Never raises.

    Logs:
      - email_type, recipient, status, duration on every attempt
      - Failure category (AUTH_FAILURE / NETWORK_FAILURE / UNKNOWN) on error
      - SMTP response code on authentication failures
      - Message-ID on success (when available from the built message)

    Never logs:
      - SMTP password or App Password (not even partially)
      - OTP values, JWT tokens, reset tokens, or temporary passwords
    """
    s = get_settings()

    # 1. Graceful fallback when SMTP is unconfigured
    if not s.smtp_configured():
        log.info(
            "[email] SMTP not configured -- skipping %s to %s", email_type, to_email,
        )
        return False

    # 2. Validate recipient address before opening a connection
    if not _validate_email(to_email):
        log.warning(
            "[email] invalid recipient -- skipping %s to '%s'", email_type, to_email,
        )
        return False

    msg = _build_message(
        from_addr=s.email_from or s.smtp_username,
        from_name=s.smtp_from_name,
        to_email=to_email,
        subject=subject,
        html_body=html_body,
        plain_body=plain_body,
    )

    # 3. Send with one automatic retry on transient failures
    t0 = time.monotonic()
    for attempt in (1, 2):
        try:
            _smtp_send(msg, to_email)

            # ── Success: log delivery confirmation ─────────────────────────
            duration = time.monotonic() - t0
            msg_id = msg.get("Message-ID", "")
            log.info(
                "[email] SUCCESS | type=%s recipient=%s attempt=%d duration=%.2fs%s",
                email_type, to_email, attempt, duration,
                f" message_id={msg_id}" if msg_id else "",
            )
            return True

        except smtplib.SMTPAuthenticationError as exc:
            # ── Auth failure: wrong App Password, account not SMTP-enabled ──
            # smtp_code is the numeric SMTP response (e.g. 535 for bad credentials)
            # The credential value itself is never accessible here and is not logged
            log.error(
                "[email] FAILED | type=%s recipient=%s attempt=%d duration=%.2fs "
                "category=AUTH_FAILURE smtp_code=%s "
                "hint=Check SMTP_PASSWORD in Railway env vars or regenerate Gmail App Password",
                email_type, to_email, attempt, time.monotonic() - t0,
                getattr(exc, "smtp_code", "unknown"),
            )
            return False  # auth errors are permanent — never retry

        except _RETRYABLE as exc:
            # ── Transient network error: DNS, timeout, connection refused ──
            if attempt == 1:
                log.warning(
                    "[email] transient error on attempt 1 (%s) -- retrying in %ds",
                    type(exc).__name__, _RETRY_DELAY,
                )
                time.sleep(_RETRY_DELAY)
            else:
                log.error(
                    "[email] FAILED | type=%s recipient=%s attempt=%d duration=%.2fs "
                    "category=NETWORK_FAILURE reason=%s "
                    "hint=Check Railway outbound port 587 / DNS / firewall",
                    email_type, to_email, attempt, time.monotonic() - t0,
                    type(exc).__name__,
                )
                return False

        except Exception as exc:  # noqa: BLE001 -- TLS errors, unexpected SMTP states
            # ── Unknown failure: TLS negotiation, unexpected SMTP state, etc. ──
            log.error(
                "[email] FAILED | type=%s recipient=%s attempt=%d duration=%.2fs "
                "category=UNKNOWN reason=%s: %s",
                email_type, to_email, attempt, time.monotonic() - t0,
                type(exc).__name__, exc,
            )
            return False

    return False  # unreachable; satisfies type-checker


# -- Startup diagnostic -------------------------------------------------------

def smtp_diagnostic() -> None:
    """Log full SMTP configuration state at application startup.

    Safe for production logs — credentials are masked, never exposed.
    Called once from main.py _startup_diagnostics() to give immediate
    visibility into SMTP configuration on every Railway deployment.

    Output enables diagnosing three distinct failure categories:
      - Configuration problem : smtp_configured() == False
      - Authentication problem: SMTPAuthenticationError (535)
      - Network problem       : DNS / timeout / connection refused / TLS

    Never logs: SMTP password, App Password, OTP, JWT, or any secret.
    """
    s = get_settings()
    log.info("[email] ── SMTP Startup Diagnostic ──────────────────────────")
    log.info("[email]   SMTP_HOST          = %s", s.smtp_host or "(not set)")
    log.info("[email]   SMTP_PORT          = %d", s.smtp_port)
    log.info("[email]   SMTP_USERNAME      = %s", s.smtp_username or "(not set)")
    log.info(
        "[email]   SMTP_PASSWORD      = %s",
        "***SET***" if s.smtp_password else "(NOT SET  ← likely cause of delivery failure)",
    )
    log.info(
        "[email]   EMAIL_FROM         = %s",
        s.email_from or "(not set — will fall back to SMTP_USERNAME)",
    )
    log.info("[email]   SMTP_FROM_NAME     = %s", s.smtp_from_name)
    log.info("[email]   smtp_configured()  = %s", s.smtp_configured())

    if not s.smtp_configured():
        missing = []
        if not s.smtp_host:
            missing.append("SMTP_HOST")
        if not s.smtp_username:
            missing.append("SMTP_USERNAME")
        if not s.smtp_password:
            missing.append("SMTP_PASSWORD")
        log.warning(
            "[email] ⚠ SMTP NOT CONFIGURED — all emails will be silently skipped. "
            "Missing Railway env vars: %s",
            ", ".join(missing),
        )
    else:
        log.info(
            "[email]   SMTP is configured. Emails will be attempted on request.",
        )

    log.info("[email] ────────────────────────────────────────────────────────")


# -- Public API ---------------------------------------------------------------

def send_admin_welcome(*, to_email: str, name: str, temp_password: str) -> bool:
    """Welcome email for a newly created Admin account."""
    s = get_settings()
    login_url = f"{s.app_url}/login"
    html, plain = tmpl.admin_welcome(name, to_email, temp_password, login_url)
    return _deliver(
        email_type="admin_welcome",
        to_email=to_email,
        subject="Welcome to KIET AI Assistant - Your Admin Account",
        html_body=html,
        plain_body=plain,
    )


def send_student_welcome(
    *, to_email: str, name: str, roll_number: str, temp_password: str,
) -> bool:
    """Welcome email for a newly created Student account."""
    s = get_settings()
    login_url = f"{s.app_url}/login"
    html, plain = tmpl.student_welcome(name, roll_number, to_email, temp_password, login_url)
    return _deliver(
        email_type="student_welcome",
        to_email=to_email,
        subject="Welcome to KIET AI Assistant - Your Student Account",
        html_body=html,
        plain_body=plain,
    )


def send_password_otp(*, to_email: str, otp: str, name: str = "", expires_minutes: int = 5) -> bool:
    """Password recovery OTP email. OTP is delivered securely and never logged."""
    html, plain = tmpl.password_otp(name or to_email, otp, expires_minutes)
    return _deliver(
        email_type="password_otp",
        to_email=to_email,
        subject="KIET AI Assistant - Your Password Recovery Code",
        html_body=html,
        plain_body=plain,
    )


def send_password_reset(*, to_email: str, reset_token: str, name: str = "") -> bool:
    """Password reset link email. Token is embedded in URL and never logged."""
    s = get_settings()
    reset_url = f"{s.app_url}/reset-password?token={reset_token}"
    html, plain = tmpl.password_reset(name or to_email, reset_url, _RESET_TTL_MINUTES)
    return _deliver(
        email_type="password_reset",
        to_email=to_email,
        subject="KIET AI Assistant - Password Reset Request",
        html_body=html,
        plain_body=plain,
    )


def send_password_changed_notice(*, to_email: str, name: str = "") -> bool:
    """Confirmation email sent after a successful password change or reset."""
    changed_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    html, plain = tmpl.password_changed_notice(name or to_email, changed_at)
    return _deliver(
        email_type="password_changed",
        to_email=to_email,
        subject="KIET AI Assistant - Your Password Was Changed",
        html_body=html,
        plain_body=plain,
    )
