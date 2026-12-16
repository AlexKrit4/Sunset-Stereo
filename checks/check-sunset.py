import json
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


base = sys.argv[1]
screens = Path(sys.argv[2])
source = Path(os.environ.get("SUNSET_BOOKS", "vps"))


def book(mode, event):
    with (source / f"{mode}.jsonl").open() as rows:
        for row in rows:
            data = json.loads(row)
            if data["id"] == event:
                return {"state": data, "payoutMultiplier": data["payoutMultiplier"] / 100}
    raise ValueError(event)


chrome = os.environ.get("CHROMIUM_EXECUTABLE")
screens.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1600, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("response", lambda response: errors.append(f"{response.status} {response.url}") if response.status >= 400 else None)
    page.route("**/bet/replay/sunset/1/scatter/900110",
               lambda route: route.fulfill(json=book("scatter", 900110)))
    page.goto(f"{base}/?replay=true&rgs_url={base}&game=sunset&mode=scatter&event=900110", wait_until="domcontentloaded")
    page.locator("#bootContinueBtn").click(timeout=45000)
    if page.locator(".intro").count():
        page.locator(".intro .cta").click()
    page.wait_for_function("window.__baba && document.querySelector('.beach-art img:last-child')", timeout=30000)
    print("Spine clips:", page.evaluate("window.__baba.player.skeleton.data.animations.map(a => a.name)"), flush=True)
    assert page.evaluate("document.querySelector('.frond-west').getAnimations().length === 1")
    assert page.evaluate("document.querySelector('.cloud-east').getAnimations().length === 1")
    page.screenshot(path=screens / "sunset-background-and-idle.png")
    print("Scene ready; motion layers and Spine loaded.", flush=True)

    page.locator("#spinBtn").click(timeout=30000)
    big = page.locator("[data-bigwin='1']")
    big.wait_for(timeout=45000)
    page.wait_for_function("window.__baba.player.animationState.getCurrent(0).animation.name === 'win-cheer'")
    canvas = big.locator(".stereo-coins")
    canvas.wait_for()
    page.wait_for_timeout(900)
    assert canvas.evaluate("(c) => c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some((v,i) => i % 4 === 3 && v > 0)")
    page.screenshot(path=screens / "sunset-big-win.png")
    print("Native replay: BIG triggers cheer and draws spinning coins.", flush=True)

    for name in ("SUPER", "MEGA", "EPIC", "SUNSET"):
        page.wait_for_function("name => document.querySelector('[data-bigwin-left]')?.dataset.bigwinLeft === name", arg=name)
        assert canvas.count() == 1
        print(f"Native replay: {name} keeps the fountain active.", flush=True)
    page.wait_for_timeout(950)
    page.screenshot(path=screens / "sunset-final-stage.png")
    big.click()
    big.wait_for(state="detached", timeout=15000)
    assert canvas.count() == 0
    assert page.evaluate("window.__baba.player.animationState.getCurrent(0).animation.name") == "animation"
    print("Closing celebration removes canvas and Spine is back in idle.", flush=True)

    with (source / "base.jsonl").open() as rows:
        ordinary = next(data for data in map(json.loads, rows)
                        if 0 < data["payoutMultiplier"] < 1500
                        and not any(event["type"] == "freeSpinTrigger" for event in data["events"]))
    event_id = ordinary["id"]
    page.route(f"**/bet/replay/sunset/1/base/{event_id}",
               lambda route: route.fulfill(json={"state": ordinary}))
    page.goto(f"{base}/?replay=true&rgs_url={base}&game=sunset&mode=base&event={event_id}")
    page.locator("#bootContinueBtn").click(timeout=45000)
    page.wait_for_function("window.__baba")
    page.locator("#spinBtn").click()
    page.wait_for_function("window.__baba.player.animationState.getCurrent(0).animation.name === 'win-nod'")
    page.wait_for_function("window.__baba.player.animationState.getCurrent(0).animation.name === 'animation'")
    print("Ordinary replay win plays a nod and returns to idle.", flush=True)
    assert not errors, errors
    print("Console errors: 0", flush=True)
    browser.close()
