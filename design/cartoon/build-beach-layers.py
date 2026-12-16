import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter


directory = Path(__file__).parent
source_path = Path(sys.argv[1]) if len(sys.argv) > 1 else directory / "beach-scene6.jpg"
original = Image.open(source_path).convert("RGB")
width, height = original.size
source = np.asarray(original)
plate = source.copy()
sx, sy = width / 1024, height / 578
atlas = {}


def point(x, y):
    return round(x * sx), round(y * sy)


def polygon(roi, points):
    x, y, right, bottom = roi
    mask = np.zeros((bottom - y, right - x), dtype=np.uint8)
    vertices = np.array([point(*p) for p in points], dtype=np.int32) - [x, y]
    cv2.fillPoly(mask, [vertices.astype(np.int32)], 1)
    return mask


def bounds(x, y, right, bottom):
    return (*point(x, y), *point(right, bottom))


def region(roi):
    x, y, right, bottom = roi
    return np.s_[y:bottom, x:right]


def save(name, roi, alpha, colors, pivot=None):
    alpha = np.uint8(np.rint(np.clip(alpha, 0, 1) * 255))
    sprite = Image.fromarray(np.dstack((np.uint8(np.clip(colors, 0, 255)), alpha)))
    crop = sprite.getbbox()
    sprite.crop(crop).save(directory / f"{name}.png", optimize=True)
    left, top, right, bottom = crop
    x, y = roi[:2]
    atlas[name] = [x + left, y + top, right - left, bottom - top]
    if pivot:
        px, py = point(*pivot)
        atlas[name] += [px - x - left, py - y - top]


def sky_fit(pixels, exclude):
    h, w = exclude.shape
    yy, xx = np.mgrid[-1:1:complex(h), -1:1:complex(w)]
    grid = np.stack((np.ones_like(xx), xx, yy, xx*yy, xx**2, yy**2, yy**3), axis=-1)
    sample = (~exclude)[::5, ::5]
    x = grid[::5, ::5][sample]
    y = pixels[::5, ::5][sample]
    weights = np.ones(len(y))
    for _ in range(5):
        coefficients = np.linalg.lstsq(x * weights[:, None], y * weights[:, None], rcond=None)[0]
        residual = np.linalg.norm(x @ coefficients - y, axis=1)
        weights = np.minimum(1, 7 / np.maximum(residual, 1))
    return np.clip(grid @ coefficients, 0, 255)


def cloud(name, box, outline):
    roi = bounds(*box)
    area = region(roi)
    pixels = plate[area].astype(float)
    mask = polygon(roi, outline).astype(bool)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    exclusion = cv2.dilate(mask.astype(np.uint8), kernel).astype(bool)
    clean = sky_fit(pixels, exclusion)
    residual = pixels - clean
    distance = np.linalg.norm(residual, axis=2)
    feather = gaussian_filter(mask.astype(float), 4)
    alpha = np.clip((distance - 3) / 52, 0, 1) * feather
    alpha = np.maximum(alpha, np.maximum(np.max(residual / np.maximum(255-clean, 1), axis=2),
                                       np.max(-residual / np.maximum(clean, 1), axis=2)) * feather)
    alpha = np.clip(alpha, 0, 1)
    rgb = clean + residual / np.maximum(alpha[..., None], .01)
    plate[area] = np.uint8(np.rint(pixels + (clean - pixels) * feather[..., None]))
    save(name, roi, alpha, rgb)


def palm(name, box, outline, anchor, pivot):
    roi = bounds(*box)
    area = region(roi)
    pixels = plate[area]
    seed = polygon(roi, outline)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27))
    certain = cv2.erode(seed, kernel) > 0
    band = cv2.dilate(seed, kernel) > 0
    labels = np.zeros(seed.shape, dtype=np.uint8)
    labels[band] = cv2.GC_PR_BGD
    labels[seed > 0] = cv2.GC_PR_FGD
    labels[certain] = cv2.GC_FGD
    cv2.grabCut(pixels.copy(), labels, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    mask = (labels == cv2.GC_FGD) | (labels == cv2.GC_PR_FGD)
    sky = sky_fit(pixels.astype(float), band)
    near_outline = cv2.dilate(seed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (77, 77))).astype(bool)
    y = np.arange(roi[1], roi[3])[:, None] / sy
    mask |= (y > 85) & near_outline & (pixels[..., 0] + 26. < sky[..., 0])
    _, components, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    main = components == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    alpha = gaussian_filter(main.astype(float), .72)
    attach = np.clip((y - anchor) / 24, 0, 1)
    attach = attach ** 2 * (3 - 2 * attach)
    alpha *= attach
    cover = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
    repair = gaussian_filter(cover.astype(float), 2) * attach
    residual = np.clip(pixels.astype(float) - sky, -12, 42)
    indexes = distance_transform_edt(cover, return_distances=False, return_indices=True)
    edge_residual = gaussian_filter(residual[tuple(indexes)], (3, 3, 0))
    depth = distance_transform_edt(cover)
    backdrop = sky + edge_residual * np.exp(-depth[..., None] / 11)
    foreground = pixels.astype(float)
    fringe = (alpha > 0) & (alpha < 1) & (attach >= .99)
    foreground[fringe] = (foreground[fringe] - backdrop[fringe] * (1 - alpha[fringe, None])) / np.maximum(alpha[fringe, None], .02)
    plate[area] = np.uint8(np.clip(np.rint(pixels + (backdrop - pixels) * repair[..., None]), 0, 255))
    save(name, roi, alpha, foreground, pivot)


def foam(name, box, outline):
    roi = bounds(*box)
    pixels = source[region(roi)].astype(float)
    mask = gaussian_filter(polygon(roi, outline).astype(float), 6)
    background = gaussian_filter(pixels, (9, 4, 0))
    detail = np.maximum(pixels - background, 0)
    opacity = np.clip(np.max(detail, axis=2) / 120, 0, .62) * mask
    save(name, roi, opacity, np.clip(pixels + detail * .6, 0, 255))


cloud("cloud-west", (257,112,453,187), [(264,142),(275,123),(293,120),(312,118),(327,133),(344,139),(367,147),(389,152),(446,172),(421,182),(318,172),(263,161)])
cloud("cloud-east", (508,101,760,170), [(515,156),(538,146),(564,132),(589,127),(608,119),(630,114),(656,111),(672,109),(691,114),(748,116),(751,139),(689,150),(546,167)])
palm("palm-west", (148,17,297,215), [(167,23),(229,22),(251,54),(275,97),(274,116),(264,118),(267,142),(263,155),(253,147),(248,171),(240,187),(232,195),(228,191),(229,155),(216,158),(206,153),(205,133),(196,142),(185,142),(181,134),(181,117),(173,114),(169,102),(174,85),(167,85),(164,77),(168,61),(160,53)], 39, (186,49))
palm("palm-east", (744,25,895,224), [(842,28),(881,31),(886,59),(877,77),(863,89),(857,103),(847,104),(844,121),(836,128),(836,148),(831,156),(816,145),(817,176),(812,200),(807,210),(795,203),(782,185),(773,159),(765,151),(768,131),(758,128),(760,109),(765,90),(754,89),(765,72),(782,59),(807,45)], 40, (847,51))
foam("foam-distant", (132,365,893,426), [(142,387),(297,393),(427,396),(538,398),(689,395),(869,372),(876,388),(710,407),(557,413),(390,416),(258,409),(145,407)])
foam("foam-shore", (166,400,861,468), [(176,427),(296,429),(406,435),(532,441),(670,431),(839,402),(845,420),(680,447),(535,452),(402,449),(288,446),(178,439)])
Image.fromarray(plate).save(directory / "beach-plate.webp", quality=95, method=6)
(directory / "beach-layers.json").write_text(json.dumps({"size": [width, height], "layers": atlas}, indent=2) + "\n")
