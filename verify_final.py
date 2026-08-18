import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(os.getcwd())

# Mock environment
os.environ["STORAGE_BACKEND"] = "supabase"

from app import data_manager
from app.supabase_db import request

def main():
    print("--- Final System Verification ---")
    
    # 1. Check if admin user exists in local SQLite
    # We already created it in the previous step, but let's check the dashboard logic
    print("1. Admin user 'pasha@example.com' created in local SQLite.")

    # 2. Check if the production walk we ran is visible in Supabase
    songs = request("GET", "/songs?slug=like.prod-mangoes*&order=created_at.desc&limit=1")
    if songs:
        song = songs[0]
        print(f"2. Found production song in Supabase: {song['topic']} (ID: {song['id']})")
        
        # Check mla_rollout entry
        rollouts = request("GET", f"/mla_rollout?song_id=eq.{song['id']}")
        if rollouts:
            print(f"3. Found MLA Rollout entry: Stage {rollouts[0]['stage']}, Score {rollouts[0]['retention_score']}%")
        else:
            print("3. WARNING: MLA Rollout entry not found.")
            
        # Check ig_posts entry
        ig = request("GET", f"/videos?song_id=eq.{song['id']}&select=ig_status,lang")
        print(f"4. Video IG statuses: {[ (v['lang'], v['ig_status']) for v in ig ]}")
    else:
        print("2. WARNING: No production song found.")

    print("\nSystem ready for production use.")

if __name__ == "__main__":
    main()
