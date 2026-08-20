import sys
from pathlib import Path
sys.path.append('toto')
from app import server, db

# Add missing /api/videos endpoint if not present
with open('toto/app/server.py', 'r') as f:
    content = f.read()

if '@app.get("/api/videos")' not in content:
    new_code = """
@app.get("/api/videos")
def get_videos(user: dict = Depends(auth.require_user)):
    with db.connect() as cx:
        videos = cx.execute('''
            SELECT v.*, s.topic as song_topic 
            FROM videos v
            LEFT JOIN songs s ON v.song_id = s.id
            ORDER BY v.updated_at DESC
        ''').fetchall()
        return [dict(v) for v in videos]

@app.post("/api/videos/{video_id}/approve")
def approve_video(video_id: int, user: dict = Depends(auth.require_user)):
    with db.connect() as cx:
        cx.execute("UPDATE videos SET stage = 'approved', updated_at = ? WHERE id = ?", (db.now(), video_id))
    return {"ok": True}
"""
    with open('toto/app/server.py', 'a') as f:
        f.write(new_code)
    print("Added /api/videos endpoints to FastAPI server")
else:
    print("/api/videos already exists")
