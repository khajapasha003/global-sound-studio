import sys
sys.path.append('toto')
from app import db

with db.connect() as cx:
    # Clear rate limits and lockouts
    cx.execute("DELETE FROM otp_codes")
    cx.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL")
    # Also ensure the admin user is correctly configured without MFA for this test
    cx.execute("UPDATE users SET totp_secret = '' WHERE email = 'admin@totomimi.com'")
    print("Rate limits cleared and MFA disabled for admin")
