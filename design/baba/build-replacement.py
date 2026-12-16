import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image


directory = Path(__file__).parent
image = Image.open(sys.argv[1]).convert("RGB")
scale = image.width / 700
rgb = np.asarray(image, dtype=np.float32)
background = np.median(rgb[0], axis=0)
ink = (np.min(rgb, axis=2) < 220).astype(np.uint8)
_, labels, stats, _ = cv2.connectedComponentsWithStats(ink)
subject = (labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
_, holes, regions, _ = cv2.connectedComponentsWithStats(1 - subject)
for index, (x, y, w, h, _) in enumerate(regions[1:], start=1):
    if x > 0 and x + w < image.width and y > 0 and y + h < 162 * scale:
        subject[holes == index] = 1
core = cv2.erode(subject, np.ones((5, 5), np.uint8)) != 0
_, nearest = cv2.distanceTransformWithLabels(
    (~core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
)
edge_color = rgb[core][nearest - 1]
contrast = edge_color - background
alpha = np.clip(((rgb - background) * contrast).sum(axis=2) /
                np.maximum((contrast ** 2).sum(axis=2), 1), 0, 1)
alpha[core] = 1
alpha[cv2.dilate(subject, np.ones((5, 5), np.uint8)) == 0] = 0
rgb[~core] = edge_color[~core]
rgba = Image.fromarray(np.dstack((rgb * alpha[..., None], alpha * 255)).round().astype(np.uint8))


def outline(knots, y):
    ys, xs = np.array(knots).T
    slopes = np.gradient(xs, ys)
    idx = np.clip(np.searchsorted(ys, y) - 1, 0, len(ys) - 2)
    step = ys[idx + 1] - ys[idx]
    t = np.clip((y - ys[idx]) / step, 0, 1)
    return ((2*t**3 - 3*t**2 + 1) * xs[idx] + (-2*t**3 + 3*t**2) * xs[idx + 1]
            + (t**3 - 2*t**2 + t) * step * slopes[idx] + (t**3 - t**2) * step * slopes[idx + 1])


xx = np.arange(image.width)[None, :] / scale
yy = np.arange(image.height)[:, None] / scale
source = np.asarray(rgba)
body = source.copy()


def cut_arm(direction, start, end, hip, arm, hip_join, arm_join, skin):
    body_edge = direction * (xx - outline(hip, yy))
    arm_edge = -direction * (xx - outline(arm, yy))
    band = (yy >= start) & (yy < end)
    redraw = (yy >= hip_join[0]) & (yy < hip_join[1])
    keep = np.clip(body_edge * scale + .5, 0, 1)
    body[:] = np.where(band[..., None], (body * keep[..., None]).round(), body)
    paint = np.clip((13 - body_edge) / 5, 0, 1) * redraw
    fill = np.clip((body_edge - 5.5) * scale + .5, 0, 1)
    color = 16 + fill[..., None] * (np.array(skin) - 16)
    body[..., :3] = (body[..., :3] * (1 - paint[..., None]) +
                    color * (paint * keep)[..., None]).round()
    body[..., 3] = (body[..., 3] * (1 - paint) + 255 * paint * keep).round()
    cutoff = np.clip(arm_edge * scale + .5, 0, 1) * np.clip((yy - start + 15) / 10, 0, 1) * (yy < end)
    result = (source * cutoff[..., None]).round().astype(np.uint8)
    arm_stroke = np.clip((yy - arm_join[0]) / 4, 0, 1) * np.clip((arm_join[1] - yy) / 4, 0, 1)
    stroke = np.clip((4.5 - arm_edge) * scale + .5, 0, 1) * arm_stroke
    result[..., :3] = (result[..., :3] * (1 - stroke[..., None]) +
                       16 * (stroke * cutoff)[..., None]).round()
    result[..., 3] = (result[..., 3] * (1 - stroke) + 255 * stroke * cutoff).round()
    return Image.fromarray(result)


near = cut_arm(1, 220, 420,
    [(220, 306), (239, 300), (270, 320), (280, 318), (292, 303),
     (310, 289), (331, 275), (348, 267), (363, 263.5), (374, 264),
     (387, 267.5), (403, 272.5), (420, 279.5)],
    [(205, 306), (241, 305), (272, 305), (288, 302), (300, 300),
     (320, 284), (340, 273), (360, 264), (374, 265), (385, 261),
     (400, 260), (419, 254)],
    (292, 404), (296, 375), (241, 171, 119))
far = cut_arm(-1, 266, 429,
    [(266, 402), (282, 394), (306, 401), (336, 412), (365, 423), (389, 424),
     (402, 420), (412, 418), (429, 413)],
    [(251, 425), (266, 399), (284, 392), (308, 398), (339, 408),
     (365, 417), (383, 421), (399, 421), (410, 423), (418, 425), (428, 435)],
    (297, 400), (265, 411), (201, 128, 87))

suit_edge = outline([(260, 401), (265, 399), (274, 396), (283, 393.5),
                     (292, 396), (299, 398), (304, 397), (311, 393),
                     (320, 389), (327, 385)], yy) - xx
suit_matte = np.clip(suit_edge * scale + .5, 0, 1)
suit_blend = np.clip((yy - 260) / 4, 0, 1) * np.clip((303 - yy) / 6, 0, 1)
body[:] = (body * (1 - suit_blend + suit_blend * suit_matte)[..., None]).round()
suit_band = np.clip((yy - 260) / 4, 0, 1) * np.clip((327 - yy) / 7, 0, 1)
suit_paint = (np.clip(suit_edge * scale + .5, 0, 1) *
              np.clip((16 - suit_edge) / 3, 0, 1) * suit_band)
suit_fill = np.clip((suit_edge - 4.5) * scale + .5, 0, 1)
suit_ink = 16 + suit_fill[..., None] * (np.array((197, 34, 37)) - 16)
body[..., :3] = (body[..., :3] * (1 - suit_paint[..., None]) +
                 suit_ink * suit_paint[..., None] * (body[..., 3, None] / 255)).round()
art = {"arm-far": far, "character": Image.fromarray(body), "arm-near": near}

bones = []
positions = {}


def bone(name, parent, x, y):
    px, py = positions.get(parent, (0, 0))
    data = {"name": name, "x": round((x - px) * scale, 3), "y": round((py - y) * scale, 3)}
    if parent:
        data["parent"] = parent
    positions[name] = (x, y)
    bones.append(data)


bone("root", None, 0, 0)
bone("stance", "root", 350, 690)
bone("hips", "stance", 350, 332)
bone("chest", "hips", 352, 328)
bone("head", "chest", 325, 172)
bone("hair", "head", 325, 105)
bone("hair-tips", "hair", 323, 128)
bone("arm-near", "chest", 289, 197)
bone("forearm-near", "arm-near", 283, 285)
bone("arm-far", "chest", 406, 266)
bone("forearm-far", "arm-far", 427, 328)
indices = {data["name"]: index for index, data in enumerate(bones)}


def smooth(low, high, value):
    t = max(0, min(1, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def weights(part, x, y):
    if part != "character":
        near = part == "arm-near"
        stem = smooth(223, 259, y) if near else smooth(265, 297, y)
        elbow = smooth(266, 301, y) if near else smooth(308, 343, y)
        return {"chest": 1 - stem, part: stem * (1 - elbow),
                part.replace("arm-", "forearm-"): stem * elbow}
    upper = 1 - smooth(275, 318, y)
    hips = 1 - smooth(440, 582, y)
    head = 1 - smooth(158, 185, y)
    outer_hair = max(1 - smooth(278, 299, x), smooth(386, 409, x))
    hair_tip = outer_hair * smooth(110, 153, y) * (1 - smooth(161, 175, y))
    torso = (1 - upper) * (1 - head)
    return {
        "stance": torso * (1 - hips),
        "hips": torso * hips,
        "chest": upper * (1 - head),
        "head": head * (1 - hair_tip),
        "hair-tips": head * hair_tip,
    }


def mesh(part, left, top, width, height):
    cols, rows = int(width / 14) + 2, int(height / 14) + 2
    uvs, vertices, triangles = [], [], []
    for row in range(rows):
        for col in range(cols):
            u, v = col / (cols - 1), row / (rows - 1)
            uvs.extend((round(u, 6), round(v, 6)))
            x, y = (left + u * width) / scale, (top + v * height) / scale
            influences = [(name, weight) for name, weight in weights(part, x, y).items() if weight > .0001]
            total = sum(weight for _, weight in influences)
            vertices.append(len(influences))
            for name, weight in influences:
                px, py = positions[name]
                vertices.extend((indices[name], round((x - px) * scale, 3),
                                 round((py - y) * scale, 3), round(weight / total, 6)))
            if row and col:
                br = row * cols + col
                triangles.extend((br - cols - 1, br - 1, br, br - cols - 1, br, br - cols))
    return {"type": "mesh", "uvs": uvs, "triangles": triangles, "vertices": vertices,
            "width": width, "height": height}


sprites = []
attachments = {}
for part, sprite in art.items():
    l, t, r, b = sprite.getbbox()
    l, t, r, b = l - 2, t - 2, r + 2, b + 2
    sprites.append((part, sprite.crop((l, t, r, b))))
    attachments[part] = {part: mesh(part, l, t, r - l, b - t)}


def clip(duration, poses, breath=0):
    tracks = {}
    for name, keys in poses.items():
        keys = [(0, 0), *keys, (duration, 0)]
        tracks[name] = {"rotate": [
            {"time": time, "angle": angle, **({"curve": .3, "c3": .7} if time != duration else {})}
            for time, angle in keys
        ]}
    if breath:
        tracks["chest"]["scale"] = [
            {"x": 1, "y": 1, "curve": .35, "c3": .65},
            {"time": duration * .42, "x": 1 + breath, "y": 1 + breath / 2, "curve": .35, "c3": .65},
            {"time": duration, "x": 1, "y": 1},
        ]
    return {"bones": tracks}


rig = {
    "skeleton": {"spine": "3.8.99"},
    "bones": bones,
    "slots": [{"name": part, "bone": "root", "attachment": part} for part in art],
    "skins": [{"name": "default", "attachments": attachments}],
    "animations": {
        "animation": clip(5.6, {
            "stance": [(1.9, -1.1), (3.9, 1.0)],
            "hips": [(1.7, -1.65), (3.7, 1.45)],
            "chest": [(1.65, 1.05), (3.5, -.8)],
            "head": [(1.6, -3.4), (3.5, 2.75), (4.65, -.8)],
            "hair-tips": [(1.85, 1.1), (3.95, -1.25)],
            "forearm-near": [(1.95, -2), (3.8, 1.3)],
            "forearm-far": [(2.35, 1.2), (4.1, -1.7)],
        }, breath=.015),
        "win-nod": clip(1.25, {
            "chest": [(.28, 1.3), (.55, -1), (.84, .4)],
            "head": [(.19, 5), (.45, -7.4), (.73, 3.2)],
            "hair-tips": [(.28, -1.3), (.55, 1.6), (.8, -.5)],
            "forearm-near": [(.44, -2.75)],
        }),
        "win-cheer": clip(2.55, {
            "stance": [(.46, -.75), (1.02, .85), (1.65, -.45)],
            "chest": [(.45, 2.6), (.92, -.9), (1.48, 1.85)],
            "head": [(.46, 5.9), (.91, -3.2), (1.42, 5.2), (1.88, -2)],
            "hair-tips": [(.57, -2.2), (1.01, 1.7), (1.57, -1.5), (2, .6)],
            "arm-near": [(.49, -4), (1.02, -1.5), (1.54, -4.5), (2.04, -1)],
            "forearm-near": [(.54, -5.5), (1.07, -2), (1.58, -5), (2.09, -1)],
            "arm-far": [(.53, 3.8), (1.09, 1.5), (1.6, 3.25)],
            "forearm-far": [(.58, 4.5), (1.08, 2), (1.65, 4)],
        }, breath=.019),
    },
}
rig["animations"]["animation"]["bones"]["hips"]["translate"] = [
    {"time": time, "x": x * scale, "y": 0, **({"curve": .3, "c3": .7} if time < 5.6 else {})}
    for time, x in ((0, 0), (1.7, -4), (3.7, 4), (5.6, 0))
]
width = sum(sprite.width + 2 for _, sprite in sprites)
height = max(sprite.height for _, sprite in sprites)
atlas = Image.new("RGBA", (width, height))
layout = [f"stereo-girl-v6.png\nsize: {width}, {height}\nformat: RGBA8888\n"
          "filter: Linear,Linear\nrepeat: none\n"]
x = 0
for part, sprite in sprites:
    atlas.paste(sprite, (x, 0))
    size = f"{sprite.width}, {sprite.height}"
    layout.append(f"{part}\n  rotate: false\n  xy: {x}, 0\n  size: {size}\n"
                  f"  orig: {size}\n  offset: 0, 0\n  index: -1\n")
    x += sprite.width + 2
atlas.save(directory / "stereo-girl-v6.png", optimize=True)
(directory / "stereo-girl-v6.json").write_text(json.dumps(rig, separators=(",", ":")) + "\n")
(directory / "stereo-girl-v6.atlas").write_text("".join(layout))
