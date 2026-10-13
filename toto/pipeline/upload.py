"""
pipeline/upload.py
──────────────────
Step 9: Upload a video to YouTube and schedule it.

Uses the YouTube Data API v3 via OAuth2 (client_secret.json + token.json).
On first run the browser will open to authorise the channel.
Subsequent runs use the cached token.json (auto-refreshed).

Public interface:
  upload(video_path, title, description, tags, publish_at, thumb_path, playlist_id)
"""
import sys, json
from pathlib import Path
import datetime as dt

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

from config import (YT_CLIENT_SECRET, YT_TOKEN, UPLOAD_DEFAULTS, AI_DISCLOSURE,
                    LANGUAGES, lang as lang_cfg)

_SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
           "https://www.googleapis.com/auth/youtube",
           "https://www.googleapis.com/auth/yt-analytics.readonly"]


# ── OAuth helper ──────────────────────────────────────────────────────────

def token_path_for(lang: str | None) -> Path:
    """
    All localized uploads use one channel and one shared OAuth token. For an
    older install, reuse a legacy language token only when exactly one exists;
    multiple legacy tokens are ambiguous and must be replaced via the dashboard.
    """
    if lang is not None:
        lang_cfg(lang)
    if YT_TOKEN.exists():
        return YT_TOKEN
    legacy = [cfg["legacy_token"] for cfg in LANGUAGES.values()
              if cfg["legacy_token"].exists()]
    return legacy[0] if len(legacy) == 1 else YT_TOKEN


def _get_credentials(lang: str | None = None):
    """Load or refresh OAuth2 credentials for one channel."""
    token_path = token_path_for(lang)
    creds = None

    if token_path.exists():
        try:
            with token_path.open("r") as f:
                info = json.load(f)
                from google.oauth2.credentials import Credentials
                creds = Credentials.from_authorized_user_info(info, _SCOPES)
        except Exception as e:
            print(f"   Warning: could not load token from {token_path}: {e}")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not YT_CLIENT_SECRET.exists():
                sys.exit(
                    f"ERROR: {YT_CLIENT_SECRET} not found.\n"
                    "Download it from Google Cloud Console → APIs & Services → Credentials."
                )
            which = f" for the {lang_cfg(lang)['channel']} channel" if lang else ""
            print(f"   Opening browser to authorise{which}...")
            flow = InstalledAppFlow.from_client_secrets_file(
                str(YT_CLIENT_SECRET), _SCOPES)
            creds = flow.run_local_server(port=0)

        token_path.parent.mkdir(parents=True, exist_ok=True)
        with token_path.open("w") as f:
            f.write(creds.to_json())

    return creds


def _youtube_client(lang: str | None = None):
    return build("youtube", "v3", credentials=_get_credentials(lang))


def authorised_languages() -> list[str]:
    """Localized upload languages available on the one authorized channel."""
    return list(LANGUAGES) if token_path_for(None).exists() else []


# ── Upload helpers ────────────────────────────────────────────────────────

def _upload_video(yt, video_path: Path, title: str, description: str,
                  tags: list, publish_at: dt.datetime | None,
                  lang: str | None = None) -> str:
    """Insert the video and return the video_id."""
    # Only writable status fields: madeForKids is read-only on insert (the
    # writable one is selfDeclaredMadeForKids), and categoryId/language belong
    # in snippet. containsSyntheticMedia is YouTube's "Altered or synthetic
    # content" declaration (Data API, added 2024-10-30), set on every upload so
    # nobody has to remember it in Studio.
    status = {
        "selfDeclaredMadeForKids": UPLOAD_DEFAULTS["madeForKids"],
        "containsSyntheticMedia": AI_DISCLOSURE,
    }
    if publish_at:
        status["privacyStatus"] = "private"
        status["publishAt"] = publish_at.isoformat()
    else:
        status["privacyStatus"] = "public"

    body = {
        "snippet": {
            "title":       title[:100],
            "description": description,
            "tags":        tags,
            "categoryId":  UPLOAD_DEFAULTS["categoryId"],
            # Declare each localized video's language while publishing all
            # variants to the same channel.
            "defaultLanguage":      lang or UPLOAD_DEFAULTS["language"],
            "defaultAudioLanguage": lang or UPLOAD_DEFAULTS["language"],
        },
        "status": status,
    }

    media = MediaFileUpload(str(video_path),
                            mimetype="video/mp4",
                            resumable=True,
                            chunksize=10 * 1024 * 1024)

    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)

    print(f"   Uploading {video_path.name} ...")
    response = None
    while response is None:
        status_obj, response = req.next_chunk()
        if status_obj:
            pct = int(status_obj.progress() * 100)
            print(f"\r   Progress: {pct}%", end="", flush=True)
    print()
    return response["id"]


def _set_thumbnail(yt, video_id: str, thumb_path: Path):
    """Upload the custom thumbnail."""
    media = MediaFileUpload(str(thumb_path), mimetype="image/jpeg")
    yt.thumbnails().set(videoId=video_id, media_body=media).execute()
    print(f"   Thumbnail set for {video_id}")


def _add_to_playlist(yt, video_id: str, playlist_id: str):
    """Add the video to a playlist."""
    yt.playlistItems().insert(
        part="snippet",
        body={
            "snippet": {
                "playlistId": playlist_id,
                "resourceId": {
                    "kind":    "youtube#video",
                    "videoId": video_id,
                },
            }
        },
    ).execute()
    print(f"   Added to playlist {playlist_id}")


# ── Public interface ──────────────────────────────────────────────────────

def upload(video_path: Path,
           title: str,
           description: str,
           tags: list,
           publish_at: dt.datetime | None = None,
           thumb_path: Path | None = None,
           playlist_id: str | None = None,
           lang: str | None = None) -> str:
    """
    Full upload + scheduling workflow.
    `lang` selects which channel to upload to (te/en/ta/hi); None = legacy
    single-channel token.
    Returns the YouTube video_id.
    """
    yt = _youtube_client(lang)

    video_id = _upload_video(yt, Path(video_path), title, description,
                             tags, publish_at, lang)
    print(f"   ✓ Uploaded: https://youtu.be/{video_id}")

    if thumb_path and Path(thumb_path).exists():
        _set_thumbnail(yt, video_id, Path(thumb_path))

    if playlist_id:
        _add_to_playlist(yt, video_id, playlist_id)

    if publish_at:
        print(f"   Scheduled for {publish_at.strftime('%Y-%m-%d %H:%M IST')}")

    return video_id
