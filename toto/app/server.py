from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import os
import time
from app.middleware import get_current_user



app = FastAPI()
START_TIME = time.time()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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
    return {"status": "ok"}


@app.post("/api/auth/login")

async def login():
    return {"user": {"email": "admin@totomimi.com", "role": "admin"}, "csrf_token": "debug"}

@app.get("/api/auth/me")
async def me():
    return {"user": {"email": "admin@totomimi.com", "role": "admin"}, "csrf_token": "debug"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
