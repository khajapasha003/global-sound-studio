"""
toto/scripts/youtube_authorise.py
─────────────────────────────────
Run this ON YOUR OWN PC (it opens a browser), not on the server.

  pip install google-auth-oauthlib
  python toto/scripts/youtube_authorise.py te client_secret.json

Sign in with the Google account that owns the Toto & Mimi Telugu channel and
allow access. It writes token_te.json next to this script's working folder.
Upload that file in the dashboard: YouTube & Sync -> Telugu -> Upload token.

The token file is a password for your channel: do not email it or commit it.
"""
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

# same scopes as pipeline/upload.py
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube",
          "https://www.googleapis.com/auth/yt-analytics.readonly"]


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in ("te", "en", "ta", "hi"):
        print(__doc__)
        return 1
    lang, secret = sys.argv[1], Path(sys.argv[2])
    if not secret.exists():
        print(f"{secret} not found. Download it from Google Cloud Console -> APIs & Services "
              "-> Credentials -> OAuth client (Desktop app).")
        return 1
    flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
    # offline + consent guarantees a refresh_token, which the server needs
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    out = Path(f"token_{lang}.json")
    out.write_text(creds.to_json())
    print(f"\nSaved {out.resolve()}\nUpload it in the dashboard: YouTube & Sync -> Upload token.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
