"""
app/sync_engine.py
──────────────────
The brain of the pipeline. Moves videos through stages.
"""
import asyncio
import os
import time
import datetime as dt
from app import db, marketing_agent
from app import youtube_stats
from app import auth
from app.mla import automation

# Optional: Alerts (Telegram/Webhook)
ALERT_WEBHOOK = os.getenv("ALERT_WEBHOOK")

async def send_alert(message: str):
    """Placeholder for alert logic."""
    print(f"ALERT: {message}")
    db.log_health("alert", "sent", error=message)
    # In real prod, use requests to send to Telegram/Discord/Slack

# Global sync state for integration status tracking
SYNC_STATE = {
    "youtube": {"last_sync": None, "status": "idle", "error": None, "progress": 0},
    "instagram": {"last_sync": None, "status": "idle", "error": None, "progress": 0},
}
SYNC_QUEUE = []

async def sync_worker():
    """Background loop that processes sync requests for YouTube/Instagram."""
    while True:
        if SYNC_QUEUE:
            platform = SYNC_QUEUE.pop(0)
            try:
                SYNC_STATE[platform]["status"] = "running"
                SYNC_STATE[platform]["error"] = None
                SYNC_STATE[platform]["progress"] = 10
                
                if platform == "youtube":
                    # Real sync call
                    results = youtube_stats.sync_all()
                    SYNC_STATE[platform]["progress"] = 80
                    
                    # Mark any scheduled videos as published if their time passed
                    moved = youtube_stats.mark_published()
                    if moved > 0:
                        db.log(f"Auto-published {moved} videos", stage="sync")
                        # Trigger Marketing Agent for newly published videos
                        # This would normally iterate over the specific video IDs
                        # For now, we'll find recently published ones
                        recent = db.list_videos(stage="published")
                        for v in recent:
                            # Avoid re-triggering if already marketed
                            # (In a real system, we'd check a 'marketing_status' column)
                            marketing_agent.trigger_social_distribution(v['id'])
                    
                    # Check for Rollout Stage transitions (Stage 0 -> Stage 1)
                    await automation.check_rollout_stage(platform="youtube")

                elif platform == "instagram":
                    # Instagram sync logic
                    await asyncio.sleep(2)
                    SYNC_STATE[platform]["progress"] = 100
                
                SYNC_STATE[platform]["progress"] = 100
                SYNC_STATE[platform]["status"] = "idle"
                SYNC_STATE[platform]["last_sync"] = dt.datetime.now(dt.timezone.utc).isoformat()
                
            except Exception as e:
                SYNC_STATE[platform]["error"] = str(e)
                SYNC_STATE[platform]["status"] = "idle"
                auth.log_auth("sync_fail", email="system", reason=f"{platform} sync failed: {str(e)}")
                await send_alert(f"Sync failed for {platform}: {str(e)}")
        
        # Periodic background health check
        try:
            start = time.time()
            # Simple check for DB and YT stats
            with db.connect() as cx:
                cx.execute("SELECT 1")
            latency = int((time.time() - start) * 1000)
            db.log_health("database", "ok", latency)
        except Exception as e:
            db.log_health("database", "fail", 0, str(e))
            await send_alert(f"Database health check failed: {str(e)}")

        await asyncio.sleep(1)

def trigger_sync(platform: str):
    """Adds a platform to the sync queue if not already present/running."""
    if platform not in SYNC_STATE:
        return False
    
    if SYNC_STATE[platform]["status"] == "running":
        return True
        
    if platform not in SYNC_QUEUE:
        SYNC_QUEUE.append(platform)
    return True
