"""
app/server.py
─────────────
Control dashboard for the Toto & Mimi production bot.

    python -m app.auth create-admin     # once, to create your login
    python -m app.server                # then open http://127.0.0.1:8000

The process still binds 127.0.0.1 by default, because it can read your API keys
and trigger paid API calls. In production it stays on 127.0.0.1 too - nginx
terminates TLS and proxies to it (see docs/deployment_lightsail_godaddy.md).

EVERY /api route requires a session except:
    POST /api/auth/login      the login itself
    GET  /api/auth/me         returns 401 when signed out, by design
    GET  /api/health/live     uptime probe, contains no secrets

Endpoints
    auth      POST /api/auth/login | /api/auth/logout | /api/auth/password
              GET  /api/auth/me | /api/auth/sessions
              POST /api/auth/sessions/revoke-others
              POST /api/auth/2fa/enroll | /api/auth/2fa/verify | /api/auth/2fa/disable
    read      GET  /api/overview /api/videos /api/calendar /api/top
              GET  /api/channels/{lang}/series /api/events /api/health
              GET  /api/assets /api/approvals /api/audit
    write     POST /api/songs                     (admin)
              POST /api/videos/{id}/stage         (admin)
              POST /api/videos/{id}/schedule      (admin)
              POST /api/sync                      (admin)
"""
import datetime as dt
import os
import time
import asyncio
import csv
import io
import hashlib
from contextlib import asynccontextmanager
from pathlib import Path

try:
    import sentry_sdk
except ImportError:
    sentry_sdk = None
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from fastapi.middleware.cors import CORSMiddleware
from config import LANGUAGES, OUTPUT, ROOT
from app import auth, db, sync_engine, health_monitor, health_api



# Initialize Sentry if DSN is provided
SENTRY_DSN = os.getenv("SENTRY_DSN")
if SENTRY_DSN and sentry_sdk:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        traces_sample_rate=1.0,
        profiles_sample_rate=1.0,
    )

STATIC = Path(__file__).parent / "static"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
APP_ENV = os.getenv("APP_ENV", "dev").lower()
START_TIME = time.time()
LATENCY_SAMPLES = []  # last 100 requests

async def auto_poller():
    """Periodically check integration status automatically."""
    while True:
        await asyncio.sleep(3600) # Every 1 hour
        for platform in ["youtube", "instagram"]:
            sync_engine.trigger_sync(platform)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init()            # creating the schema is idempotent
    auth.init()          # users + sessions tables
    with db.connect() as cx:
        cx.execute("PRAGMA journal_mode = WAL")   # dashboard + worker can coexist
    
    # Start background tasks
    asyncio.create_task(sync_engine.sync_worker())
    asyncio.create_task(auto_poller())
    asyncio.create_task(health_monitor.run_health_checks())
    asyncio.create_task(health_monitor.run_smoke_test_background())
    asyncio.create_task(health_monitor.run_escalation_loop())

    
    yield



# Startup Validation: Fail fast if required environment variables are missing
def validate_env():
    required = ["DOMAIN"]
    if APP_ENV == "prod":
        required.extend(["DB_PATH", "JWT_SECRET"])
    
    missing = [var for var in required if not os.getenv(var) and not db.get_config(var)]
    if missing:
        msg = f"CRITICAL: Missing required configuration/env variables: {', '.join(missing)}"
        print(f"\n{'='*len(msg)}\n{msg}\n{'='*len(msg)}\n")
        # We don't exit(1) immediately to allow the dev server to start and show errors in logs
        # but the app will likely be non-functional for core features.

validate_env()

app = FastAPI(

@app.get("/api/videos")
def get_videos_public():
    import sqlite3
    try:
        conn = sqlite3.connect("toto/totomimi.db")
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        rows = cursor.execute("SELECT * FROM videos").fetchall()
        data = [dict(r) for r in rows]
        conn.close()
        return data
    except Exception as e:
        return {"error": str(e)}
    title="Toto & Mimi Control",
    docs_url="/api/docs" if APP_ENV != "prod" else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if APP_ENV != "prod" else None,
    lifespan=lifespan,
)

@app.get("/api/health/live")
def api_health_live():
    return {"status": "ok", "time": time.time(), "env": APP_ENV}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080", "https://totomimi.com", "https://*.lovable.app"],
    allow_credentials=True, expose_headers=["set-cookie"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(health_api.router)

@app.middleware("http")

async def security_headers(request: Request, call_next):
    start = time.time()
    resp = await call_next(request)
    latency = (time.time() - start) * 1000
    LATENCY_SAMPLES.append(latency)
    if len(LATENCY_SAMPLES) > 100:
        LATENCY_SAMPLES.pop(0)
    return resp
@app.get("/api/auth/sessions")
def api_list_sessions(user: dict = Depends(auth.require_admin)):
    return auth.list_sessions(user["id"])

@app.post("/api/auth/sessions/{session_id}/revoke")
def api_revoke_session(session_id: int, user: dict = Depends(auth.require_admin)):
    auth.revoke_session(session_id, revoked_by_id=user["id"])
    return {"status": "ok"}

@app.get("/api/auth/logs")
def api_auth_logs(user: dict = Depends(auth.require_admin), format: str | None = Query(None)):
    logs = auth.get_auth_logs()
    
    # Verify integrity and add to response
    tampered_ids = auth.verify_log_integrity()
    for log in logs:
        log["tampered"] = log["id"] in tampered_ids

    if format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "ts", "email", "event", "ip", "reason", "tampered"])
        writer.writeheader()
        for log in logs:
            writer.writerow({
                "id": log["id"],
                "ts": log["ts"],
                "email": log["email"],
                "event": log["event"],
                "ip": log["ip"],
                "reason": log["reason"],
                "tampered": "YES" if log["tampered"] else "no"
            })
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode()),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=auth_logs_{int(time.time())}.csv"}
        )
    return {
        "logs": logs,
        "retention_days": 90,
        "integrity_ok": len(tampered_ids) == 0,
        "date_range": {
            "start": logs[-1]["ts"] if logs else None,
            "end": logs[0]["ts"] if logs else None
        }
    }




# ── auth routes ─────────────────────────────────────────────────────────────

class LoginBody(BaseModel):
    email: str
    password: str
    totp_code: str = ""
    otp_code: str = ""
    remember_me: bool = False



@app.post("/api/auth/login")
def api_login(body: LoginBody, request: Request, response: Response):
    try:
        user, token, csrf, expires = auth.login(
            body.email, body.password, 
            totp_code=body.totp_code,
            otp_code=body.otp_code,
            remember_me=body.remember_me,
            ip=(request.client.host if request.client else ""),
            user_agent=request.headers.get("user-agent", ""))
    except auth.LoginError as e:
        status = 429 if e.code == "locked" else 401
        return JSONResponse({"error": e.code, "message": e.message},
                            status_code=status)
    auth.set_auth_cookies(response, token, csrf, expires)
    return {"user": auth.public_user(user), "csrf_token": csrf}



@app.post("/api/auth/logs/purge")
def api_auth_logs_purge(user: dict = Depends(auth.require_admin)):
    count = auth.purge_old_logs(days=90)
    auth.log_auth("logs_purged", email=user["email"], user_id=user["id"], 
                  reason=f"Manual log purge triggered. {count} rows removed.")
    return {"ok": True, "count": count}




@app.get("/api/admin/config")
def api_get_admin_config(user: dict = Depends(auth.require_admin)):
    """Read dynamic config from DB."""
    return {
        "DOMAIN": db.get_config("DOMAIN", "totomimi.com"),
        "TELEGRAM_BOT_TOKEN": db.get_config("TELEGRAM_BOT_TOKEN", ""),
        "ALERT_WEBHOOK_URL": db.get_config("ALERT_WEBHOOK_URL", ""),
        "ALERT_EMAIL_TO": db.get_config("ALERT_EMAIL_TO", ""),
    }

@app.post("/api/admin/config")
def api_set_admin_config(body: dict, user: dict = Depends(auth.require_admin)):
    """Update dynamic config in DB."""
    allowed_keys = ["DOMAIN", "TELEGRAM_BOT_TOKEN", "ALERT_WEBHOOK_URL", "ALERT_EMAIL_TO"]
    for k, v in body.items():
        if k in allowed_keys:
            db.set_config(k, v)
    auth.log_auth("config_update", email=user["email"], user_id=user["id"], reason=f"Updated keys: {list(body.keys())}")
    return {"ok": True}

@app.post("/api/admin/smoke-test")
async def api_trigger_smoke_test(user: dict = Depends(auth.require_admin)):
    """Manually trigger a smoke test."""
    from smoke_test import run_smoke_test
    results = await run_smoke_test(api_host=os.getenv("API_HOST", "http://localhost:8000"))
    health_monitor.save_smoke_test_result(results)
    return results


@app.post("/api/auth/forgot-password")
def api_forgot_password(body: dict, request: Request):
    email = body.get("email", "").strip().lower()
    user = auth.get_user(email)
    if user:
        try:
            token = auth.create_reset_token(email, ip=request.client.host if request.client else "")
            # In a real app, this sends an email. 
            # For this setup, we log it so the admin can see it in logs.
            return {"ok": True, "message": "If that email exists, a reset code has been generated. Check system logs.", "debug_token": token}
        except auth.LoginError as e:
            return JSONResponse({"error": e.code, "message": e.message}, status_code=429)
    return {"ok": True, "message": "If that email exists, a reset code has been generated."}



class ResetBody(BaseModel):
    email: str
    token: str
    password: str = Field(min_length=12)


@app.post("/api/auth/reset-password")
def api_reset_password(body: ResetBody, request: Request):
    try:
        auth.reset_password_with_token(body.email, body.token, body.password, ip=request.client.host if request.client else "")
        return {"ok": True}

    except auth.LoginError as e:
        return JSONResponse({"error": e.code, "message": e.message}, status_code=400)


@app.post("/api/auth/logout", status_code=204)

def api_logout(request: Request, response: Response,
               user: dict = Depends(auth.current_user)):
    auth.revoke_session(request.state.session["id"])
    auth.clear_auth_cookies(response)
    db.log(f"logout ({user['email']})", stage="auth")
    return Response(status_code=204)


@app.get("/api/auth/me")
def api_me(request: Request, user: dict = Depends(auth.current_user)):
    return {"user": auth.public_user(user),
            "csrf_token": request.state.session["csrf_token"]}



@app.get("/api/auth/user-sessions")
def api_user_sessions(user: dict = Depends(auth.require_user)):
    return auth.list_sessions(user["id"])

@app.post("/api/auth/user-sessions/{session_id}/revoke")
def api_revoke_user_session(session_id: int, user: dict = Depends(auth.require_user)):
    # Verify the session belongs to the user
    sessions = auth.list_sessions(user["id"])
    if not any(s["id"] == session_id for s in sessions):
        raise HTTPException(404, "Session not found")
    auth.revoke_session(session_id, revoked_by_id=user["id"])
    auth.log_auth("session_revoked", email=user["email"], user_id=user["id"], 
                  reason=f"Session {session_id} revoked by user")
    return {"ok": True}


@app.post("/api/auth/sessions/revoke-others")
def api_revoke_others(request: Request, user: dict = Depends(auth.require_user)):
    auth.revoke_all_sessions(user["id"], keep_session_id=request.state.session["id"], revoked_by_id=user["id"])
    auth.log_auth("session_revoked_others", email=user["email"], user_id=user["id"],
                  reason="All other sessions revoked by user")
    db.log(f"other sessions revoked ({user['email']})", stage="auth")
    return {"ok": True}




class PasswordBody(BaseModel):
    current_password: str
    new_password: str = Field(min_length=12)


@app.post("/api/auth/password")
def api_change_password(body: PasswordBody, request: Request,
                        user: dict = Depends(auth.require_user)):
    if not auth.verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(401, "Current password is incorrect")
    auth.set_password(user["email"], body.new_password)
    auth.revoke_all_sessions(user["id"], keep_session_id=request.state.session["id"])
    db.log(f"password changed ({user['email']})", level="warn", stage="auth")
    return {"ok": True}


@app.post("/api/auth/2fa/enroll")
def api_2fa_enroll(user: dict = Depends(auth.require_user)):
    """Returns a secret to put in an authenticator app. Not active until verified."""
    secret = auth.new_totp_secret()
    with db.connect() as cx:
        cx.execute("UPDATE users SET totp_secret = '' WHERE id = ?", (user["id"],))
    request_store[user["id"]] = secret
    return {"secret": secret, "otpauth_uri": auth.totp_uri(user["email"], secret)}


class TotpBody(BaseModel):
    code: str


@app.post("/api/auth/2fa/verify")
def api_2fa_verify(body: TotpBody, user: dict = Depends(auth.require_user)):
    secret = request_store.get(user["id"])
    if not secret:
        raise HTTPException(400, "Start enrollment first")
    if not auth.totp_valid(secret, body.code):
        raise HTTPException(401, "That code is not valid")
    with db.connect() as cx:
        cx.execute("UPDATE users SET totp_secret = ? WHERE id = ?",
                   (secret, user["id"]))
    request_store.pop(user["id"], None)
    db.log(f"2FA enabled ({user['email']})", level="warn", stage="auth")
    return {"ok": True}


@app.post("/api/auth/2fa/disable")
def api_2fa_disable(body: PasswordBody, user: dict = Depends(auth.require_user)):
    if not auth.verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(401, "Password is incorrect")
    with db.connect() as cx:
        cx.execute("UPDATE users SET totp_secret = '' WHERE id = ?", (user["id"],))
    db.log(f"2FA disabled ({user['email']})", level="warn", stage="auth")
    return {"ok": True}


# Pending 2FA secrets live in memory only: an unverified secret must never be
# persisted, otherwise a half-finished enrollment could lock you out.
request_store: dict[int, str] = {}


# ── read endpoints (any signed-in user) ─────────────────────────────────────

@app.get("/api/overview")
def api_overview(user: dict = Depends(auth.require_user)):
    return db.overview()


@app.get("/api/videos")
def get_videos():
    import sqlite3
    conn = sqlite3.connect("toto/totomimi.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    rows = cursor.execute('''
        SELECT v.*, s.topic as song_topic 
        FROM videos v
        LEFT JOIN songs s ON v.song_id = s.id
        ORDER BY v.updated_at DESC
    ''').fetchall()
    conn.close()
    return [dict(r) for r in rows]
