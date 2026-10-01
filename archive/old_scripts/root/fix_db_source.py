import sys
sys.path.append('toto')
from app import db
import sqlite3

with db.connect() as cx:
    # Check if we have videos
    res = cx.execute("SELECT id, stage, thumb_path FROM videos").fetchall()
    print(f"Current SQLite videos: {res}")
    
    # If using Supabase as backend, the frontend fetch might be hitting that instead of FastAPI
    # But wait, src/routes/dashboard.tsx uses supabase client directly for videos!
    # "supabase.from('videos').select('*, songs(topic)')"
    # This means it's hitting Lovable Cloud, not the local SQLite!
