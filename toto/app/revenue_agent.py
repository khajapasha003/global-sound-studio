"""
app/revenue_agent.py
────────────────────
Analyzes financial performance across platforms and optimizes automation settings.
"""
import json, logging
from datetime import datetime
from app.db import connect, now, today


logger = logging.getLogger(__name__)

class RevenueAgent:
    def run_optimization(self):
        """
        1. Fetch recent monetization metrics.
        2. Adjust dynamic pricing based on demand.
        3. Identify highest RPM / conversion paths.
        4. Adjust automation_settings.
        """
        logger.info("Revenue Agent: Starting optimization cycle...")
        
        with connect() as c:
            # 1. Dynamic Pricing Engine logic
            products = c.execute("SELECT * FROM product_pricing").fetchall()
            for p in products:
                # Basic demand logic: if conversions > 10 in last 7 days, increase price by 5%
                conv = c.execute(
                    "SELECT SUM(conversions) FROM monetization_metrics WHERE date >= date('now', '-7 days')"
                ).fetchone()[0] or 0
                
                new_price = p['base_price']
                if conv > 10:
                    new_price = round(p['current_price'] * 1.05, 2)
                    logger.info(f"Dynamic Pricing: Increasing {p['product_slug']} price to {new_price}")
                
                c.execute(
                    "UPDATE product_pricing SET current_price = ?, last_optimized = ? WHERE id = ?",
                    (new_price, now(), p['id'])
                )

            # 2. Analyze recent metrics
            metrics = c.execute(
                "SELECT platform, SUM(revenue_usd) as total_revenue, SUM(conversions) as total_conv "
                "FROM monetization_metrics "
                "WHERE date >= date('now', '-30 days') "
                "GROUP BY platform"
            ).fetchall()
            
            summary = {m["platform"]: {"revenue": m["total_revenue"], "conv": m["total_conv"]} for m in metrics}
            
            # 3. LTV Forecasting (Simple mockup)
            yt_revenue = summary.get("youtube", {}).get("revenue", 0)
            ltv_forecast = yt_revenue * 1.2
            
            # Simulated Intelligence
            if yt_revenue > 500:
                c.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES ('premium_marketing', 1)")
                c.execute("UPDATE automation_settings SET enabled = 1 WHERE key = 'premium_marketing'")
            
            # Log task completion
            c.execute(
                "INSERT INTO agent_tasks (agent_name, task_type, status, result, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                ("revenue", "optimization", "completed", json.dumps({"summary": summary, "ltv_forecast": ltv_forecast}), now(), now())
            )
            
            # Update milestones
            c.execute(
                "UPDATE milestones SET status = 'completed', updated_at = ? WHERE task = 'Dynamic Pricing Engine'",
                (now(),)
            )

if __name__ == "__main__":
    agent = RevenueAgent()
    agent.run_optimization()
