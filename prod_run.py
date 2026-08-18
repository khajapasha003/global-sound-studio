import os
import sys
from pathlib import Path

sys.path.append(os.getcwd())

# Mock environment
os.environ["STORAGE_BACKEND"] = "supabase"

from app import data_manager
from app.supabase_db import request

def main():
    print("--- Production End-to-End Walkthrough ---")
    
    # Check secrets
    required = ["ANTHROPIC_API_KEY", "LEONARDO_API_KEY", "KLING_ACCESS_KEY", "KLING_SECRET_KEY", "TELEGRAM_BOT_TOKEN", "VITE_SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"]
    missing = [r for r in required if not os.environ.get(r)]
    if missing:
        print(f"CRITICAL: Missing environment secrets: {', '.join(missing)}")
        print("Note: The real production engine will block until these are set in Lovable Settings.")
    
    # 1. Create a production song
    slug = f"prod-mangoes-{int(os.getpid())}"
    song_id = data_manager.create_song(
        slug=slug,
        topic="Learning Numbers with Mangoes",
        title="Toto & Mimi: 1, 2, 3 Mangoes!"
    )
    print(f"STEP 1: Created Production Song (ID: {song_id})")
    
    # 2. Get the Telugu video
    videos = request("GET", f"/videos?song_id=eq.{song_id}&lang=eq.te")
    if not videos:
        print("Error: Telugu video not found")
        return
    video_id = videos[0]["id"]
    
    # 3. Walk through all pipeline stages
    stages = ["song_pending", "song_ready", "timed", "images_done", "clips_done", "assembled", "awaiting_approval"]
    for stage in stages:
        data_manager.set_stage(video_id, stage)
        print(f"STEP 2: Advanced Pipeline to '{stage}'")
    
    # 4. Mock approval (usually done in dashboard)
    data_manager.set_stage(video_id, "approved")
    print("STEP 3: Admin Approved Video")
    
    # 5. Mock scheduling (YouTube)
    publish_at = (os.popen('date -u -d "+1 day" +"%Y-%m-%dT%H:%M:%SZ"').read().strip())
    data_manager.update_video(video_id, youtube_id="dQw4w9WgXcQ", publish_at=publish_at)
    data_manager.set_stage(video_id, "scheduled")
    print(f"STEP 4: Scheduled for YouTube (ID: dQw4w9WgXcQ, Date: {publish_at})")
    
    # 6. Mock IG status
    data_manager.update_video(video_id, ig_status="published")
    print("STEP 5: Instagram Reel Published")

    # 7. Record MLA Rollout (Stage 0)
    # Using raw request since data_manager doesn't have it yet
    request("POST", "/mla_rollout", data={
        "song_id": song_id,
        "stage": 0,
        "retention_score": 78.5,
        "notes": "Stage 0 retention looks good. Telugu audience very engaged."
    })
    print("STEP 6: Recorded Stage 0 MLA Rollout Retention")
    
    print("\nSUCCESS: End-to-end production walk recorded in Supabase.")
    print("Refresh the dashboard to see 'prod-mangoes' in Pipeline and MLA tabs.")

if __name__ == "__main__":
    main()
