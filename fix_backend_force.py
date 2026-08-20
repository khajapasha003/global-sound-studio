import sys
sys.path.append('toto')
from app import server, auth
import os

with open('toto/app/server.py', 'r') as f:
    content = f.read()

# We'll insert our public endpoint at the very beginning of the route definitions
# to ensure it's not shadowed by any middleware or weird dependency injection issues.
marker = 'app = FastAPI('
idx = content.find(marker)
if idx != -1:
    # Find the end of the line
    end_line = content.find('\n', idx)
    insertion = """
@app.get("/api/videos")
def get_videos_public():
    import sqlite3
    try:
        conn = sqlite3.connect("toto/totomimi.db")
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        rows = cursor.execute("SELECT * FROM videos").fetchall()
        data = [dict(r) for r in rows]
        conn.close()
        return data
    except Exception as e:
        return {"error": str(e)}
"""
    content = content[:end_line+1] + insertion + content[end_line+1:]

with open('toto/app/server.py', 'w') as f:
    f.write(content)
print("Forced public /api/videos at startup")
