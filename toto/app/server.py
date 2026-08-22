from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import os
from app.middleware import get_current_user


app = FastAPI()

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

@app.post("/api/auth/login")
async def login():
    return {"user": {"email": "admin@totomimi.com", "role": "admin"}, "csrf_token": "debug"}

@app.get("/api/auth/me")
async def me():
    return {"user": {"email": "admin@totomimi.com", "role": "admin"}, "csrf_token": "debug"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
