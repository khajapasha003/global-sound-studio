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
    results = {"ok": True, "services": {}, "ts": time.time()}
    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1280, "height": 1800})
            page = await context.new_page()

            # 1. API Health Check
            try:
                # We use localhost since the script runs on the server
                resp = requests.get("http://localhost:8000/api/health/live", timeout=5)
                results["services"]["api"] = {"ok": resp.status_code == 200}
            except Exception as e:
                results["services"]["api"] = {"ok": False, "error": str(e)}
                results["ok"] = False

            # 2. Frontend Render Check
            try:
                await page.goto("http://localhost:8080/dashboard", wait_until="domcontentloaded", timeout=10000)
                results["services"]["frontend"] = {"ok": True}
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

