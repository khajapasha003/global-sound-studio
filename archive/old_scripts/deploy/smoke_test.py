import asyncio
import os
from pathlib import Path
from playwright.async_api import async_playwright

SCREENSHOTS = Path("/tmp/browser/smoke_tests")
SCREENSHOTS.mkdir(parents=True, exist_ok=True)

async def run_smoke_test(url):
    print(f"🚀 Starting Production Smoke Test for {url}")
    
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 1800})
        page = await context.new_page()

        try:
            # 1. Landing Page
            print("Step 1: Checking landing page...")
            await page.goto(url, wait_until="networkidle")
            await page.screenshot(path=str(SCREENSHOTS / "1_landing.png"))
            assert await page.title() != "", "Page title should not be empty"
            print("✅ Landing page loaded")

            # 2. Login Flow
            print("Step 2: Navigating to auth...")
            await page.goto(f"{url}/auth", wait_until="networkidle")
            await page.screenshot(path=str(SCREENSHOTS / "2_auth.png"))
            assert await page.is_visible("input[type='email']"), "Email input should be visible"
            print("✅ Auth page loaded")

            # 3. Dashboard Redirection (Unauthenticated)
            print("Step 3: Verifying unauthenticated redirect...")
            await page.goto(f"{url}/dashboard", wait_until="networkidle")
            await page.wait_for_url("**/auth**")
            print("✅ Redirect to /auth successful")

            # 4. API Health Check
            print("Step 4: Checking backend API health...")
            response = await page.request.get(f"{url}/api/health")
            assert response.ok, f"API Health check failed with {response.status}"
            health_data = await response.json()
            assert health_data.get("ready"), "Backend should be ready"
            print("✅ Backend API is healthy")

            print("\n🎉 ALL SMOKE TESTS PASSED")
            return True

        except Exception as e:
            print(f"\n❌ SMOKE TEST FAILED: {e}")
            await page.screenshot(path=str(SCREENSHOTS / "error.png"))
            return False
        finally:
            await browser.close()

if __name__ == "__main__":
    target = os.environ.get("PRODUCTION_URL", "https://totomimi.com")
    success = asyncio.run(run_smoke_test(target))
    exit(0 if success else 1)
