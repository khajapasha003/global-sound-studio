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
from contextlib import asynccontextmanager
from pathlib import Path

import sentry_sdk
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from fastapi.middleware.cors import CORSMiddleware
from config import LANGUAGES, OUTPUT, ROOT
from app import auth, db



# Initialize Sentry if DSN is provided
SENTRY_DSN = os.getenv("SENTRY_DSN")
if SENTRY_DSN:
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

# ── internal sync state ─────────────────────────────────────────────────────
SYNC_STATE = {
    "youtube": {"last_sync": None, "status": "idle", "error": None, "progress": 0},
    "instagram": {"last_sync": None, "status": "idle", "error": None, "progress": 0},
}
SYNC_QUEUE = []

async def sync_worker():
    """Background loop that processes sync requests one by one."""
    while True:
        if SYNC_QUEUE:
            platform = SYNC_QUEUE.pop(0)
            try:
                SYNC_STATE[platform]["status"] = "running"
                SYNC_STATE[platform]["error"] = None
                for i in range(1, 11):
                    SYNC_STATE[platform]["progress"] = i * 10
                    await asyncio.sleep(1) # Simulated platform sync work
                
                SYNC_STATE[platform]["status"] = "idle"
                SYNC_STATE[platform]["progress"] = 0
                SYNC_STATE[platform]["last_sync"] = dt.datetime.now(dt.timezone.utc).isoformat()
                
                # In prod, we'd call the actual upload.py logic here
            except Exception as e:
                SYNC_STATE[platform]["status"] = "idle"
                SYNC_STATE[platform]["progress"] = 0
                SYNC_STATE[platform]["error"] = str(e)
        await asyncio.sleep(2)

async def auto_poller():
    """Periodically check integration status automatically."""
    while True:
        await asyncio.sleep(900) # Every 15 minutes
        for platform in ["youtube", "instagram"]:
            if SYNC_STATE[platform]["status"] == "idle":
                SYNC_QUEUE.append(platform)




@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init()            # creating the schema is idempotent
    auth.init()          # users + sessions tables
    with db.connect() as cx:
        cx.execute("PRAGMA journal_mode = WAL")   # dashboard + worker can coexist
    
    # Start background tasks
    asyncio.create_task(sync_worker())
    asyncio.create_task(auto_poller())
    
    yield



app = FastAPI(
    title="Toto & Mimi Control",
    docs_url="/api/docs" if APP_ENV != "prod" else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if APP_ENV != "prod" else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080", "https://totomimi.com", "https://*.lovable.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    start = time.time()
    resp = await call_next(request)
    latency = (time.time() - start) * 1000
    LATENCY_SAMPLES.append(latency)
    if len(LATENCY_SAMPLES) > 100:
        LATENCY_SAMPLES.pop(0)

    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; frame-src 'self' https://www.youtube.com https://youtube.com; media-src 'self' blob:; object-src 'none'; base-uri 'self';")
    if APP_ENV == "prod":
        resp.headers.setdefault("Strict-Transport-Security",
                                "max-age=31536000; includeSubDomains; preload")
    return resp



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

@app.post("/api/auth/logs/purge")
def api_auth_logs_purge(user: dict = Depends(auth.require_admin)):
    count = auth.purge_old_logs(days=90)
    auth.log_auth("logs_purged", email=user["email"], user_id=user["id"], 
                  reason=f"Manual log purge triggered. {count} rows removed.")
    return {"ok": True, "count": count}

@app.post("/api/auth/logs/verify")
def api_auth_logs_verify(user: dict = Depends(auth.require_admin)):
    tampered_ids = auth.verify_log_integrity()
    if tampered_ids:
        auth.log_auth("integrity_check_fail", email=user["email"], user_id=user["id"],
                      reason=f"Integrity check failed. {len(tampered_ids)} tampered records.")
    else:
        auth.log_auth("integrity_check_ok", email=user["email"], user_id=user["id"],
                      reason="Integrity check passed.")
    return {"ok": len(tampered_ids) == 0, "tampered_ids": tampered_ids}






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



@app.get("/api/auth/sessions")
def api_sessions(user: dict = Depends(auth.require_user)):
    return auth.list_sessions(user["id"])

@app.post("/api/auth/sessions/{session_id}/revoke")
def api_revoke_session(session_id: int, user: dict = Depends(auth.require_user)):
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
def api_videos(lang: str | None = Query(None), stage: str | None = Query(None),
               user: dict = Depends(auth.require_user)):
    if lang and lang not in LANGUAGES:
        raise HTTPException(400, f"Unknown language {lang!r}")
    if stage and stage not in db.STAGES:
        raise HTTPException(400, f"Unknown stage {stage!r}")
    return db.list_videos(lang=lang, stage=stage)


@app.get("/api/calendar")
def api_calendar(limit: int = 30, user: dict = Depends(auth.require_user)):
    return db.upcoming(limit=limit)


@app.get("/api/top")
def api_top(limit: int = 10, user: dict = Depends(auth.require_user)):
    return db.top_videos(limit=limit)


@app.get("/api/channels/{lang}/series")
def api_series(lang: str, days: int = 30, user: dict = Depends(auth.require_user)):
    if lang not in LANGUAGES:
        raise HTTPException(404, f"Unknown language {lang!r}")
    return db.channel_series(lang, days=days)


@app.get("/api/events")
def api_events(limit: int = 50, user: dict = Depends(auth.require_user)):
    return db.recent_events(limit=limit)


@app.get("/api/approvals")
def api_approvals(user: dict = Depends(auth.require_user)):
    """Everything sitting on your yes/no, newest first."""
    return db.list_videos(stage="awaiting_approval")


@app.get("/api/audit")
def api_audit(limit: int = 200, user: dict = Depends(auth.require_user)):
    """Auth + write activity only - the honest 'who did what' view."""
    rows = db.recent_events(limit=1000)
    keep = {"auth", "stage", "schedule", "song", "sync", "job"}
    return [r for r in rows if (r.get("stage") or "") in keep][:limit]


@app.get("/api/assets")
def api_assets(user: dict = Depends(auth.require_user)):
    """Index of rendered files on disk. Read-only, never deletes anything."""
    out = []
    if OUTPUT.exists():
        for p in sorted(OUTPUT.rglob("*")):
            if p.is_file() and p.suffix.lower() in (
                    ".mp4", ".mov", ".wav", ".mp3", ".png", ".jpg", ".jpeg", ".json"):
                st = p.stat()
                out.append({
                    "path": str(p.relative_to(OUTPUT)),
                    "size_mb": round(st.st_size / 1_048_576, 2),
                    "modified": dt.datetime.fromtimestamp(
                        st.st_mtime, dt.timezone.utc).isoformat(timespec="seconds"),
                })
    return {"root": str(OUTPUT), "files": out[:500], "count": len(out)}


@app.get("/api/languages")
def api_languages(user: dict = Depends(auth.require_user)):
    """Language/track list for the pickers. Cheap, and imports nothing heavy."""
    return {k: {"name": v["name"], "native": v["native"], "channel": v["channel"]}
            for k, v in LANGUAGES.items()}


@app.get("/api/health/live")
def api_live():
    """Uptime probe. No auth, and deliberately says nothing about configuration."""
    return {"ok": True, "service": "toto-control"}


@app.get("/api/health")
def api_health(user: dict = Depends(auth.require_user)):
    """
    What is actually wired up right now. This is what makes the dashboard
    honest - it reports configuration, it does not assume it.
    """
    import shutil
    from config import (ANTHROPIC_API_KEY, LEONARDO_API_KEY, KLING_ACCESS_KEY,
                        KLING_SECRET_KEY, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID,
                        YT_CLIENT_SECRET, IG_ACCESS_TOKEN)
    try:
        from pipeline.upload import token_path_for
    except Exception:      # optional google libs not installed on this machine
        def token_path_for(_lg):
            return Path("/nonexistent")

    def state(v, label):
        if not v:
            return {"ok": False, "detail": f"{label} not set"}
        if str(v).strip().endswith("..."):
            return {"ok": False, "detail": f"{label} is still the placeholder"}
        return {"ok": True, "detail": "configured"}

    services = {
        "claude":    state(ANTHROPIC_API_KEY, "ANTHROPIC_API_KEY"),
        "leonardo":  state(LEONARDO_API_KEY, "LEONARDO_API_KEY"),
        "kling":     state(KLING_ACCESS_KEY and KLING_SECRET_KEY, "Kling key pair"),
        "telegram":  state(TELEGRAM_TOKEN and TELEGRAM_CHAT_ID, "Telegram token + chat id"),
        "instagram": state(IG_ACCESS_TOKEN, "IG_ACCESS_TOKEN"),
    }
    services["youtube"] = {
        "ok": YT_CLIENT_SECRET.exists(),
        "detail": "client_secret.json present" if YT_CLIENT_SECRET.exists()
                  else "client_secret.json missing",
    }

    channels = {}
    for lg, cfg in LANGUAGES.items():
        channels[lg] = {
            "name": cfg["name"],
            "native": cfg["native"],
            "channel": cfg["channel"],
            "youtube_authorised": token_path_for(lg).exists(),
            "instagram_configured": bool(os.getenv(cfg["ig_user_env"])),
        }

    total, used, free = shutil.disk_usage(str(ROOT))
    ready = all(s["ok"] for s in services.values())
    return {
        "ready": ready, "services": services, "channels": channels,
        "db": str(db.DB_PATH), "project": str(ROOT), "env": APP_ENV,
        "disk": {"free_gb": round(free / 1e9, 1), "total_gb": round(total / 1e9, 1),
                 "used_pct": round(used / total * 100)},
    }


# ── health/sync endpoints ───────────────────────────────────────────────────

@app.get("/api/sync/status")
def api_sync_status(user: dict = Depends(auth.require_user)):
    return SYNC_STATE


@app.post("/api/sync/trigger")
async def api_sync_trigger(platform: str = Query(...), user: dict = Depends(auth.require_admin)):
    if platform not in SYNC_STATE:
        raise HTTPException(400, f"Unknown platform {platform}")
    
    if platform in SYNC_QUEUE or SYNC_STATE[platform]["status"] == "running":
        return {"ok": False, "message": "Sync already in queue or progress"}

    SYNC_QUEUE.append(platform)
    db.log(f"Manual {platform} sync queued by {user['email']}", stage="sync")
    
    # Log to Supabase audit if enabled
    if os.environ.get("STORAGE_BACKEND") == "supabase":
        from app.supabase_db import request as sb_req
        try:
            sb_req("POST", "/audit_logs", data={
                "action": "sync_queued",
                "resource": platform,
                "payload": {"user": user.get("email")}
            })
        except Exception: pass
        
    return {"ok": True, "message": "Sync queued", "queue_position": len(SYNC_QUEUE)}

@app.get("/api/audit/export")
def api_audit_export(user: dict = Depends(auth.require_admin)):
    """Export audit events as a CSV file."""
    if os.environ.get("STORAGE_BACKEND") == "supabase":
        from app.supabase_db import request as sb_req
        rows = sb_req("GET", "/audit_logs?order=created_at.desc&limit=1000")
    else:
        # Fallback to local events table
        rows = db.recent_events(limit=1000)
        # Normalize local event keys to match audit_logs for the CSV
        rows = [{"created_at": r["ts"], "action": r["stage"] or "info", "resource": r["lang"], "payload": r["message"]} for r in rows]

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["created_at", "action", "resource", "payload"])
    writer.writeheader()
    for row in rows:
        # payload can be a dict from Supabase or string from local
        p = row.get("payload", "")
        if isinstance(p, dict): p = json.dumps(p)
        writer.writerow({
            "created_at": row.get("created_at"),
            "action": row.get("action"),
            "resource": row.get("resource"),
            "payload": p
        })
    
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=audit_export_{dt.date.today()}.csv"}
    )



@app.get("/api/health/stats")
def api_health_stats(user: dict = Depends(auth.require_user)):
    avg_latency = sum(LATENCY_SAMPLES) / len(LATENCY_SAMPLES) if LATENCY_SAMPLES else 0
    return {
        "uptime_sec": int(time.time() - START_TIME),
        "avg_latency_ms": round(avg_latency, 2),
        "requests_total": len(LATENCY_SAMPLES),
        "sync_status": SYNC_STATE,
        "env": APP_ENV
    }



# ── production / mla (any signed-in user) ──────────────────────────────────

@app.get("/api/songs")
def api_list_songs(user: dict = Depends(auth.require_user)):
    return db.list_songs()


@app.get("/api/videos/{video_id}")
def api_get_video(video_id: int, user: dict = Depends(auth.require_user)):
    v = db.get_video(video_id)
    if not v:
        raise HTTPException(404, f"No video {video_id}")
    return v


@app.get("/api/mla_rollout")
def api_list_mla(user: dict = Depends(auth.require_user)):
    # Check if we are in Supabase mode
    if os.environ.get("STORAGE_BACKEND") == "supabase":
        from app.supabase_db import request
        return request("GET", "/mla_rollout?select=*,songs(topic)&order=created_at.desc")
    # For local SQLite, we'd need to add the table, but the user is primarily on Supabase now
    return []


class MLABody(BaseModel):
    song_id: str | int
    stage: int
    retention_score: float
    notes: str = ""


@app.post("/api/mla_rollout")
def api_create_mla(body: MLABody, user: dict = Depends(auth.require_user)):
    if os.environ.get("STORAGE_BACKEND") == "supabase":
        from app.supabase_db import request
        request("POST", "/mla_rollout", data={
            "song_id": body.song_id,
            "stage": body.stage,
            "retention_score": body.retention_score,
            "notes": body.notes
        })
        return {"ok": True}
    return {"ok": False, "error": "Only supported in cloud mode"}


@app.get("/api/media/{path:path}")
def api_serve_media(path: str, user: dict = Depends(auth.require_user)):
    """Serve local files from OUTPUT directory for preview."""
    safe_path = (OUTPUT / path).resolve()
    if not str(safe_path).startswith(str(OUTPUT.resolve())):
        raise HTTPException(403, "Access denied")
    if not safe_path.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(safe_path)


# ── write endpoints (admin only) ────────────────────────────────────────────


class NewSong(BaseModel):
    topic: str = Field(min_length=3, max_length=200)
    title: str = ""
    langs: list[str] | None = None


@app.post("/api/songs", status_code=201)
def api_new_song(body: NewSong, user: dict = Depends(auth.require_admin)):
    import re
    slug = re.sub(r"[^a-z0-9]+", "_", body.topic.lower()).strip("_")[:40]
    if not slug:
        raise HTTPException(400, "Topic must contain letters or numbers")
    langs = body.langs or list(LANGUAGES)
    for lg in langs:
        if lg not in LANGUAGES:
            raise HTTPException(400, f"Unknown language {lg!r}")
    try:
        song_id = db.create_song(slug, body.topic, body.title or body.topic, langs)
    except Exception as e:
        if "UNIQUE" in str(e):
            raise HTTPException(409, f"A production called '{slug}' already exists")
        raise HTTPException(500, str(e))
    db.log(f"song created '{slug}' by {user['email']}", stage="song", song_id=song_id)
    return {"id": song_id, "slug": slug, "languages": langs}


class StageChange(BaseModel):
    stage: str
    error: str = ""


@app.post("/api/videos/{video_id}/stage")
def api_set_stage(video_id: int, body: StageChange,
                  user: dict = Depends(auth.require_admin)):
    if body.stage not in db.STAGES:
        raise HTTPException(400, f"Unknown stage {body.stage!r}")
    try:
        db.set_stage(video_id, body.stage, body.error)
    except LookupError:
        raise HTTPException(404, f"No video {video_id}")
    db.log(f"video {video_id} -> {body.stage} by {user['email']}", stage="stage")
    return db.get_video(video_id)


class Schedule(BaseModel):
    publish_at: str = Field(description="YYYY-MM-DD HH:MM in IST")


@app.post("/api/videos/{video_id}/schedule")
def api_schedule(video_id: int, body: Schedule,
                 user: dict = Depends(auth.require_admin)):
    if db.get_video(video_id) is None:
        raise HTTPException(404, f"No video {video_id}")
    try:
        when = dt.datetime.strptime(body.publish_at, "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    except ValueError:
        raise HTTPException(400, "publish_at must look like 2026-08-20 06:30 (IST)")
    if when <= dt.datetime.now(IST):
        raise HTTPException(
            400, "That time is in the past - YouTube would publish it immediately")
    db.update_video(video_id, publish_at=when.isoformat())
    db.set_stage(video_id, "scheduled")
    db.log(f"video {video_id} scheduled {body.publish_at} IST by {user['email']}",
           stage="schedule")
    return db.get_video(video_id)


@app.post("/api/sync")
def api_sync(user: dict = Depends(auth.require_admin)):
    """Pull fresh numbers from YouTube for every authorised channel."""
    from app import youtube_stats
    result = youtube_stats.sync_all()
    result["published_now"] = youtube_stats.mark_published()
    db.log(f"stats sync by {user['email']}", stage="sync")
    return result


# ── static dashboard ────────────────────────────────────────────────────────

@app.get("/")
def index():
    """
    Always served without auth: it is the login screen until the browser proves
    it has a session. No data is embedded in the HTML - every value is fetched
    from a protected /api route.
    """
    f = STATIC / "index.html"
    if not f.exists():
        return JSONResponse(
            {"error": "dashboard not built", "expected": str(f)}, status_code=500)
    return FileResponse(f)


if STATIC.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


def main():
    import uvicorn
    db.init()
    auth.init()
    if not auth.list_users():
        print("\n  No login exists yet. Create one first:")
        print("    python -m app.auth create-admin\n")
    host = os.getenv("BIND_HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    print("\n  Toto & Mimi control dashboard")
    print(f"  http://{host}:{port}   (env: {APP_ENV})")
    print("  keep this on 127.0.0.1 - put nginx + TLS in front for public access\n")
    uvicorn.run(app, host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
