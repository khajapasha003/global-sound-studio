import os
import sys
from pathlib import Path
import datetime as dt

# Add the parent directory to sys.path so we can import app
sys.path.append(str(Path(__file__).parent))

os.environ["STORAGE_BACKEND"] = "supabase"
# Note: VITE_SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be in env

from app import data_manager
from app.supabase_db import request

def run_production():
    print("--- Starting Production Rollout Walk ---")
    
    # 1. Create a real song
    slug = f"prod-song-{dt.datetime.now().strftime('%Y%m%d-%H%M')}"
    song_id = data_manager.create_song(
        slug=slug,
        topic="Learning Colors with Mimi",
        title="The Color Song"
    )
    print(f"Song created: {slug} (ID: {song_id})")
    
    # Get a video ID
    videos = request("GET", f"/videos?song_id=eq.{song_id}&limit=1")
    video_id = videos[0]["id"]
    lang = videos[0]["lang"]
    
    # 2. Walk stages to Scheduled
    stages = ["song_pending", "song_ready", "timed", "images_done", "clips_done", "assembled", "awaiting_approval", "approved"]
    for stage in stages:
        data_manager.set_stage(video_id, stage)
        print(f"Video {video_id} moved to: {stage}")
        
    # Schedule it
    publish_at = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).isoformat()
    data_manager.update_video(video_id, publish_at=publish_at)
    data_manager.set_stage(video_id, "scheduled")
    print(f"Video {video_id} scheduled for {publish_at}")
    
    # 3. Simulate IG post
    data_manager.update_video(video_id, ig_status="posted")
    request("POST", "/ig_posts", data={
        "video_id": video_id,
        "permalink": "https://instagram.com/p/test",
        "status": "posted",
        "posted_at": dt.datetime.now(dt.timezone.utc).isoformat()
    })
    print("Instagram post recorded.")
    
    # 4. Sync stats (simulated)
    data_manager.record_channel_stats(lang, 1250, 45000, 15)
    data_manager.record_video_stats(video_id, 500, 45, 12)
    print("Stats recorded.")
    
    # 5. MLA Rollout Stage 0
    request("POST", "/mla_rollout", data={
        "song_id": song_id,
        "stage": 0,
        "retention_score": 0.85,
        "notes": "Excellent Stage 0 retention. Ready for Stage 1."
    })
    print("MLA Rollout Stage 0 recorded.")

if __name__ == "__main__":
    run_production()
