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
    
    # YouTube MLA strategy: One video, multiple audio tracks
    # We map internal language IDs to YouTube's BCP-47 tags
    lang_map = {"te": "te", "en": "en-US", "hi": "hi", "ta": "ta"}
    
    return {
        "video_id": video.get('youtube_id'),
        "default_audio_language": lang_map.get(video.get('lang'), 'en-US'),
        "available_tracks": [lang_map.get(l) for l in ["en", "te", "hi", "ta"]],
        "strategy": "multi_language_audio_tracks"
    }

def generate_social_post(video_id, platform="instagram"):
    video = db.get_video(video_id)
    if not video: return None
    
    title = video['title'] or video.get('topic', 'New Video')
    
    captions = {
        "instagram": f"🌟 New Fun Learning! 🌟 \n\nSing along to '{title}' with Toto & Mimi! 🐱👶 \n\nPerfect for learning Telugu and English together. Link in bio! 🌈✨\n\n#TotoAndMimi #TeluguLearning #KidsSongs #BilingualKids",
        "tiktok": f"Wait for the dance! 🐱🕺 '{title}' is out now! #Telugu #KidsMusic #TotoMimi #LearningIsFun",
        "facebook": f"Parents! Our newest song '{title}' is live on YouTube. Watch now and help your little ones learn Telugu through catchy music! 🎶\n\nWatch here: https://totomimi.com/watch/{video['id']}"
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


