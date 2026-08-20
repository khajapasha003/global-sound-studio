import sys
sys.path.append('toto')
from app import auth, db

auth.init()
with db.connect() as cx:
    # Ensure admin user exists and has correct password
    pw_hash = auth.hash_password('admin12345678')
    cx.execute("INSERT OR IGNORE INTO users (email, password_hash, role, created_at) VALUES ('admin@totomimi.com', ?, 'admin', '2026-08-20T00:00:00')", (pw_hash,))
    cx.execute("UPDATE users SET password_hash = ? WHERE email = ?", (pw_hash, 'admin@totomimi.com'))
    print("Admin user updated successfully")
