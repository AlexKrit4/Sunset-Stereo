import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter


directory = Path(__file__).parent
inputs = Path(sys.argv[1])
plate = Image.open(inputs / "plate-gen-169.png").convert("RGB")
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

still.convert("RGB").save(directory / "beach-still.webp", quality=93, method=6)
(directory / "beach-layers.json").write_text(json.dumps({"size": [width, height], "layers": layers}, indent=2) + "\n")
