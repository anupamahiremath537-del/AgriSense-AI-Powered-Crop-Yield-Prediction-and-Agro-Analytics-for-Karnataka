"""
AgriSense User Management Database (Supabase Built-in Auth backend)
Uses Supabase Auth (`/auth/v1/*`) with bcrypt password hashing and `public.profiles`.
Features:
- Register new users via Supabase Auth (`POST /auth/v1/signup`)
- Sign in with email & password via Supabase Auth (`POST /auth/v1/token?grant_type=password`)
- Password recovery via 6-digit OTP (Gmail SMTP `AgriSense <devduttpadikkal1817@gmail.com>` or Supabase Custom SMTP)
- Session sign-out (`POST /auth/v1/logout`)
"""

import hashlib
import hmac
import re
import secrets
import smtplib
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr
import httpx
from .config import (
    SUPABASE_URL,
    SUPABASE_KEY,
    SUPABASE_SERVICE_ROLE_KEY,
    SMTP_HOST,
    SMTP_PORT,
    SMTP_EMAIL,
    SMTP_SENDER_NAME,
    SMTP_APP_PASSWORD,
)

# Fallback memory store if password_reset_otps table is unreachable; primary store is Supabase Postgres.
_PENDING_OTPS: dict[str, dict] = {}
_OTP_TTL_SECONDS = 600


def _otp_rest_headers() -> dict[str, str]:
    return {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json",
    }


def _store_otp_record(email: str, user_id: str, otp_hash: str, salt: str, expires_at_ts: float) -> None:
    _PENDING_OTPS[email] = {
        "hash": otp_hash,
        "salt": salt,
        "user_id": user_id,
        "expires_at": expires_at_ts,
    }
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return
    expires_iso = datetime.fromtimestamp(expires_at_ts, tz=timezone.utc).isoformat()
    try:
        headers = _otp_rest_headers()
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
        httpx.post(
            f"{SUPABASE_URL}/rest/v1/password_reset_otps",
            headers=headers,
            params={"on_conflict": "email"},
            json={
                "email": email,
                "user_id": user_id,
                "otp_hash": otp_hash,
                "salt": salt,
                "expires_at": expires_iso,
            },
            timeout=8.0,
        )
    except httpx.HTTPError:
        pass


def _load_otp_record(email: str) -> dict | None:
    if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
        try:
            resp = httpx.get(
                f"{SUPABASE_URL}/rest/v1/password_reset_otps",
                headers=_otp_rest_headers(),
                params={"select": "email,user_id,otp_hash,salt,expires_at", "email": f"eq.{email}", "limit": 1},
                timeout=8.0,
            )
            if resp.status_code == 200:
                rows = resp.json()
                if isinstance(rows, list) and rows:
                    row = rows[0]
                    exp_ts = datetime.fromisoformat(str(row["expires_at"]).replace("Z", "+00:00")).timestamp()
                    return {
                        "hash": str(row["otp_hash"]),
                        "salt": str(row["salt"]),
                        "user_id": str(row["user_id"]),
                        "expires_at": exp_ts,
                    }
        except (httpx.HTTPError, ValueError, KeyError):
            pass
    return _PENDING_OTPS.get(email)


def _delete_otp_record(email: str) -> None:
    _PENDING_OTPS.pop(email, None)
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return
    try:
        httpx.delete(
            f"{SUPABASE_URL}/rest/v1/password_reset_otps",
            headers=_otp_rest_headers(),
            params={"email": f"eq.{email}"},
            timeout=8.0,
        )
    except httpx.HTTPError:
        pass


def _build_headers(api_key: str, bearer_token: str | None = None) -> dict[str, str]:
    """Builds Supabase Auth headers for publishable/anon keys and user JWT tokens."""
    headers = {
        "apikey": api_key,
        "Content-Type": "application/json",
    }
    if bearer_token:
        headers["Authorization"] = f"Bearer {bearer_token}"
    elif api_key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _extract_auth_error(response: httpx.Response) -> str:
    """Extracts a human-readable error message from a Supabase Auth error response."""
    try:
        body = response.json()
        if isinstance(body, dict):
            return str(
                body.get("msg")
                or body.get("error_description")
                or body.get("message")
                or body.get("error")
                or response.text
            )
    except ValueError:
        pass
    return response.text or f"HTTP {response.status_code}"


def _auth_request(
    method: str,
    path: str,
    payload: dict | None = None,
    bearer_token: str | None = None,
    api_key_override: str | None = None,
) -> tuple[bool, dict | str]:
    """Executes an HTTP request against Supabase Auth (`/auth/v1/...`)."""
    key = api_key_override or SUPABASE_KEY
    if not SUPABASE_URL or not key:
        return False, "Supabase is not configured. Please set SUPABASE_URL and SUPABASE_KEY in .env."

    endpoint = f"{SUPABASE_URL}/auth/v1/{path.lstrip('/')}"
    try:
        response = httpx.request(
            method,
            endpoint,
            headers=_build_headers(key, bearer_token=bearer_token),
            json=payload,
            timeout=15.0,
        )
    except httpx.HTTPError as exc:
        return False, f"Unable to reach Supabase Auth: {exc}"

    if response.status_code >= 400:
        return False, _extract_auth_error(response)

    if not response.content:
        return True, {}

    try:
        data = response.json()
    except ValueError:
        return False, "Received an invalid JSON response from Supabase Auth."

    if not isinstance(data, dict):
        return False, "Unexpected response format from Supabase Auth."

    return True, data


def init_user_db() -> bool:
    """Checks that Supabase Auth configuration is present."""
    return bool(SUPABASE_URL and SUPABASE_KEY)


def is_valid_email(email: str) -> bool:
    """Validates standard email format."""
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return bool(re.match(pattern, email.strip()))


def register_user(username: str, email: str, password: str, confirm_password: str) -> tuple[bool, str]:
    """
    Registers a new user via Supabase Built-in Auth (`auth.users`).
    Returns (True, success_msg) or (False, error_msg).
    """
    username = username.strip()
    email = email.strip().lower()

    if not username:
        return False, "Username is required."
    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if not email:
        return False, "Email address is required."
    if not is_valid_email(email):
        return False, "Please enter a valid email address (e.g. user@example.com)."
    if not password:
        return False, "Password is required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if password != confirm_password:
        return False, "Password and Confirm Password do not match."

    ok, res = _auth_request(
        "POST",
        "signup",
        payload={
            "email": email,
            "password": password,
            "data": {
                "username": username,
                "full_name": username,
            },
        },
    )
    if not ok:
        err = str(res)
        low = err.lower()
        if "already registered" in low:
            return False, f"Email '{email}' is already registered. Please sign in or reset password."
        if "rate limit" in low:
            return False, (
                "Supabase built-in email rate limit reached (2 emails/hour). "
                "Disable 'Confirm email' in Supabase Dashboard → Authentication → Providers → Email "
                "(or configure custom SMTP) and click Register again."
            )
        return False, err

    user_obj = res.get("user") if isinstance(res.get("user"), dict) else res
    identities = user_obj.get("identities") if isinstance(user_obj, dict) else None
    if isinstance(identities, list) and len(identities) == 0:
        return False, f"Email '{email}' is already registered. Please sign in or reset password."

    if res.get("session") or res.get("access_token"):
        return True, f"Account '{username}' created successfully! You can now sign in."

    return (
        True,
        f"Account '{username}' created! Please check '{email}' for the confirmation link before signing in.",
    )


def verify_user(email: str, password: str) -> tuple[bool, dict | str]:
    """
    Verifies user login credentials via Supabase Built-in Auth (`auth.users`).
    Returns (True, user_dict) or (False, error_msg).
    """
    target = email.strip().lower()
    if not target or not password:
        return False, "Please enter both email address and password."
    if not is_valid_email(target):
        return False, "Please enter your registered Email Address to sign in."

    ok, res = _auth_request(
        "POST",
        "token?grant_type=password",
        payload={
            "email": target,
            "password": password,
        },
    )
    if not ok:
        err = str(res)
        low = err.lower()
        if "email not confirmed" in low:
            return False, "Email not confirmed yet. Please confirm your email from your inbox before signing in."
        if "invalid login credentials" in low:
            return False, "Incorrect email or password. Please verify your credentials and try again."
        return False, err

    user_obj = res.get("user") if isinstance(res.get("user"), dict) else {}
    meta = user_obj.get("user_metadata") if isinstance(user_obj.get("user_metadata"), dict) else {}
    resolved_email = str(user_obj.get("email") or target)
    username = str(meta.get("username") or meta.get("full_name") or resolved_email.split("@")[0])

    return True, {
        "id": str(user_obj.get("id", "")),
        "username": username,
        "email": resolved_email,
        "created_at": str(user_obj.get("created_at", "")),
        "access_token": str(res.get("access_token", "")),
        "refresh_token": str(res.get("refresh_token", "")),
    }


def _find_admin_user_id(email: str) -> str | None:
    """Looks up a Supabase Auth user ID by email using SUPABASE_SERVICE_ROLE_KEY."""
    if not SUPABASE_SERVICE_ROLE_KEY:
        return None
    ok, res = _auth_request(
        "GET",
        "admin/users?page=1&per_page=1000",
        bearer_token=SUPABASE_SERVICE_ROLE_KEY,
        api_key_override=SUPABASE_SERVICE_ROLE_KEY,
    )
    if not ok:
        return None
    for u in res.get("users") or []:
        if str(u.get("email", "")).strip().lower() == email:
            return str(u.get("id"))
    return None


def _send_gmail_otp_email(recipient_email: str, otp_code: str) -> tuple[bool, str]:
    """Sends a 6-digit password reset OTP email from AgriSense <devduttpadikkal1817@gmail.com>."""
    if not SMTP_APP_PASSWORD:
        return False, "SMTP_APP_PASSWORD is not configured."

    msg = EmailMessage()
    msg["Subject"] = "AgriSense Password Reset OTP"
    msg["From"] = formataddr((SMTP_SENDER_NAME or "AgriSense", SMTP_EMAIL))
    msg["To"] = recipient_email
    msg.set_content(
        f"Hello,\n\n"
        f"Your AgriSense password reset OTP is: {otp_code}\n\n"
        f"This code expires in 10 minutes. If you did not request this, please ignore this email.\n\n"
        f"— {SMTP_SENDER_NAME or 'AgriSense'}"
    )
    msg.add_alternative(
        f"""
        <div style="font-family: Arial, sans-serif; max-width: 480px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px;">
            <h2 style="color: #0d1b2a; margin-top: 0;">🌾 {SMTP_SENDER_NAME or 'AgriSense'} Password Reset</h2>
            <p style="color: #334155;">Use the verification OTP below to reset your password:</p>
            <div style="background: #f0fdf4; border: 2px solid #16a34a; border-radius: 10px; padding: 14px; text-align: center; font-size: 28px; font-weight: 800; letter-spacing: 6px; color: #15803d; margin: 18px 0;">
                {otp_code}
            </div>
            <p style="color: #64748b; font-size: 13px;">This OTP is valid for 10 minutes. If you did not request a password reset, you can safely ignore this message.</p>
        </div>
        """,
        subtype="html",
    )

    try:
        if SMTP_PORT == 465:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=15) as server:
                server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
                server.send_message(msg)
        else:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
                server.starttls()
                server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
                server.send_message(msg)
        return True, f"OTP sent from {SMTP_SENDER_NAME} ({SMTP_EMAIL}) to '{recipient_email}'."
    except smtplib.SMTPAuthenticationError:
        return False, (
            f"Gmail SMTP login failed for {SMTP_EMAIL}. "
            "Use a 16-character Google App Password (not your regular Gmail password) in SMTP_APP_PASSWORD."
        )
    except Exception as exc:
        return False, f"Failed to send OTP email: {exc}"


def send_password_reset(email: str, redirect_to: str | None = None) -> tuple[bool, str]:
    """
    Sends a password reset OTP to `email`.
    - If `SMTP_APP_PASSWORD` & `SUPABASE_SERVICE_ROLE_KEY` are set in `.env`, sends a 6-digit OTP
      directly from `AgriSense <devduttpadikkal1817@gmail.com>` via Gmail SMTP.
    - Otherwise uses Supabase Auth (`POST /auth/v1/recover`), which uses your configured Supabase Custom SMTP.
    """
    target = email.strip().lower()
    if not target:
        return False, "Email address is required."
    if not is_valid_email(target):
        return False, "Please enter a valid email address (e.g. user@example.com)."

    if SMTP_APP_PASSWORD:
        if not SUPABASE_SERVICE_ROLE_KEY:
            return False, (
                "SUPABASE_SERVICE_ROLE_KEY is required in .env to verify accounts and update passwords "
                "when sending OTPs via direct Gmail SMTP."
            )
        user_id = _find_admin_user_id(target)
        if not user_id:
            return False, f"No registered account found with email '{target}'."

        otp_code = f"{secrets.randbelow(900000) + 100000}"
        salt = secrets.token_hex(8)
        otp_hash = hashlib.sha256(f"{salt}:{otp_code}".encode("utf-8")).hexdigest()
        _store_otp_record(target, user_id, otp_hash, salt, time.time() + _OTP_TTL_SECONDS)
        ok_mail, mail_msg = _send_gmail_otp_email(target, otp_code)
        if not ok_mail:
            _delete_otp_record(target)
            return False, mail_msg
        return True, mail_msg

    path = f"recover?redirect_to={redirect_to}" if redirect_to else "recover"
    ok, res = _auth_request("POST", path, payload={"email": target})
    if not ok:
        err = str(res)
        if "rate limit" in err.lower():
            return False, (
                "Email rate limit reached. Configure Custom SMTP (AgriSense / devduttpadikkal1817@gmail.com) "
                "in Supabase Dashboard → Authentication → SMTP Settings, or set SMTP_APP_PASSWORD & "
                "SUPABASE_SERVICE_ROLE_KEY in .env."
            )
        return False, err

    return (
        True,
        f"OTP recovery email requested for '{target}'. Check your inbox for the 6-digit OTP.",
    )


def verify_recovery_otp(email: str, otp_code: str) -> tuple[bool, dict | str]:
    """
    Verifies the 6-digit recovery OTP before unlocking the New Password form.
    Returns (True, recovery_context_dict) or (False, error_msg).
    """
    target = email.strip().lower()
    code = otp_code.strip()

    if not target or not is_valid_email(target):
        return False, "Please enter a valid email address."
    if not code:
        return False, "Please enter the OTP sent to your email."

    entry = _load_otp_record(target)
    if entry is not None:
        if time.time() > entry["expires_at"]:
            _delete_otp_record(target)
            return False, "OTP has expired. Please request a new OTP."
        calc = hashlib.sha256(f"{entry['salt']}:{code}".encode("utf-8")).hexdigest()
        if not hmac.compare_digest(calc, entry["hash"]):
            return False, "Invalid OTP code. Please check your email and try again."
        return True, {"mode": "admin", "email": target, "user_id": entry["user_id"], "otp": code}

    ok, verify_res = _auth_request(
        "POST",
        "verify",
        payload={"type": "recovery", "email": target, "token": code},
    )
    if not ok:
        return False, str(verify_res)

    access_token = str(verify_res.get("access_token", ""))
    if not access_token:
        return False, "Invalid or expired OTP code."

    return True, {"mode": "supabase", "email": target, "access_token": access_token}


def complete_password_reset(
    recovery_ctx: dict,
    new_password: str,
    confirm_password: str,
) -> tuple[bool, str]:
    """Updates the user's password in Supabase Auth after OTP verification succeeds."""
    if not new_password or len(new_password) < 6:
        return False, "New password must be at least 6 characters."
    if new_password != confirm_password:
        return False, "Passwords do not match."

    mode = recovery_ctx.get("mode")
    if mode == "admin":
        target = str(recovery_ctx.get("email", "")).strip().lower()
        user_id = str(recovery_ctx.get("user_id", ""))
        code = str(recovery_ctx.get("otp", ""))
        ok_chk, chk = verify_recovery_otp(target, code)
        if not ok_chk:
            return False, str(chk)
        ok_upd, upd_res = _auth_request(
            "PUT",
            f"admin/users/{user_id}",
            payload={"password": new_password},
            bearer_token=SUPABASE_SERVICE_ROLE_KEY,
            api_key_override=SUPABASE_SERVICE_ROLE_KEY,
        )
        if not ok_upd:
            return False, str(upd_res)
        _delete_otp_record(target)
        return True, "Your password has been reset! You can now sign in with your new password."

    access_token = str(recovery_ctx.get("access_token", ""))
    if not access_token:
        return False, "Recovery session expired. Please verify your OTP again."

    ok_upd, upd_res = _auth_request(
        "PUT",
        "user",
        payload={"password": new_password},
        bearer_token=access_token,
    )
    if not ok_upd:
        return False, str(upd_res)

    return True, "Your password has been reset! You can now sign in with your new password."


def reset_password(
    email: str,
    recovery_code: str,
    new_password: str,
    confirm_password: str,
) -> tuple[bool, str]:
    """Verifies OTP and updates password in a single call."""
    ok, ctx = verify_recovery_otp(email, recovery_code)
    if not ok or not isinstance(ctx, dict):
        return False, str(ctx)
    return complete_password_reset(ctx, new_password, confirm_password)


def reset_password_with_token_hash(
    token_hash: str,
    new_password: str,
    confirm_password: str,
) -> tuple[bool, str]:
    """Completes password reset using a `token_hash` from a Supabase recovery email link."""
    th = token_hash.strip()
    if not th:
        return False, "Missing recovery token."
    if not new_password or len(new_password) < 6:
        return False, "New password must be at least 6 characters."
    if new_password != confirm_password:
        return False, "Passwords do not match."

    ok, verify_res = _auth_request("POST", "verify", payload={"type": "recovery", "token_hash": th})
    if not ok:
        return False, str(verify_res)

    access_token = str(verify_res.get("access_token", ""))
    if not access_token:
        return False, "Recovery link is invalid or has expired."

    return complete_password_reset({"mode": "supabase", "access_token": access_token}, new_password, confirm_password)


def sign_out_user(access_token: str | None) -> None:
    """Revokes the current Supabase Auth session (best-effort)."""
    if not access_token:
        return
    _auth_request("POST", "logout", bearer_token=access_token)
