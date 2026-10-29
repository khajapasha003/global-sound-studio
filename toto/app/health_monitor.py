import asyncio
import json
import time
import os
import requests
import datetime as dt
from app import db, auth

async def run_health_checks():
    """Background loop to monitor system health and send alerts."""
    print("Starting background health monitor...")
    while True:
        try:
            status = await perform_check()
            save_check(status)
            
            # Alert on failures (send_alert skips a repeat of the same alert)
            if not status["ok"]:
                send_alert(status)
            else:
                _forget_last_alert()
                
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
    
    # 0. Check Repository Synchronization
    try:
        import subprocess
        from pathlib import Path
        repo_root = Path("/srv/toto/app")
        if not (repo_root / ".git").exists():
            repo_root = Path(__file__).resolve().parent.parent.parent

        if (repo_root / ".git").exists():
            subprocess.run(["git", "fetch", "origin"], check=False, capture_output=True, cwd=str(repo_root), timeout=20)
            local_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, cwd=str(repo_root)).strip()
            remote_sha = subprocess.check_output(["git", "rev-parse", "origin/main"], text=True, cwd=str(repo_root)).strip()
            is_behind = local_sha != remote_sha
            
            results["services"]["repo"] = {
                "ok": True,  # Non-blocking informational status
                "status": "synchronized" if not is_behind else "update_available",
                "local_rev": local_sha[:7],
                "remote_rev": remote_sha[:7]
            }
            db.log_health("repo", "ok")
        else:
            results["services"]["repo"] = {"ok": True, "status": "local_dev"}
            db.log_health("repo", "ok")
    except Exception as e:
        results["services"]["repo"] = {"ok": True, "status": "unknown"}
        db.log_health("repo", "ok")


    
    # 1. Check SQLite / DB
    try:
        with db.connect() as cx:
            cx.execute("SELECT 1").fetchone()
        results["services"]["db"] = {"ok": True}
        db.log_health("db", "ok")
    except Exception as e:
        results["services"]["db"] = {"ok": False, "error": str(e)}
        results["ok"] = False
        results["errors"].append(f"DB failure: {e}")
        db.log_health("db", "fail", error=str(e))

    # 2. Check Sync Engine (look for stuck jobs)
    try:
        db.init() # Ensure tables exist
        with db.connect() as cx:
            # Check if jobs table exists and has active jobs
            stuck = cx.execute(
                "SELECT count(*) FROM jobs WHERE status = 'started' AND updated_at < datetime('now', '-2 hours')"
            ).fetchone()[0]
            
            recent_job = cx.execute("SELECT count(*) FROM jobs WHERE created_at > datetime('now', '-1 day')").fetchone()[0]
            
            results["services"]["sync"] = {
                "ok": stuck == 0, 
                "stuck_jobs": stuck,
                "configured": True,
                "active_today": recent_job > 0
            }
            
            if stuck > 0:
                results["ok"] = False
                results["errors"].append(f"{stuck} stuck sync jobs detected")
                db.log_health("sync", "fail", error=f"{stuck} stuck jobs")
            else:
                db.log_health("sync", "ok")
    except Exception as e:
        results["services"]["sync"] = {"ok": False, "error": str(e), "configured": False}
        db.log_health("sync", "fail", error=f"Not configured: {e}")

    # 3. Check Latency
    try:
        from app.server import LATENCY_SAMPLES
        if LATENCY_SAMPLES:
            avg_latency = sum(LATENCY_SAMPLES) / len(LATENCY_SAMPLES)
            results["services"]["api"] = {"ok": avg_latency < 500, "avg_latency_ms": round(avg_latency, 2)}
            db.log_health("api", "ok", latency_ms=int(avg_latency))
            if avg_latency > 1000:
                results["ok"] = False
                results["errors"].append(f"High API latency: {avg_latency:.0f}ms")
    except ImportError:
        pass

    # 4. Website (the Node frontend nginx proxies to)
    web = os.getenv("WEB_INTERNAL_URL", "http://127.0.0.1:3000/")
    ok = False
    err_msg = ""
    for attempt in range(2):
        try:
            resp = requests.get(web, timeout=6)
            if resp.status_code in (200, 301, 302, 307, 308):
                ok = True
                err_msg = ""
                break
            else:
                err_msg = f"Website answered HTTP {resp.status_code}"
        except Exception as e:
            err_msg = f"Website unreachable: {e}"
        if attempt == 0 and not ok:
            time.sleep(3)

    results["services"]["website"] = {"ok": ok, "error": err_msg if not ok else ""}
    db.log_health("website", "ok" if ok else "fail", error=err_msg)
    if not ok:
        results["ok"] = False
        results["errors"].append(err_msg)

    
    return results

def save_check(status):
    """Persist check results for the dashboard."""
    msg = f"Health check: {'OK' if status['ok'] else 'FAIL'} - {', '.join(status['errors'])}"
    print(msg)
    try:
        auth.log_auth("health_check", email="system", user_id=0, reason=msg)
    except Exception:
        pass

ALERT_REPEAT_HOURS = 6


def _is_repeat(msg: str, path=None) -> bool:
    """True when this exact alert was already sent in the last ALERT_REPEAT_HOURS.

    The health loop runs every 5 minutes; without this, one problem (for example
    new code on GitHub that is not deployed yet) sent the same alert 12 times an hour.
    """
    try:
        last = json.loads(db.get_config("last_alert", "", path=path) or "{}")
        now = time.time()
        if last.get("msg") == msg and now - float(last.get("ts", 0)) < ALERT_REPEAT_HOURS * 3600:
            return True
        db.set_config("last_alert", json.dumps({"msg": msg, "ts": now}), path=path)
    except Exception as e:          # never let bookkeeping block an alert
        print(f"alert dedupe skipped: {e}")
    return False


def _forget_last_alert(path=None):
    """Healthy again: the next failure alerts at once, even if it is the same one."""
    try:
        db.set_config("last_alert", "", path=path)
    except Exception:
        pass


def send_alert(status, path=None):
    """Send alert to configured channels (once per distinct problem, see _is_repeat)."""
    errors_list = status.get("errors", [])
    if not errors_list:
        # Construct from services if errors list is empty but ok is False
        for svc, info in status.get("services", {}).items():
            if not info.get("ok"):
                errors_list.append(f"{svc}: {info.get('error', 'Unknown error')}")

    msg = f"⚠️ SYSTEM ALERT: totomimi.com\n\nErrors:\n" + "\n".join(f"- {e}" for e in errors_list)
    subject = "SYSTEM ALERT: totomimi.com (FAIL status detected)"
    if _is_repeat(msg, path):
        return
    
    # Telegram
    token = os.getenv("TELEGRAM_BOT_TOKEN") or db.get_config("TELEGRAM_BOT_TOKEN", path=path)
    chat_id = os.getenv("TELEGRAM_CHAT_ID") or db.get_config("TELEGRAM_CHAT_ID", path=path)
    if token and chat_id:
        try:
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage", 
                         json={"chat_id": chat_id, "text": msg}, timeout=5)
        except Exception as e:
            print(f"Failed to send Telegram alert: {e}")

    # Webhook
    webhook_url = os.getenv("ALERT_WEBHOOK_URL") or db.get_config("ALERT_WEBHOOK_URL", path=path)
    if webhook_url:
        try:
            requests.post(webhook_url, json=status, timeout=5)
        except Exception as e:
            print(f"Failed to send Webhook alert: {e}")

    # Email
    email_to = os.getenv("ALERT_EMAIL_TO") or db.get_config("ALERT_EMAIL_TO", path=path)
    if email_to:
        try:
            import smtplib
            from email.mime.text import MIMEText
            email_msg = MIMEText(msg)
            email_msg["Subject"] = subject
            email_msg["From"] = "alerts@totomimi.com"
            email_msg["To"] = email_to
            
            smtp_host = os.getenv("SMTP_HOST", "localhost")
            smtp_port = int(os.getenv("SMTP_PORT", "25"))
            
            # If using a real provider like Resend or SendGrid via SMTP
            smtp_user = os.getenv("SMTP_USER")
            smtp_pass = os.getenv("SMTP_PASS")
            
            with smtplib.SMTP(smtp_host, smtp_port) as server:
                if smtp_user and smtp_pass:
                    server.starttls()
                    server.login(smtp_user, smtp_pass)
                server.send_message(email_msg)
            print(f"Alert email sent to {email_to}")
        except Exception as e:
            print(f"Failed to send Email alert: {e}")


async def run_smoke_test_background():
    """Background task to run periodic smoke tests for uptime monitoring."""
    from smoke_test import run_smoke_test
    while True:
        try:
            results = await run_smoke_test()
            
            # Analyze results for alerts
            errors = []
            if not results.get("ok"):
                errors = results.get("errors", []) or []
                
                # Check specific services from smoke test
                services = results.get("services", {})
                if not services.get("api", {}).get("ok"):
                    errors.append("FastAPI Backend API is down or unreachable")
                if not services.get("database", {}).get("ok"):
                    errors.append("Database connectivity failed")
                if not services.get("frontend", {}).get("ok"):
                    errors.append("Nginx/HTTPS/Frontend verification failed (Title mismatch)")
            
            if errors:
                send_alert({"ok": False, "errors": errors})
            
            # Save results for dashboard visibility
            save_smoke_test_result(results)
            
        except Exception as e:
            print(f"Smoke test background error: {e}")
        await asyncio.sleep(600) # Every 10 minutes

def save_smoke_test_result(results):
    msg = f"Smoke test: {'OK' if results.get('ok') else 'FAIL'}"
    auth.log_auth("smoke_test", email="system", user_id=0, reason=msg, metadata=results)

async def run_escalation_loop():
    """Periodically check for unacknowledged health failures and escalate."""
    print("Starting alert escalation loop...")
    while True:
        try:
            await escalate_alerts()
        except Exception as e:
            print(f"Escalation loop error: {e}")
        await asyncio.sleep(60) # Check every minute

async def escalate_alerts():
    """Find unacknowledged failures older than 15 minutes and send high-priority alerts."""
    now_ts = db.now()
    fifteen_mins_ago = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=15)).isoformat()
    
    with db.connect() as cx:
        # Find failures that are:
        # 1. Status is not 'ok'
        # 2. Not acknowledged
        # 3. Not already escalated
        # 4. Older than 15 minutes
        failures = cx.execute(
            "SELECT * FROM health_checks WHERE status != 'ok' "
            "AND (acked_at IS NULL OR acked_at = '') "
            "AND (escalated_at IS NULL OR escalated_at = '') "
            "AND ts < ?", (fifteen_mins_ago,)
        ).fetchall()
        
        for f in failures:
            f = dict(f)
            # If the service has logged 'ok' since this failure, it is resolved!
            resolved = cx.execute(
                "SELECT id FROM health_checks WHERE service = ? AND status = 'ok' AND ts > ? LIMIT 1",
                (f['service'], f['ts'])
            ).fetchone()
            if resolved:
                cx.execute("UPDATE health_checks SET acked_at = ?, acked_by = 'auto_resolved' WHERE id = ?",
                           (now_ts, f['id']))
                continue

            print(f"ESCALATING alert #{f['id']} for {f['service']}")
            
            # Mark as escalated in DB
            cx.execute("UPDATE health_checks SET escalated_at = ? WHERE id = ?", (now_ts, f['id']))
            
            # Send high-priority alert
            msg = f"🚨 URGENT ESCALATION: Health failure for {f['service']} has been UNACKNOWLEDGED for >15 minutes!\n\n" \
                  f"Service: {f['service']}\n" \
                  f"Status: {f['status']}\n" \
                  f"Triggered: {f['ts']}\n" \
                  f"Error: {f['error']}"
            
            send_alert({"ok": False, "errors": [msg], "priority": "high"})
            
            auth.log_auth("alert_escalated", email="system", user_id=0, 
                          reason=f"Alert #{f['id']} ({f['service']}) escalated after 15m unacked")
