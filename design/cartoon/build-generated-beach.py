import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter


directory = Path(__file__).parent
inputs = Path(sys.argv[1])
plate = Image.open(inputs / "plate2-gen.png").convert("RGB")
width, height = 3408, 1917
scale = width / plate.width
plate = plate.resize((width, height), Image.Resampling.LANCZOS)
plate = plate.filter(ImageFilter.UnsharpMask(radius=1.25, percent=40, threshold=3))
plate.save(directory / "beach-plate.webp", quality=94, method=6)
still = plate.convert("RGBA")
layers = {}


def save(name, sprite, origin, anchor=None, static=False):
    box = sprite.getbbox()
    sprite = sprite.crop(box)
    x, y = origin[0] + box[0], origin[1] + box[1]
    layers[name] = [x, y, *sprite.size]
    if anchor is not None:
        layers[name] += [anchor[0] - x, anchor[1] - y]
    if anchor is not None or static:
        still.alpha_composite(sprite, (x, y))
    sprite.save(directory / f"{name}.png", optimize=True)


def crown(side, root, target, cap_outline, lean=0):
    art = np.array(Image.open(inputs / f"palm-{side}-gen.png").convert("RGBA"))
    alpha = art[..., 3]
    _, labels, stats, _ = cv2.connectedComponentsWithStats((alpha >= 32).astype(np.uint8))
    subject = labels == (1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])))
    edge = cv2.dilate(subject.astype(np.uint8), np.ones((3, 3), np.uint8)) != 0
    alpha[~edge] = 0
    cap_mask = np.zeros(alpha.shape, np.uint8)
    cv2.fillPoly(cap_mask, [np.array(cap_outline, dtype=np.int32)], 1)
    cap = art.copy()
    cap[..., 3] *= cap_mask
    alpha[cap_mask != 0] = 0
    factor = scale * .43
    size = tuple(round(n * factor) for n in art.shape[1::-1])
    anchor = tuple(round(n * scale) for n in target)
    origin = tuple(a - round(p * factor) for a, p in zip(anchor, root))

    def align(pixels):
        sprite = Image.fromarray(pixels).resize(size, Image.Resampling.LANCZOS)
        if lean:
            sprite = sprite.transform(size, Image.Transform.AFFINE,
                                      (1, -lean, lean * root[1] * factor, 0, 1, 0),
                                      Image.Resampling.BICUBIC)
        return sprite

    save(f"palm-{side}", align(art), origin, anchor)
    save(f"palm-{side}-joint", align(cap), origin, static=True)


def foregrounds(source, minimum_area):
    alpha = source[..., 3]
    count, labels, stats, _ = cv2.connectedComponentsWithStats((alpha >= 32).astype(np.uint8))
    for label in range(1, count):
        if stats[label, cv2.CC_STAT_AREA] < minimum_area:
            continue
        subject = np.uint8(labels == label)
        edge = cv2.dilate(subject, np.ones((3, 3), np.uint8)) != 0
        sprite = source.copy()
        sprite[..., 3][~edge] = 0
        yield Image.fromarray(sprite).crop(Image.fromarray(sprite[..., 3]).getbbox())


def white_matte(path):
    rgb = np.array(Image.open(path).convert("RGB"), dtype=np.float32)
    background = np.median(rgb[0], axis=0)
    dark = np.min(rgb, axis=2) < 225
    _, labels, stats, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8))
    subject = labels == (1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    core = cv2.erode(subject.astype(np.uint8), np.ones((5, 5), np.uint8)) != 0
    _, nearest = cv2.distanceTransformWithLabels(
        (~core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    foreground = rgb[core][nearest - 1]
    ink = foreground - background
    alpha = np.clip(((rgb - background) * ink).sum(axis=2) /
                    np.maximum((ink ** 2).sum(axis=2), 1), 0, 1)
    alpha[core] = 1
    alpha[cv2.dilate(subject.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0] = 0
    rgb[~core] = foreground[~core]
    return np.dstack((rgb, np.round(alpha * 255))).astype(np.uint8)


def place(name, sprite, x, y, w, *, flip=False, bush=False):
    if flip:
        sprite = sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    sprite = sprite.resize((round(w * scale), round(w * scale * sprite.height / sprite.width)),
                           Image.Resampling.LANCZOS)
    origin = round(x * scale), round(y * scale)
    pivot = (origin[0] + sprite.width // 2, origin[1] + sprite.height) if bush else None
    save(name, sprite, origin, pivot, static=not bush)


clouds = list(foregrounds(np.array(Image.open(inputs / "clouds-blue-gen.png").convert("RGBA")), 10000))
for name, sprite, x, y, w, flip in zip(
    ("cloud-west", "cloud-east", "cloud-mid-west", "cloud-mid-east", "cloud-high"),
    clouds, (225, 1055, 300, 1002, 550), (219, 217, 138, 146, 100),
    (334, 309, 225, 225, 405), (False, True, False, True, False), strict=True
):
    place(name, sprite, x, y, w, flip=flip)

crown("west", (780, 344), (250, -8), [(755,192),(782,194),(798,207),(803,297),
      (799,343),(782,350),(754,338),(754,285),(751,230)])
crown("east", (769, 373), (1330, -18), [(750,356),(776,356),(807,371),(813,389),
      (803,425),(817,576),(805,597),(742,597),(728,580),(738,530),(752,456),
      (750,411),(732,390),(737,369)], lean=.31)

x0, y0, x1, y1 = (round(n * scale) for n in (550, 521, 980, 702))
surf = np.asarray(plate.crop((x0, y0, x1, y1))).astype(float)
yy, xx = np.mgrid[-1:1:complex(surf.shape[0]), -1:1:complex(surf.shape[1])]
warm = np.clip((surf[..., 0] - surf[..., 2] - 45) / 140, 0, 1)
warm *= np.clip((surf[..., 1] - 96) / 155, 0, 1)
envelope = np.clip(1 - xx ** 2, 0, 1) ** 2 * np.clip(1 - yy ** 2, 0, 1) ** 2
glint = np.dstack((np.clip(surf + [24, 35, 48], 0, 255), 125 * warm * envelope))
save("water-glint", Image.fromarray(glint.astype(np.uint8)), (x0, y0))

big, = foregrounds(white_matte(inputs / "bush-big-gen.png"), 10000)
small, = foregrounds(np.array(Image.open(inputs / "bush-small-gen.png").convert("RGBA")), 10000)
for name, sprite, x, y, w, flip in (
    ("bush-west-deck", small, 120, 579, 167, False),
    ("bush-east-deck", small, 1252, 575, 173, True),
    ("bush-west-corner", big, -117, 615, 363, False),
    ("bush-east-corner", big, 1311, 619, 353, True),
):
    place(name, sprite, x, y, w, flip=flip, bush=True)

still.convert("RGB").save(directory / "beach-still.webp", quality=93, method=6)
(directory / "beach-layers.json").write_text(json.dumps({"size": [width, height], "layers": layers}, indent=2) + "\n")
