"""
toto/app/thumbnail_agent.py
-------------------------
Generates AI thumbnails and manages A/B testing cycles.
"""
import logging
import json
import os
from datetime import datetime
from app import db

class ThumbnailAgent:
    def __init__(self):
        self.ai_gateway_url = os.getenv("AI_GATEWAY_URL")
        self.ai_api_key = os.getenv("AI_API_KEY")

    async def generate_variants(self, video_id):
        """Generates 3 thumbnail variants (A/B/C testing)."""
        video = db.get_video(video_id)
        if not video:
            return {"error": "video_not_found"}

        logging.info(f"ThumbnailAgent: Generating A/B variants for video {video_id}...")
        
        # In production, this calls OpenAI DALL-E 3 or Flux via AI Gateway
        prompts = [
            f"Original 3D cartoon style, Toto the kitten playing with {video['topic']}, bright colors, high quality render",
            f"Close up of Mimi the bunny laughing with {video['topic']}, warm lighting, cinematic composition",
            f"Toto and Mimi together exploring {video['topic']}, vibrant educational theme, kids cartoon style"
        ]
        
        variants = []
        for i, prompt in enumerate(prompts):
            variant_label = chr(65 + i) # A, B, C
            # Mocking the generation and saving of a file
            mock_path = f"/mnt/assets/thumbnails/video_{video_id}_{variant_label}.jpg"
            
            with db.connect() as conn:
                conn.execute(
                    "INSERT INTO thumbnails (video_id, variant_name, image_path, prompt, created_at) VALUES (?,?,?,?,?)",
                    (video_id, variant_label, mock_path, prompt, db.now())
                )
            variants.append({"variant": variant_label, "path": mock_path})
            
        return {"status": "success", "variants": variants}

    async def run_ab_test_cycle(self):
        """Analyzes CTR for active thumbnails and picks a winner."""
        with db.connect() as conn:
            # Find videos with multiple thumbnails but no winner yet
            active_tests = conn.execute("""
                SELECT DISTINCT video_id FROM thumbnails 
                WHERE is_winner = 0 
                GROUP BY video_id 
                HAVING COUNT(*) > 1
            """).fetchall()
            
            for test in active_tests:
                video_id = test['video_id']
                # Simulate CTR updates from YouTube analytics
                variants = conn.execute("SELECT * FROM thumbnails WHERE video_id = ?", (video_id,)).fetchall()
                
                # Mock performance data
                best_variant = None
                max_ctr = -1
                
                for v in variants:
                    # Simulated data: Variant B usually wins in this mock
                    sim_ctr = 0.05 if v['variant_name'] == 'B' else 0.03
                    conn.execute("UPDATE thumbnails SET ctr = ?, impressions = 1000, clicks = ? WHERE id = ?", 
                               (sim_ctr, int(1000 * sim_ctr), v['id']))
                    
                    if sim_ctr > max_ctr:
                        max_ctr = sim_ctr
                        best_variant = v['id']
                
                # If we have enough "data" (simulation), pick a winner
                if best_variant:
                    conn.execute("UPDATE thumbnails SET is_winner = 1 WHERE id = ?", (best_variant,))
                    # Update the main video thumbnail
                    winner = conn.execute("SELECT image_path FROM thumbnails WHERE id = ?", (best_variant,)).fetchone()
                    db.update_video(video_id, thumb_path=winner['image_path'])
                    
                    logging.info(f"ThumbnailAgent: Variant {best_variant} won for video {video_id} with CTR {max_ctr}")

thumbnail_agent = ThumbnailAgent()
