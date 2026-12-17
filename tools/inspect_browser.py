import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        page = await browser.new_page(viewport={'width': 1440, 'height': 900}, device_scale_factor=1)
        page.on('pageerror', lambda error: print('PAGE ERROR:', error))
        await page.goto('http://127.0.0.1:1337', wait_until='networkidle')
        await page.wait_for_timeout(9000)
        await page.locator('#bootContinueBtn').click()
        await page.wait_for_timeout(600)
        if await page.locator('.intro').count():
            await page.locator('.intro').click()
        await page.wait_for_timeout(1500)
        print(await page.locator('body').inner_text())
        print(await page.locator('button').evaluate_all('(els) => els.map(e => ({text:e.innerText, label:e.ariaLabel, class:e.className}))'))
        await page.screenshot(path='/opt/sunset-stereo-redesign/tools/original.png')
        Path('/opt/sunset-stereo-redesign/tools/original-dom.html').write_text(await page.content())
        await browser.close()

asyncio.run(main())
