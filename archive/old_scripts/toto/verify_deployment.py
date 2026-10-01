import os
import sys
from pathlib import Path

# Add the parent directory to sys.path so we can import app
sys.path.append(str(Path(__file__).parent))

def check_env():
    print("--- Checking Environment for Deployment ---")
    required = [
        "VITE_SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
        "ANTHROPIC_API_KEY",
        "LEONARDO_API_KEY",
        "KLING_ACCESS_KEY",
        "KLING_SECRET_KEY",
        "TELEGRAM_BOT_TOKEN",
        "TELEGRAM_CHAT_ID"
    ]
    missing = []
    placeholders = []
    for r in required:
        val = os.environ.get(r)
        if not val:
            missing.append(r)
        elif val.strip().endswith("...") or "PLACEHOLDER" in val.upper():
            placeholders.append(r)

    if missing:
        print(f"❌ Missing environment variables: {', '.join(missing)}")
    if placeholders:
        print(f"⚠️  Placeholder environment variables detected: {', '.join(placeholders)}")
    
    if not missing and not placeholders:
        print("✅ All required environment variables are set correctly.")
    
    # Check for client_secret.json (needed for YouTube)
    yt_secret = Path("toto/client_secret.json")
    if not yt_secret.exists():
        print("❌ Warning: toto/client_secret.json is missing. YouTube uploads will fail.")
    else:
        print("✅ toto/client_secret.json found.")
        # Check if it's a valid JSON
        try:
            import json
            with yt_secret.open() as f:
                json.load(f)
            print("✅ toto/client_secret.json is valid JSON.")
        except Exception:
            print("❌ toto/client_secret.json is NOT a valid JSON.")


if __name__ == "__main__":
    check_env()
