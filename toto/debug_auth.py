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
            # Increase timeout and wait for load state
            await page.goto("http://localhost:8080/auth", wait_until="networkidle", timeout=60000)
            await page.wait_for_timeout(5000)
            
            await page.screenshot(path=str(SCREENSHOTS / "debug_auth_v2.png"))
            
            title = await page.title()
            print(f"Page Title: {title}")
            
            body_text = await page.inner_text('body')
            print(f"Page Text Content (first 500 chars): {body_text[:500]}")
            
            inputs = await page.query_selector_all("input")
            print(f"Found {len(inputs)} inputs")
            for i, input_el in enumerate(inputs):
                itype = await input_el.get_attribute('type')
                placeholder = await input_el.get_attribute('placeholder')
                print(f"Input {i}: type={itype}, placeholder={placeholder}")
                
            buttons = await page.query_selector_all("button")
            print(f"Found {len(buttons)} buttons")
            for i, button in enumerate(buttons):
                btext = await button.inner_text()
                print(f"Button {i}: text='{btext.strip()}'")

        except Exception as e:
            print(f"Navigation failed: {e}")
            await page.screenshot(path=str(SCREENSHOTS / "debug_error.png"))

        await browser.close()

asyncio.run(main())
