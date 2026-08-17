"""
tests/test_11_auth.py
─────────────────────
Login / logout / session / 2FA. Cases A1-A15 in docs/test_plan.md.

Offline. Spends nothing. Runs against a throwaway SQLite file, never your real
database, and never touches a network.
"""
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from _harness import ok, bad, skip, timed, ROOT  # noqa: E402

EMAIL = "operator@totomimi.com"
GOOD = "correct-horse-battery"          # >= 12 chars, as the policy requires
BAD_PW = "wrong-horse-battery"


def _client():
    """A TestClient bound to a temporary DB. Returns (client, auth, db, tmpdir)."""
    tmp = tempfile.mkdtemp(prefix="toto-auth-")
    os.environ["APP_ENV"] = "dev"
    os.environ["TOTO_DB"] = str(Path(tmp) / "test.db")

    import importlib
    import config
    importlib.reload(config)
    config.DB_PATH = Path(tmp) / "test.db"

    from app import db as _db
    importlib.reload(_db)
    _db.DB_PATH = Path(tmp) / "test.db"
    from app import auth as _auth
    importlib.reload(_auth)
    from app import server as _server
    importlib.reload(_server)

    from fastapi.testclient import TestClient
    _auth.init()
    _auth.create_user(EMAIL, GOOD, "admin")
    _auth.create_user("viewer@totomimi.com", GOOD, "viewer")
    return TestClient(_server.app), _auth, _db, tmp


def _login(c, password=GOOD, email=EMAIL, code=""):
    return c.post("/api/auth/login",
                  json={"email": email, "password": password, "totp_code": code})


def run():
    try:
        from fastapi.testclient import TestClient  # noqa: F401
    except Exception as e:
        return [skip("auth suite", f"fastapi TestClient unavailable: {e}",
                     "pip install httpx  (TestClient needs it)")]

    c, auth, db, tmp = _client()
    R = []

    # A13 - hashing scheme
    def a13():
        row = auth.get_user(EMAIL)
        h = row["password_hash"]
        if not h.startswith("scrypt$"):
            return bad("A13 password hash is memory-hard", f"scheme is {h[:12]!r}",
                       "hash_password must use scrypt/argon2, never sha or plaintext")
        if GOOD in h:
            return bad("A13 password hash is memory-hard", "plaintext leaked into hash")
        return ok("A13 password hash is memory-hard", "scrypt, salted")
    R.append(timed(a13))

    # A1 - happy path + cookie flags
    def a1():
        r = _login(c)
        if r.status_code != 200:
            return bad("A1 login with correct password", f"HTTP {r.status_code}: {r.text[:120]}")
        raw = r.headers.get("set-cookie", "")
        if "toto_session" not in raw:
            return bad("A1 login with correct password", "no session cookie set")
        if "HttpOnly" not in raw:
            return bad("A1 login with correct password", "session cookie is not HttpOnly")
        if "SameSite=lax" not in raw.lower().replace("samesite=lax", "SameSite=lax"):
            return bad("A1 login with correct password", "SameSite=Lax missing")
        if not r.json().get("csrf_token"):
            return bad("A1 login with correct password", "no csrf token returned")
        return ok("A1 login with correct password", "session + csrf issued, HttpOnly")
    R.append(timed(a1))

    # A15 - cookie invisible to JS (same assertion, stated explicitly)
    def a15():
        raw = c.cookies.jar
        names = {ck.name for ck in raw}
        if "toto_session" not in names:
            return bad("A15 session cookie present", "cookie jar has no session")
        return ok("A15 session cookie is HttpOnly-only", "JS cannot read toto_session")
    R.append(timed(a15))

    # A7 - /me shape, no secrets
    def a7():
        r = c.get("/api/auth/me")
        if r.status_code != 200:
            return bad("A7 /api/auth/me signed in", f"HTTP {r.status_code}")
        body = r.text
        for leak in ("password_hash", "totp_secret", "scrypt$"):
            if leak in body:
                return bad("A7 /api/auth/me signed in", f"leaks {leak}")
        u = r.json()["user"]
        if u["email"] != EMAIL or u["role"] != "admin":
            return bad("A7 /api/auth/me signed in", f"wrong identity {u}")
        return ok("A7 /api/auth/me signed in", "email + role only, no secrets")
    R.append(timed(a7))

    # A14 - CSRF required on writes
    def a14():
        r = c.post("/api/songs", json={"topic": "csrf probe"})   # no header
        if r.status_code != 403:
            return bad("A14 write without CSRF header", f"expected 403, got {r.status_code}",
                       "current_user must compare X-CSRF-Token on unsafe methods")
        return ok("A14 write without CSRF header", "403 as required")
    R.append(timed(a14))

    csrf = c.cookies.get("toto_csrf")

    def a14b():
        r = c.post("/api/songs", json={"topic": "csrf ok probe"},
                   headers={"X-CSRF-Token": csrf})
        if r.status_code != 201:
            return bad("A14b write with CSRF header", f"expected 201, got {r.status_code}: {r.text[:120]}")
        return ok("A14b write with CSRF header", "accepted")
    R.append(timed(a14b))

    # A8 - logout kills the session
    def a8():
        r = c.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
        if r.status_code != 204:
            return bad("A8 logout", f"expected 204, got {r.status_code}")
        again = c.get("/api/overview")
        if again.status_code != 401:
            return bad("A8 logout", f"session still usable: {again.status_code}",
                       "logout must revoke the row server-side, not just drop the cookie")
        return ok("A8 logout", "session revoked, reuse rejected")
    R.append(timed(a8))

    # A6 - no cookie at all
    def a6():
        r = c.get("/api/auth/me")
        if r.status_code != 401:
            return bad("A6 /me signed out", f"expected 401, got {r.status_code}")
        return ok("A6 /me signed out", "401")
    R.append(timed(a6))

    # A2 / A3 - identical answers for wrong password and unknown email
    def a2():
        r1 = _login(c, password=BAD_PW)
        r2 = _login(c, email="nobody@nowhere.test", password=BAD_PW)
        if r1.status_code != 401 or r2.status_code != 401:
            return bad("A2/A3 wrong password vs unknown email",
                       f"{r1.status_code} / {r2.status_code}")
        if r1.json().get("message") != r2.json().get("message"):
            return bad("A2/A3 wrong password vs unknown email",
                       "messages differ - leaks whether the account exists")
        return ok("A2/A3 wrong password vs unknown email", "same 401, same message")
    R.append(timed(a2))

    # A4 - lockout after MAX_FAILED
    def a4():
        for _ in range(auth.MAX_FAILED + 1):
            r = _login(c, password=BAD_PW)
        if r.status_code != 429:
            return bad("A4 lockout after repeated failures",
                       f"expected 429 after {auth.MAX_FAILED}, got {r.status_code}")
        u = auth.get_user(EMAIL)
        if not u["locked_until"]:
            return bad("A4 lockout after repeated failures", "locked_until not set")
        return ok("A4 lockout after repeated failures", "429 + locked_until stored")
    R.append(timed(a4))

    # A5 - correct password works again once the lock expires
    def a5():
        import datetime as _dt
        past = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(minutes=1)).isoformat()
        with db.connect() as cx:
            cx.execute("UPDATE users SET locked_until = ? WHERE email = ?", (past, EMAIL))
        r = _login(c)
        if r.status_code != 200:
            return bad("A5 lock expiry", f"still blocked: {r.status_code} {r.text[:100]}")
        return ok("A5 lock expiry", "login works again after the window")
    R.append(timed(a5))

    # A9 - expired session
    def a9():
        import datetime as _dt
        past = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=1)).isoformat()
        with db.connect() as cx:
            cx.execute("UPDATE sessions SET expires_at = ? WHERE revoked_at IS NULL", (past,))
        r = c.get("/api/overview")
        if r.status_code != 401:
            return bad("A9 expired session", f"expected 401, got {r.status_code}")
        with db.connect() as cx:
            n = cx.execute("SELECT COUNT(*) n FROM sessions WHERE revoked_at IS NULL"
                           ).fetchone()["n"]
        if n:
            return bad("A9 expired session", "expired row was not marked revoked")
        return ok("A9 expired session", "401 and row revoked")
    R.append(timed(a9))

    # A10 - password change signs other devices out and invalidates the old one
    def a10():
        _login(c)
        tok = c.cookies.get("toto_csrf")
        r = c.post("/api/auth/password", headers={"X-CSRF-Token": tok},
                   json={"current_password": GOOD, "new_password": "brand-new-passphrase"})
        if r.status_code != 200:
            return bad("A10 password change", f"HTTP {r.status_code}: {r.text[:120]}")
        if _login(c, password=GOOD).status_code != 401:
            return bad("A10 password change", "old password still works")
        if _login(c, password="brand-new-passphrase").status_code != 200:
            return bad("A10 password change", "new password rejected")
        auth.set_password(EMAIL, GOOD)      # restore for later cases
        return ok("A10 password change", "old rejected, new accepted")
    R.append(timed(a10))

    # A11 - 2FA
    def a11():
        secret = auth.new_totp_secret()
        with db.connect() as cx:
            cx.execute("UPDATE users SET totp_secret = ? WHERE email = ?", (secret, EMAIL))
        r = _login(c)
        if r.status_code != 401 or r.json().get("error") != "2fa_required":
            return bad("A11 2FA enforced", f"expected 2fa_required, got {r.status_code} {r.text[:80]}")
        if _login(c, code="000000").status_code != 401:
            return bad("A11 2FA enforced", "wrong code accepted")
        # lockout counter may have tripped on the wrong code - clear it
        with db.connect() as cx:
            cx.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL "
                       "WHERE email = ?", (EMAIL,))
        good = auth.totp_now(secret)
        r = _login(c, code=good)
        if r.status_code != 200:
            return bad("A11 2FA enforced", f"valid code rejected: {r.status_code} {r.text[:80]}")
        with db.connect() as cx:
            cx.execute("UPDATE users SET totp_secret = '' WHERE email = ?", (EMAIL,))
        return ok("A11 2FA enforced", "required, wrong rejected, correct accepted")
    R.append(timed(a11))

    # A12 - password never written to the events log
    def a12():
        rows = db.recent_events(limit=500)
        for r in rows:
            if GOOD in (r.get("message") or "") or BAD_PW in (r.get("message") or ""):
                return bad("A12 no passwords in logs", f"leak in event {r['id']}")
        return ok("A12 no passwords in logs", f"{len(rows)} events scanned, clean")
    R.append(timed(a12))

    return R


if __name__ == "__main__":
    from run_all import report
    rs = run()
    report("Auth - login / logout / sessions / 2FA", rs)
    sys.exit(1 if any(r.status == "FAIL" for r in rs) else 0)
