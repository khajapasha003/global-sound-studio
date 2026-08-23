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
            # Example: Trigger social distribution
            video_id = json.loads(task['result']).get('video_id')
            return marketing_agent.trigger_social_distribution(video_id)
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
        # Placeholder for SEO optimization logic
        pass

    async def run_traffic_agent(self):
        # Placeholder for Traffic/Revenue monitoring logic
        pass

worker_engine = WorkerEngine()
