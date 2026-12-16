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
left, top, right, bottom = rgba.getbbox()
width, height = right - left + 4, bottom - top + 4
left, top = left - 2, top - 2
rgba = rgba.crop((left, top, left + width, top + height))
rgba.save(directory / "stereo-girl.png", optimize=True)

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
bone("chest", "stance", 352, 328)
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


def weights(x, y):
    upper = 1 - smooth(289, 392, y)
    head = 1 - smooth(158, 185, y)
    outer_hair = max(1 - smooth(278, 299, x), smooth(386, 409, x))
    hair_tip = outer_hair * smooth(110, 153, y) * (1 - smooth(161, 175, y))
    shoulder = np.interp(y, (185, 220, 267, 285, 315, 349, 399),
                         (308, 307, 302, 307, 292, 273, 260))
    near = (1 - smooth(shoulder - 4, shoulder + 3, x)) * smooth(174, 208, y) * (1 - smooth(420, 438, y))
    far_edge = np.interp(y, (259, 284, 313, 348, 409), (407, 395, 404, 416, 420))
    far = smooth(far_edge - 1, far_edge + 6, x) * smooth(252, 283, y) * (1 - smooth(424, 444, y))
    near_elbow = smooth(266, 301, y)
    far_elbow = smooth(308, 343, y)
    torso = (1 - near - far) * (1 - head)
    return {
        "stance": torso * (1 - upper),
        "chest": torso * upper,
        "head": head * (1 - hair_tip),
        "hair-tips": head * hair_tip,
        "arm-near": near * (1 - head) * (1 - near_elbow),
        "forearm-near": near * (1 - head) * near_elbow,
        "arm-far": far * (1 - head) * (1 - far_elbow),
        "forearm-far": far * (1 - head) * far_elbow,
    }


cols, rows = 37, 101
uvs, vertices, triangles = [], [], []
for row in range(rows):
    for col in range(cols):
        u, v = col / (cols - 1), row / (rows - 1)
        uvs.extend((round(u, 6), round(v, 6)))
        x, y = (left + u * width) / scale, (top + v * height) / scale
        influences = [(name, weight) for name, weight in weights(x, y).items() if weight > .0001]
        total = sum(weight for _, weight in influences)
        vertices.append(len(influences))
        for name, weight in influences:
            px, py = positions[name]
            vertices.extend((indices[name], round((x - px) * scale, 3),
                             round((py - y) * scale, 3), round(weight / total, 6)))
        if row and col:
            br = row * cols + col
            triangles.extend((br - cols - 1, br - 1, br, br - cols - 1, br, br - cols))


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
    "skeleton": {"spine": "3.8.99", "width": width, "height": height},
    "bones": bones,
    "slots": [{"name": "character", "bone": "root", "attachment": "stereo-girl"}],
    "skins": [{"name": "default", "attachments": {"character": {"stereo-girl": {
        "type": "mesh", "uvs": uvs, "triangles": triangles, "vertices": vertices,
        "width": width, "height": height,
    }}}}],
    "animations": {
        "animation": clip(5.6, {
            "stance": [(1.9, -.65), (3.9, .6)],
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
(directory / "stereo-girl.json").write_text(json.dumps(rig, separators=(",", ":")) + "\n")
(directory / "stereo-girl.atlas").write_text(
    f"stereo-girl.png\nsize: {width}, {height}\nformat: RGBA8888\n"
    f"filter: Linear,Linear\nrepeat: none\nstereo-girl\n  rotate: false\n  xy: 0, 0\n"
    f"  size: {width}, {height}\n  orig: {width}, {height}\n  offset: 0, 0\n  index: -1\n"
)
