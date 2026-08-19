import datetime as dt
from app import db
from app import auth
from app import youtube_stats

async def check_rollout_stage(platform="youtube"):
    """
    Checks if Stage 0 (Magic Box) targets are met.
    If met, triggers Stage 1 (Multi-Language) activation.
    """
    # 1. Fetch current scores
    scores = youtube_stats.get_retention_scores() # Assuming this returns {vid_id: score}
    if not scores:
        return
    
    avg_retention = sum(scores.values()) / len(scores) if scores else 0
    target = 35.0
    
    current_stage = db.get_config("rollout_stage", "0")
    
    if current_stage == "0" and avg_retention >= target:
        db.set_config("rollout_stage", "1")
        db.log(f"Stage 1 Activated: Avg Retention {avg_retention:.1f}% met target {target}%", stage="system")
        
        # Trigger Alert
        auth.trigger_security_alert(
            event="STAGE_UPGRADE",
            details={
                "old_stage": 0,
                "new_stage": 1,
                "metric": "retention",
                "value": avg_retention
            }
        )
        print(f"🎉 Stage 1 Activated! Average Retention: {avg_retention:.1f}%")

def get_mla_validation_status(video_data):
    """Validates if a video is ready for MLA based on the current stage."""
    stage = db.get_config("rollout_stage", "0")
    if stage == "0":
        return {"status": "blocked", "reason": "Stage 0 (Magic Box) retention target not met."}
    
    # Placeholder for actual MLAValidator logic
    return {"status": "eligible", "reason": "Ready for multi-language upload."}
