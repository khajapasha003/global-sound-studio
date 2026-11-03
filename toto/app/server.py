"""
app/server.py
─────────────
The Toto & Mimi control API, served at https://totomimi.com/api/ behind nginx.

Rules this file keeps:
  * Every /api route needs a signed-in session, except login, the password
    reset pair, /api/auth/me (which answers 401) and /api/health/live.
    tests/test_12_authz.py walks the route table to enforce that.
  * Anything that spends money or changes state needs the admin role, and
    writes an audit row naming the actor.
  * Long work (render, YouTube upload) runs as a background job process
    (app/jobs.py), never inside a request.
"""
from __future__ import annotations

import asyncio
import collections
import csv
import datetime as dt
import io
import json
import os
import re
import shutil
import time
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel

from config import LANGUAGES, GLOBAL_LANGUAGES, ALL_LANGUAGES, OUTPUT, YT_CLIENT_SECRET
from app import auth, db, jobs, notify
from app.auth import require_admin, require_user

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
START_TIME = time.time()
LATENCY_SAMPLES: collections.deque = collections.deque(maxlen=200)

# interactive API docs only on a dev machine, never on the public server
_docs = ({"docs_url": None, "openapi_url": None} if auth.is_prod()
         else {"docs_url": "/api/docs", "openapi_url": "/api/openapi.json"})
app = FastAPI(title="Toto & Mimi API", redoc_url=None, **_docs)


@app.middleware("http")
async def _latency(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        LATENCY_SAMPLES.append(round((time.perf_counter() - t0) * 1000, 1))
    return response


@app.on_event("startup")
async def _startup():
    auth.check_prod_config()
    auth.init()
    jobs.reap_stale()

    # Record deployment revision for dashboard metrics
    try:
        import subprocess
        from pathlib import Path
        repo_root = Path("/srv/toto/app")
        if not (repo_root / ".git").exists():
            repo_root = Path(__file__).resolve().parent.parent.parent
        if (repo_root / ".git").exists():
            head_rev = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, cwd=str(repo_root)).strip()
            rev_file = Path(os.getenv("DEPLOYED_REV_FILE", "/srv/toto/deployed_rev.txt"))
            try:
                rev_file.parent.mkdir(parents=True, exist_ok=True)
                rev_file.write_text(head_rev)
            except Exception:
                pass
            with db.connect() as cx:
                last = cx.execute("SELECT rev FROM deployments ORDER BY id DESC LIMIT 1").fetchone()
                if not last or last["rev"] != head_rev:
                    cx.execute("INSERT INTO deployments (ts, rev, status) VALUES (?,?,?)",
                               (db.now(), head_rev, "success"))
        # Auto-acknowledge old unacknowledged health failures from previous sessions
        with db.connect() as cx:
            one_hr_ago = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)).isoformat()
            cx.execute("UPDATE health_checks SET acked_at = ?, acked_by = 'system_startup' WHERE status != 'ok' AND (acked_at IS NULL OR acked_at = '') AND ts < ?",
                       (db.now(), one_hr_ago))
        # Load dynamic social config from database if present
        for k in ("META_PAGE_ID", "META_PAGE_TOKEN", "IG_USER_ID_TE", "IG_ACCESS_TOKEN"):
            val = db.get_config(k)
            if val and not os.getenv(k):
                os.environ[k] = val
                setattr(config, k, val)
    except Exception as e:
        print(f"Startup bookkeeping: {e}")

    from app import sync_engine
    asyncio.create_task(sync_engine.sync_worker())
    # Autopilot (keeps videos coming) and the Telegram bot (your approvals).
    # Autopilot does nothing until it is resumed (/resume in Telegram).
    from app import autopilot, telegram_bot
    asyncio.create_task(autopilot.run_forever())
    # daemon thread: a blocking long-poll must never hold up a service restart
    import threading
    threading.Thread(target=telegram_bot.run_forever, name="telegram", daemon=True).start()
    if auth.is_prod() or os.getenv("ENABLE_MONITOR") == "1":
        from app import health_monitor
        asyncio.create_task(health_monitor.run_health_checks())
    # The legacy marketing/revenue worker contains simulated integrations.
    # It must not run until those tasks are implemented and tested.


def _ip(request: Request) -> str:
    return (request.headers.get("x-real-ip")
            or (request.client.host if request.client else ""))


def _err(status: int, code: str, message: str, **extra) -> JSONResponse:
    return JSONResponse({"error": code, "message": message, **extra}, status_code=status)


def _csv(rows: list[dict], name: str) -> StreamingResponse:
    out = io.StringIO()
    if rows:
        w = csv.DictWriter(out, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return StreamingResponse(iter([out.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f"attachment; filename={name}"})


# ════════════════════════════════════════════════════════════════════════════
#  Public
# ════════════════════════════════════════════════════════════════════════════

@app.get("/api/health/live")
def health_live():
    return {"status": "up"}


class LoginBody(BaseModel):
    email: str = ""
    password: str = ""
    totp_code: str = ""
    otp_code: str = ""
    remember_me: bool = False


@app.post("/api/auth/login")
def login(body: LoginBody, request: Request, response: Response):
    try:
        user, token, csrf, expires = auth.login(
            body.email, body.password, totp_code=body.totp_code, otp_code=body.otp_code,
            remember_me=body.remember_me, ip=_ip(request),
            user_agent=request.headers.get("user-agent", ""))
    except auth.LoginError as e:
        status = 429 if e.code == "locked" else 401
        return _err(status, e.code, e.message, retry_after=e.retry_after)
    auth.set_auth_cookies(response, token, csrf, expires)
    return {"user": auth.public_user(user), "csrf_token": csrf}


@app.get("/api/auth/me")
def me(request: Request):
    user = auth.current_user(request)
    return {"user": auth.public_user(user), "csrf_token": request.state.session["csrf_token"]}


class ForgotBody(BaseModel):
    email: str = ""


@app.post("/api/auth/forgot-password")
def forgot_password(body: ForgotBody, request: Request):
    msg = ("If that account exists, a reset code was sent to the admin Telegram chat. "
           "No Telegram set up? On the server run: python -m app.auth passwd <email>")
    user = auth.get_user(body.email)
    if user:
        try:
            code = auth.create_reset_token(user["email"], ip=_ip(request))
        except auth.LoginError as e:
            return _err(429, e.code, e.message)
        notify.telegram(f"🔑 Password reset code for {user['email']} (valid 1 hour):\n{code}\n"
                        f"If you did not ask for this, ignore it.")
    return {"message": msg}


class ResetBody(BaseModel):
    email: str = ""
    token: str = ""
    password: str = ""


@app.post("/api/auth/reset-password")
def reset_password(body: ResetBody, request: Request):
    try:
        auth.reset_password_with_token(body.email, body.token.strip(), body.password, ip=_ip(request))
    except auth.LoginError as e:
        return _err(400, e.code, e.message)
    except ValueError as e:
        return _err(400, "weak_password", str(e))
    return {"message": "Password changed. Sign in with the new password."}


# ════════════════════════════════════════════════════════════════════════════
#  Session / account
# ════════════════════════════════════════════════════════════════════════════

@app.post("/api/auth/logout", status_code=204)
def logout(request: Request, response: Response, user: dict = Depends(require_user)):
    s = request.state.session
    auth.revoke_session(s["id"], revoked_by_id=user["id"])
    auth.log_auth("logout", email=user["email"], user_id=user["id"], ip=_ip(request))
    auth.clear_auth_cookies(response)
    response.status_code = 204
    return response


class PasswordBody(BaseModel):
    current_password: str = ""
    new_password: str = ""


@app.post("/api/auth/password")
def change_password(body: PasswordBody, request: Request, user: dict = Depends(require_user)):
    if not auth.verify_password(body.current_password, user["password_hash"]):
        return _err(400, "invalid", "Current password is incorrect")
    try:
        auth.set_password(user["email"], body.new_password)
    except ValueError as e:
        return _err(400, "weak_password", str(e))
    auth.revoke_all_sessions(user["id"], keep_session_id=request.state.session["id"],
                             revoked_by_id=user["id"])
    auth.log_auth("password_changed", email=user["email"], user_id=user["id"], ip=_ip(request))
    return {"message": "Password changed. Other devices were signed out."}


@app.get("/api/auth/sessions")
def sessions(user: dict = Depends(require_user)):
    if user["role"] == "admin":
        return auth.list_all_sessions()
    return auth.list_sessions(user["id"])


class RevokeBody(BaseModel):
    session_id: int


@app.post("/api/auth/sessions/revoke")
def revoke(body: RevokeBody, request: Request, user: dict = Depends(require_user)):
    s = auth.get_session(body.session_id)
    if s is None:
        raise HTTPException(404, "Session not found")
    if s["user_id"] != user["id"] and user["role"] != "admin":
        raise HTTPException(403, "Not your session")
    auth.revoke_session(s["id"], revoked_by_id=user["id"])
    auth.log_auth("session_revoked", email=user["email"], user_id=user["id"], ip=_ip(request),
                  reason=f"session {s['id']}")
    return {"ok": True}


@app.get("/api/auth/mfa/setup")
def mfa_setup(user: dict = Depends(require_user)):
    secret, qr_b64, codes = auth.generate_totp_setup(user["email"])
    # the pending secret lives server-side; enroll only needs the 6-digit code
    db.set_config(f"mfa_pending_{user['id']}", json.dumps({"secret": secret, "codes": codes}))
    return {"secret": secret, "qr_code": f"data:image/png;base64,{qr_b64}", "backup_codes": codes}


class MfaEnrollBody(BaseModel):
    code: str = ""


@app.post("/api/auth/mfa/enroll")
def mfa_enroll(body: MfaEnrollBody, request: Request, user: dict = Depends(require_user)):
    raw = db.get_config(f"mfa_pending_{user['id']}")
    if not raw:
        raise HTTPException(400, "Start the setup first")
    pending = json.loads(raw)
    if not auth.totp_valid(pending["secret"], body.code.strip()):
        raise HTTPException(400, "That code is not valid. Check the time on your phone.")
    auth.enroll_mfa(user["id"], pending["secret"], pending["codes"])
    db.set_config(f"mfa_pending_{user['id']}", "")
    auth.log_auth("mfa_enabled", email=user["email"], user_id=user["id"], ip=_ip(request))
    return {"ok": True}


class MfaResetBody(BaseModel):
    email: str


@app.post("/api/admin/mfa-reset")
def mfa_reset(body: MfaResetBody, request: Request, admin: dict = Depends(require_admin)):
    target = auth.get_user(body.email)
    if target is None:
        raise HTTPException(404, "No such user")
    auth.disable_mfa(target["id"])
    auth.revoke_all_sessions(target["id"], revoked_by_id=admin["id"])
    auth.log_auth("mfa_reset", email=target["email"], user_id=admin["id"], ip=_ip(request),
                  reason=f"by {admin['email']}")
    db.audit(admin["email"], "mfa_reset", target["email"])
    return {"ok": True}


@app.get("/api/auth/logs")
def auth_logs(limit: int = Query(200, le=2000), admin: dict = Depends(require_admin)):
    rows = auth.get_auth_logs(limit)
    for r in rows:
        r["integrity"] = auth.log_row_valid(r)
        r.pop("signature", None)
    return rows


@app.get("/api/auth/logs/export")
def auth_logs_export(admin: dict = Depends(require_admin)):
    return _csv(auth.get_auth_logs(10_000), f"auth_logs_{int(time.time())}.csv")


@app.post("/api/auth/logs/verify")
def auth_logs_verify(admin: dict = Depends(require_admin)):
    bad = auth.verify_log_integrity()
    return {"ok": not bad, "tampered_ids": bad}


@app.post("/api/auth/logs/purge")
def auth_logs_purge(admin: dict = Depends(require_admin)):
    n = auth.purge_old_logs(90)
    db.audit(admin["email"], "auth_logs_purged", f"{n} rows older than 90 days")
    return {"count": n}


@app.get("/api/users")
def users(admin: dict = Depends(require_admin)):
    return auth.list_users()


class NewUserBody(BaseModel):
    email: str
    password: str
    role: str = "viewer"


@app.post("/api/users", status_code=201)
def create_user(body: NewUserBody, admin: dict = Depends(require_admin)):
    try:
        uid = auth.create_user(body.email, body.password, body.role)
    except ValueError as e:
        raise HTTPException(400, str(e))
    db.audit(admin["email"], "user_created", f"{body.email} ({body.role})")
    return {"id": uid}


# ════════════════════════════════════════════════════════════════════════════
#  Admin settings / health
# ════════════════════════════════════════════════════════════════════════════

CONFIG_KEYS = ("DOMAIN", "SERVER_IP", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID",
               "ALERT_WEBHOOK_URL", "ALERT_EMAIL_TO")
SECRET_CONFIG = {"TELEGRAM_BOT_TOKEN"}
MASK = "••••"


@app.get("/api/admin/config")
def get_admin_config(admin: dict = Depends(require_admin)):
    out = {}
    for k in CONFIG_KEYS:
        v = db.get_config(k, "")
        out[k] = (MASK + v[-4:]) if (k in SECRET_CONFIG and v) else v
    out["DOMAIN"] = out["DOMAIN"] or "totomimi.com"
    return out


@app.post("/api/admin/config")
def set_admin_config(body: dict, admin: dict = Depends(require_admin)):
    changed = []
    for k, v in body.items():
        if k not in CONFIG_KEYS or not isinstance(v, str):
            continue
        if k in SECRET_CONFIG and v.startswith(MASK):
            continue                     # unchanged masked value echoed back
        db.set_config(k, v.strip())
        changed.append(k)
    db.audit(admin["email"], "config_changed", ", ".join(changed))
    return {"ok": True, "changed": changed}


SECRET_ENV = ("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "LEONARDO_API_KEY", "KLING_ACCESS_KEY",
              "KLING_SECRET_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "AUTH_LOG_SECRET")
# only one key per step is needed; these are optional when Gemini covers the step
OPTIONAL_SECRETS = {"ANTHROPIC_API_KEY", "LEONARDO_API_KEY", "KLING_ACCESS_KEY", "KLING_SECRET_KEY"}


def _secrets_status() -> list[dict]:
    # Telegram can also be set in Admin Settings (database); notify reads both.
    tg_token, tg_chat = notify.telegram_config()
    in_db = {"TELEGRAM_BOT_TOKEN": tg_token, "TELEGRAM_CHAT_ID": tg_chat}
    rows = [{"name": k, "status": "configured" if (os.getenv(k) or in_db.get(k))
             else ("not used" if k in OPTIONAL_SECRETS else "missing")} for k in SECRET_ENV]
    rows.append({"name": "YOUTUBE_CLIENT_SECRET (client_secret.json)",
                 "status": "configured" if YT_CLIENT_SECRET.exists() else "missing"})
    return rows


@app.get("/api/admin/secrets")
def secrets_status(admin: dict = Depends(require_admin)):
    return _secrets_status()


def _youtube_status() -> dict:
    from pipeline.upload import token_path_for
    return {lg: token_path_for(lg).exists() for lg in LANGUAGES}


def _providers() -> dict:
    """Which service each production step uses, and whether its key is present."""
    import config
    has = {
        "gemini": bool(config.GEMINI_FREE_API_KEY if config.FREE_ONLY else config.GEMINI_API_KEY),
        "claude": bool(os.getenv("ANTHROPIC_API_KEY")),
        "leonardo": bool(os.getenv("LEONARDO_API_KEY")),
        "kling": bool(os.getenv("KLING_ACCESS_KEY") and os.getenv("KLING_SECRET_KEY")),
        "kenburns": shutil.which("ffmpeg") is not None,
        "veo": bool(config.GEMINI_API_KEY) and shutil.which("ffmpeg") is not None,
        "manual": True,
        "lyria": bool(config.GEMINI_API_KEY),
        "local": True,
        "free": True,
    }
    out = {}
    for step in ("llm", "image", "video", "song"):
        name = config.resolved_provider(step)
        out[step] = {"provider": name, "ready": has.get(name, False)}
    return out


@app.get("/api/health")
def health(user: dict = Depends(require_user)):
    providers = _providers()
    return {
        "providers": providers,
        "services": {
            "gemini": providers["llm"]["provider"] == "gemini" and providers["llm"]["ready"],
            "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
            "leonardo": bool(os.getenv("LEONARDO_API_KEY")),
            "kling": bool(os.getenv("KLING_ACCESS_KEY") and os.getenv("KLING_SECRET_KEY")),
            "telegram": all(notify.telegram_config()),
            "youtube_client_secret": YT_CLIENT_SECRET.exists(),
            "ffmpeg": shutil.which("ffmpeg") is not None,
        },
        "channels": _youtube_status(),
        "render_busy": jobs.busy() is not None,
    }


@app.post("/api/admin/smoke-test")
def smoke_test(admin: dict = Depends(require_admin)):
    import requests
    svc = {}
    try:
        with db.connect() as c:
            c.execute("SELECT 1").fetchone()
        svc["database"] = {"ok": True}
    except Exception as e:
        svc["database"] = {"ok": False, "detail": str(e)}
    svc["api"] = {"ok": True}
    try:
        r = requests.get(os.getenv("WEB_INTERNAL_URL", "http://127.0.0.1:3000/"), timeout=5)
        svc["website"] = {"ok": r.status_code == 200, "detail": f"HTTP {r.status_code}"}
    except Exception as e:
        svc["website"] = {"ok": False, "detail": str(e)}
    free_gb = shutil.disk_usage(str(OUTPUT)).free / 1e9
    svc["disk"] = {"ok": free_gb > 5, "detail": f"{free_gb:.1f} GB free"}
    svc["ffmpeg"] = {"ok": shutil.which("ffmpeg") is not None}
    for step, pinfo in _providers().items():
        svc[f"{step} ({pinfo['provider']})"] = {"ok": pinfo["ready"]}
    for s in _secrets_status():
        if s["name"] in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "AUTH_LOG_SECRET"):
            svc[s["name"].lower()] = {"ok": s["status"] == "configured"}
    if all(notify.telegram_config()):
        # set by the Telegram polling thread: "ok" or the reason Telegram refused it
        poll = db.get_config("tg_poll_status", "") or "starting (check again in a minute)"
        svc["telegram_polling"] = {"ok": poll == "ok", "detail": poll}
    yt = _youtube_status()
    svc["youtube_te"] = {"ok": yt.get("te", False)}
    ok = all(v["ok"] for v in svc.values())
    db.log_health("smoke_test", "ok" if ok else "fail",
                  error="" if ok else ", ".join(k for k, v in svc.items() if not v["ok"]))
    return {"ok": ok, "services": svc}


@app.get("/api/system/metrics")
def system_metrics(user: dict = Depends(require_user)):
    current_rev = "unknown"
    rev_file = Path(os.getenv("DEPLOYED_REV_FILE", "/srv/toto/deployed_rev.txt"))
    if rev_file.exists():
        current_rev = rev_file.read_text().strip()[:7]
    with db.connect() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT ts, rev, status FROM deployments ORDER BY id DESC LIMIT 5")]
    samples = list(LATENCY_SAMPLES)[-20:]
    return {
        "uptime": int(time.time() - START_TIME),
        "last_deploy": rows[0]["ts"] if rows else "Never",
        "current_rev": current_rev,
        "deploy_history": rows,
        "latency_stats": {
            "avg": round(sum(samples) / len(samples), 1) if samples else 0,
            "max": max(samples) if samples else 0,
            "recent": samples[-10:],
        },
    }


@app.get("/api/audit")
def audit_log(since: str = "all", user_filter: str = Query("", alias="user"),
              limit: int = Query(200, le=5000), admin: dict = Depends(require_admin)):
    start = None
    if since in ("24h", "7d"):
        delta = dt.timedelta(hours=24) if since == "24h" else dt.timedelta(days=7)
        start = (dt.datetime.now(dt.timezone.utc) - delta).replace(microsecond=0).isoformat()
    return db.list_audit(limit=limit, since=start, user=user_filter)


@app.get("/api/audit/export")
def audit_export(admin: dict = Depends(require_admin)):
    return _csv(db.list_audit(limit=100_000), f"audit_{dt.date.today().isoformat()}.csv")


@app.get("/api/events")
def events(limit: int = Query(50, le=500), user: dict = Depends(require_user)):
    return db.recent_events(limit)


# ════════════════════════════════════════════════════════════════════════════
#  Content: songs, videos, calendar, stats
# ════════════════════════════════════════════════════════════════════════════

@app.get("/api/overview")
def overview(user: dict = Depends(require_user)):
    return db.overview()


def _slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:40]


class SongBody(BaseModel):
    topic: str = ""
    slug: str = ""
    title: str = ""
    langs: list[str] | None = None


@app.post("/api/songs", status_code=201)
def create_song(body: SongBody, admin: dict = Depends(require_admin)):
    topic = body.topic.strip()
    if len(topic) < 3:
        raise HTTPException(400, "Topic is required")
    slug = _slugify(body.slug or topic)
    langs = body.langs or ["te"]
    try:
        song_id = db.create_song(slug, topic, body.title.strip(), langs)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        if "UNIQUE" in str(e):
            raise HTTPException(409, f"A production named '{slug}' already exists")
        raise
    db.audit(admin["email"], "song_created", f"{slug} ({', '.join(langs)})")
    return {"song_id": song_id, "slug": slug}


@app.get("/api/songs")
def songs(user: dict = Depends(require_user)):
    return db.list_songs()


def _latest_jobs() -> dict[int, dict]:
    with db.connect() as c:
        rows = c.execute(
            "SELECT j.* FROM jobs j JOIN (SELECT video_id, MAX(id) mid FROM jobs "
            "WHERE video_id IS NOT NULL GROUP BY video_id) l ON l.mid = j.id").fetchall()
    return {r["video_id"]: {k: r[k] for k in ("id", "type", "status", "progress", "message",
                                               "updated_at")} for r in rows}


@app.get("/api/videos")
def videos(lang: str | None = None, stage: str | None = None, user: dict = Depends(require_user)):
    if lang and lang not in ALL_LANGUAGES:
        raise HTTPException(400, f"Unknown language {lang!r}")
    if stage and stage not in db.STAGES:
        raise HTTPException(400, f"Unknown stage {stage!r}")
    latest = _latest_jobs()
    out = db.list_videos(lang=lang, stage=stage)
    for v in out:
        v["job"] = latest.get(v["id"])
        v["has_song"] = _has_song(v)
    return out


def _has_song(v: dict) -> bool:
    from pipeline import runner
    try:
        return runner.song_file(runner.job_dir_for(v)) is not None
    except Exception:
        return False


def _video_or_404(video_id: int) -> dict:
    v = db.get_video(video_id)
    if v is None:
        raise HTTPException(404, "Video not found")
    return v


@app.get("/api/videos/{video_id}")
def video_detail(video_id: int, user: dict = Depends(require_user)):
    from pipeline import runner
    v = _video_or_404(video_id)
    job_dir = runner.job_dir_for(v)
    v["lyrics"] = (job_dir / "lyrics.txt").read_text(encoding="utf-8") if (job_dir / "lyrics.txt").exists() else ""
    v["suno_style"] = (job_dir / "suno_style.txt").read_text(encoding="utf-8") if (job_dir / "suno_style.txt").exists() else ""
    v["has_song"] = runner.song_file(job_dir) is not None
    v["jobs"] = db.list_jobs(video_id=video_id, limit=10)
    with db.connect() as c:
        v["shorts"] = [dict(r) for r in c.execute("SELECT * FROM shorts WHERE video_id=? ORDER BY idx",
                                                  (video_id,))]
    return v


class StageBody(BaseModel):
    stage: str


@app.post("/api/videos/{video_id}/stage")
def move_stage(video_id: int, body: StageBody, admin: dict = Depends(require_admin)):
    _video_or_404(video_id)
    try:
        db.set_stage(video_id, body.stage)
    except ValueError as e:
        raise HTTPException(400, str(e))
    db.audit(admin["email"], "stage_changed", f"video {video_id} -> {body.stage}")
    return db.get_video(video_id)


@app.post("/api/videos/{video_id}/approve")
def approve(video_id: int, admin: dict = Depends(require_admin)):
    v = _video_or_404(video_id)
    if v["stage"] != "awaiting_approval":
        raise HTTPException(400, f"Only videos waiting for approval can be approved (this one is '{v['stage']}')")
    db.set_stage(video_id, "approved")
    db.audit(admin["email"], "video_approved", f"video {video_id}")
    return db.get_video(video_id)


class ScheduleBody(BaseModel):
    publish_at: str


@app.post("/api/videos/{video_id}/schedule")
def schedule(video_id: int, body: ScheduleBody, admin: dict = Depends(require_admin)):
    """Set the release time (IST). Uploading happens with /publish once approved."""
    _video_or_404(video_id)
    try:
        when = dt.datetime.strptime(body.publish_at.strip().replace("T", " ")[:16],
                                    "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    except ValueError:
        raise HTTPException(400, "Use IST like 2026-08-15 06:30")
    if when <= dt.datetime.now(IST):
        raise HTTPException(400, "That time is in the past; YouTube would publish immediately")
    db.update_video(video_id, publish_at=when.isoformat())
    db.audit(admin["email"], "video_scheduled", f"video {video_id} at {when.isoformat()}")
    return db.get_video(video_id)


ALLOWED_SONG_EXT = {".wav": "song.wav", ".mp3": "song.mp3"}
MAX_SONG_BYTES = 150 * 1024 * 1024


@app.post("/api/videos/{video_id}/song")
async def upload_song(video_id: int, file: UploadFile = File(...),
                      admin: dict = Depends(require_admin)):
    from pipeline import runner
    v = _video_or_404(video_id)
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_SONG_EXT:
        raise HTTPException(400, "Upload the Suno song as .wav or .mp3")
    job_dir = runner.job_dir_for(v)
    job_dir.mkdir(parents=True, exist_ok=True)
    if not v.get("job_dir"):
        db.update_video(video_id, job_dir=str(job_dir))
    for name in runner.SONG_NAMES:          # one song per video
        (job_dir / name).unlink(missing_ok=True)
    dest = job_dir / ALLOWED_SONG_EXT[ext]
    size = 0
    with dest.open("wb") as out:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_SONG_BYTES:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, "Song file is larger than 150 MB")
            out.write(chunk)
    if v["stage"] in ("planned", "song_pending", "failed"):
        db.set_stage(video_id, "song_ready")
    db.audit(admin["email"], "song_uploaded", f"video {video_id} ({size // 1024} KB)")
    return {"ok": True, "bytes": size}


def _start_job(kind: str, video_id: int, admin: dict) -> dict:
    try:
        job_id = jobs.start(kind, video_id, admin["email"])
    except jobs.JobConflict as e:
        raise HTTPException(409, str(e))
    db.audit(admin["email"], f"{kind}_started", f"video {video_id}, job {job_id}")
    return {"job_id": job_id}


@app.post("/api/videos/{video_id}/render")
def render(video_id: int, admin: dict = Depends(require_admin)):
    v = _video_or_404(video_id)
    if v["stage"] in ("approved", "scheduled", "published"):
        raise HTTPException(400, f"Video is already {v['stage']}")
    return _start_job("render", video_id, admin)


@app.post("/api/videos/{video_id}/publish")
def publish(video_id: int, admin: dict = Depends(require_admin)):
    v = _video_or_404(video_id)
    if v["stage"] != "approved":
        raise HTTPException(400, "Approve the video first")
    if not v.get("publish_at"):
        raise HTTPException(400, "Set a publish date first")
    return _start_job("publish", video_id, admin)


@app.get("/api/jobs/{job_id}")
def job_status(job_id: int, user: dict = Depends(require_user)):
    job = db.get_job(job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    job.pop("pid", None)
    job["log"] = jobs.tail(job)
    job.pop("log_path", None)
    return job


@app.post("/api/jobs/{job_id}/cancel")
def job_cancel(job_id: int, admin: dict = Depends(require_admin)):
    if not jobs.cancel(job_id):
        raise HTTPException(400, "Job is not running")
    db.audit(admin["email"], "job_cancelled", f"job {job_id}")
    return {"ok": True}


@app.get("/api/media/{path:path}")
def media(path: str, user: dict = Depends(require_user)):
    root = OUTPUT.resolve()
    target = (root / path).resolve()
    if root not in target.parents or not target.is_file() or "_jobs" in target.parts:
        raise HTTPException(404, "Not found")
    return FileResponse(target)


@app.get("/api/share/{exp}/{sig}/{path:path}")
def share(exp: int, sig: str, path: str):
    """No login: Instagram's servers download a Short from here. Only a signed,
    unexpired link to one Short file works (app/social.py share_url)."""
    from app import social
    target = social.shared_file(exp, sig, path)
    if target is None:
        raise HTTPException(404, "Not found")
    return FileResponse(target, media_type="video/mp4")


@app.get("/api/calendar")
def calendar(user: dict = Depends(require_user)):
    return db.upcoming(limit=50)


@app.get("/api/top")
def top(limit: int = Query(10, le=100), user: dict = Depends(require_user)):
    return db.top_videos(limit)


@app.get("/api/channels/{lang}/series")
def series(lang: str, days: int = Query(30, le=365), user: dict = Depends(require_user)):
    if lang not in LANGUAGES:
        raise HTTPException(400, f"Unknown language {lang!r}")
    return db.channel_series(lang, days)


@app.get("/api/pipeline/status")
def pipeline_status(user: dict = Depends(require_user)):
    latest = _latest_jobs()
    out = []
    for v in db.list_videos():
        if v["stage"] == "published":
            continue
        out.append({"id": v["id"], "title": v["title"] or v["topic"], "lang": v["lang"],
                    "stage": v["stage"], "updated_at": v["updated_at"], "error": v["error"],
                    "job": latest.get(v["id"])})
    return out


@app.get("/api/pipeline/qc/{video_id}")
def qc_history(video_id: int, user: dict = Depends(require_user)):
    with db.connect() as c:
        rows = c.execute("SELECT * FROM qc_reviews WHERE video_id = ? ORDER BY ts DESC",
                         (video_id,)).fetchall()
    return [dict(r) for r in rows]


class QcBody(BaseModel):
    status: str
    notes: str = ""
    stage: str = ""


@app.post("/api/pipeline/qc/{video_id}")
def qc_submit(video_id: int, body: QcBody, admin: dict = Depends(require_admin)):
    v = _video_or_404(video_id)
    if body.status not in ("approved", "changes_requested"):
        raise HTTPException(400, "status must be approved or changes_requested")
    with db.connect() as c:
        c.execute("INSERT INTO qc_reviews (video_id, stage, status, notes, reviewer, ts) "
                  "VALUES (?,?,?,?,?,?)",
                  (video_id, body.stage or v["stage"], body.status, body.notes, admin["email"], db.now()))
    db.audit(admin["email"], "qc_review", f"video {video_id}: {body.status}")
    return {"ok": True}


# ════════════════════════════════════════════════════════════════════════════
#  YouTube, sync, rollout
# ════════════════════════════════════════════════════════════════════════════

@app.get("/api/youtube/status")
def youtube_status(user: dict = Depends(require_user)):
    from pipeline.upload import token_path_for
    return {
        "client_secret": YT_CLIENT_SECRET.exists(),
        "authorized": token_path_for(None).exists(),
        "channel_name": "Toto & Mimi",
        "languages": list(LANGUAGES),
        "channels": _youtube_status(),
    }


@app.post("/api/youtube/token")
async def youtube_token(file: UploadFile = File(...), admin: dict = Depends(require_admin)):
    """Token JSON made on your PC by scripts/youtube_authorise.py (a server has no browser)."""
    from config import YT_TOKEN
    raw = await file.read(64 * 1024)
    try:
        info = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "That is not a token JSON file")
    if not all(info.get(k) for k in ("refresh_token", "client_id", "client_secret")):
        raise HTTPException(400, "Token file must contain refresh_token, client_id and client_secret")
    path = YT_TOKEN
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(info))
    os.chmod(path, 0o600)
    db.audit(admin["email"], "youtube_token_uploaded", "shared channel token")
    return {"ok": True}


class SocialConnectBody(BaseModel):
    page_id: str = ""
    page_token: str = ""
    app_id: str = ""
    app_secret: str = ""
    user_token: str = ""


@app.get("/api/social/status")
def social_status(user: dict = Depends(require_user)):
    fb_page_id = config.META_PAGE_ID or db.get_config("META_PAGE_ID", "")
    fb_page_tok = config.META_PAGE_TOKEN or db.get_config("META_PAGE_TOKEN", "")
    fb_connected = bool(fb_page_id and fb_page_tok)

    ig_token = config.IG_ACCESS_TOKEN or db.get_config("IG_ACCESS_TOKEN", "") or fb_page_tok
    ig_uid = config.ig_user_id("te") or db.get_config("IG_USER_ID_TE", "") or fb_page_id
    ig_connected = bool(ig_token and ig_uid)

    page_name = db.get_config("META_PAGE_NAME", "")
    ig_user = db.get_config("IG_USERNAME", "")

    if fb_connected and not page_name:
        try:
            r = requests.get(f"https://graph.facebook.com/{config.META_GRAPH_VERSION}/{fb_page_id}",
                             params={"fields": "name", "access_token": fb_page_tok}, timeout=5)
            if r.status_code == 200:
                page_name = r.json().get("name", "Toto Mimi")
                db.set_config("META_PAGE_NAME", page_name)
        except Exception:
            page_name = "Toto Mimi"

    return {
        "facebook": {
            "connected": fb_connected,
            "page_id": fb_page_id,
            "page_name": page_name or ("Toto Mimi" if fb_connected else "Not Connected"),
        },
        "instagram": {
            "connected": ig_connected,
            "username": ig_user or ("Toto Mimi" if ig_connected else "Not Connected"),
        },
        "autopublish": config.SOCIAL_AUTOPUBLISH,
    }


@app.post("/api/social/connect")
def social_connect(body: SocialConnectBody, admin: dict = Depends(require_admin)):
    from app import social
    if body.app_id and body.app_secret and body.user_token:
        try:
            res = social.exchange(body.app_id.strip(), body.app_secret.strip(), body.user_token.strip())
        except Exception as e:
            raise HTTPException(400, f"Meta token exchange failed: {e}")

        page_id = res.get("page_id", "")
        page_token = res.get("page_token", "")
        page_name = res.get("page_name", "")
        ig_id = res.get("ig_id", "")
        ig_user = res.get("ig_username", "")
    elif body.page_id and body.page_token:
        page_id = body.page_id.strip()
        page_token = body.page_token.strip()
        try:
            r = requests.get(f"https://graph.facebook.com/{config.META_GRAPH_VERSION}/{page_id}",
                             params={"fields": "name,instagram_business_account{id,username}", "access_token": page_token}, timeout=10)
            if r.status_code != 200:
                raise HTTPException(400, f"Facebook verification failed: {r.text}")
            data = r.json()
            page_name = data.get("name", "Toto & Mimi Page")
            ig_acc = data.get("instagram_business_account") or {}
            ig_id = ig_acc.get("id", "")
            ig_user = ig_acc.get("username", "")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(400, f"Facebook connection error: {e}")
    else:
        raise HTTPException(400, "Provide either Page ID + Page Token or App ID + Secret + User Token")

    db.set_config("META_PAGE_ID", page_id)
    db.set_config("META_PAGE_TOKEN", page_token)
    db.set_config("META_PAGE_NAME", page_name)
    if ig_id:
        db.set_config("IG_USER_ID_TE", ig_id)
        db.set_config("IG_USERNAME", ig_user)
        db.set_config("IG_ACCESS_TOKEN", page_token)
        os.environ["IG_USER_ID_TE"] = ig_id
        os.environ["IG_ACCESS_TOKEN"] = page_token
        setattr(config, "IG_ACCESS_TOKEN", page_token)

    os.environ["META_PAGE_ID"] = page_id
    os.environ["META_PAGE_TOKEN"] = page_token
    setattr(config, "META_PAGE_ID", page_id)
    setattr(config, "META_PAGE_TOKEN", page_token)

    db.audit(admin["email"], "social_connect", f"Connected Facebook Page: {page_name}")
    return {
        "ok": True,
        "page_id": page_id,
        "page_name": page_name,
        "instagram_connected": bool(ig_id),
        "instagram_username": ig_user,
    }


@app.post("/api/social/disconnect")
def social_disconnect(admin: dict = Depends(require_admin)):
    for k in ("META_PAGE_ID", "META_PAGE_TOKEN", "META_PAGE_NAME", "IG_USER_ID_TE", "IG_USERNAME", "IG_ACCESS_TOKEN"):
        db.set_config(k, "")
        os.environ.pop(k, None)
    setattr(config, "META_PAGE_ID", "")
    setattr(config, "META_PAGE_TOKEN", "")
    setattr(config, "IG_ACCESS_TOKEN", None)
    db.audit(admin["email"], "social_disconnect", "Disconnected Facebook Page and Instagram")
    return {"ok": True}


@app.get("/api/sync/status")
def sync_status(user: dict = Depends(require_user)):
    from app import sync_engine
    return sync_engine.SYNC_STATE


@app.post("/api/sync")
def sync_now(admin: dict = Depends(require_admin)):
    from app import sync_engine
    sync_engine.trigger_sync("youtube")
    db.audit(admin["email"], "sync_triggered", "youtube")
    return {"ok": True}


@app.post("/api/sync/trigger")
def sync_trigger(platform: str = "youtube", admin: dict = Depends(require_admin)):
    from app import sync_engine
    if not sync_engine.trigger_sync(platform):
        raise HTTPException(400, f"Unknown platform {platform!r}")
    db.audit(admin["email"], "sync_triggered", platform)
    return {"ok": True}


@app.get("/api/rollout/status")
def rollout_status(user: dict = Depends(require_user)):
    published = db.list_videos(stage="published")
    with db.connect() as c:
        rows = c.execute(
            "SELECT p.video_id, p.retention_30s FROM video_performance p "
            "JOIN (SELECT video_id, MAX(ts) t FROM video_performance WHERE platform='youtube' "
            "GROUP BY video_id) l ON l.video_id = p.video_id AND l.t = p.ts "
            "WHERE p.platform='youtube' AND p.retention_30s > 0").fetchall()
    scores = [r["retention_30s"] for r in rows]
    avg = round(sum(scores) / len(scores), 1) if scores else 0.0
    yt = _youtube_status()
    criteria = [
        {"label": "Magic Box published", "met": len(published) > 0, "value": str(len(published))},
        {"label": "30s retention entered from YouTube Studio", "met": bool(scores),
         "value": f"{len(scores)} video(s)"},
        {"label": "Retention target (35%)", "met": avg >= 35.0, "value": f"{avg:.1f}%"},
        {"label": "Telugu channel authorised", "met": yt.get("te", False)},
    ]
    return {"stage": int(db.get_config("rollout_stage", "0") or 0), "avg_retention": avg,
            "measured": bool(scores), "criteria": criteria,
            "complete": all(c["met"] for c in criteria)}


class RetentionBody(BaseModel):
    video_id: int
    retention_30s: float


@app.post("/api/rollout/retention")
def record_retention(body: RetentionBody, admin: dict = Depends(require_admin)):
    """30-second retention % read from YouTube Studio (the Data API does not expose it)."""
    _video_or_404(body.video_id)
    if not 0 < body.retention_30s <= 100:
        raise HTTPException(400, "Retention must be a percentage between 0 and 100")
    with db.connect() as c:
        c.execute("INSERT INTO video_performance (video_id, platform, retention_30s, ts) VALUES (?,?,?,?)",
                  (body.video_id, "youtube", body.retention_30s, db.now()))
    db.audit(admin["email"], "retention_recorded", f"video {body.video_id}: {body.retention_30s}%")
    return {"ok": True}


# ════════════════════════════════════════════════════════════════════════════
#  Autopilot
# ════════════════════════════════════════════════════════════════════════════

@app.get("/api/autopilot")
def autopilot_status(user: dict = Depends(require_user)):
    from app import autopilot, telegram_bot
    return {
        "settings": autopilot.settings(),
        "telegram": telegram_bot.configured(),
        "in_flight": autopilot.in_flight_selected(),
        "renders_today": autopilot.renders_today(),
        "next_slots": [t.isoformat() for t in autopilot.free_slots(5)],
        "status_text": autopilot.status_text(),
    }


@app.post("/api/autopilot")
def autopilot_update(body: dict, admin: dict = Depends(require_admin)):
    from app import autopilot
    changed = []
    for k, v in body.items():
        if k in autopilot.DEFAULTS and isinstance(v, (str, int, bool)):
            value = ("1" if v else "0") if isinstance(v, bool) else str(v)
            try:
                autopilot.set_setting(k, value)
            except (KeyError, ValueError) as e:
                raise HTTPException(400, str(e))
            changed.append(k)
    db.audit(admin["email"], "autopilot_changed", ", ".join(changed))
    return autopilot_status(admin)


# ════════════════════════════════════════════════════════════════════════════
#  Roadmap, revenue, agents (kept from earlier phases, now behind login)
# ════════════════════════════════════════════════════════════════════════════

@app.get("/api/milestones")
def milestones(user: dict = Depends(require_user)):
    with db.connect() as c:
        rows = c.execute("SELECT * FROM milestones ORDER BY phase ASC, id ASC").fetchall()
    return [dict(r) for r in rows]


class MilestoneBody(BaseModel):
    status: str


@app.post("/api/milestones/{milestone_id}/status")
def milestone_status(milestone_id: int, body: MilestoneBody, admin: dict = Depends(require_admin)):
    if body.status not in ("pending", "working", "completed"):
        raise HTTPException(400, "status must be pending, working or completed")
    with db.connect() as c:
        old = c.execute("SELECT status, task FROM milestones WHERE id = ?", (milestone_id,)).fetchone()
        if old is None:
            raise HTTPException(404, "Milestone not found")
        c.execute("UPDATE milestones SET status = ?, updated_at = ? WHERE id = ?",
                  (body.status, db.now(), milestone_id))
        c.execute("INSERT INTO milestone_logs (milestone_id, changed_by, old_status, new_status, ts) "
                  "VALUES (?,?,?,?,?)", (milestone_id, admin["email"], old["status"], body.status, db.now()))
    db.audit(admin["email"], "milestone_updated", f"'{old['task']}' -> {body.status}")
    return {"ok": True}


@app.get("/api/milestones/{milestone_id}/logs")
def milestone_logs(milestone_id: int, user: dict = Depends(require_user)):
    with db.connect() as c:
        rows = c.execute("SELECT * FROM milestone_logs WHERE milestone_id = ? ORDER BY ts DESC",
                         (milestone_id,)).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/revenue/metrics")
def revenue_metrics(user: dict = Depends(require_user)):
    with db.connect() as c:
        rows = c.execute("SELECT * FROM monetization_metrics ORDER BY date DESC LIMIT 30").fetchall()
    return {"metrics": [dict(r) for r in rows],
            "settings": {"global": False, "seo": False, "marketing": False, "traffic": False},
            "agents_enabled": False,
            "agents_status": "Legacy agents are disabled: SEO, social, and revenue integrations are not production-ready."}


@app.post("/api/revenue/automation")
def revenue_automation(body: dict, admin: dict = Depends(require_admin)):
    if any(bool(enabled) for enabled in body.values()):
        raise HTTPException(
            409,
            "Marketing and revenue agents are not production-ready and cannot be enabled.",
        )
    with db.connect() as c:
        for key in ("global", "seo", "marketing", "traffic"):
            c.execute("INSERT INTO automation_settings (key, enabled) VALUES (?, ?) "
                      "ON CONFLICT(key) DO UPDATE SET enabled=0", (key, 0))
    db.audit(admin["email"], "automation_changed", json.dumps(body))
    return {"ok": True}


@app.get("/api/revenue/pricing")
def pricing(user: dict = Depends(require_user)):
    with db.connect() as c:
        rows = c.execute("SELECT * FROM product_pricing").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/agent/tasks")
def agent_tasks(user: dict = Depends(require_user)):
    with db.connect() as c:
        rows = c.execute("SELECT * FROM agent_tasks ORDER BY created_at DESC LIMIT 20").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/thumbnails/tests")
def thumbnail_tests(user: dict = Depends(require_user)):
    with db.connect() as c:
        rows = c.execute("SELECT t.*, v.title AS video_title FROM thumbnails t "
                         "JOIN videos v ON v.id = t.video_id ORDER BY t.created_at DESC").fetchall()
    return [dict(r) for r in rows]


# health history, acknowledgements, CSV export. Registered route by route (not
# include_router) so app.routes lists them and test_12's auth sweep covers them.
from app.health_api import router as health_router  # noqa: E402
for _r in health_router.routes:
    app.add_api_route(_r.path, _r.endpoint, methods=list(_r.methods), name=_r.name)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

@app.get("/api/languages")
def list_languages(user: dict = Depends(require_user)):
    return {
        "core": list(LANGUAGES),
        "global": list(GLOBAL_LANGUAGES),
        "all": [{
            "id": k,
            "name": v["name"],
            "native": v["native"],
            "iso_639_2": v.get("iso_639_2", k),
            "tier": "Tier 1 (Global)" if k in ("en", "es", "pt", "hi") else ("Tier 2 (Growth)" if k in ("ar", "id", "fr", "de") else "Regional Indian")
        } for k, v in ALL_LANGUAGES.items()]
    }
