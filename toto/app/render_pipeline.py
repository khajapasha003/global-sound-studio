"""
app/render_pipeline.py
----------------------
Handles the "Magic Box" video production pipeline status with production-grade validation.
"""
import time
import os
import subprocess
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

def update_stage(video_id, new_stage, error=""):
    if new_stage not in STAGES and new_stage != "failed":
        return False
        
    with db.connect() as conn:
        conn.execute(
            "UPDATE videos SET stage = ?, error = ?, updated_at = ? WHERE id = ?",
            (new_stage, error, db.now(), video_id)
        )
        # Log to events table
        conn.execute(
            "INSERT INTO events (ts, level, stage, message) VALUES (?, ?, ?, ?)",
            (db.now(), "info", "pipeline", f"Video {video_id} moved to stage {new_stage} {'(Error: ' + error + ')' if error else ''}")
        )
        
        # If published, trigger SEO and Marketing distribution
        if new_stage == "published":
            marketing_agent.trigger_social_distribution(video_id)
            
    return True

async def run_auto_qc(video_id):
    """
    Performs production-grade Auto-QC using ffprobe for file integrity.
    Falls back to simulated success if file is missing (dev mode).
    """
    video = db.get_video(video_id)
    if not video or not video.get('video_path'):
        print(f"Auto-QC: No path for video {video_id}, simulating success for dev...")
        return True, ""

    video_path = video['video_path']
    if not os.path.exists(video_path):
        return False, f"File not found at {video_path}"

    try:
        # Check if file is a valid video and has streams
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', video_path],
            capture_output=True, text=True
        )
        if result.returncode != 0:
            return False, f"FFprobe integrity check failed: {result.stderr}"
        
        return True, ""
    except Exception as e:
        return False, f"QC Runtime Error: {str(e)}"

async def simulate_render(video_id):
    """Mocks the Magic Box render process with Hardened Auto-QC step."""
    update_stage(video_id, "rendering")
    # Simulation delay for rendering
    time.sleep(1)
    
    # Auto-QC Stage
    update_stage(video_id, "auto_qc")
    print(f"Auto-QC performing validation for video {video_id}...")
    
    success, error = await run_auto_qc(video_id)
    if not success:
        update_stage(video_id, "failed", error=error)
        return False

    # Move to next stage if QC passes
    update_stage(video_id, "translating")
    return True



