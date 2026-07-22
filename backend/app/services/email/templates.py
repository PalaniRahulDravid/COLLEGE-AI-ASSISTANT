"""Email HTML templates — all email templates live here.

All templates share one _layout() HTML wrapper to avoid duplication and
ensure consistent branding, typography, and footer across every email.

Each public function returns:
    (html_body: str, plain_text_body: str)
"""
from __future__ import annotations

from datetime import datetime, timezone

_BRAND = "KIET AI Assistant"
_SUPPORT_EMAIL = "support@kiet.edu"


def _layout(title: str, content_html: str) -> str:
    """Single shared HTML wrapper — used by every template."""
    year = datetime.now(timezone.utc).year
    return (
        "<!DOCTYPE html>\n"
        "<html lang=\"en\">\n"
        "<head>\n"
        "  <meta charset=\"UTF-8\" />\n"
        "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />\n"
        f"  <title>{title}</title>\n"
        "  <style>\n"
        "    body{margin:0;padding:0;background:#f4f6f8;font-family:'Segoe UI',Arial,sans-serif;color:#1a1a2e;}\n"
        "    .wrapper{max-width:600px;margin:40px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,.08);}\n"
        "    .header{background:linear-gradient(135deg,#4f46e5 0%,#7c3aed 100%);padding:36px 40px 28px;}\n"
        "    .header h1{margin:0;font-size:22px;color:#fff;font-weight:700;letter-spacing:-.3px;}\n"
        "    .header p{margin:4px 0 0;font-size:13px;color:rgba(255,255,255,.75);}\n"
        "    .body{padding:36px 40px;}\n"
        "    .body p{margin:0 0 16px;font-size:15px;line-height:1.65;color:#374151;}\n"
        "    .body h2{margin:0 0 20px;font-size:18px;color:#1a1a2e;font-weight:600;}\n"
        "    .box{background:#f8f9ff;border:1px solid #e0e4ff;border-radius:8px;padding:20px 24px;margin:20px 0;}\n"
        "    .box .label{font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:#6b7280;margin:0 0 4px;}\n"
        "    .box .value{font-size:17px;font-weight:700;color:#4f46e5;font-family:monospace;word-break:break-all;}\n"
        "    .btn{display:inline-block;margin:8px 0 24px;padding:14px 32px;background:#4f46e5;color:#fff!important;text-decoration:none;border-radius:8px;font-size:15px;font-weight:600;}\n"
        "    .notice{background:#fef9ec;border-left:4px solid #f59e0b;border-radius:4px;padding:14px 18px;margin:20px 0;font-size:14px;color:#92400e;}\n"
        "    .footer{background:#f8f9ff;padding:24px 40px;border-top:1px solid #e9eaf0;text-align:center;}\n"
        "    .footer p{margin:0;font-size:12px;color:#9ca3af;line-height:1.6;}\n"
        "    .footer a{color:#4f46e5;text-decoration:none;}\n"
        "  </style>\n"
        "</head>\n"
        "<body>\n"
        "<div class=\"wrapper\">\n"
        "  <div class=\"header\">\n"
        f"    <h1>&#9733; {_BRAND}</h1>\n"
        f"    <p>{title}</p>\n"
        "  </div>\n"
        "  <div class=\"body\">\n"
        f"{content_html}\n"
        "  </div>\n"
        "  <div class=\"footer\">\n"
        f"    <p>{_BRAND} &bull; Automated notification, please do not reply.<br/>\n"
        f"    Need help? Contact your administrator or email "
        f"<a href=\"mailto:{_SUPPORT_EMAIL}\">{_SUPPORT_EMAIL}</a>.<br/>\n"
        f"    &copy; {year} {_BRAND}. All rights reserved.</p>\n"
        "  </div>\n"
        "</div>\n"
        "</body>\n"
        "</html>"
    )


# ─── Admin Welcome ───────────────────────────────────────────────────────────────

def admin_welcome(
    name: str,
    email: str,
    temp_password: str,
    login_url: str,
) -> tuple[str, str]:
    """Welcome email sent when a Super Admin creates a new Admin account."""
    content = (
        f"    <h2>Welcome, {name}!</h2>\n"
        f"    <p>Your administrator account for <strong>{_BRAND}</strong> has been "
        "created. Below are your login credentials. Please sign in and "
        "<strong>change your password immediately</strong>.</p>\n"
        f"    <div class=\"box\"><div class=\"label\">Email Address</div>"
        f"<div class=\"value\">{email}</div></div>\n"
        f"    <div class=\"box\"><div class=\"label\">Temporary Password</div>"
        f"<div class=\"value\">{temp_password}</div></div>\n"
        f"    <a class=\"btn\" href=\"{login_url}\">Sign In Now</a>\n"
        "    <div class=\"notice\">&#9888;&nbsp; This is a temporary password. "
        "You will be prompted to set a new password on your first login. "
        "Keep this message confidential.</div>\n"
        "    <p>If you did not expect this email, please contact your system "
        "administrator immediately.</p>"
    )
    html = _layout("Admin Account Created", content)
    plain = (
        f"Welcome to {_BRAND}, {name}!\n\n"
        "Your admin account has been created.\n\n"
        f"Email:              {email}\n"
        f"Temporary Password: {temp_password}\n\n"
        f"Sign in at: {login_url}\n\n"
        "You will be asked to change your password after first login.\n"
        "Keep this message confidential.\n\n"
        f"-- {_BRAND}"
    )
    return html, plain


# ─── Student Welcome ───────────────────────────────────────────────────────────

def student_welcome(
    name: str,
    roll_number: str,
    email: str,
    temp_password: str,
    login_url: str,
) -> tuple[str, str]:
    """Welcome email sent when an Admin creates a new Student account."""
    content = (
        f"    <h2>Welcome, {name}!</h2>\n"
        f"    <p>Your student account for <strong>{_BRAND}</strong> has been "
        "created. Use the credentials below to sign in for the first time.</p>\n"
        f"    <div class=\"box\"><div class=\"label\">Roll Number</div>"
        f"<div class=\"value\">{roll_number}</div></div>\n"
        f"    <div class=\"box\"><div class=\"label\">Email Address</div>"
        f"<div class=\"value\">{email}</div></div>\n"
        f"    <div class=\"box\"><div class=\"label\">Temporary Password</div>"
        f"<div class=\"value\">{temp_password}</div></div>\n"
        f"    <a class=\"btn\" href=\"{login_url}\">Sign In Now</a>\n"
        "    <div class=\"notice\">&#9888;&nbsp; Your initial password is your "
        "roll number. You will be required to change it after your first login. "
        "Keep this message confidential.</div>\n"
    )
    html = _layout("Student Account Created", content)
    plain = (
        f"Welcome to {_BRAND}, {name}!\n\n"
        "Your student account has been created.\n\n"
        f"Roll Number:        {roll_number}\n"
        f"Email:              {email}\n"
        f"Temporary Password: {temp_password}\n\n"
        f"Sign in at: {login_url}\n\n"
        "You will be asked to change your password after first login.\n"
        "Keep this message confidential.\n\n"
        f"-- {_BRAND}"
    )
    return html, plain


# ─── Password OTP Notification ───────────────────────────────────────────────

def password_otp(
    name: str,
    otp: str,
    expires_minutes: int = 5,
) -> tuple[str, str]:
    """Password recovery OTP email sent on a forgot-password request."""
    content = (
        f"    <h2>Password Recovery Request</h2>\n"
        f"    <p>Hi {name}, we received a request to recover the password for "
        f"your <strong>{_BRAND}</strong> account.</p>\n"
        f"    <p>Your 6-digit Verification Code (OTP) is:</p>\n"
        f"    <div class=\"box\" style=\"text-align:center;\">"
        f"<div class=\"label\">One-Time Password (OTP)</div>"
        f"<div class=\"value\" style=\"font-size:32px;letter-spacing:8px;color:#4f46e5;margin:8px 0;\">{otp}</div></div>\n"
        f"    <div class=\"notice\">&#9888;&nbsp; This verification code is valid for <strong>{expires_minutes} minutes</strong>. "
        "Do not share this OTP with anyone. Our team will never ask for your code.</div>\n"
        f"    <p style=\"font-size:13px;color:#6b7280;\">If you did not request this OTP, "
        "please secure your account or ignore this message.</p>\n"
    )
    html = _layout("Password Recovery OTP", content)
    plain = (
        f"Hi {name},\n\n"
        f"We received a request to recover your {_BRAND} password.\n\n"
        f"Your 6-digit Verification Code (OTP):\n{otp}\n\n"
        f"This OTP expires in {expires_minutes} minutes.\n"
        "Do not share this code with anyone.\n\n"
        f"-- {_BRAND}"
    )
    return html, plain


# ─── Password Reset Link ─────────────────────────────────────────────────────

def password_reset(
    name: str,
    reset_url: str,
    expires_minutes: int = 60,
) -> tuple[str, str]:
    """Password reset link email sent on a forgot-password request."""
    content = (
        f"    <h2>Reset Your Password</h2>\n"
        f"    <p>Hi {name}, we received a request to reset the password for "
        f"your <strong>{_BRAND}</strong> account.</p>\n"
        f"    <p>Click the button below to set a new password. This link expires "
        f"in <strong>{expires_minutes} minutes</strong>.</p>\n"
        f"    <a class=\"btn\" href=\"{reset_url}\">Reset Password</a>\n"
        "    <div class=\"notice\">&#128274;&nbsp; If you did not request a password "
        "reset, please ignore this email. Your password will not change. "
        "Do not share this link with anyone.</div>\n"
        f"    <p style=\"font-size:13px;color:#6b7280;\">If the button does not work, "
        "copy and paste the following link into your browser:<br/>"
        f"<a href=\"{reset_url}\" style=\"color:#4f46e5;word-break:break-all;\">"
        f"{reset_url}</a></p>\n"
    )
    html = _layout("Password Reset Request", content)
    plain = (
        f"Hi {name},\n\n"
        f"We received a request to reset your {_BRAND} password.\n\n"
        f"Reset link (expires in {expires_minutes} minutes):\n{reset_url}\n\n"
        "If you did not request this, ignore this email.\n"
        "Do not share this link with anyone.\n\n"
        f"-- {_BRAND}"
    )
    return html, plain


# ─── Password Changed Confirmation ───────────────────────────────────────────

def password_changed_notice(
    name: str,
    changed_at_str: str,
) -> tuple[str, str]:
    """Confirmation email sent after a successful password change or reset."""
    content = (
        f"    <h2>Password Changed Successfully</h2>\n"
        f"    <p>Hi {name}, the password for your <strong>{_BRAND}</strong> "
        "account was changed successfully.</p>\n"
        f"    <div class=\"box\"><div class=\"label\">Changed At</div>"
        f"<div class=\"value\" style=\"font-size:15px;font-family:inherit;\">"
        f"{changed_at_str}</div></div>\n"
        "    <div class=\"notice\">&#128274;&nbsp; If you did not make this change, "
        "contact your administrator immediately or reach us at "
        f"<strong>{_SUPPORT_EMAIL}</strong>.</div>\n"
        f"    <p>For your security, never share your password with anyone. "
        f"{_BRAND} staff will never ask for your password.</p>\n"
    )
    html = _layout("Password Changed", content)
    plain = (
        f"Hi {name},\n\n"
        f"Your {_BRAND} account password was changed successfully.\n\n"
        f"Changed at: {changed_at_str}\n\n"
        "If you did not make this change, contact your administrator immediately\n"
        f"or email {_SUPPORT_EMAIL}.\n\n"
        f"-- {_BRAND}"
    )
    return html, plain
