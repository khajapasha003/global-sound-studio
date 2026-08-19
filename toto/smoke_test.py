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

        print("Navigating to Dashboard...")
        # We need to bypass or handle the auth if needed, but for a smoke test 
        # let's see what the dashboard actually renders.
        try:
            await page.goto("http://localhost:8080/dashboard", wait_until="networkidle")
            await page.wait_for_timeout(3000)
            await page.screenshot(path=str(SCREENSHOTS / "dashboard_final.png"))
            
            content = await page.content()
            print(f"Page title: {await page.title()}")
            
            # Check for specific dashboard markers
            has_sidebar = await page.locator("aside").is_visible()
            print(f"Sidebar visible: {has_sidebar}")
            
            # Try to trigger a diagnostic check via the UI if the tab is visible
            # For now, let's just check the HealthCheckTab content if we can switch to it
            tabs = await page.locator("button").all_text_contents()
            print(f"Visible buttons/tabs: {tabs}")
            
        except Exception as e:
            print(f"Error during smoke test: {e}")
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(run_smoke_test())
