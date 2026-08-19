import asyncio
import os
import json
import time
from pathlib import Path
from playwright.async_api import async_playwright

# Injected Supabase Auth logic if available
LOVABLE_BROWSER_AUTH_STATUS = os.environ.get("LOVABLE_BROWSER_AUTH_STATUS")
LOVABLE_BROWSER_SUPABASE_STORAGE_KEY = os.environ.get("LOVABLE_BROWSER_SUPABASE_STORAGE_KEY")
LOVABLE_BROWSER_SUPABASE_SESSION_JSON = os.environ.get("LOVABLE_BROWSER_SUPABASE_SESSION_JSON")
LOVABLE_BROWSER_SUPABASE_COOKIES_JSON = os.environ.get("LOVABLE_BROWSER_SUPABASE_COOKIES_JSON")

SCREENSHOTS = Path("/tmp/browser/toto_e2e/screenshots")
SCREENSHOTS.mkdir(parents=True, exist_ok=True)

async def run_smoke_test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 1800})
        page = await context.new_page()

        # Establish origin
        await page.goto("http://localhost:8080")
        
        # 1. Login Flow (FastAPI Session check)
        # Note: In a real test we'd fill the form, but here we check if dashboard loads
        print("Checking Dashboard health...")
        await page.goto("http://localhost:8080/dashboard")
        await page.wait_for_timeout(2000)
        await page.screenshot(path=str(SCREENSHOTS / "1_dashboard_load.png"))
        
        # 2. Check API Routes via console logs or network
        print("Checking API responses...")
        api_check = await page.evaluate("async () => { \
            try { \
                const res = await fetch('http://localhost:8000/api/health/live'); \
                return { ok: res.ok, status: res.status }; \
            } catch (e) { return { ok: false, error: e.message }; } \
        }")
        print(f"Health API check: {api_check}")

        # 3. Check for UI Elements
        has_mla = await page.get_by_text("MLA Rollout").is_visible()
        print(f"MLA Rollout Tab visible: {has_mla}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_smoke_test())
