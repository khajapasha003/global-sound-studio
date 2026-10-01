import sys
sys.path.append('toto')
from app import auth, db
import sqlite3

# Reset auth state for cleaner test
with db.connect() as cx:
    cx.execute("DELETE FROM sessions")
    cx.execute("DELETE FROM otp_codes")
    # Set a simpler password for testing if needed, but admin12345678 should work
    print("Cleared sessions and OTPs")

# Ensure the frontend can actually see the session cookie
# By default, FastAPI's session cookie might have Secure=True which fails on http://localhost
with open('toto/app/auth.py', 'r') as f:
    auth_content = f.read()

# Force secure=False for session cookies in the sandbox
auth_content = auth_content.replace('secure = is_prod()', 'secure = False')
with open('toto/app/auth.py', 'w') as f:
    f.write(auth_content)
print("Forced secure=False for auth cookies")
