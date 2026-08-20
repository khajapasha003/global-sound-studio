import sys
sys.path.append('toto')
from app import db

with db.connect() as cx:
    # Ensure stages match the frontend's stageLabels keys exactly
    # Frontend keys: planned, images_done, clips_done, awaiting_approval, scheduled, published
    cx.execute("UPDATE videos SET stage = 'awaiting_approval' WHERE id = 1")
    cx.execute("UPDATE videos SET stage = 'planned' WHERE id IN (2, 3)")
    
    # Ensure song_id matches songs table
    cx.execute("UPDATE videos SET song_id = 1 WHERE id = 1")
    cx.execute("UPDATE videos SET song_id = 2 WHERE id = 2")
    cx.execute("UPDATE videos SET song_id = 3 WHERE id = 3")
    
    print("Database stages and relations updated")
