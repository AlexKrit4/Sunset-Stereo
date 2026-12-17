import asyncio
import base64
from pathlib import Path
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        page = await browser.new_page(viewport={'width':1280,'height':800},reduced_motion='reduce')
        page.on('pageerror', lambda e: print('ERROR',e,flush=True))
        page.on('console', lambda e: print('CONSOLE',e.type,e.text[:200],flush=True) if e.type=='error' else None)
        await page.goto('http://127.0.0.1:1338',wait_until='domcontentloaded')
        await page.locator('#bootContinueBtn').wait_for(timeout=90000)
        print('boot',flush=True)
        await page.locator('#bootContinueBtn').click()
        await page.locator('.intro').wait_for()
        await page.locator('.intro').press('Enter')
        await page.locator('.intro').wait_for(state='detached')
        await page.wait_for_timeout(1500)
        print('state',await page.evaluate('({stage:document.querySelector(".stage").className,canvas:[...document.querySelectorAll("canvas")].map(c=>[c.width,c.height]),title:document.title})'),flush=True)
        print('buttons',await page.locator('button').evaluate_all('(els)=>els.map(e=>[e.id,e.disabled,e.getBoundingClientRect().toJSON()])'),flush=True)
        client = await page.context.new_cdp_session(page)
        print('capturing',flush=True)
        shot = await client.send('Page.captureScreenshot', {'format':'png','captureBeyondViewport':False})
        Path('/opt/sunset-stereo-redesign/tools/diagnostic.png').write_bytes(base64.b64decode(shot['data']))
        print('captured',flush=True)
        await browser.close()

asyncio.run(main())
