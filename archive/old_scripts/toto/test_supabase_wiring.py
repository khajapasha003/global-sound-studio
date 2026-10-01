import os
import sys
from pathlib import Path

# Add the parent directory to sys.path so we can import app
sys.path.append(str(Path(__file__).parent))

os.environ["STORAGE_BACKEND"] = "supabase"

from app import data_manager
from app.supabase_db import request

def run_test():
    print("--- Testing Supabase Wiring ---")
    try:
        url = os.environ.get("VITE_SUPABASE_URL")
        key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        
        if not url:
            print("Error: VITE_SUPABASE_URL not found in environment")
            return
        if not key:
            print("Error: SUPABASE_SERVICE_ROLE_KEY not found in environment")
            return

        slug = f"test-mangoes-{int(os.getpid())}"
        song_id = data_manager.create_song(
            slug=slug,
            topic="Counting Mangoes",
            title="Counting Mangoes with Toto"
        )
        print(f"Successfully created song with ID: {song_id}")
        
        # In the Supabase version, create_song returns song_id.
        # But we need video_id for set_stage.
        # Let's find one of the videos created for this song.
        videos = request("GET", f"/videos?song_id=eq.{song_id}&limit=1")
        if not videos:
            print("Error: No videos found for created song")
            return
            
        video_id = videos[0]["id"]
        print(f"Found video ID: {video_id}")

        # Walk stages
        data_manager.set_stage(video_id, "song_pending")
        print("Updated stage to song_pending")
        
        data_manager.set_stage(video_id, "song_ready")
        print("Updated stage to song_ready")
        
        data_manager.log("Test stage walk complete", level="info", song_id=song_id)
        print("Test log recorded")
        
        print("--- Wiring Test Passed ---")
    except Exception as e:
        print(f"--- Wiring Test Failed ---")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_test()
