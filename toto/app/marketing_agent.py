"""
Marketing & SEO Agent
---------------------
Responsible for automated social distribution and SEO metadata generation.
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
        "name": video['title'],
        "description": video['description'],
        "thumbnailUrl": video['thumb_path'],
        "uploadDate": video['published_at'],
        "contentUrl": f"https://totomimi.com/watch/{video['id']}",
        "embedUrl": f"https://www.youtube.com/embed/{video.get('youtube_id')}" if video.get('youtube_id') else "",
        "interactionStatistic": {
            "@type": "InteractionCounter",
            "interactionType": "https://schema.org/WatchAction",
            "userInteractionCount": 0 # Would be populated from stats
        }
    }
    return schema

def generate_learning_material_schema(material_id):
    # Future: get from DB
    schema = {
        "@context": "https://schema.org",
        "@type": "CreativeWork",
        "name": "Telugu Alphabet Chart",
        "educationalUse": "Learning Material",
        "inLanguage": ["te", "en"],
        "learningResourceType": "Printable Worksheet"
    }
    return schema

def generate_social_post(video_id, platform="instagram"):
    video = db.get_video(video_id)
    if not video: return None
    
    title = video['title']
    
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
    # This will be hooked into the 'published' stage in sync_engine
    print(f"Triggering social distribution agent for video {video_id}...")
    
    # 1. Generate SEO Metadata
    seo = generate_seo_metadata(video_id)
    
    # 2. Prepare Viral Segments & Captions
    ig_post = generate_social_post(video_id, "instagram")
    tt_post = generate_social_post(video_id, "tiktok")
    
    # In a real scenario, this would post to the platform APIs
    # For now, we log the intent and payloads
    with db.connect() as conn:
        conn.execute("INSERT INTO events (ts, level, stage, message) VALUES (?,?,?,?)", 
                     (db.now(), "info", "marketing", f"Social posts prepared for video {video_id}"))
    
    return {"seo": seo, "social": {"ig": ig_post, "tiktok": tt_post}}
