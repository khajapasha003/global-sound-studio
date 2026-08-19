import os
from . import db
from . import supabase_db

STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "sqlite")

def get_backend():
    if STORAGE_BACKEND == "supabase":
        return supabase_db
    return db

def create_song(slug: str, topic: str, title: str = "", langs: list = None):
    return get_backend().create_song(slug, topic, title, langs)

def set_stage(video_id: str, stage: str, error: str = ""):
    return get_backend().set_stage(video_id, stage, error)

def update_video(video_id: str, **fields):
    return get_backend().update_video(video_id, **fields)

def record_video_stats(video_id: str, views: int, likes: int = 0, comments: int = 0, day: str = None):
    return get_backend().record_video_stats(video_id, views, likes, comments, day)

def record_channel_stats(lang: str, subscribers: int, total_views: int, video_count: int = 0, day: str = None):
    return get_backend().record_channel_stats(lang, subscribers, total_views, video_count, day)

def log(message: str, level: str = "info", stage: str = "", lang: str = "", song_id: str = None):
    return get_backend().log(message, level, stage, lang, song_id)

def list_videos(lang: str = None, stage: str = None):
    return get_backend().list_videos(lang=lang, stage=stage)

def now():
    return db.now()

def get_config(key: str, default: str = ""):
    return get_backend().get_config(key, default)

def set_config(key: str, value: str):
    return get_backend().set_config(key, value)


