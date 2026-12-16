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


def cloud(name, box, outline, protect=None):
    roi = bounds(*box)
    area = region(roi)
    pixels = plate[area].astype(float)
    mask = polygon(roi, outline).astype(bool)
    if protect:
        mask &= ~polygon(roi, protect).astype(bool)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    exclusion = cv2.dilate(mask.astype(np.uint8), kernel).astype(bool)
    clean = sky_fit(pixels, exclusion)
    residual = pixels - clean
    distance = np.linalg.norm(residual, axis=2)
    feather = gaussian_filter(mask.astype(float), 4)
    sky_or_cloud = np.clip((residual[..., 0] + 29) / 17, 0, 1) if protect else 1
    visible_cloud = feather * sky_or_cloud
    alpha = np.clip((distance - 3) / 52, 0, 1) * visible_cloud
    alpha = np.maximum(alpha, np.maximum(np.max(residual / np.maximum(255-clean, 1), axis=2),
                                       np.max(-residual / np.maximum(clean, 1), axis=2)) * visible_cloud)
    alpha = np.clip(alpha, 0, 1)
    rgb = clean + residual / np.maximum(alpha[..., None], .01)
    plate[area] = np.uint8(np.rint(pixels + (clean - pixels) * visible_cloud[..., None]))
    save(name, roi, alpha, rgb)


def west_cloud():
    roi = bounds(239, 96, 477, 198)
    area = region(roi)
    pixels = plate[area].astype(float)
    outline = [(259,137),(272,126),(286,119),(303,115),(318,116),
               (329,126),(337,133),(350,134),(365,138),(378,145),
               (396,149),(420,156),(455,165),(463,172),(433,175),
               (393,171),(352,165),(304,161),(264,155),(252,150)]
    guide = polygon(roi, outline)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))
    search = cv2.dilate(guide, kernel).astype(bool)
    other_art = polygon(roi, [(239,96),(272,96),(269,119),(259,147),(249,166),(239,174)])
    other_art |= polygon(roi, [(239,188),(265,184),(292,189),(310,198),(239,198)])
    sky = sky_fit(pixels, search | (other_art > 0))
    delta = gaussian_filter(pixels - sky, (.9, .9, 0))
    # Cloud pigments are warmer or pinker than the clear sky; dark palm
    # outlines and cooler gradients do not belong in the moving matte.
    pigment = np.maximum(delta[..., 1] - 2, delta[..., 2] * .62 + delta[..., 0] * .38 - 7)
    x = np.arange(roi[0], roi[2])[None, :] / sx
    away_from_palm = np.clip((x - 253) / 17, 0, 1)
    palm_shade = np.maximum(away_from_palm, np.clip((delta[..., 0] + 14) / 12, 0, 1))
    strength = np.maximum(pigment, 0) * palm_shade * search
    fill = cv2.dilate((strength > 5).astype(np.uint8), kernel).astype(bool)
    fill = gaussian_filter(fill.astype(float), 5) * palm_shade
    plate[area] = np.uint8(np.rint(pixels - (pixels - sky) * fill[..., None]))

    alpha = np.clip((strength - 6) / 35, 0, 1)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    rgb = sky + (pixels - sky) / np.maximum(alpha[..., None], .01)
    save("cloud-west", roi, alpha, rgb)


def palm(name, box, outline, anchor, pivot, reach=77):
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
    near_outline = cv2.dilate(seed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach, reach))).astype(bool)
    y = np.arange(roi[1], roi[3])[:, None] / sy
    mask |= (y > anchor + 32) & near_outline & (pixels[..., 0] + 26. < sky[..., 0])
    joined = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    _, components, stats, _ = cv2.connectedComponentsWithStats(joined)
    main = components == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    alpha = gaussian_filter((main & mask).astype(float), .72)
    attach = np.clip((y - anchor) / 34, 0, 1)
    attach = attach ** 2 * (3 - 2 * attach)
    alpha *= attach
    sweep = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 21))
    cover = cv2.dilate(mask.astype(np.uint8), sweep)
    repair = gaussian_filter(cover.astype(float), 3) * attach
    residual = np.clip(pixels.astype(float) - sky, -8, 35)
    indexes = distance_transform_edt(cover, return_distances=False, return_indices=True)
    edge_residual = gaussian_filter(residual[tuple(indexes)], (3, 3, 0))
    depth = distance_transform_edt(cover)
    backdrop = sky + edge_residual * np.exp(-depth[..., None] / 6)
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


cloud("cloud-east", (508,99,762,174), [(513,158),(538,144),(563,130),(589,125),(607,117),(630,112),(656,108),(672,107),(693,112),(750,114),(753,140),(691,154),(547,168)])
cloud("cloud-far", (640,148,788,211), [(645,192),(680,185),(704,176),(720,167),(739,158),(753,156),(767,163),(775,175),(784,180),(774,188),(730,192),(665,196)],
      protect=[(769,148),(788,148),(788,191),(778,173),(773,170)])
palm("palm-west", (148,17,297,215), [(167,23),(229,22),(251,54),(275,97),(274,116),(264,118),(267,142),(263,155),(253,147),(248,171),(240,187),(232,195),(228,191),(229,155),(216,158),(206,153),(205,133),(196,142),(185,142),(181,134),(181,117),(173,114),(169,102),(174,85),(167,85),(164,77),(168,61),(160,53)], 39, (186,49))
palm("palm-east", (744,25,895,224), [(842,28),(881,31),(886,59),(877,77),(863,89),(857,103),(847,104),(844,121),(836,128),(836,148),(831,156),(816,145),(817,176),(812,200),(807,210),(795,203),(782,185),(773,159),(765,151),(768,131),(758,128),(760,109),(765,90),(754,89),(765,72),(782,59),(807,45)], 40, (847,51))
palm("palm-west-tip", (271,4,376,126), [(294,8),(317,6),(337,20),(346,33),(336,31),(352,54),(360,75),(366,111),(359,116),(343,106),(324,85),(313,77),(301,65),(286,57),(279,45)], 18, (316,32), 35)
palm("palm-east-tip", (649,3,752,111), [(708,8),(747,6),(745,33),(730,56),(711,76),(700,79),(700,67),(674,90),(667,91),(664,83),(670,61),(681,43),(678,39),(688,23)], 18, (718,29), 41)
west_cloud()
foam("foam-distant", (132,365,893,426), [(142,387),(297,393),(427,396),(538,398),(689,395),(869,372),(876,388),(710,407),(557,413),(390,416),(258,409),(145,407)])
foam("foam-shore", (166,400,861,468), [(176,427),(296,429),(406,435),(532,441),(670,431),(839,402),(845,420),(680,447),(535,452),(402,449),(288,446),(178,439)])

glint_roi = bounds(441, 341, 586, 478)
glint_pixels = source[region(glint_roi)].astype(float)
gy, gx = np.mgrid[:glint_pixels.shape[0], :glint_pixels.shape[1]]
warm = np.clip((glint_pixels[..., 1] - 110) / 110, 0, 1)
warm *= np.clip((glint_pixels[..., 0] - glint_pixels[..., 2] - 50) / 130, 0, 1)
ripple = np.clip((glint_pixels[..., 1] - gaussian_filter(glint_pixels[..., 1], (4, 11))) / 45, 0, 1)
envelope = np.exp(-((gx / sx - 72) / 35)**2 - ((gy / sy - 63) / 49)**2)
save("water-glint", glint_roi, warm * ripple * envelope * .8, np.minimum(glint_pixels + [20, 55, 65], 255))
Image.fromarray(plate).save(directory / "beach-plate.webp", quality=95, method=6)
(directory / "beach-layers.json").write_text(json.dumps({"size": [width, height], "layers": atlas}, indent=2) + "\n")
