import sys
sys.path.append('toto')
from app import server, auth
import os

with open('toto/app/server.py', 'r') as f:
    content = f.read()

# Add /api/videos endpoint if missing, or update if it exists but is broken
new_endpoint = """
@app.get("/api/videos")
def get_videos():
    import sqlite3
    conn = sqlite3.connect("toto/totomimi.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    rows = cursor.execute('''
        SELECT v.*, s.topic as song_topic 
        FROM videos v
        LEFT JOIN songs s ON v.song_id = s.id
        ORDER BY v.updated_at DESC
    ''').fetchall()
    conn.close()
    return [dict(r) for r in rows]
"""

# If it exists, replace it. If not, append it.
if '@app.get("/api/videos")' in content:
    # Extremely aggressive replacement
    import re
    content = re.sub(r'@app\.get\("/api/videos"\)\ndef get_videos\(.*?\):.*?(?=@app|\Z)', new_endpoint, content, flags=re.DOTALL)
else:
    content += new_endpoint

with open('toto/app/server.py', 'w') as f:
    f.write(content)
print("Implemented public /api/videos with direct sqlite access")
