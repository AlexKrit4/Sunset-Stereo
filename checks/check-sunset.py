from io import BytesIO
import json
import os
from pathlib import Path
import sys
from urllib.parse import urljoin
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageChops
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


def beach_poses(page, viewport, side=None):
    animations = page.evaluate("""() => document.getAnimations()
      .filter(a => a.effect.target.matches('.beach-layer'))
      .map(a => [a.animationName, a.effect.target.classList[1]])""")
    assert len(animations) == 12, animations
    fractions = {
        "beach-sway": (0, .39, .57, .16, .79, .275, .68),
        "beach-cloud": (0, .50, .25, .75, .125, .375, .625),
        "beach-foam": (0, .30, .71, .89, .15, .50, .80),
        "beach-glint": (0, .35, .65, .89, .175, .50, .77),
    }

    def pose(selector, fractions):
        return page.evaluate("""([selector, fractions]) => {
          const bounds = {};
          for (const animation of document.getAnimations()) {
            const target = animation.effect.target;
            if (!target.matches(selector)) continue;
            animation.pause();
            const time = animation.effect.getTiming();
            animation.currentTime = time.delay + time.duration * fractions[animation.animationName];
            const rect = target.getBoundingClientRect();
            bounds[target.classList[1]] = [rect.left, rect.top, rect.right, rect.bottom];
          }
          return bounds;
        }""", [selector, fractions])

    frames = []
    boxes = {}
    for index in range(max(map(len, fractions.values()))):
        rects = pose(".beach-layer", {name: steps[index] for name, steps in fractions.items()})
        for name, rect in rects.items():
            if side and not name.startswith(f"palm-{side}"):
                continue
            boxes.setdefault(name, []).append(rect)
        frames.append(Image.open(BytesIO(page.screenshot(
            path=screens / f"beach-{viewport}-pose-{index}.png", timeout=60000
        ))).convert("RGB"))
    style = page.add_style_tag(content=".beach-layer { visibility: hidden !important; }")
    plate = Image.open(BytesIO(page.screenshot(path=screens / f"beach-{viewport}-plate.png"))).convert("RGB")
    style.evaluate("(style) => style.remove()")
    reference = Image.open(screens / f"beach-{viewport}-original.png").convert("RGB")
    fixed = np.asarray(plate, dtype=np.int16)
    plate_delta = fixed - np.asarray(reference, dtype=np.int16)
    motion_deltas = [np.asarray(frame, dtype=np.int16) - fixed for frame in frames]

    def edge_jumps(delta, rect):
        left, top, right, bottom = map(round, rect)
        scores = {}
        for side, at, start, end, plane in (
            ("left", left, top, bottom, delta), ("right", right, top, bottom, delta),
            ("top", top, left, right, delta.transpose(1, 0, 2)),
            ("bottom", bottom, left, right, delta.transpose(1, 0, 2)),
        ):
            strip = plane[max(start, 0):min(end, plane.shape[0]), max(at - 4, 0):at + 5]
            if strip.shape[0] < 8 or strip.shape[1] < 9:
                continue
            gradient = np.abs(strip[:, 5:9].mean(axis=1) - strip[:, :4].mean(axis=1)).max(axis=1)
            scores[side] = round(float(np.percentile(gradient, 75)), 1)
        return scores

    visible = []
    audit = {}
    for name, rects in boxes.items():
        left, top = (max(0, int(min(rect[i] for rect in rects)) - 12) for i in (0, 1))
        right, bottom = (min(limit, int(max(rect[i] for rect in rects)) + 12)
                         for i, limit in ((2, plate.width), (3, plate.height)))
        if right <= left or bottom <= top:
            continue
        audit[name] = {
            "plate": edge_jumps(plate_delta, rects[0]),
            "motion": [edge_jumps(delta, rect) for delta, rect in zip(motion_deltas, rects)],
        }
        box = (left, top, right, bottom)
        base_crop = plate.crop(box)
        base_crop.save(screens / f"{viewport}-{name}-plate.png")
        crops = [frame.crop(box) for frame in frames]
        if viewport == "portrait" and not any(ImageChops.difference(base_crop, crop).getbbox() for crop in crops):
            continue
        assert any(ImageChops.difference(base_crop, crop).getbbox() for crop in crops), name
        assert any(ImageChops.difference(crops[0], crop).getbbox() for crop in crops[1:]), name
        visible.append(name)
        for index, crop in enumerate(crops):
            crop.save(screens / f"{viewport}-{name}-pose-{index}.png")
    if viewport == "desktop":
        assert len(visible) == len(animations), visible
        for corner_side, left, right in (("west", 0, 610), ("east", 990, 1600)):
            corner = (left, 0, right, 420)
            plate.crop(corner).save(screens / f"desktop-{corner_side}-corner-plate.png")
            for index, frame in enumerate(frames):
                frame.crop(corner).save(screens / f"desktop-{corner_side}-corner-pose-{index}.png")
    if side:
        assert set(visible) == {f"palm-{side}", f"palm-{side}-tip", f"palm-{side}-outer"}, visible
    (screens / f"beach-{viewport}-edge-audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(f"Beach {viewport} extreme crops and plate: {', '.join(visible)}.", flush=True)


def check_frond_strokes(page):
    assets = page.locator(".beach-art img").evaluate_all("(images) => images.map(image => image.currentSrc)")
    urls = {url.split("/")[-1].split("?")[0]: url for url in assets}

    def pixels(name, mode):
        with urlopen(urls[name], timeout=15) as response:
            return np.asarray(Image.open(BytesIO(response.read())).convert(mode))

    with urlopen(urljoin(urls["beach-plate.webp"], "beach-layers.json?" +
                         urls["beach-plate.webp"].split("?")[1]), timeout=15) as response:
        manifest = json.load(response)
    layers = manifest["layers"]
    art_width, art_height = manifest["size"]
    plate = pixels("beach-plate.webp", "RGB")
    for name, rect in layers.items():
        if not name.startswith("palm-") or len(rect) != 6:
            continue
        x, y, width, height, _, pivot_y = rect
        sprite = pixels(f"{name}.png", "RGBA")
        below_joint = np.arange(height)[:, None] > pivot_y + 100
        ink = (sprite[..., 3] > 240) & (sprite[..., :3].max(axis=2) < 75) & below_joint
        if name.endswith("-outer"):
            # The roof has its own dark strokes where it passes behind the leaves.
            ref_x = (x + np.arange(width)) * 1024 / art_width
            ref_y = (y + np.arange(height))[:, None] * 578 / art_height
            if name == "palm-west-outer":
                ink &= (ref_y < 75.5 + (ref_x - 13) * .455) | (ref_x >= 107)
            else:
                ink &= (ref_y < 111 - (ref_x - 1021) * .46) | (ref_x <= 951)
        background = plate[y:y + height, x:x + width]
        retained = ink & (background.max(axis=2) < 80)
        assert ink.sum() > 100 and not retained.any(), (name, int(ink.sum()), int(retained.sum()))
        print(f"{name}: {ink.sum()} dark frond pixels checked; 0 retained on the plate below the joint.", flush=True)


chrome = os.environ.get("CHROMIUM_EXECUTABLE")
screens.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1600, "height": 900})
    page.add_init_script("""(() => {
      const { clearRect, drawImage } = CanvasRenderingContext2D.prototype;
      window.coinPeaks = {};
      window.biggestCoin = 0;
      let coins = 0;
      CanvasRenderingContext2D.prototype.clearRect = function (...args) {
        if (this.canvas.classList.contains('stereo-coins')) coins = 0;
        return clearRect.apply(this, args);
      };
      CanvasRenderingContext2D.prototype.drawImage = function (...args) {
        if (this.canvas.classList.contains('stereo-coins')) {
          const stage = this.canvas.parentElement.dataset.bigwinLeft;
          window.coinPeaks[stage] = Math.max(++coins, window.coinPeaks[stage] || 0);
          window.biggestCoin = Math.max(window.biggestCoin, args[7]);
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
    page.wait_for_function("window.__baba && document.querySelectorAll('.beach-art img').length === 17", timeout=30000)
    assert page.locator('.beach-layer[class*="-joint"]').count() == 4
    check_frond_strokes(page)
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
    page.evaluate("document.getAnimations().filter(a => a.effect.target.matches('.beach-layer')).forEach(a => { a.pause(); a.currentTime = a.effect.getTiming().delay; })")
    rest = page.screenshot(path=screens / "beach-rest.png")
    page.emulate_media(reduced_motion="reduce")
    assert not page.locator(".beach-art").is_visible()
    original = page.screenshot(path=screens / "beach-original.png")
    Image.open(BytesIO(original)).save(screens / "beach-desktop-original.png")
    page.emulate_media(reduced_motion="no-preference")
    assert rest != original
    for region, clip in clips.items():
        page.screenshot(path=screens / f"beach-{region}-rest.png", clip=clip)
    assert page.evaluate("""() => {
      const animations = document.getAnimations().filter(a => a.effect.target.matches('.beach-layer'));
      return animations.length === 12 && animations.every(a => {
        a.pause();
        const { delay, duration } = a.effect.getTiming();
        a.currentTime = delay;
        const before = getComputedStyle(a.effect.target).transform;
        a.currentTime = delay + duration * .35;
        return before !== getComputedStyle(a.effect.target).transform;
      });
    }""")
    for region, clip in clips.items():
        page.screenshot(path=screens / f"beach-{region}-moving.png", clip=clip)
    beach_poses(page, "desktop")
    page.set_viewport_size({"width": 390, "height": 844})
    show_original = page.add_style_tag(content=".beach-motion { visibility: hidden !important; }")
    page.screenshot(path=screens / "beach-portrait-original.png", timeout=60000)
    show_original.evaluate("(style) => style.remove()")
    beach_poses(page, "portrait")
    for side, edge in (("west", "left"), ("east", "right")):
        crop_style = page.add_style_tag(content=f"""
          .beach-art {{ left: auto; right: auto; {edge}: -55px; transform: translateY(-50%); }}
          html.cartoon-ui {{ background-position: {edge} -55px center; }}
        """)
        viewport = f"portrait-{side}"
        show_original = page.add_style_tag(content=".beach-motion { visibility: hidden !important; }")
        page.screenshot(path=screens / f"beach-{viewport}-original.png", timeout=60000)
        show_original.evaluate("(style) => style.remove()")
        beach_poses(page, viewport, side)
        crop_style.evaluate("(style) => style.remove()")
    page.set_viewport_size({"width": 1600, "height": 900})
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
    page.evaluate("document.fonts.ready")
    counter_boxes = big.locator(".amount").evaluate("""amount => {
      const sample = amount.cloneNode();
      sample.removeAttribute('id');
      sample.style.visibility = 'hidden';
      amount.parentElement.append(sample);
      const range = document.createRange();
      range.selectNodeContents(sample);
      const boxes = ['$111.11', '$888.88', '$1,111.11'].map(text => {
        sample.textContent = text;
        range.selectNodeContents(sample);
        const {width, x} = range.getBoundingClientRect();
        const box = sample.getBoundingClientRect();
        return [width, x + width / 2, box.width, box.height];
      });
      sample.remove();
      return boxes;
    }""")
    assert abs(counter_boxes[0][0] - counter_boxes[1][0]) < .05, counter_boxes
    assert all(all(abs(a - b) < .05 for a, b in zip(box[1:], counter_boxes[0][1:]))
               for box in counter_boxes[1:]), counter_boxes
    print("Big Win counter: equal digit widths and stable centered box as the amount changes.", flush=True)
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
    assert 85 <= peaks[-1] <= 156, peaks
    biggest_coin = page.evaluate("window.biggestCoin")
    assert 95 <= biggest_coin <= 99, biggest_coin
    print(f"Largest drawn coin: {biggest_coin:.1f} CSS px.", flush=True)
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
