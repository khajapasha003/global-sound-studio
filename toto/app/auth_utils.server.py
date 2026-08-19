import pyotp
import hashlib
import hmac
import os
from . import db

# Secret key for signing logs - in real prod, store in environment
LOG_SIGNING_SECRET = os.getenv("AUTH_LOG_SECRET", "super-secret-integrity-key-3000")

def generate_totp_secret():
    return pyotp.random_base32()

def verify_totp(secret, code):
    totp = pyotp.TOTP(secret)
    return totp.verify(code)

def sign_log(entry_dict):
    """Generates a signature for a log entry to prevent tampering."""
    # Canonicalize the data
    payload = f"{entry_dict.get('ts')}|{entry_dict.get('email')}|{entry_dict.get('event')}|{entry_dict.get('ip')}|{entry_dict.get('reason')}"
    return hmac.new(
        LOG_SIGNING_SECRET.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()

def verify_log_integrity(log_entry):
    """Returns True if the log signature matches the content."""
    stored_sig = log_entry.get("sig")
    if not stored_sig:
        return False
    expected_sig = sign_log(log_entry)
    return hmac.compare_digest(stored_sig, expected_sig)

# Existing functions (scrypt login, etc.) would remain below
