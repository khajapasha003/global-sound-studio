from fastapi import FastAPI, Request, Response, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import sqlite3
import os
import time
import asyncio
from app import auth
from app.middleware import get_current_user




app = FastAPI()
START_TIME = time.time()

@app.on_event("startup")
async def startup_event():
    from toto.app.worker_engine import worker_engine
    asyncio.create_task(worker_engine.start())


@app.on_event("startup")
async def seed_data():
    from app import db
    with db.connect() as conn:
        conn.execute("INSERT OR IGNORE INTO product_pricing (product_slug, base_price, current_price, last_optimized) VALUES (?,?,?,?)", ("parent-premium-kit", 29.99, 29.99, db.now()))
        conn.execute("INSERT OR IGNORE INTO product_pricing (product_slug, base_price, current_price, last_optimized) VALUES (?,?,?,?)", ("educational-bundle-vol1", 19.99, 19.99, db.now()))
        
        # Phase 12: Ensure all YouTube languages are registered in settings if needed
        conn.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES ('universal_localization', 0)")
        conn.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES ('market_discovery', 0)")

        
        # Seed a test thumbnail A/B test if empty
        res = conn.execute("SELECT id FROM thumbnails LIMIT 1").fetchone()
        if not res:
            video = conn.execute("SELECT id FROM videos WHERE stage = 'published' LIMIT 1").fetchone()
            if video:
                conn.execute("INSERT INTO thumbnails (video_id, variant_name, image_path, prompt, created_at) VALUES (?,?,?,?,?)", (video[0], 'A', '/mnt/assets/thumb_a.jpg', 'Prompt A', db.now()))
                conn.execute("INSERT INTO thumbnails (video_id, variant_name, image_path, prompt, created_at) VALUES (?,?,?,?,?)", (video[0], 'B', '/mnt/assets/thumb_b.jpg', 'Prompt B', db.now()))

# Credentialed requests (session cookies) must never be allowed from any origin,
# or any website could act as a signed-in admin. List the real frontends here.
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "https://totomimi.com,https://www.totomimi.com,http://localhost:8080,http://127.0.0.1:8080",
    ).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/videos")
async def get_videos(user: dict = Depends(get_current_user)):
    conn = sqlite3.connect("toto/totomimi.db")
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM videos").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/health/status")
async def get_health():
    from app import health_monitor
    # We return the live results to the dashboard
    return await health_monitor.perform_check()

@app.get("/api/system/metrics")
async def get_system_metrics(user: dict = Depends(get_current_user)):
    from app import db
    
    # Uptime
    uptime = int(time.time() - START_TIME)
    
    # Deployment info
    last_deploy = "Never"
    deploy_history = []
    deployed_rev_file = "/srv/toto/deployed_rev.txt"
    current_rev = "unknown"
    
    if os.path.exists(deployed_rev_file):
        try:
            with open(deployed_rev_file, "r") as f:
                current_rev = f.read().strip()[:7]
        except: pass

    with db.connect() as conn:
        # Last deploy
        r = conn.execute("SELECT ts, rev FROM deployments ORDER BY id DESC LIMIT 1").fetchone()
        if r:
            last_deploy = r[0]
        
        # History
        rows = conn.execute("SELECT ts, rev, status FROM deployments ORDER BY id DESC LIMIT 5").fetchall()
        deploy_history = [{"ts": r[0], "rev": r[1], "status": r[2]} for r in rows]
        
        # Latency stats from health checks
        latency_rows = conn.execute(
            "SELECT latency_ms FROM health_checks WHERE latency_ms IS NOT NULL ORDER BY id DESC LIMIT 20"
        ).fetchall()
        latencies = [r[0] for r in latency_rows]
        
    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    max_latency = max(latencies) if latencies else 0
    
    return {
        "uptime": uptime,
        "last_deploy": last_deploy,
        "current_rev": current_rev,
        "deploy_history": deploy_history,
        "latency_stats": {
            "avg": round(avg_latency, 2),
            "max": max_latency,
            "recent": latencies[:10]
        }
    }

@app.get("/api/pipeline/status")
async def get_pipeline_status(user: dict = Depends(get_current_user)):
    from app import render_pipeline
    return render_pipeline.get_pipeline_status()

@app.post("/api/pipeline/render/{video_id}")
async def trigger_render(video_id: int, user: dict = Depends(get_current_user)):
    from app import render_pipeline
    success = await render_pipeline.simulate_render(video_id)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to trigger render")
    return {"status": "ok"}



@app.get("/api/pipeline/qc/{video_id}")
async def get_qc_history(video_id: int, user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM qc_reviews WHERE video_id = ? ORDER BY ts DESC",
            (video_id,)
        ).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/pipeline/qc/{video_id}")
async def submit_qc(video_id: int, review: dict, user: dict = Depends(get_current_user)):
    from app import db
    status = review.get("status")
    notes = review.get("notes", "")
    stage = review.get("stage")
    
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO qc_reviews (video_id, stage, status, notes, reviewer, ts) VALUES (?, ?, ?, ?, ?, ?)",
            (video_id, stage, status, notes, user.get("email", "admin"), db.now())
        )

@app.get("/api/revenue/metrics")
async def get_revenue_metrics(user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM monetization_metrics ORDER BY date DESC LIMIT 30").fetchall()
        settings = conn.execute("SELECT * FROM automation_settings").fetchall()
    return {
        "metrics": [dict(r) for r in rows],
        "settings": {r["key"]: r["enabled"] == 1 for r in settings}
    }

@app.post("/api/revenue/automation")
async def update_automation(settings: dict, user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        for key, enabled in settings.items():
            conn.execute(
                "INSERT INTO automation_settings (key, enabled) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET enabled=excluded.enabled",
                (key, 1 if enabled else 0)
            )
    return {"status": "ok"}

@app.get("/api/agent/tasks")
async def get_agent_tasks(user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM agent_tasks ORDER BY created_at DESC LIMIT 20").fetchall()
    return [dict(r) for r in rows]

@app.get("/api/milestones")
async def get_milestones(user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM milestones ORDER BY phase DESC, id ASC").fetchall()
    return [dict(r) for r in rows]

@app.post("/api/milestones/{milestone_id}/status")
async def update_milestone_status(milestone_id: int, data: dict, user: dict = Depends(get_current_user)):
    from app import db
    status = data.get("status")
    user_email = user.get("email", "admin")
    with db.connect() as conn:
        # Get old status for logging
        old = conn.execute("SELECT status, task FROM milestones WHERE id = ?", (milestone_id,)).fetchone()
        old_status = old[0] if old else None
        task_name = old[1] if old else "Unknown"
        
        conn.execute("UPDATE milestones SET status = ?, updated_at = ? WHERE id = ?", (status, db.now(), milestone_id))
        
        # Log the activity
        conn.execute(
            "INSERT INTO milestone_logs (milestone_id, changed_by, old_status, new_status, ts) VALUES (?, ?, ?, ?, ?)",
            (milestone_id, user_email, old_status, status, db.now())
        )

        # Phase 11: Hardened Security Audit Log
        conn.execute(
            "INSERT INTO audit_logs (ts, user_email, action, details) VALUES (?, ?, ?, ?)",
            (db.now(), user_email, "update_milestone", f"Changed '{task_name}' to {status}")
        )
    return {"status": "ok"}

@app.get("/api/milestones/{milestone_id}/logs")
async def get_milestone_logs(milestone_id: int, user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM milestone_logs WHERE milestone_id = ? ORDER BY ts DESC",
            (milestone_id,)
        ).fetchall()
    return [dict(r) for r in rows]

@app.get("/api/premium/content")
async def get_premium_content(user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        sub = conn.execute("SELECT status FROM premium_subscriptions WHERE user_email = ?", (user['email'],)).fetchone()
        if not sub or sub['status'] != 'active':
            raise HTTPException(status_code=403, detail="Active subscription required")
        
        # In production, return signed URLs for high-res downloads
        return {
            "exclusive_videos": ["High-Res: Colors Song", "High-Res: Jai Hind"],
            "printables": ["Coloring Book Vol 1", "Alphabet Flashcards"]
        }

@app.get("/api/revenue/pricing")
async def get_pricing(user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM product_pricing").fetchall()
    return [dict(r) for r in rows]

@app.get("/api/thumbnails/tests")
async def get_thumbnail_tests(user: dict = Depends(get_current_user)):
    from app import db
    with db.connect() as conn:
        rows = conn.execute("""
            SELECT t.*, v.title as video_title 
            FROM thumbnails t 
            JOIN videos v ON v.id = t.video_id 
            ORDER BY t.created_at DESC
        """).fetchall()
    return [dict(r) for r in rows]




class LoginBody(BaseModel):
    email: str
    password: str
    otp_code: str = ""
    totp_code: str = ""
    remember_me: bool = False


_LOGIN_ERROR_STATUS = {"locked": 423, "rate_limit": 429}


@app.post("/api/auth/login")
async def login(body: LoginBody, request: Request):
    ip = request.client.host if request.client else ""
    try:
        user, token, csrf, expires = auth.login(
            body.email,
            body.password,
            totp_code=body.totp_code,
            otp_code=body.otp_code,
            remember_me=body.remember_me,
            ip=ip,
            user_agent=request.headers.get("user-agent", ""),
        )
    except auth.LoginError as e:
        return JSONResponse(
            {"error": e.code, "message": e.message, "retry_after": e.retry_after},
            status_code=_LOGIN_ERROR_STATUS.get(e.code, 401),
        )
    response = JSONResponse({"user": auth.public_user(user), "csrf_token": csrf})
    auth.set_auth_cookies(response, token, csrf, expires)
    return response


@app.get("/api/auth/me")
async def me(request: Request, user: dict = Depends(get_current_user)):
    return {"user": auth.public_user(user), "csrf_token": request.cookies.get(auth.CSRF_COOKIE, "")}


@app.post("/api/auth/logout")
async def logout(request: Request):
    token = request.cookies.get(auth.SESSION_COOKIE, "")
    if token:
        session = auth.session_for(token)
        if session:
            auth.revoke_session(session["id"])
    response = JSONResponse({"ok": True})
    auth.clear_auth_cookies(response)
    return response


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.getenv("BIND_HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")))
