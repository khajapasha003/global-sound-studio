"""
Marketing & SEO Agent
---------------------
Responsible for automated social distribution, SEO metadata generation, and Multi-Language Audio (MLA) metadata orchestration.
"""
import os
import json
from app import db

def generate_seo_metadata(video_id):
    video = db.get_video(video_id)
    if not video: return None
    
    # Logic for generating JSON-LD Schema
    schema = {
        "@context": "https://schema.org",
        "@type": "VideoObject",
        "name": video['title'] or video.get('topic', 'Toto & Mimi Video'),
        "description": video['description'],
        "thumbnailUrl": video['thumb_path'],
        "uploadDate": video['published_at'] or db.now(),
        "contentUrl": f"https://totomimi.com/watch/{video['id']}",
        "embedUrl": f"https://www.youtube.com/embed/{video.get('youtube_id')}" if video.get('youtube_id') else "",
        "inLanguage": video.get('lang', 'en'),
        "interactionStatistic": {
            "@type": "InteractionCounter",
            "interactionType": "https://schema.org/WatchAction",
            "userInteractionCount": 0
        }
    }
    return schema

def get_mla_metadata(video_id):
    """Generates Multi-Language Audio metadata for YouTube."""
    video = db.get_video(video_id)
    if not video: return None
    
    # YouTube MLA strategy: One master video, multiple native audio tracks
    # We map internal language IDs to YouTube's BCP-47 tags
    lang_map = {
        "en": "en-US", "es": "es-419", "pt": "pt-BR", "hi": "hi-IN",
        "ar": "ar-SA", "id": "id-ID", "fr": "fr-FR", "de": "de-DE",
        "bn": "bn-BD", "te": "te-IN", "ta": "ta-IN"
    }
    
    current_lang = video.get('lang', 'en')
    available = [lang_map.get(current_lang, 'en-US')]
    
    # Check if this video has sibling MLA tracks in the same song
    song_id = video.get("song_id")
    if song_id:
        siblings = db.list_videos_for_song(song_id) if hasattr(db, "list_videos_for_song") else []
        for s in siblings:
            tag = lang_map.get(s.get("lang"))
            if tag and tag not in available:
                available.append(tag)
    
    if len(available) <= 1:
        # Default top global audio tracks if single-rendered
        available = [lang_map.get(l, l) for l in ["en", "es", "pt", "hi"]]

    return {
        "video_id": video.get('youtube_id'),
        "default_audio_language": lang_map.get(current_lang, 'en-US'),
        "available_tracks": available,
        "strategy": "multi_language_audio_tracks"
    }

def generate_social_post(video_id, platform="instagram"):
    video = db.get_video(video_id)
    if not video: return None
    
    title = video['title'] or video.get('topic', 'New Video')
    lang = video.get('lang', 'en')
    
    captions = {
        "instagram": (
            f"🌟 Brand New Song for Toddlers! 🌟\n\n"
            f"Sing and dance along to '{title}' with Toto & Mimi! 🐱🐰✨\n\n"
            f"🎶 Fun preschool learning with catchy beats and colorful animation.\n"
            f"👉 Watch full episode on YouTube: totomimi.com/watch/{video['id']}\n\n"
            f"#TotoAndMimi #KidsSongs #NurseryRhymes #PreschoolLearning #ToddlerMusic #CartoonForKids"
        ),
        "tiktok": f"Wait for the bounce! 🐱🐰💃 '{title}' is out now on YouTube! #KidsMusic #NurseryRhyme #TotoAndMimi #ToddlersOfTikTok #ForYouKids",
        "facebook": (
            f"Parents! 🌈 Our newest animated learning song '{title}' is now streaming on YouTube.\n\n"
            f"Help your little ones learn through joyous music and lovable characters Toto & Mimi! 🎶\n\n"
            f"Watch the full 1080p song here: https://totomimi.com/watch/{video['id']}"
        )
    }
    
    return {
        "caption": captions.get(platform, captions["instagram"]),
        "segments": [
            {"start": 0, "end": 15, "type": "intro_hook"},
            {"start": 30, "end": 45, "type": "chorus_viral"},
            {"start": 60, "end": 75, "type": "dance_break"}
        ]
    }

def trigger_social_distribution(video_id):
    """Hooked into the 'published' stage. Coordinates all post-launch marketing."""
    print(f"Triggering social distribution agent for video {video_id}...")
    
    # 1. Generate SEO Metadata
    seo = generate_seo_metadata(video_id)
    
    # 2. Prepare MLA metadata for YouTube
    mla = get_mla_metadata(video_id)
    
    # 3. Prepare Viral Segments & Captions
    ig_post = generate_social_post(video_id, "instagram")
    tt_post = generate_social_post(video_id, "tiktok")
    
    with db.connect() as conn:
        conn.execute("INSERT INTO events (ts, level, stage, message) VALUES (?,?,?,?)", 
                     (db.now(), "info", "marketing", f"Production distribution active for video {video_id} (MLA + SEO + Social)"))
        
        # Log to agent_tasks for record keeping
        conn.execute("INSERT INTO agent_tasks (agent_name, task_type, status, result, created_at, updated_at, agent_reasoning) VALUES (?,?,?,?,?,?,?)",
                     ("marketing", "social_distribution", "completed", json.dumps({"video_id": video_id}), db.now(), db.now(), "Post-launch distribution sequence initialized."))
        
        # PHASE 7: Queue viral clipping task
        conn.execute("INSERT INTO agent_tasks (agent_name, task_type, status, result, created_at, updated_at, agent_reasoning) VALUES (?,?,?,?,?,?,?)",
                     ("marketing", "clip_viral_segments", "pending", json.dumps({"video_id": video_id}), db.now(), db.now(), "Queued auto-clipping for Reels/Shorts extraction."))
    
    return {"seo": seo, "mla": mla, "social": {"ig": ig_post, "tiktok": tt_post}}


