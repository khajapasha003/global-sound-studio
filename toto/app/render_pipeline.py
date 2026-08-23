"""
app/render_pipeline.py
----------------------
Handles the "Magic Box" video production pipeline status.
"""
import time
from app import db

STAGES = ["ready", "rendering", "translating", "qc", "published"]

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
            "id": row[0],
            "title": row[1],
            "stage": row[2],
            "updated_at": row[3]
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
        db.log(f"Video {video_id} moved to stage {new_stage}", stage="pipeline")
    return True

def simulate_render(video_id):
    """Mocks a render process."""
    update_stage(video_id, "rendering")
    # In a real scenario, this would trigger a background task
    return True
