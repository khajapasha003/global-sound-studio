import os
import json
import csv
import io
from datetime import datetime
from pathlib import Path
from app import db, auth

def generate_mla_validation_report(job_id: int, format="csv"):
    job = db.get_job(job_id)
    if not job or not job.get("result"):
        return None
        
    result_data = json.loads(job["result"])
    validation_data = result_data.get("validation", [])
    
    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Track", "Language", "BPM", "BPM_Status", "Chorus_Drift_ms", "Drift_Status"])
        for track in validation_data:
            writer.writerow([
                track.get("name"),
                track.get("lang"),
                track.get("bpm"),
                "OK" if track.get("bpm_ok") else "MISMATCH",
                track.get("drift_ms"),
                "OK" if track.get("drift_ok") else "DRIFT_HIGH"
            ])
        return output.getvalue()
    return None

def trigger_mla_processing(user_id: int, song_id: int, tracks: list):
    """Mocks the start of a background MLA processing job."""
    job_id = db.create_job("mla_processing", message=f"Processing song {song_id}")
    
    # In a real system, this would be a background task via asyncio.create_task
    # or a task queue. For now, we'll simulate the starting state.
    db.update_job(job_id, status="running", progress=10)
    
    return job_id
