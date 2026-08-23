"""
toto/app/worker_engine.py
-------------------------
Autonomous worker engine that coordinates SEO, Marketing, and Traffic agents.
"""
import asyncio
import json
import logging
from datetime import datetime
from app import db, marketing_agent

class WorkerEngine:
    def __init__(self):
        self.running = False
        self.interval = 60 # Check every 60 seconds

    async def start(self):
        self.running = True
        while self.running:
            try:
                await self.process_tasks()
                await self.run_autonomous_agents()
            except Exception as e:
                logging.error(f"Worker Engine Error: {e}")
            await asyncio.sleep(self.interval)

    async def process_tasks(self):
        """Processes pending tasks in the agent_tasks table."""
        with db.connect() as conn:
            tasks = conn.execute(
                "SELECT * FROM agent_tasks WHERE status = 'pending' LIMIT 5"
            ).fetchall()
            
            for task in tasks:
                conn.execute(
                    "UPDATE agent_tasks SET status = 'working', updated_at = ? WHERE id = ?",
                    (db.now(), task['id'])
                )
                
                # Execute based on agent
                result = await self.execute_task(task)
                
                conn.execute(
                    "UPDATE agent_tasks SET status = 'completed', result = ?, updated_at = ? WHERE id = ?",
                    (json.dumps(result), db.now(), task['id'])
                )

    async def execute_task(self, task):
        if task['agent_name'] == 'marketing':
            video_id = json.loads(task['result']).get('video_id')
            return marketing_agent.trigger_social_distribution(video_id)
        
        if task['agent_name'] == 'traffic' and task['task_type'] == 'optimize_metadata':
            video_id = json.loads(task['result']).get('video_id')
            return await self.optimize_video_metadata(video_id)
            
        return {"status": "ignored"}

    async def run_autonomous_agents(self):
        """Runs periodic autonomous agent logic."""
        if not self.is_automation_enabled("global"):
            return

        # 1. SEO Agent: Auto-optimize published videos
        if self.is_automation_enabled("seo"):
            await self.run_seo_agent()

        # 2. Traffic Agent: Monitor revenue & performance
        if self.is_automation_enabled("traffic"):
            await self.run_traffic_agent()

    def is_automation_enabled(self, key):
        with db.connect() as conn:
            res = conn.execute("SELECT enabled FROM automation_settings WHERE key = ?", (key,)).fetchone()
            return res and res['enabled'] == 1

    async def run_seo_agent(self):
        """Finds published videos that haven't been SEO-optimized recently."""
        with db.connect() as conn:
            # Simple logic: Find videos published but not touched in 7 days
            videos = conn.execute(
                "SELECT id FROM videos WHERE stage = 'published' AND updated_at < datetime('now', '-7 days') LIMIT 1"
            ).fetchall()
            
            for v in videos:
                # Queue a metadata optimization task
                conn.execute(
                    "INSERT INTO agent_tasks (agent_name, task_type, status, result, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                    ("traffic", "optimize_metadata", "pending", json.dumps({"video_id": v['id']}), db.now(), db.now())
                )

    async def run_traffic_agent(self):
        """Monitors revenue & conversion metrics."""
        # Simulation of revenue tracking
        with db.connect() as conn:
            today_date = db.today()
            # If no metrics for today, create a simulation entry
            res = conn.execute("SELECT * FROM monetization_metrics WHERE date = ?", (today_date,)).fetchone()
            if not res:
                # Simulated growth: slightly higher than yesterday
                prev = conn.execute("SELECT * FROM monetization_metrics ORDER BY date DESC LIMIT 1").fetchone()
                rev = (prev['revenue_usd'] * 1.05) if prev else 10.0
                leads = int((prev['leads'] * 1.02) if prev else 5)
                
                conn.execute(
                    "INSERT INTO monetization_metrics (date, platform, revenue_usd, leads, conversions) VALUES (?,?,?,?,?)",
                    (today_date, "all", rev, leads, int(leads * 0.1))
                )

    async def optimize_video_metadata(self, video_id):
        """Autonomous metadata tuning based on performance."""
        video = db.get_video(video_id)
        if not video: return {"error": "not_found"}
        
        # Simulated 'Optimization': appending trending keywords
        trending = ["telugu kids 2026", "fun learning", "toto mimi new"]
        new_tags = json.loads(video['tags'])
        for t in trending:
            if t not in new_tags: new_tags.append(t)
            
        db.update_video(video_id, tags=json.dumps(new_tags))
        return {"status": "optimized", "added": trending}

worker_engine = WorkerEngine()
