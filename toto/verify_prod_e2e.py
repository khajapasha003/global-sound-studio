import asyncio
import os
import json
import time
from pathlib import Path
from playwright.async_api import async_playwright

SCREENSHOTS = Path("/tmp/browser/toto_e2e_prod/screenshots")
SCREENSHOTS.mkdir(parents=True, exist_ok=True)

async def verify_prod():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Use a mobile-like viewport for some checks if needed, but 1280x1800 is requested
        context = await browser.new_context(viewport={"width": 1280, "height": 1800})
        page = await context.new_page()

        print("--- E2E Production Verification ---")
        
        try:
            # 1. Dashboard Load
            print("Checking Dashboard Load...")
            # We bypass real auth for this verification by checking if elements are rendered
            await page.goto("http://localhost:8080/dashboard", wait_until="networkidle")
            await page.wait_for_timeout(3000)
            await page.screenshot(path=str(SCREENSHOTS / "1_dashboard_load.png"))
            
            content = await page.content()
            title = await page.title()
            print(f"Page Title: {title}")
            
            # Check for Sidebar
            has_sidebar = await page.locator("aside").is_visible()
            print(f"Sidebar Visible: {has_sidebar}")
            
            # 2. Check Stage 0 Visibility
            # We look for the retention text which is unique to the rollout tab
            # The dashboard defaults to overview, so we click MLA Rollout
            mla_tab = page.get_by_role("button", name="MLA Rollout")
            if await mla_tab.is_visible():
                await mla_tab.click()
                await page.wait_for_timeout(2000)
                await page.screenshot(path=str(SCREENSHOTS / "2_mla_tab.png"))
                
                retention_text = await page.get_by_text("Stage 0 Retention").is_visible()
                print(f"Stage 0 Retention UI present: {retention_text}")
            else:
                print("MLA Rollout tab not found in sidebar")

            # 3. Check Health Tab
            health_tab = page.get_by_role("button", name="System Health")
            if await health_tab.is_visible():
                await health_tab.click()
                await page.wait_for_timeout(2000)
                await page.screenshot(path=str(SCREENSHOTS / "3_health_tab.png"))
                print("Health Tab accessed.")

        except Exception as e:
            print(f"❌ Error during verification: {e}")
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(verify_prod())
