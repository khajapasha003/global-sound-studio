import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

SCREENSHOTS = Path("/tmp/browser/debug_auth/screenshots")
SCREENSHOTS.mkdir(parents=True, exist_ok=True)

async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 1800})
        page = await context.new_page()

        print("Navigating to http://localhost:8080/auth")
        try:
            # Enable console log capture
            page.on("console", lambda msg: print(f"BROWSER CONSOLE: {msg.text}"))
            page.on("pageerror", lambda exc: print(f"BROWSER ERROR: {exc}"))

            await page.goto("http://localhost:8080/auth", wait_until="domcontentloaded")
            # Wait a bit for JS to execute and potentially crash or render
            await page.wait_for_timeout(10000)
            
            await page.screenshot(path=str(SCREENSHOTS / "debug_auth_v3.png"))
            
            title = await page.title()
            print(f"Page Title: {title}")
            
            # Check if any root element exists
            root = await page.query_selector("#root")
            print(f"Root element found: {bool(root)}")
            
            body_html = await page.evaluate("document.body.innerHTML")
            print(f"Body HTML length: {len(body_html)}")
            if len(body_html) < 1000:
                print(f"Body HTML: {body_html}")

        except Exception as e:
            print(f"Navigation failed: {e}")

        await browser.close()

asyncio.run(main())
