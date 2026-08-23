"""
app/render_pipeline.py
----------------------
Handles the "Magic Box" video production pipeline status.
"""
import time
import datetime as dt
from app import db, marketing_agent

# Magic Box Stages (Simulation of the production engine)
STAGES = ["ready", "rendering", "auto_qc", "translating", "qc", "published"]

def get_pipeline_status():
    """Returns a list of videos currently in the production pipeline."""
    with db.connect() as conn:
        # Fetching videos that aren't 'published' yet
        rows = conn.execute(
            "SELECT id, title, stage, updated_at FROM videos WHERE stage != 'published' ORDER BY updated_at DESC"
        ).fetchall()
        
    pipeline = []
    for row in rows:
        pipeline.append({
            "id": row['id'],
            "title": row['title'] or "Untitled Production",
            "stage": row['stage'],
            "updated_at": row['updated_at']
        })
    return pipeline

def update_stage(video_id, new_stage):
    if new_stage not in STAGES:
        return False
        
    with db.connect() as conn:
        conn.execute(
            "UPDATE videos SET stage = ?, updated_at = ? WHERE id = ?",
            (new_stage, db.now(), video_id)
        )
        # Log to events table
        conn.execute(
            "INSERT INTO events (ts, level, stage, message) VALUES (?, ?, ?, ?)",
            (db.now(), "info", "pipeline", f"Video {video_id} moved to stage {new_stage}")
        )
        
        # If published, trigger SEO and Marketing distribution
        if new_stage == "published":
            marketing_agent.trigger_social_distribution(video_id)
            
    return True

async def simulate_render(video_id):
    """Mocks the Magic Box render process with Auto-QC step."""
    update_stage(video_id, "rendering")
    # Simulation delay
    time.sleep(1)
    
    # Auto-QC Stage: Checks for basic errors (Mock)
    update_stage(video_id, "auto_qc")
    print(f"Auto-QC performing validation for video {video_id}...")
    
    return True


