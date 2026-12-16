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
    page.add_init_script("""(() => {
      const { clearRect, drawImage } = CanvasRenderingContext2D.prototype;
      window.coinPeaks = {};
      let coins = 0;
      CanvasRenderingContext2D.prototype.clearRect = function (...args) {
        if (this.canvas.classList.contains('stereo-coins')) coins = 0;
        return clearRect.apply(this, args);
      };
      CanvasRenderingContext2D.prototype.drawImage = function (...args) {
        if (this.canvas.classList.contains('stereo-coins')) {
          const stage = this.canvas.parentElement.dataset.bigwinLeft;
          window.coinPeaks[stage] = Math.max(++coins, window.coinPeaks[stage] || 0);
        }
        return drawImage.apply(this, args);
      };
    })()""")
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
    page.wait_for_function("window.__baba && document.querySelectorAll('.beach-art img').length === 7", timeout=30000)
    print("Spine clips:", page.evaluate("window.__baba.player.skeleton.data.animations.map(a => a.name)"), flush=True)
    assert page.evaluate("""() => {
      const { skeleton } = window.__baba.player;
      const hair = skeleton.findBone('hair');
      const head = skeleton.findBone('head');
      const anchored = ['hair', 'bone30', 'bone31', 'bone38', 'bone39']
        .map(name => skeleton.findBone(name).data.index);
      const meshBones = skeleton.findSlot('Hair').getAttachment().bones;
      for (let i = 0; i < meshBones.length;) {
        const count = meshBones[i++];
        for (let end = i + count; i < end; i++) {
          let bone = skeleton.bones[meshBones[i]];
          while (bone && bone !== hair) bone = bone.parent;
          if (bone !== hair) return false;
        }
      }
      return hair.parent.parent === head &&
        skeleton.data.animations.every(clip => !clip.timelines.some(track => anchored.includes(track.boneIndex)));
    }""")
    print("Spine hair mesh follows the head; hair roots have no independent animation tracks.", flush=True)
    clips = {
        "palm": {"x": 253, "y": 65, "width": 182, "height": 245},
        "cloud": {"x": 834, "y": 157, "width": 346, "height": 101},
        "surf": {"x": 848, "y": 612, "width": 420, "height": 100},
    }
    scenery_only = page.add_style_tag(content="#app, .cartoon-ambience, #baba { visibility: hidden !important; }")
    page.evaluate("document.getAnimations().filter(a => a.effect.target.matches('.beach-layer')).forEach(a => { a.pause(); a.currentTime = 0; })")
    rest = page.screenshot(path=screens / "beach-rest.png")
    page.emulate_media(reduced_motion="reduce")
    assert not page.locator(".beach-art").is_visible()
    original = page.screenshot(path=screens / "beach-original.png")
    page.emulate_media(reduced_motion="no-preference")
    assert rest != original
    for region, clip in clips.items():
        page.screenshot(path=screens / f"beach-{region}-rest.png", clip=clip)
    assert page.evaluate("""() => {
      const animations = document.getAnimations().filter(a => a.effect.target.matches('.beach-layer'));
      return animations.length === 6 && animations.every(a => {
        a.pause();
        a.currentTime = 0;
        const before = getComputedStyle(a.effect.target).transform;
        a.currentTime = a.effect.getTiming().duration * .35;
        return before !== getComputedStyle(a.effect.target).transform;
      });
    }""")
    for region, clip in clips.items():
        page.screenshot(path=screens / f"beach-{region}-moving.png", clip=clip)
    page.evaluate("document.getAnimations().filter(a => a.effect.target.matches('.beach-layer')).forEach(a => a.play())")
    scenery_only.evaluate("(style) => style.remove()")
    print("Beach PNG layers loaded and animate independently; reduced motion shows the original.", flush=True)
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
    text_styles = """win => ['.titles', '.amount'].map(selector => {
      const text = getComputedStyle(win.querySelector(selector));
      const coins = getComputedStyle(win.querySelector('.stereo-coins'));
      return [Number.parseFloat(text.fontSize), Number(text.zIndex) > Number(coins.zIndex)];
    })"""
    previous = big.evaluate(text_styles)
    print("Native replay: BIG triggers cheer and draws spinning coins.", flush=True)

    for name in ("SUPER", "MEGA", "EPIC", "SUNSET"):
        page.wait_for_function("name => document.querySelector('[data-bigwin-left]')?.dataset.bigwinLeft === name", arg=name)
        assert canvas.count() == 1
        current = big.evaluate(text_styles)
        assert all(size > prev_size and above for (size, above), (prev_size, _) in zip(current, previous)), current
        previous = current
        print(f"Native replay: {name} keeps the fountain active.", flush=True)
        if name != "SUNSET":
            page.wait_for_timeout(1100)
            page.screenshot(path=screens / f"sunset-{name.lower()}-win.png")
    page.wait_for_timeout(2900)
    page.screenshot(path=screens / "sunset-final-stage.png")
    peaks = page.evaluate("['BIG', 'SUPER', 'MEGA', 'EPIC', 'SUNSET'].map(stage => window.coinPeaks[stage])")
    assert all(isinstance(peak, int) for peak in peaks) and all(a < b for a, b in zip(peaks, peaks[1:])), peaks
    assert peaks[-1] >= 100 and peaks[-1] <= 240, peaks
    print("Peak coins drawn per frame (BIG → SUNSET):", peaks, flush=True)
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
