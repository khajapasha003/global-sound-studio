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
        await page.goto("http://localhost:8080/auth", wait_until="networkidle")
        await page.wait_for_timeout(5000)
        
        await page.screenshot(path=str(SCREENSHOTS / "debug_auth.png"))
        
        # Dump all text and interactive elements
        content = await page.content()
        print(f"Page Title: {await page.title()}")
        print(f"Page Text Content (first 1000 chars): {await page.inner_text('body')[:1000]}")
        
        inputs = await page.query_selector_all("input")
        print(f"Found {len(inputs)} inputs")
        for i, input_el in enumerate(inputs):
            print(f"Input {i}: type={await input_el.get_attribute('type')}, placeholder={await input_el.get_attribute('placeholder')}")
            
        buttons = await page.query_selector_all("button")
        print(f"Found {len(buttons)} buttons")
        for i, button in enumerate(buttons):
            print(f"Button {i}: text='{await button.inner_text()}'")

        await browser.close()

asyncio.run(main())
