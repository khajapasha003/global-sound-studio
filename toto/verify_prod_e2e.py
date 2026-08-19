import asyncio
import os
from playwright.async_api import async_playwright

async def verify():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        print("--- PRODUCTION VERIFICATION ---")
        
        # 1. Check HTTPS and Main Site
        try:
            print("Checking https://totomimi.com...")
            await page.goto("https://totomimi.com", wait_until="domcontentloaded", timeout=10000)
            print(f"URL: {page.url}")
            print(f"Title: {await page.title()}")
        except Exception as e:
            print(f"Main site check failed: {e}")

        # 2. Check Dashboard Login Page
        try:
            print("Checking /auth page...")
            await page.goto("http://localhost:8080/auth", wait_until="domcontentloaded")
            title = await page.title()
            print(f"Dashboard Title: {title}")
            if "Sign In" in title:
                print("Auth page looks correct.")
        except Exception as e:
            print(f"Dashboard check failed: {e}")

        # 3. Check Backend API
        try:
            print("Checking Backend API Health...")
            import requests
            resp = requests.get("http://127.0.0.1:8000/api/health/live", timeout=5)
            print(f"Backend Status: {resp.status_code}")
            print(f"Backend Response: {resp.json()}")
        except Exception as e:
            print(f"Backend check failed: {e}")

        await browser.close()
        print("--- VERIFICATION COMPLETE ---")

if __name__ == "__main__":
    asyncio.run(verify())
