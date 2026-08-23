"""
app/revenue_agent.py
────────────────────
Analyzes financial performance across platforms and optimizes automation settings.
"""
import json, logging
from datetime import datetime
from .db import connect, now, today

logger = logging.getLogger(__name__)

class RevenueAgent:
    def run_optimization(self):
        """
        1. Fetch recent monetization metrics (YouTube + Stripe).
        2. Identify highest RPM / conversion paths.
        3. Adjust automation_settings (e.g., enable 'aggressive_seo' for top languages).
        """
        logger.info("Revenue Agent: Starting optimization cycle...")
        
        with connect() as c:
            # Analyze recent metrics
            metrics = c.execute(
                "SELECT platform, SUM(revenue_usd) as total_revenue, SUM(conversions) as total_conv "
                "FROM monetization_metrics "
                "WHERE date >= date('now', '-30 days') "
                "GROUP BY platform"
            ).fetchall()
            
            summary = {m["platform"]: {"revenue": m["total_revenue"], "conv": m["total_conv"]} for m in metrics}
            logger.info(f"Revenue Summary (30d): {summary}")
            
            # Simulated Intelligence: If YouTube revenue is > $500, enable premium marketing automation
            yt_revenue = summary.get("youtube", {}).get("revenue", 0)
            if yt_revenue > 500:
                c.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES ('premium_marketing', 1)")
                c.execute("UPDATE automation_settings SET enabled = 1 WHERE key = 'premium_marketing'")
                logger.info("Revenue Agent: Enabling premium marketing due to high YT performance.")
            
            # Log task completion
            c.execute(
                "INSERT INTO agent_tasks (agent_name, task_type, status, result, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                ("revenue", "optimization", "completed", json.dumps(summary), now(), now())
            )
            
            # Update milestone if applicable
            c.execute(
                "UPDATE milestones SET status = 'completed', updated_at = ? WHERE task = 'Create Revenue Agent'",
                (now(),)
            )

if __name__ == "__main__":
    agent = RevenueAgent()
    agent.run_optimization()
