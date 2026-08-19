import asyncio
import time
import os
import requests
from app import db, auth

async def run_health_checks():
    """Background loop to monitor system health and send alerts."""
    print("Starting background health monitor...")
    while True:
        try:
            status = await perform_check()
            save_check(status)
            
            # Alert on failures
            if not status["ok"]:
                send_alert(status)
                
        except Exception as e:
            print(f"Health monitor error: {e}")
            
        await asyncio.sleep(300)  # Check every 5 minutes

async def perform_check():
    """Run all health probes."""
    results = {
        "ts": time.time(),
        "ok": True,
        "services": {},
        "errors": []
    }
    
    # 1. Check SQLite / DB
    try:
        with db.connect() as cx:
            cx.execute("SELECT 1").fetchone()
        results["services"]["db"] = {"ok": True}
    except Exception as e:
        results["services"]["db"] = {"ok": False, "error": str(e)}
        results["ok"] = False
        results["errors"].append(f"DB failure: {e}")

    # 2. Check Sync Engine (look for stuck jobs)
    try:
        with db.connect() as cx:
            stuck = cx.execute(
                "SELECT count(*) FROM jobs WHERE status = 'started' AND updated_at < datetime('now', '-2 hours')"
            ).fetchone()[0]
        results["services"]["sync"] = {"ok": stuck == 0, "stuck_jobs": stuck}
        if stuck > 0:
            results["ok"] = False
            results["errors"].append(f"{stuck} stuck sync jobs detected")
    except Exception:
        results["services"]["sync"] = {"ok": False}

    # 3. Check Latency
    from app.server import LATENCY_SAMPLES
    if LATENCY_SAMPLES:
        avg_latency = sum(LATENCY_SAMPLES) / len(LATENCY_SAMPLES)
        results["services"]["api"] = {"ok": avg_latency < 500, "avg_latency_ms": round(avg_latency, 2)}
        if avg_latency > 1000:
            results["ok"] = False
            results["errors"].append(f"High API latency: {avg_latency:.0f}ms")
    
    return results

def save_check(status):
    """Persist check results for the dashboard."""
    # Using a simple file-based store or log for health status if a dedicated table isn't ready
    # For now, let's use the db to log it
    db.log(f"Health check: {'OK' if status['ok'] else 'FAIL'} - {', '.join(status['errors'])}", stage="health")

def send_alert(status):
    """Send alert to configured channels."""
    msg = f"⚠️ SYSTEM ALERT: totomimi.com\n\nErrors:\n" + "\n".join(f"- {e}" for e in status["errors"])
    
    # Telegram
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if token and chat_id:
        try:
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage", 
                         json={"chat_id": chat_id, "text": msg}, timeout=5)
        except Exception as e:
            print(f"Failed to send Telegram alert: {e}")

    # Webhook
    webhook_url = os.getenv("ALERT_WEBHOOK_URL")
    if webhook_url:
        try:
            requests.post(webhook_url, json=status, timeout=5)
        except Exception as e:
            print(f"Failed to send Webhook alert: {e}")

