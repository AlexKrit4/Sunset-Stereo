import asyncio
import json
import os
import base64
from pathlib import Path
from playwright.async_api import async_playwright, expect

ROOT = Path('/opt/sunset-stereo-redesign/tools')

async def screenshot(page, path):
    if os.environ.get('CAPTURE') != '1':
        return
    client = await page.context.new_cdp_session(page)
    image = await client.send('Page.captureScreenshot', {'format':'png','fromSurface':False})
    Path(path).write_bytes(base64.b64decode(image['data']))
    await client.detach()

async def main():
    errors, failures = [], []
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        page = await browser.new_page(viewport={'width':1440,'height':900}, device_scale_factor=1, reduced_motion='reduce')
        page.set_default_timeout(45000)
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('response', lambda response: failures.append(f'{response.status}: {response.url}') if response.status >= 400 else None)
        await page.goto('http://127.0.0.1:1338', wait_until='domcontentloaded')
        await expect(page.locator('#bootContinueBtn')).to_be_visible(timeout=90000)
        await screenshot(page, path=str(ROOT / 'redesign-loading.png'))
        print('Loading ready', flush=True)
        await page.locator('#bootContinueBtn').click()
        await expect(page.locator('.intro')).to_be_visible(timeout=20000)
        await screenshot(page, path=str(ROOT / 'redesign-intro.png'))
        await page.locator('.intro').press('Enter')
        await expect(page.locator('.intro')).to_have_count(0, timeout=20000)
        await page.wait_for_function("!document.querySelector('.stage').classList.contains('intro-hidden')")
        await expect(page.locator('#spinBtn')).to_be_enabled(timeout=15000)
        await page.wait_for_timeout(1500)
        await screenshot(page, path=str(ROOT / 'redesign-desktop.png'))
        print('Desktop ready', flush=True)
        before = await page.locator('#betValue').inner_text()
        await page.locator('#betUp').click()
        assert await page.locator('#betValue').inner_text() != before
        await page.locator('#betDown').click()
        assert await page.locator('#betValue').inner_text() == before
        await page.locator('.sound-toggle').click()
        await expect(page.locator('.sound-toggle')).to_have_attribute('aria-pressed','true')
        await page.locator('.sound-toggle').click()
        await expect(page.locator('.sound-toggle')).to_have_attribute('aria-pressed','false')
        await page.locator('#menuBtn').click()
        await page.get_by_role('button', name='Rules', exact=True).click()
        await expect(page.get_by_role('dialog', name='Game rules')).to_be_visible()
        await screenshot(page, path=str(ROOT / 'redesign-rules.png'))
        await page.get_by_role('dialog', name='Game rules').get_by_role('button').click()
        if await page.locator('.tray').count():
            await page.locator('#menuBtn').click()
        await page.locator('#bonusBtn').click()
        await expect(page.locator('.shop')).to_be_visible()
        await screenshot(page, path=str(ROOT / 'redesign-shop.png'))
        print('Shop:', await page.locator('.shop').inner_text(), flush=True)
        await page.locator('.shop .purchase').first.click()
        await expect(page.locator('.confirm')).to_be_visible()
        await page.locator('.confirm .ghost').click()
        await page.keyboard.press('Escape')
        await page.locator('#autoplayBtn').click()
        await expect(page.locator('#autoplayPanel')).to_be_visible()
        await screenshot(page, path=str(ROOT / 'redesign-autoplay.png'))
        await page.keyboard.press('Escape')
        await page.locator('#turboBtn').click()
        balance = await page.locator('#balanceValue').inner_text()
        await page.locator('#spinBtn').click()
        await page.wait_for_timeout(300)
        await expect(page.locator('#spinBtn')).to_be_enabled(timeout=60000)
        print('Spin settled:', balance, '->', await page.locator('#balanceValue').inner_text(), flush=True)
        for name, width, height in [('mobile',390,844),('small',360,640),('landscape',844,390),('tablet',768,1024)]:
            await page.set_viewport_size({'width':width,'height':height})
            await page.wait_for_timeout(1200)
            await screenshot(page, path=str(ROOT / f'redesign-{name}.png'))
            assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{name}: horizontal overflow'
            for selector in ['#spinBtn','#bonusBtn','#betUp','#betDown','#menuBtn','#autoplayBtn','#turboBtn']:
                box = await page.locator(selector).bounding_box()
                assert box and box['x'] >= 0 and box['y'] >= 0 and box['x'] + box['width'] <= width + 1 and box['y'] + box['height'] <= height + 1, f'{name}: clipped {selector}: {box}'
                reachable = await page.locator(selector).evaluate('(e) => {const r=e.getBoundingClientRect();const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return hit===e || e.contains(hit)}')
                assert reachable, f'{name}: overlapped {selector}'
            if name == 'mobile':
                await page.locator('#bonusBtn').click()
                await screenshot(page, path=str(ROOT / 'redesign-mobile-shop.png'))
                await page.keyboard.press('Escape')
            print(f'{name}: controls visible and reachable', flush=True)
        assert not errors, errors
        assert not failures, failures
        print('PASS: boot, intro, bet adjustment, music, rules, bonus confirmation/cancel, autoplay menu, spin, responsive layouts; no browser errors or failed requests.', flush=True)
        (ROOT / 'verification.json').write_text(json.dumps({'errors':errors,'failed_responses':failures,'status':'passed'}, indent=2))
        await browser.close()

asyncio.run(main())
