import os
import json
import datetime as dt
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional

# These will be read from environment variables
SUPABASE_URL = os.environ.get("VITE_SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

def get_headers():
    if not SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("SUPABASE_SERVICE_ROLE_KEY must be set")
    return {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }

def request(method: str, path: str, data: Any = None, extra_headers: Dict = None):
    if not SUPABASE_URL:
        raise RuntimeError("SUPABASE_URL must be set")
    
    url = f"{SUPABASE_URL}/rest/v1{path}"
    headers = get_headers()
    if extra_headers:
        headers.update(extra_headers)
    
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    
    try:
        with urllib.request.urlopen(req) as response:
            res_body = response.read().decode("utf-8")
            return json.loads(res_body) if res_body else []
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        print(f"HTTP Error {e.code}: {error_body}")
        raise

def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()

def today() -> str:
    return dt.date.today().isoformat()

def create_song(slug: str, topic: str, title: str = "", langs: List[str] = None) -> str:
    from .db import LANGUAGES
    langs = langs or list(LANGUAGES)
    
    # 1. Create song
    song_res = request("POST", "/songs", data={
        "slug": slug,
        "topic": topic,
        "title": title,
        "created_at": now()
    })
    song = song_res[0]
    song_id = song["id"]
    
    # 2. Create videos
    videos = []
    for lg in langs:
        videos.append({
            "song_id": song_id,
            "lang": lg,
            "stage": "planned",
            "title": title,
            "updated_at": now()
        })
    request("POST", "/videos", data=videos)
    
    # 3. Log event
    request("POST", "/events", data={
        "ts": now(),
        "level": "info",
        "stage": "planned",
        "song_id": song_id,
        "message": f"Created '{topic}' for {len(langs)} language(s)"
    })
    
    return song_id

def set_stage(video_id: str, stage: str, error: str = ""):
    from .db import STAGE_LABEL
    # Get video info for logging
    video = request("GET", f"/videos?id=eq.{video_id}&select=song_id,lang")[0]
    
    # Update stage
    request("PATCH", f"/videos?id=eq.{video_id}", data={
        "stage": stage,
        "error": error,
        "updated_at": now()
    })
    
    # Log event
    request("POST", "/events", data={
        "ts": now(),
        "level": "error" if stage == "failed" else "info",
        "stage": stage,
        "lang": video["lang"],
        "song_id": video["song_id"],
        "message": error or STAGE_LABEL.get(stage, stage)
    })

def update_video(video_id: str, **fields):
    if not fields:
        return
    fields["updated_at"] = now()
    request("PATCH", f"/videos?id=eq.{video_id}", data=fields)

def record_video_stats(video_id: str, views: int, likes: int = 0, comments: int = 0, day: str = None):
    day = day or today()
    request("POST", "/video_stats", data={
        "video_id": video_id,
        "day": day,
        "views": views,
        "likes": likes,
        "comments": comments
    }, extra_headers={"Prefer": "resolution=merge-duplicates,return=representation"})

def record_channel_stats(lang: str, subscribers: int, total_views: int, video_count: int = 0, day: str = None):
    day = day or today()
    request("POST", "/channel_stats", data={
        "lang": lang,
        "day": day,
        "subscribers": subscribers,
        "total_views": total_views,
        "video_count": video_count
    }, extra_headers={"Prefer": "resolution=merge-duplicates,return=representation"})

def log(message: str, level: str = "info", stage: str = "", lang: str = "", song_id: str = None):
    request("POST", "/events", data={
        "ts": now(),
        "level": level,
        "stage": stage,
        "lang": lang,
        "song_id": song_id,
        "message": message
    })

def list_videos(lang: str = None, stage: str = None):
    q = "/videos?select=*,songs(topic)"
    if lang:
        q += f"&lang=eq.{lang}"
    if stage:
        q += f"&stage=eq.{stage}"
    q += "&order=id.desc"
    return request("GET", q)

def list_songs():
    return request("GET", "/songs?order=id.desc")

