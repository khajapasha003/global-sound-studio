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
        context = await browser.new_context(viewport={"width": 1280, "height": 1800})
        page = await context.new_page()

        print("--- E2E Production Verification (Login Flow) ---")
        
        try:
            # 1. Navigate to Auth
            print("Navigating to login page...")
            await page.goto("http://localhost:8080/auth", wait_until="networkidle")
            await page.wait_for_timeout(2000)
            await page.screenshot(path=str(SCREENSHOTS / "0_login_page.png"))
            
            # 2. Perform Login
            print("Entering credentials...")
            await page.get_by_placeholder("admin@example.com").fill("admin@totomimi.com")
            await page.get_by_placeholder("••••••••").fill("SecurePass123!")
            
            print("Clicking Sign In...")
            await page.get_by_role("button", name="Sign In").click()
            
            # Wait for navigation to dashboard
            print("Waiting for dashboard redirect...")
            await page.wait_for_url("**/dashboard", timeout=10000)
            await page.wait_for_timeout(3000)
            await page.screenshot(path=str(SCREENSHOTS / "1_dashboard_loaded.png"))
            
            print(f"Logged in successfully. Current URL: {page.url}")

            # 3. Check Admin Tabs
            print("Verifying Admin Tabs visibility...")
            admin_tabs = ["Active Sessions", "System Health", "MLA Rollout", "Security & MFA"]
            for tab in admin_tabs:
                visible = await page.get_by_role("button", name=tab).is_visible()
                print(f"Tab '{tab}' visible: {visible}")

            # 4. Check Security Tab (MFA)
            print("Navigating to Security Tab...")
            await page.get_by_role("button", name="Security & MFA").click()
            await page.wait_for_timeout(2000)
            await page.screenshot(path=str(SCREENSHOTS / "2_security_tab.png"))
            
            has_mfa_button = await page.get_by_role("button", name="Enable TOTP MFA").is_visible()
            print(f"MFA Enrollment Button present: {has_mfa_button}")

            # 5. Check Health Tab
            print("Navigating to System Health...")
            await page.get_by_role("button", name="System Health").click()
            await page.wait_for_timeout(2000)
            await page.screenshot(path=str(SCREENSHOTS / "3_health_tab.png"))
            
            # Check for latency text or status
            has_latency = await page.get_by_text("Latency").is_visible()
            print(f"Health Monitoring active (Latency visible): {has_latency}")

            # 6. Verify Logout
            print("Logging out...")
            await page.get_by_role("button", name="Sign Out").click()
            await page.wait_for_url("**/auth", timeout=5000)
            print("Logout successful.")

        except Exception as e:
            print(f"❌ Error during verification: {e}")
            await page.screenshot(path=str(SCREENSHOTS / "error.png"))
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(verify_prod())
