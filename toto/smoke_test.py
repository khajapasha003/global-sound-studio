import asyncio
import os
import json
import time
import requests
from pathlib import Path
from playwright.async_api import async_playwright

SCREENSHOTS = Path("/tmp/browser/toto_e2e/screenshots")
SCREENSHOTS.mkdir(parents=True, exist_ok=True)

async def run_smoke_test():
    """Automated end-to-end smoke test for API and Frontend."""
    results = {"ok": True, "services": {}, "ts": time.time()}
    async with async_playwright() as p:
        try:
            # Check protocol to decide on target
            # In production on Lightsail, the backend is on port 8000 but behind Nginx SSL
            # For internal tests on the server, we use localhost:8000
            
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1280, "height": 1800})
            page = await context.new_page()

            # 1. API Health Check
            try:
                # Internal check to FastAPI
                resp = requests.get("http://localhost:8000/api/health/live", timeout=5)
                results["services"]["api"] = {"ok": resp.status_code == 200, "status": resp.status_code}
                if resp.status_code != 200:
                    results["ok"] = False
            except Exception as e:
                results["services"]["api"] = {"ok": False, "error": str(e)}
                results["ok"] = False

            # 2. Database Check
            try:
                from app import db
                with db.connect() as cx:
                    cx.execute("SELECT 1").fetchone()
                results["services"]["database"] = {"ok": True}
            except Exception as e:
                results["services"]["database"] = {"ok": False, "error": str(e)}
                results["ok"] = False

            # 3. Frontend Render Check (Dashboard)
            try:
                # Check if Vite dev server or production Nginx is serving the app
                # Defaulting to 8080 for dev-server verification
                await page.goto("http://localhost:8080/auth", wait_until="networkidle", timeout=10000)
                title = await page.title()
                results["services"]["frontend"] = {"ok": "Login" in title or "Dashboard" in title, "title": title}
                if not results["services"]["frontend"]["ok"]:
                    results["ok"] = False
            except Exception as e:
                results["services"]["frontend"] = {"ok": False, "error": str(e)}
                results["ok"] = False

            await browser.close()
        except Exception as e:
            results["ok"] = False
            results["error"] = str(e)
            
    return results

if __name__ == "__main__":
    import asyncio
    res = asyncio.run(run_smoke_test())
    print(json.dumps(res, indent=2))
