import asyncio
import os
import json
import time
from pathlib import Path
from playwright.async_api import async_playwright

SCREENSHOTS = Path("/tmp/browser/toto_e2e/screenshots")
SCREENSHOTS.mkdir(parents=True, exist_ok=True)

async def run_smoke_test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 1800})
        page = await context.new_page()

        print("Checking Dashboard health...")
        # Since we are in the sandbox, we use the local dev server
        await page.goto("http://localhost:8080/dashboard")
        await page.wait_for_timeout(3000)
        await page.screenshot(path=str(SCREENSHOTS / "1_dashboard_load.png"))
        
        print("Checking API responses...")
        api_check = await page.evaluate("async () => { \
            try { \
                const res = await fetch('http://localhost:8000/api/health/live'); \
                return { ok: res.ok, status: res.status }; \
            } catch (e) { return { ok: false, error: e.message }; } \
        }")
        print(f"Health API check: {api_check}")

        has_sidebar = await page.locator("aside").is_visible()
        print(f"Sidebar visible: {has_sidebar}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_smoke_test())
