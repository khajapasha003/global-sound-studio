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
                    LANGUAGES, ALL_LANGUAGES, lang as lang_cfg)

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
    legacy = [cfg["legacy_token"] for cfg in ALL_LANGUAGES.values()
              if cfg.get("legacy_token") and cfg["legacy_token"].exists()]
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
    return list(ALL_LANGUAGES) if token_path_for(None).exists() else []


# ── Auto-Playlist Manager ──────────────────────────────────────────────────

PLAYLIST_CATEGORIES = {
    "colors": {
        "title": "🎨 Toto & Mimi - Colors & Shapes Songs for Kids",
        "description": "Fun learning songs about colors, shapes, and rainbow magic for toddlers and preschoolers with Toto & Mimi!",
        "keywords": ["color", "colour", "shape", "red", "blue", "green", "yellow", "pink", "circle", "square", "triangle", "rainbow"],
    },
    "numbers": {
        "title": "🔢 Toto & Mimi - 123 Counting Songs for Toddlers",
        "description": "Learn numbers and counting 1 to 10 with catchy rhymes and playful characters!",
        "keywords": ["number", "counting", "count", "123", "one two", "math", "ten", "five"],
    },
    "vehicles": {
        "title": "🚗 Toto & Mimi - Wheels, Cars & Trains Rhymes",
        "description": "Beep beep! Joyful rhymes about cars, buses, trains, trucks, and planes for kids!",
        "keywords": ["wheel", "bus", "car", "train", "truck", "plane", "boat", "vehicle", "drive", "tractor"],
    },
    "animals": {
        "title": "🦁 Toto & Mimi - Animal Songs for Children",
        "description": "Roar and meow! Discover domestic and wild animals with Toto & Mimi nursery rhymes!",
        "keywords": ["animal", "cat", "dog", "lion", "elephant", "monkey", "duck", "cow", "farm", "jungle", "zoo", "bird", "fish"],
    },
    "habits": {
        "title": "⭐ Toto & Mimi - Good Habits & Healthy Routines",
        "description": "Morning routines, brushing teeth, washing hands, saying please, and bedtime habits made fun!",
        "keywords": ["habit", "brush", "teeth", "wash", "hand", "bath", "clean", "morning", "eat", "vegetable", "please", "thank you", "bedtime", "sleep"],
    },
    "learning": {
        "title": "🌈 Toto & Mimi - Nursery Rhymes & Preschool Learning",
        "description": "The best nursery rhymes, educational songs, and gentle fun for little ones worldwide!",
        "keywords": [],
    },
}


def detect_category(title: str, description: str, tags: list) -> str:
    """Identify the educational theme of the video."""
    text = (title + " " + description + " " + " ".join(tags)).lower()
    for cat, info in PLAYLIST_CATEGORIES.items():
        if cat == "learning":
            continue
        if any(kw in text for kw in info["keywords"]):
            return cat
    return "learning"


def get_or_create_playlist(yt, title: str, description: str, tags: list) -> str | None:
    """Find existing or create a new playlist for the video's theme, cached in SQLite."""
    cat = detect_category(title, description, tags)
    target_info = PLAYLIST_CATEGORIES[cat]
    target_title = target_info["title"]

    from app import db
    cached_id = db.get_config(f"yt_playlist_{cat}")
    if cached_id:
        return cached_id

    try:
        resp = yt.playlists().list(part="snippet", mine=True, maxResults=50).execute()
        for item in resp.get("items", []):
            if item.get("snippet", {}).get("title") == target_title:
                pid = item["id"]
                db.set_config(f"yt_playlist_{cat}", pid)
                return pid

        created = yt.playlists().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": target_title,
                    "description": target_info["description"],
                    "defaultLanguage": "en",
                },
                "status": {"privacyStatus": "public"}
            }
        ).execute()
        pid = created["id"]
        db.set_config(f"yt_playlist_{cat}", pid)
        print(f"   [OK] Created new playlist: {target_title} ({pid})")
        return pid
    except Exception as e:
        print(f"   Warning: auto-playlist lookup/create failed: {e}")
        return None


# ── Upload helpers ────────────────────────────────────────────────────────

def _upload_video(yt, video_path: Path, title: str, description: str,
                  tags: list, publish_at: dt.datetime | None,
                  lang: str | None = None,
                  localizations: dict | None = None) -> str:
    """Insert the video and return the video_id."""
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
            "defaultLanguage":      lang or UPLOAD_DEFAULTS["language"],
            "defaultAudioLanguage": lang or UPLOAD_DEFAULTS["language"],
        },
        "status": status,
    }
    part = "snippet,status"
    if localizations:
        body["localizations"] = localizations
        part = "snippet,status,localizations"

    media = MediaFileUpload(str(video_path),
                            mimetype="video/mp4",
                            resumable=True,
                            chunksize=10 * 1024 * 1024)

    req = yt.videos().insert(part=part, body=body, media_body=media)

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
           lang: str | None = None,
           localizations: dict | None = None) -> str:
    """
    Full upload + scheduling workflow.
    `lang` selects which channel to upload to; None = default shared token.
    Returns the YouTube video_id.
    """
    yt = _youtube_client(lang)

    video_id = _upload_video(yt, Path(video_path), title, description,
                             tags, publish_at, lang, localizations=localizations)
    print(f"   [OK] Uploaded: https://youtu.be/{video_id}")

    if thumb_path and Path(thumb_path).exists():
        _set_thumbnail(yt, video_id, Path(thumb_path))

    # Auto-categorize full songs into curated binge playlists (Shorts stay out of long-form playlists)
    if not playlist_id and "shorts" not in tags:
        playlist_id = get_or_create_playlist(yt, title, description, tags)

    if playlist_id:
        try:
            _add_to_playlist(yt, video_id, playlist_id)
        except Exception as e:
            print(f"   Warning: could not add to playlist {playlist_id}: {e}")

    if publish_at:
        print(f"   Scheduled for {publish_at.strftime('%Y-%m-%d %H:%M IST')}")

    return video_id
