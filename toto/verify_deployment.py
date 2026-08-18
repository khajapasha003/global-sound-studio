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
    missing = [r for r in required if not os.environ.get(r)]
    if missing:
        print(f"Missing environment variables: {', '.join(missing)}")
    else:
        print("All required environment variables are set.")
    
    # Check for client_secret.json (needed for YouTube)
    if not Path("toto/client_secret.json").exists():
        print("Warning: toto/client_secret.json is missing. YouTube uploads will fail.")
    else:
        print("toto/client_secret.json found.")

if __name__ == "__main__":
    check_env()
