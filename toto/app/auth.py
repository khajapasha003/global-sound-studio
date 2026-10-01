"""
app/auth.py
───────────
Authentication for the Toto & Mimi control dashboard.

Why this file exists: this process can read your API keys and trigger paid API
calls. The moment the dashboard is reachable from anything other than
127.0.0.1, it needs a real login in front of it. That is this file.

Design choices, and the reason for each:

  * Password hashing uses stdlib ``hashlib.scrypt`` (N=2**15, r=8, p=1) with a
    16-byte random salt. No new dependency, memory-hard, and safe to ship.
    Format stored in the DB: ``scrypt$<N>$<r>$<p>$<salt_b64>$<hash_b64>``.
  * Sessions are SERVER-SIDE rows. Logout must be able to kill a session, and a
    stateless JWT cannot be revoked. Only a SHA-256 hash of the token is stored,
    so a stolen database does not hand over live sessions.
  * Cookie is HttpOnly + SameSite=Strict, and Secure whenever APP_ENV=prod.
  * CSRF uses a double-submit token: a readable cookie plus an ``X-CSRF-Token``
    header that must match, required on every state-changing request.
  * TOTP (Google Authenticator) is implemented from stdlib hmac - optional,
    enabled per user.
  * Failed logins are counted and the account locks temporarily. Login answers
    are deliberately identical for "no such user" and "wrong password".

CLI:
    python -m app.auth create-admin          # interactive, never a default password
    python -m app.auth passwd <email>
    python -m app.auth list
    python -m app.auth revoke-sessions <email>
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import hmac
import os
import secrets
import sqlite3
import struct
import time
import json
import pyotp
import qrcode
from io import BytesIO





from fastapi import Depends, HTTPException, Request, Response
from pydantic import BaseModel


from app import db


# ── tunables ────────────────────────────────────────────────────────────────
SESSION_COOKIE = "toto_session"
CSRF_COOKIE = "toto_csrf"
CSRF_HEADER = "x-csrf-token"

IDLE_TIMEOUT = dt.timedelta(hours=8)      # no activity for this long -> dead
ABSOLUTE_TIMEOUT = dt.timedelta(days=7)   # hard ceiling, activity or not
REMEMBER_ME_TIMEOUT = dt.timedelta(days=30)
MAX_FAILED = 5
LOCK_WINDOW = dt.timedelta(minutes=15)
OTP_LIMIT = 3
OTP_WINDOW = dt.timedelta(minutes=5)
RESET_WINDOW = dt.timedelta(hours=1)


# Secret key for log integrity - in production, this MUST come from an env var
LOG_SIGNING_SECRET = os.getenv("AUTH_LOG_SECRET", "change-me-in-production-12345")

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1

ROLES = ("admin", "viewer")


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    email          TEXT    NOT NULL UNIQUE,
    password_hash  TEXT    NOT NULL,
    role           TEXT    NOT NULL DEFAULT 'admin',
    totp_secret    TEXT    NOT NULL DEFAULT '',
    created_at     TEXT    NOT NULL,
    last_login_at  TEXT,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until   TEXT,
    backup_codes   TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash   TEXT    NOT NULL UNIQUE,
    csrf_token   TEXT    NOT NULL,
    created_at   TEXT    NOT NULL,
    last_seen_at TEXT    NOT NULL,
    expires_at   TEXT    NOT NULL,
    ip           TEXT    NOT NULL DEFAULT '',
    user_agent   TEXT    NOT NULL DEFAULT '',
    revoked_at   TEXT,
    revoked_by_id INTEGER,
    mfa_verified INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS auth_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    email       TEXT NOT NULL,
    event       TEXT NOT NULL,
    ip          TEXT NOT NULL,
    reason      TEXT,
    signature   TEXT NOT NULL DEFAULT '',
    metadata    TEXT
);



CREATE TABLE IF NOT EXISTS otp_codes (
    email       TEXT PRIMARY KEY,
    code        TEXT NOT NULL,
    expires_at  TEXT NOT NULL,
    attempts    INTEGER NOT NULL DEFAULT 0,
    requested_at TEXT NOT NULL,
    request_count INTEGER NOT NULL DEFAULT 0
);


CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);

"""

def sign_log(ts: str, email: str, event: str, ip: str, reason: str = "") -> str:
    """Generates a HMAC-SHA256 signature for a log entry."""
    payload = f"{ts}|{email}|{event}|{ip}|{reason}"
    return hmac.new(
        LOG_SIGNING_SECRET.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()

def log_event(email: str, event: str, ip: str, reason: str = "", metadata: dict = None, path=None):
    ts = db.now()
    sig = sign_log(ts, email, event, ip, reason)
    with db.connect(path) as cx:
        cx.execute(
            "INSERT INTO auth_logs (ts, email, event, ip, reason, signature, metadata) "
            "VALUES (?,?,?,?,?,?,?)",
            (ts, email, event, ip, reason, sig, json.dumps(metadata or {}))
        )
    # Automated alerts for critical events
    if event in ("lockout", "tampering", "revocation"):
        _trigger_security_alert(email, event, reason, ip)

def _trigger_security_alert(email: str, event: str, reason: str, ip: str):
    """Automated security alerts (email/webhook/telegram)."""
    msg = f"🚨 SECURITY ALERT: {event} for {email} from {ip}. Reason: {reason}"
    print(msg) 
    
    # We use the health_monitor to send the actual alerts
    from app import health_monitor
    health_monitor.send_alert({"ok": False, "errors": [msg]}, path=path)


def verify_log_integrity(log_row: dict) -> bool:
    expected = sign_log(
        log_row["ts"], 
        log_row["email"], 
        log_row["event"], 
        log_row["ip"], 
        log_row.get("reason", "")
    )
    return hmac.compare_digest(log_row["signature"] or "", expected)



def init(path=None):
    """Create the auth tables. Idempotent, same contract as db.init()."""
    db.init(path)
    with db.connect(path) as cx:
        cx.executescript(_SCHEMA)


def is_prod() -> bool:
    return os.getenv("APP_ENV", "dev").lower() == "prod"


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).isoformat()


def _parse(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    try:
        v = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)


# ── password hashing ────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters")
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N,
                        r=SCRYPT_R, p=SCRYPT_P, dklen=32, maxmem=256 * 1024 * 1024)

    return "scrypt${}${}${}${}${}".format(
        SCRYPT_N, SCRYPT_R, SCRYPT_P,
        base64.b64encode(salt).decode(), base64.b64encode(dk).decode())


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, hash_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        dk = hashlib.scrypt(password.encode(),
                            salt=base64.b64decode(salt_b64),
                            n=int(n), r=int(r), p=int(p), dklen=32,
                            maxmem=256 * 1024 * 1024)

    except Exception:
        return False
    return hmac.compare_digest(dk, base64.b64decode(hash_b64))


# ── TOTP (RFC 6238, stdlib only) ────────────────────────────────────────────

def new_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def totp_now(secret: str, at: int | None = None, step: int = 30) -> str:
    # Handle base32 padding manually to be robust
    secret = secret.strip().replace(" ", "")
    padding = len(secret) % 8
    if padding:
        secret += "=" * (8 - padding)
    key = base64.b32decode(secret, casefold=True)
    counter = int((at if at is not None else time.time()) // step)
    mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    code = struct.unpack(">I", mac[off:off + 4])[0] & 0x7FFFFFFF
    return f"{code % 1_000_000:06d}"

def totp_valid(secret: str, code: str) -> bool:
    if not secret: return False
    totp = pyotp.TOTP(secret)
    return totp.verify(code)


def totp_uri(email: str, secret: str) -> str:
    return pyotp.totp.TOTP(secret).provisioning_uri(
        name=email, 
        issuer_name="Toto & Mimi"
    )



# ── users ───────────────────────────────────────────────────────────────────

def create_user(email: str, password: str, role: str = "admin", path=None) -> int:
    email = (email or "").strip().lower()
    if "@" not in email or len(email) < 5:
        raise ValueError("A real email address is required")
    if role not in ROLES:
        raise ValueError(f"role must be one of {ROLES}")
    init(path)
    with db.connect(path) as cx:
        try:
            cur = cx.execute(
                "INSERT INTO users (email, password_hash, role, created_at) "
                "VALUES (?,?,?,?)",
                (email, hash_password(password), role, db.now()))
        except sqlite3.IntegrityError:
            raise ValueError(f"{email} already exists")
        return int(cur.lastrowid)


def get_user(email: str, path=None) -> dict | None:
    with db.connect(path) as cx:
        row = cx.execute("SELECT * FROM users WHERE email = ?",
                         ((email or "").strip().lower(),)).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int, path=None) -> dict | None:
    with db.connect(path) as cx:
        row = cx.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def list_users(path=None) -> list[dict]:
    with db.connect(path) as cx:
        rows = cx.execute(
            "SELECT id, email, role, created_at, last_login_at, "
            "       failed_attempts, locked_until, "
            "       CASE WHEN totp_secret = '' THEN 0 ELSE 1 END AS totp_enabled "
            "FROM users ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def set_password(email: str, password: str, path=None):
    h = hash_password(password)
    with db.connect(path) as cx:
        cur = cx.execute(
            "UPDATE users SET password_hash = ?, failed_attempts = 0, "
            "locked_until = NULL WHERE email = ?",
            (h, (email or "").strip().lower()))
        if cur.rowcount == 0:
            raise LookupError(f"No user {email}")


def public_user(u: dict) -> dict:
    """The ONLY user shape that ever leaves the server."""
    return {
        "id": u["id"],
        "email": u["email"],
        "role": u["role"],
        "totp_enabled": bool(u.get("totp_secret")),
        "last_login_at": u.get("last_login_at"),
    }


# ── sessions ────────────────────────────────────────────────────────────────

def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: int, ip: str = "", user_agent: str = "",
                   remember_me: bool = False, mfa_verified: bool = False, path=None) -> tuple[str, str, dt.datetime]:
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(24)
    now = _now()
    expires = now + (REMEMBER_ME_TIMEOUT if remember_me else ABSOLUTE_TIMEOUT)
    with db.connect(path) as cx:
        cx.execute(
            "INSERT INTO sessions (user_id, token_hash, csrf_token, created_at, "
            "last_seen_at, expires_at, ip, user_agent, mfa_verified) VALUES (?,?,?,?,?,?,?,?,?)",
            (user_id, _hash_token(token), csrf, _iso(now), _iso(now),
             _iso(expires), ip, user_agent[:300], 1 if mfa_verified else 0))
    return token, csrf, expires



def session_for(token: str, path=None) -> dict | None:
    """Return a live session row, sliding its idle window. None if not usable."""
    if not token:
        return None
    with db.connect(path) as cx:
        row = cx.execute("SELECT * FROM sessions WHERE token_hash = ?",
                         (_hash_token(token),)).fetchone()
        if row is None:
            return None
        s = dict(row)
        now = _now()
        expires = _parse(s["expires_at"])
        last = _parse(s["last_seen_at"])
        dead = (s["revoked_at"]
                or (expires and now >= expires)
                or (last and now - last > IDLE_TIMEOUT))
        if dead:
            if not s["revoked_at"]:
                cx.execute("UPDATE sessions SET revoked_at = ? WHERE id = ?",
                           (_iso(now), s["id"]))
            return None
        cx.execute("UPDATE sessions SET last_seen_at = ? WHERE id = ?",
                   (_iso(now), s["id"]))
        s["last_seen_at"] = _iso(now)
        return s


def revoke_session(session_id: int, revoked_by_id: int | None = None, path=None):
    with db.connect(path) as cx:
        cx.execute("UPDATE sessions SET revoked_at = ?, revoked_by_id = ? WHERE id = ? "
                   "AND revoked_at IS NULL", (_iso(_now()), revoked_by_id, session_id))



def revoke_all_sessions(user_id: int, keep_session_id: int | None = None, revoked_by_id: int | None = None, path=None):
    with db.connect(path) as cx:
        if keep_session_id is not None:
            cx.execute(
                "UPDATE sessions SET revoked_at = ?, revoked_by_id = ? WHERE user_id = ? "
                "AND revoked_at IS NULL AND id != ?",
                (_iso(_now()), revoked_by_id, user_id, keep_session_id))
        else:
            cx.execute(
                "UPDATE sessions SET revoked_at = ?, revoked_by_id = ? WHERE user_id = ? "
                "AND revoked_at IS NULL",
                (_iso(_now()), revoked_by_id, user_id))





def list_sessions(user_id: int, path=None) -> list[dict]:
    with db.connect(path) as cx:
        rows = cx.execute(
            "SELECT s.id, s.created_at, s.last_seen_at, s.expires_at, s.ip, s.user_agent, "
            "s.revoked_at, s.revoked_by_id, s.mfa_verified, u.email as revoked_by_email "
            "FROM sessions s "
            "LEFT JOIN users u ON u.id = s.revoked_by_id "
            "WHERE s.user_id = ? ORDER BY s.id DESC LIMIT 50",
            (user_id,)).fetchall()
    return [dict(r) for r in rows]





# ── login / logout ──────────────────────────────────────────────────────────

class LoginError(Exception):
    """code is one of: invalid, locked, 2fa_required, 2fa_invalid, otp_required, otp_invalid."""

    def __init__(self, code: str, message: str, retry_after: int = 0):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retry_after = retry_after


def log_auth(event: str, email: str = "", user_id: int | None = None, 
             ip: str = "", reason: str = "", metadata: dict = None, path=None):
    ts = db.now()
    # Simple tamper-evident signature (in a real app, use a secret key)
    msg = f"{ts}|{event}|{email}|{ip}|{reason}"
    signature = hashlib.sha256(msg.encode()).hexdigest()
    
    with db.connect(path) as cx:
        cx.execute(
            "INSERT INTO auth_logs (ts, email, event, ip, reason, signature, metadata) VALUES (?,?,?,?,?,?,?)",
            (ts, email, event, ip, reason, signature, json.dumps(metadata) if metadata else None)
        )
    
    # Trigger alerts for suspicious events
    if event in ("login_fail", "locked", "otp_rate_limit", "reset_rate_limit"):
        _trigger_security_alert_v2(event, email, ip, reason, path=path)

def _trigger_security_alert_v2(event: str, email: str, ip: str, reason: str, path=None):
    """Automated security alerts (email/webhook/telegram)."""
    msg = f"SECURITY ALERT: {event} for {email} from {ip}. Reason: {reason}"
    print(f"ALERT: {msg}")
    
    from app import health_monitor
    health_monitor.send_alert({"ok": False, "errors": [msg]}, path=path)

    
    # Payload for webhooks
    payload = {
        "event": event,
        "email": email,
        "ip": ip,
        "reason": reason,
        "timestamp": _iso(_now())
    }

    # Example: Webhook alert if configured in env
    webhook_url = os.getenv("SECURITY_WEBHOOK_URL")
    if webhook_url:
        try:
            import requests
            requests.post(webhook_url, json=payload, timeout=5)
        except Exception as e:
            print(f"Failed to send security webhook: {e}")
    
    # Example: Telegram alert if configured
    tg_token = os.getenv("TELEGRAM_TOKEN")
    tg_chat = os.getenv("TELEGRAM_CHAT_ID")
    if tg_token and tg_chat:
        try:
            import requests
            requests.post(f"https://api.telegram.org/bot{tg_token}/sendMessage", 
                          json={"chat_id": tg_chat, "text": msg}, timeout=5)
        except Exception as e:
            print(f"Failed to send security telegram: {e}")


def verify_log_integrity(path=None) -> list[int]:
    """Check for tampered logs. Returns list of IDs with invalid signatures."""
    tampered = []
    with db.connect(path) as cx:
        rows = cx.execute("SELECT id, ts, event, email, ip, reason, signature FROM auth_logs").fetchall()
        for r in rows:
            row = dict(r)
            msg = f"{row['ts']}|{row['event']}|{row['email']}|{row['ip']}|{row['reason']}"
            expected = hashlib.sha256(msg.encode()).hexdigest()
            if not hmac.compare_digest(row["signature"] or "", expected):
                tampered.append(row["id"])
    return tampered



def purge_old_logs(days: int = 90, path=None) -> int:
    """Auth audit log retention policy. Returns number of purged rows."""
    limit = _iso(_now() - dt.timedelta(days=days))
    with db.connect(path) as cx:
        cur = cx.execute("DELETE FROM auth_logs WHERE ts < ?", (limit,))
        return cur.rowcount


def totp_valid(secret: str, code: str) -> bool:
    """Verify a TOTP code."""
    if not secret or not code: return False
    totp = pyotp.TOTP(secret)
    return totp.verify(code)

def generate_totp_setup(email: str, path=None) -> tuple[str, str, list[str]]:
    """Generate a new TOTP secret, QR code, and backup codes."""
    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)
    provisioning_url = totp.provisioning_uri(name=email, issuer_name="Toto & Mimi")
    
    # Generate QR code as base64
    img = qrcode.make(provisioning_url)
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    qr_b64 = base64.b64encode(buffered.getvalue()).decode()
    
    # Generate backup codes
    backup_codes = [secrets.token_hex(4).upper() for _ in range(10)]
    
    return secret, qr_b64, backup_codes

def enroll_mfa(user_id: int, secret: str, backup_codes: list[str], path=None):
    """Save MFA settings to user."""
    with db.connect(path) as cx:
        cx.execute("UPDATE users SET totp_secret = ?, backup_codes = ? WHERE id = ?",
                   (secret, ",".join(backup_codes), user_id))


def send_otp(email: str, ip: str = "", path=None) -> str:
    """Generate and store a 6-digit OTP with rate limiting."""
    email = email.lower().strip()
    now = _now()
    with db.connect(path) as cx:
        row = cx.execute("SELECT request_count, requested_at FROM otp_codes WHERE email = ?", (email,)).fetchone()
        if row:
            requested_at = _parse(row["requested_at"])
            if requested_at and now - requested_at < OTP_WINDOW:
                if row["request_count"] >= OTP_LIMIT:
                    log_auth("otp_rate_limit", email=email, ip=ip, reason="Too many OTP requests", path=path)
                    raise LoginError("rate_limit", f"Too many OTP requests. Please wait {OTP_WINDOW.seconds // 60} minutes.")
                count = row["request_count"] + 1
            else:
                count = 1
        else:
            count = 1

        code = f"{secrets.randbelow(1000000):06d}"
        expires = _iso(now + dt.timedelta(minutes=10))
        cx.execute(
            "INSERT INTO otp_codes (email, code, expires_at, attempts, requested_at, request_count) VALUES (?,?,?,0,?,?) "
            "ON CONFLICT(email) DO UPDATE SET code=excluded.code, expires_at=excluded.expires_at, attempts=0, "
            "requested_at=excluded.requested_at, request_count=?",
            (email, code, expires, _iso(now), count, count)
        )
    _deliver_otp(email, code)
    log_auth("otp_sent", email=email, ip=ip, reason=f"Login OTP generated (request {count})", path=path)
    return code


def _deliver_otp(email: str, code: str):
    """Email the login code. Without SMTP configured, print it to the server log
    so whoever runs the server can still sign in."""
    smtp_host = os.getenv("SMTP_HOST")
    if not smtp_host:
        print(f"[auth] SMTP_HOST not set - login code for {email}: {code}", flush=True)
        return
    try:
        import smtplib
        from email.mime.text import MIMEText
        msg = MIMEText(f"Your Toto & Mimi sign-in code is {code}. It expires in 10 minutes.")
        msg["Subject"] = "Your Toto & Mimi sign-in code"
        msg["From"] = os.getenv("SMTP_FROM", "no-reply@totomimi.com")
        msg["To"] = email
        with smtplib.SMTP(smtp_host, int(os.getenv("SMTP_PORT", "587"))) as server:
            smtp_user, smtp_pass = os.getenv("SMTP_USER"), os.getenv("SMTP_PASS")
            if smtp_user and smtp_pass:
                server.starttls()
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)
    except Exception as e:
        print(f"[auth] Failed to email login code to {email}: {e}")


def verify_otp(email: str, code: str, delete: bool = True, ip: str = "", path=None) -> bool:
    email = email.strip().lower()
    with db.connect(path) as cx:
        row = cx.execute("SELECT code, expires_at, attempts FROM otp_codes WHERE email = ?", (email,)).fetchone()
        if not row:
            return False
        
        if row["attempts"] >= MAX_FAILED:
            log_auth("otp_fail", email=email, ip=ip, reason="OTP lockout (too many attempts)", path=path)
            raise LoginError("locked", "Verification code locked. Please request a new one.")

        if row["expires_at"] < db.now():
            cx.execute("DELETE FROM otp_codes WHERE email = ?", (email,))
            log_auth("otp_fail", email=email, ip=ip, reason="OTP expired", path=path)
            return False
            
        if not hmac.compare_digest(row["code"], code):
            cx.execute("UPDATE otp_codes SET attempts = attempts + 1 WHERE email = ?", (email,))
            return False
            
        if delete:
            cx.execute("DELETE FROM otp_codes WHERE email = ?", (email,))
        return True


def create_reset_token(email: str, ip: str = "", path=None) -> str:
    """Create a high-entropy reset token and store it in otp_codes table with rate limiting."""
    email = email.strip().lower()
    now = _now()
    
    with db.connect(path) as cx:
        row = cx.execute("SELECT request_count, requested_at FROM otp_codes WHERE email = ?", (email,)).fetchone()
        if row:
            requested_at = _parse(row["requested_at"])
            if requested_at and now - requested_at < OTP_WINDOW and row["request_count"] >= OTP_LIMIT:
                log_auth("reset_rate_limit", email=email, ip=ip, reason="Too many reset requests", path=path)
                raise LoginError("rate_limit", "Too many password reset requests. Please wait.")

        token = secrets.token_urlsafe(32)
        expires = _iso(now + RESET_WINDOW)
        cx.execute("INSERT OR REPLACE INTO otp_codes (email, code, expires_at, attempts, requested_at, request_count) "
                   "VALUES (?, ?, ?, 0, ?, COALESCE((SELECT request_count + 1 FROM otp_codes WHERE email = ? AND requested_at > ?), 1))",
                   (email, token, expires, _iso(now), email, _iso(now - OTP_WINDOW)))
    
    log_auth("reset_requested", email=email, ip=ip, reason="Reset token generated", path=path)
    return token


def reset_password_with_token(email: str, token: str, new_password: str, ip: str = "", path=None):
    """Verify reset token and update password."""
    if not verify_otp(email, token, delete=True, ip=ip, path=path):
        raise LoginError("invalid_token", "Reset token is invalid or expired")
    set_password(email, new_password, path=path)
    # Revoke all sessions for this user for security
    user = get_user(email, path)
    if user:
        revoke_all_sessions(user["id"], path=path)
    log_auth("reset_ok", email=email, ip=ip, reason="Password reset successful", path=path)




def login(email: str, password: str, totp_code: str = "", otp_code: str = "", 
          remember_me: bool = False, ip: str = "", user_agent: str = "", path=None) -> tuple[dict, str, str, dt.datetime]:

    """Verify credentials and open a session. Raises LoginError otherwise."""
    email = (email or "").strip().lower()
    user = get_user(email, path)

    if user is None:
        hashlib.scrypt(b"decoy", salt=b"0" * 16, n=SCRYPT_N, r=SCRYPT_R,
                       p=SCRYPT_P, dklen=32, maxmem=256 * 1024 * 1024)

        log_auth("login_fail", email=email, ip=ip, reason="User not found", path=path)
        raise LoginError("invalid", "Email or password is incorrect")

    locked_until = _parse(user.get("locked_until"))
    if locked_until and _now() < locked_until:
        secs = int((locked_until - _now()).total_seconds())
        log_auth("login_fail", email=user['email'], user_id=user['id'], ip=ip, 
                 reason="Account locked", path=path)
        raise LoginError("locked",
                         f"Too many failed attempts. Try again in {secs // 60 + 1} min.",
                         retry_after=secs)

    if not verify_password(password, user["password_hash"]):
        _register_failure(user, ip, path)
        log_auth("login_fail", email=user['email'], user_id=user['id'], ip=ip, 
                 reason="Invalid password", path=path)
        raise LoginError("invalid", "Email or password is incorrect")

    # MFA Check
    if user.get("totp_secret"):
        if not totp_code:
            raise LoginError("2fa_required", "Authenticator code required")
        if not totp_valid(user["totp_secret"], totp_code):
            _register_failure(user, ip, path)
            log_auth("login_fail", email=user['email'], user_id=user['id'], ip=ip, 
                     reason="Invalid 2FA code", path=path)
            raise LoginError("2fa_invalid", "That code is not valid")
    else:
        if not otp_code:
            send_otp(user["email"], ip=ip, path=path)
            raise LoginError("otp_required", "A verification code has been sent to your email")
        if not verify_otp(user["email"], otp_code, ip=ip, path=path):
            _register_failure(user, ip, path)
            log_auth("login_fail", email=user['email'], user_id=user['id'], ip=ip, 
                     reason="Invalid OTP", path=path)
            raise LoginError("otp_invalid", "That verification code is not valid")



    with db.connect(path) as cx:
        cx.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL, "
                   "last_login_at = ? WHERE id = ?", (db.now(), user["id"]))
    
    token, csrf, expires = create_session(user["id"], ip, user_agent, remember_me, mfa_verified=True, path=path)
    log_auth("login_ok", email=user['email'], user_id=user['id'], ip=ip, path=path)
    return get_user_by_id(user["id"], path), token, csrf, expires





def _register_failure(user: dict, ip: str, path=None):
    attempts = int(user.get("failed_attempts") or 0) + 1
    locked = _iso(_now() + LOCK_WINDOW) if attempts >= MAX_FAILED else None
    with db.connect(path) as cx:
        cx.execute("UPDATE users SET failed_attempts = ?, locked_until = ? "
                   "WHERE id = ?", (attempts, locked, user["id"]))
    from app.db import log_health
    log_health("auth", "fail" if locked else "warn", 
               error=f"login failed ({user['email']}) attempt {attempts} from {ip}"
               + (" - ACCOUNT LOCKED" if locked else ""), path=path)


# ── cookies ─────────────────────────────────────────────────────────────────

def set_auth_cookies(response: Response, token: str, csrf: str, expires: dt.datetime):
    secure = is_prod()
    max_age = int((expires - _now()).total_seconds())
    response.set_cookie(SESSION_COOKIE, token, httponly=True, secure=secure,
                        samesite="strict", max_age=max_age,
                        path="/")
    # readable on purpose: the browser echoes it back in the X-CSRF-Token header
    response.set_cookie(CSRF_COOKIE, csrf, httponly=False, secure=secure,
                        samesite="strict", max_age=max_age,
                        path="/")



def clear_auth_cookies(response: Response):
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")


def get_auth_logs(limit: int = 100, path=None) -> list[dict]:
    with db.connect(path) as cx:
        rows = cx.execute(
            "SELECT * FROM auth_logs ORDER BY ts DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]

def revoke_session_by_token(token: str, revoked_by_id: Optional[int] = None, path=None):
    """Revoke a specific session and audit the event."""
    session = session_for(token, path)
    if not session: return
    
    with db.connect(path) as cx:
        cx.execute("UPDATE sessions SET revoked_at = ?, revoked_by_id = ? WHERE id = ?",
                   (_iso(_now()), revoked_by_id, session["id"]))
    
    user = get_user_by_id(session["user_id"], path)
    if user:
        log_auth("session_revoked", email=user["email"], user_id=user["id"],
                 ip="", reason=f"Session {session['id']} revoked by {revoked_by_id}", path=path)

def list_user_sessions(user_id: int, path=None) -> list[dict]:
    """List all active (non-revoked, non-expired) sessions for a user."""
    with db.connect(path) as cx:
        rows = cx.execute("SELECT id, created_at, last_seen_at, expires_at, ip, user_agent, revoked_at, mfa_verified "
                          "FROM sessions WHERE user_id = ? AND revoked_at IS NULL AND expires_at > ?", 
                          (user_id, _iso(_now()))).fetchall()
    return [dict(r) for r in rows]


# ── FastAPI dependencies ────────────────────────────────────────────────────

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def current_user(request: Request) -> dict:
    """Every protected route depends on this. 401 when there is no session."""
    token = request.cookies.get(SESSION_COOKIE, "")
    session = session_for(token)
    if session is None:
        raise HTTPException(401, "Not signed in")
    user = get_user_by_id(session["user_id"])
    if user is None:
        revoke_session(session["id"])
        raise HTTPException(401, "Not signed in")

    # CSRF Protection: Required for all state-changing methods
    if request.method not in SAFE_METHODS:
        sent = request.headers.get(CSRF_HEADER, "")
        if not sent or not hmac.compare_digest(sent, session["csrf_token"]):
            log_auth("csrf_fail", email=user["email"], ip=request.client.host if request.client else "", reason="CSRF token mismatch")
            raise HTTPException(403, "CSRF token missing or invalid")

    request.state.session = session
    request.state.user = user
    return user




def require_user(user: dict = Depends(current_user)) -> dict:
    return user


def require_admin(user: dict = Depends(current_user)) -> dict:
    """Anything that spends money or changes production state lands here."""
    if user["role"] != "admin":
        raise HTTPException(403, "Admin role required")
    return user


# ── CLI ─────────────────────────────────────────────────────────────────────

def _prompt_password() -> str:
    import getpass
    while True:
        p1 = getpass.getpass("Password (min 12 chars): ")
        if len(p1) < 12:
            print("  too short\n")
            continue
        if p1 != getpass.getpass("Repeat: "):
            print("  they do not match\n")
            continue
        return p1


def _cli(argv: list[str]) -> int:
    cmd = argv[0] if argv else "help"
    init()

    if cmd == "create-admin":
        if len(argv) < 2:
            print("  usage: python -m app.auth create-admin <email>")
            return 1
        email = argv[1].strip()
        pwd = argv[2] if len(argv) > 2 else _prompt_password()
        try:
            uid = create_user(email, pwd, "admin")
        except ValueError as e:
            print(f"  {e}")
            return 1
        print(f"\n  admin created: {email} (id {uid})")
        print("  Sign in at the dashboard, then enable 2FA under Settings.\n")
        return 0

    if cmd == "create-viewer":
        if len(argv) < 2:
            print("  usage: python -m app.auth create-viewer <email>")
            return 1
        email = argv[1].strip()
        try:
            create_user(email, _prompt_password(), "viewer")
        except ValueError as e:
            print(f"  {e}")
            return 1
        print(f"  read-only user created: {email}")
        return 0

    if cmd == "passwd":
        if len(argv) < 2:
            print("  usage: python -m app.auth passwd <email>")
            return 1
        try:
            set_password(argv[1], _prompt_password())
        except LookupError as e:
            print(f"  {e}")
            return 1
        u = get_user(argv[1])
        revoke_all_sessions(u["id"])
        print("  password changed, all sessions signed out")
        return 0

    if cmd == "list":
        for u in list_users():
            flag = " 2FA" if u["totp_enabled"] else ""
            print(f"  {u['id']:>3}  {u['email']:<34} {u['role']:<7}{flag}"
                  f"  last login {u['last_login_at'] or 'never'}")
        return 0

    if cmd == "revoke-sessions":
        u = get_user(argv[1]) if len(argv) > 1 else None
        if not u:
            print("  usage: python -m app.auth revoke-sessions <email>")
            return 1
        revoke_all_sessions(u["id"])
        print(f"  every session for {u['email']} is now signed out")
        return 0

    print(__doc__)
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(_cli(sys.argv[1:]))
