import asyncio
import os
import sys
import json
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from toto.app import auth, db

async def run_e2e_suite():
    print("🚀 Starting Automated E2E Security Test Suite...")
    db_path = "/tmp/toto_test.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    # Initialize
    auth.init(db_path)
    email = "test@totomimi.com"
    pwd = "securepassword123"
    
    print("\n1. Testing User Creation & Login Flow...")
    uid = auth.create_user(email, pwd, path=db_path)
    print(f"✅ User created: {email} (id {uid})")
    
    try:
        # Initial login attempt triggers OTP
        try:
            auth.login(email, pwd, path=db_path)
        except auth.LoginError as e:
            if e.code == "otp_required":
                print("✅ OTP requirement triggered as expected")
                otp = auth.send_otp(email, path=db_path)
                user, token, csrf, exp = auth.login(email, pwd, otp_code=otp, path=db_path)
                print("✅ Login with OTP successful")
            else:
                raise e
    except Exception as e:
        print(f"❌ Login flow failed: {e}")
        return

    
    print("\n2. Testing OTP Reset & Login...")
    otp = auth.send_otp(email, path=db_path)
    print(f"✅ OTP generated: {otp}")
    
    valid = auth.verify_otp(email, otp, delete=True, path=db_path)
    print(f"✅ OTP verification result: {valid}")
    
    print("\n3. Testing Lockout & Backoff...")
    for i in range(5):
        try:
            auth.login(email, "wrongpassword", path=db_path)
        except auth.LoginError:
            pass
    
    try:
        auth.login(email, pwd, path=db_path)
        print("❌ Lockout failed to trigger after 5 attempts")
    except auth.LoginError as e:
        print(f"✅ Lockout triggered: {e.code} ({e.message})")

    print("\n4. Testing Session Revocation...")
    token1, csrf1, exp1 = auth.create_session(uid, path=db_path)
    token2, csrf2, exp2 = auth.create_session(uid, path=db_path)
    
    sessions = auth.list_sessions(uid, path=db_path)
    print(f"✅ Initial active sessions: {len([s for s in sessions if not s['revoked_at']])}")
    
    auth.revoke_all_sessions(uid, path=db_path)
    sessions = auth.list_sessions(uid, path=db_path)
    print(f"✅ Sessions after global revocation: {len([s for s in sessions if not s['revoked_at']])}")

    print("\n5. Testing Log Integrity...")
    logs = auth.get_auth_logs(path=db_path)
    print(f"✅ Logs generated: {len(logs)}")
    
    tampered = auth.verify_log_integrity(path=db_path)
    if not tampered:
        print("✅ Log integrity verified (none tampered)")
    else:
        print(f"❌ Tampering detected in IDs: {tampered}")

    print("\n✨ E2E Security Test Suite Complete!")

if __name__ == "__main__":
    asyncio.run(run_e2e_suite())
