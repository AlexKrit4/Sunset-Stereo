import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes, gaussian_filter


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


def palm(name, box, outline, anchor, pivot, protect=(), overlap=()):
    roi = bounds(*box)
    area = region(roi)
    pixels = source[area].astype(float)
    current = plate[area].astype(float)
    seed = polygon(roi, outline)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27))
    certain = cv2.erode(seed, kernel) > 0
    band = cv2.dilate(seed, kernel) > 0
    labels = np.zeros(seed.shape, dtype=np.uint8)
    labels[band] = cv2.GC_PR_BGD
    labels[seed > 0] = cv2.GC_PR_FGD
    labels[certain] = cv2.GC_FGD
    cv2.grabCut(pixels.astype(np.uint8), labels, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    mask = (labels == cv2.GC_FGD) | (labels == cv2.GC_PR_FGD)
    sky_left = np.median(plate[roi[1]:roi[3], point(386, 0)[0]:point(400, 0)[0]], axis=1)
    sky_right = np.median(plate[roi[1]:roi[3], point(619, 0)[0]:point(635, 0)[0]], axis=1)
    farther_sky = sky_left if box[0] < 512 else sky_right
    farther_sky = gaussian_filter(farther_sky, (12, 0))[:, None, :]
    clean_sky = np.linalg.norm(current - farther_sky, axis=2) < 42
    sky = sky_fit(current, band | ~clean_sky)
    sky = np.clip(sky, farther_sky - 32, farther_sky + 32)
    near_outline = cv2.dilate(seed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (37, 37))).astype(bool)
    y = np.arange(roi[1], roi[3])[:, None] / sy
    protected = polygon(roi, protect).astype(bool) if protect else np.zeros(seed.shape, dtype=bool)
    dark_stroke = pixels.sum(axis=2) < sky.sum(axis=2) - 85
    yellow_stroke = (pixels[..., 1] > sky[..., 1] + 45) & (pixels[..., 2] + 45. < sky[..., 2])
    mask |= near_outline & (
        (pixels[..., 0] + 26. < sky[..., 0]) | dark_stroke | yellow_stroke
    )
    hidden = polygon(roi, overlap).astype(bool) if overlap else np.zeros(seed.shape, dtype=bool)
    mask &= ~(protected | hidden)
    joined = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    _, components, stats, _ = cv2.connectedComponentsWithStats(joined)
    main = components == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    silhouette = main & mask
    red, green, blue = pixels.transpose(2, 0, 1)
    ink = np.maximum.reduce((red, green, blue)) < 85
    cool_leaf = (red + 20 < blue) & (green > 30)
    warm_leaf = (green > 48) & (green > blue + 20) & (green > red * .59)
    leaf = binary_fill_holes(ink | cool_leaf | warm_leaf).astype(np.uint8)
    foliage = cv2.dilate(leaf, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))).astype(bool)
    silhouette &= foliage | (y < anchor + 18)
    if name == "palm-east":
        silhouette &= ~polygon(roi, [(745,0),(833,0),(814,19),(797,31),(785,42),(774,55),
                                     (764,72),(752,86),(745,85)]).astype(bool)
    if name == "palm-west":
        trunk_fringe = polygon(roi, [(145,50),(171,50),(178,58),(179,64),(177,75),
                                     (172,87),(168,98),(162,112),(153,137),(145,150)])
        silhouette &= ~trunk_fringe.astype(bool)
    if name == "palm-west-tip":
        fringe = polygon(roi, [(251,30),(257,35),(262,38),(267,38),(270,42),
                              (279,68),(263,69),(254,49)])
        silhouette &= ~fringe.astype(bool)
    alpha = gaussian_filter(silhouette.astype(float), 1.1)
    sweep = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (35, 35))
    cover = cv2.dilate((silhouette | (dark_stroke & band & ~protected) | hidden).astype(np.uint8), sweep)
    if name == "palm-east":
        feather = gaussian_filter(cover.astype(float), 13)
        repair = np.clip(feather * 1.35, 0, 1) * ~protected
    else:
        repair = gaussian_filter(cover.astype(float), 3) * ~protected
    known = clean_sky & ~cover.astype(bool) & ~protected
    residual = np.clip(current - sky, -28, 28) * known[..., None]
    weight = gaussian_filter(known.astype(float), 35)
    backdrop = sky + gaussian_filter(residual, (35, 35, 0)) / np.maximum(weight[..., None], .15)
    foreground = sky + (pixels - sky) / np.maximum(alpha[..., None], .02)
    plate[area] = np.uint8(np.clip(np.rint(current + (backdrop - current) * repair[..., None]), 0, 255))
    moving = y >= anchor - 4
    cap = np.clip((anchor + 7 - y) / 5, 0, 1)
    save(name, roi, alpha * moving, foreground, pivot)
    save(f"{name}-joint", roi, alpha * cap, foreground)


def west_trunk_sky():
    roi = bounds(132, 94, 294, 183)
    area = region(roi)
    pixels = plate[area].astype(float)
    trunk = polygon(roi, [(132,94),(164,94),(154,122),(144,147),(132,175)]).astype(bool)
    guide = polygon(roi, [(149,110),(170,109),(184,112),(197,121),(214,125),
                          (237,131),(262,133),(274,146),(280,166),(220,169),
                          (197,160),(159,147),(144,143)])
    excluded = cv2.dilate(guide, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27))).astype(bool)
    sky = sky_fit(pixels, excluded | trunk)
    feather = gaussian_filter(excluded.astype(float), 6) * ~trunk
    plate[area] = np.uint8(np.rint(pixels + (sky - pixels) * feather[..., None]))


def outer_crown(name, box, outline, pivot, repaint, roof_profile):
    roi = bounds(*box)
    area = region(roi)
    pixels = source[area]
    current = plate[area].astype(float)
    guide = polygon(roi, outline)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    inner = cv2.erode(guide, kernel) > 0
    band = cv2.dilate(guide, kernel) > 0
    labels = np.zeros(guide.shape, np.uint8)
    labels[band] = cv2.GC_PR_BGD
    labels[guide > 0] = cv2.GC_PR_FGD
    labels[inner] = cv2.GC_FGD
    cv2.grabCut(pixels.copy(), labels, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    leaf = (labels == cv2.GC_FGD) | (labels == cv2.GC_PR_FGD)
    alpha = gaussian_filter(leaf.astype(float), .8)
    _, y0, _, y1 = roi
    sample = (380, 397) if box[0] == 0 else (625, 638)
    sky = np.median(plate[y0:y1, point(sample[0], 0)[0]:point(sample[1], 0)[0]], axis=1)
    sky = gaussian_filter(sky, (7, 0))[:, None, :]
    cover = polygon(roi, repaint).astype(bool)
    cover |= cv2.dilate(leaf.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(bool)
    yy, xx = np.mgrid[roi[1]:roi[3], roi[0]:roi[2]]
    roof_x, roof_y, slope, max_x, roof_depth = roof_profile
    above_roof = (yy / sy - roof_y - (xx / sx - roof_x) * slope)
    on_roof = (above_roof > -1) & (above_roof < roof_depth)
    on_roof &= xx / sx < max_x if box[0] == 0 else xx / sx > max_x
    structural = on_roof
    known = ~cover & ~structural
    weights = gaussian_filter(known.astype(float), 65)
    delta = np.clip(current - sky, -22, 22) * known[..., None]
    backdrop = sky + gaussian_filter(delta, (65, 65, 0)) / np.maximum(.12, weights[..., None])
    roof_y_source = np.clip(np.rint((roof_y + above_roof) * sy).astype(int), 0, height - 1)
    roof_pixels = source[roof_y_source, point(roof_x, 0)[0]]
    backdrop[structural] = roof_pixels[structural]
    repair = gaussian_filter(cover.astype(float), 7)
    repair = np.maximum(repair, gaussian_filter(leaf.astype(float), 1.5))
    roof_area = (above_roof > -2) & ((xx / sx < max_x) if box[0] == 0 else (xx / sx > max_x))
    leaf_margin = cv2.dilate(leaf.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
    repair[roof_area] = gaussian_filter(leaf_margin.astype(float), 2.5)[roof_area]
    plate[area] = np.uint8(np.clip(np.rint(current + (backdrop - current) * repair[..., None]), 0, 255))
    foreground = backdrop + (pixels - backdrop) / np.maximum(alpha[..., None], .02)
    save(name, roi, alpha, foreground, pivot)


def foam(name, box, outline):
    roi = bounds(*box)
    pixels = source[region(roi)].astype(float)
    mask = gaussian_filter(polygon(roi, outline).astype(float), 6)
    background = gaussian_filter(pixels, (9, 4, 0))
    detail = np.maximum(pixels - background, 0)
    opacity = np.clip(np.max(detail, axis=2) / 120, 0, .62) * mask
    save(name, roi, opacity, np.clip(pixels + detail * .6, 0, 255))


def blend_crown_sky(center, end):
    roi = bounds(center - 22, 0, center + 22, end)
    area = region(roi)
    pixels = plate[area].astype(float)
    h, w = pixels.shape[:2]
    left = gaussian_filter(np.median(pixels[:, :8], axis=1), (4, 0))
    right = gaussian_filter(np.median(pixels[:, -8:], axis=1), (4, 0))
    t = np.linspace(0, 1, w)[None, :, None]
    gradient = left[:, None] * (1 - t) + right[:, None] * t
    horizontal = np.sin(np.pi * t) ** 2
    vertical = np.clip((end - np.arange(h) / sy) / 10, 0, 1)[:, None, None]
    weight = horizontal * vertical
    plate[area] = np.uint8(np.rint(pixels + (gradient - pixels) * weight))


cloud("cloud-east", (508,99,762,174), [(513,158),(538,144),(563,130),(589,125),(607,117),(630,112),(656,108),(672,107),(693,112),(750,114),(753,140),(691,154),(547,168)])
cloud("cloud-far", (640,148,788,211), [(645,192),(680,185),(704,176),(720,167),(739,158),(753,156),(767,163),(775,175),(784,180),(774,188),(730,192),(665,196)],
      protect=[(769,148),(788,148),(788,191),(778,173),(773,170)])
palm("palm-west-tip", (215,0,381,133), [(220,0),(310,0),(337,19),(346,27),(338,25),(356,43),(349,42),(363,74),(368,105),(365,119),(356,114),(343,101),(331,81),(322,69),(319,84),(313,89),(302,80),(294,60),(289,54),(287,66),(280,72),(269,66),(261,48),(243,25)], 13, (267,12),
     overlap=[(215,0),(226,0),(241,12),(252,27),(261,41),(269,56),(274,65),
              (280,75),(284,90),(286,105),(286,114),(273,114),(259,81),(215,48)])
palm("palm-east-tip", (650,0,845,105), [(703,0),(827,0),(818,10),(801,22),(789,37),(777,42),(777,28),(766,48),(753,53),(748,46),(748,28),(741,51),(731,62),(723,64),(717,60),(716,52),(709,69),(702,77),(694,76),(693,62),(681,77),(668,91),(661,91),(660,83),(666,62),(674,46),(687,31),(682,31),(686,23),(697,10)], 13, (780,12),
     overlap=[(825,0),(845,0),(830,11),(813,22),(796,31),(782,45),(775,46),(789,30),(805,16)])
palm("palm-west", (145,0,288,217), [(168,0),(222,0),(237,25),(250,42),(266,64),(277,80),(277,87),(268,82),(275,104),(281,125),(278,135),(270,129),(268,142),(273,160),(269,169),(262,168),(258,154),(252,169),(243,186),(234,194),(228,193),(227,184),(227,152),(216,166),(207,167),(203,160),(206,135),(196,145),(187,146),(181,141),(181,125),(186,112),(175,124),(166,122),(162,114),(166,91),(157,94),(151,87),(151,77),(159,57),(152,61),(149,51),(155,23)], 15, (172,49),
     protect=[(145,0),(165,0),(165,18),(166,28),(170,33),(171,46),(173,52),
              (173,58),(170,67),(165,80),(161,93),(156,106),(152,117),(145,137)])
palm("palm-east", (745,0,900,226), [(845,0),(887,0),(894,34),(892,68),(886,81),(880,85),(870,74),(873,96),(868,106),(862,111),(850,104),(855,128),(851,139),(844,140),(837,132),(840,151),(836,165),(830,166),(819,155),(823,172),(821,184),(815,188),(808,179),(809,203),(805,211),(799,210),(790,203),(779,187),(771,167),(765,174),(759,173),(756,160),(757,140),(763,122),(753,129),(748,124),(750,107),(762,79),(755,85),(751,85),(752,75),(771,48),(798,21)], 15, (882,49),
     protect=[(883,0),(900,0),(900,116),(891,97),(886,83),(883,73),
              (880,66),(880,63),(883,57),(885,49),(886,37),(885,25)])
west_cloud()
west_trunk_sky()
outer_crown("palm-west-outer", (0,0,166,145),
    [(34,0),(157,0),(162,8),(163,18),(161,33),(155,46),(150,53),(146,52),
     (144,56),(143,65),(139,74),(135,79),(132,78),(128,71),(127,66),
     (126,78),(123,89),(120,96),(117,97),(114,94),(112,88),(111,101),
     (107,112),(104,117),(101,117),(98,111),(95,118),(91,127),(86,133),
     (81,134),(76,130),(73,123),(70,112),(70,98),(72,86),(73,83),(66,89),
     (62,91),(60,88),(60,83),(63,73),(69,62),(76,54),(85,46),(81,47),
     (83,42),(88,36),(82,38),(79,37),(79,33),(74,41),(68,48),(61,51),(57,50),
     (55,46),(55,42),(50,50),(44,56),(37,60),(33,60),(32,56),(25,63),
     (17,68),(8,71),(2,70),(0,67),(0,54),(5,42),(12,31),(22,20),(35,10),
     (29,11),(25,13),(22,12),(21,10),(24,6)],
    (157,17),
    [(0,0),(166,0),(165,35),(155,55),(148,63),(138,86),(127,111),
     (111,134),(98,146),(66,146),(67,106),(49,90),(0,76)],
    (13,76.5,.455,107,25))
outer_crown("palm-east-outer", (884,0,1024,144),
    [(897,0),(1016,0),(1019,8),(1019,13),(1015,15),(1009,14),(1004,13),
     (1013,22),(1024,38),(1024,73),(1019,69),(1010,63),(999,58),(994,56),
     (999,65),(1005,79),(1008,93),(1010,104),(1008,112),(1005,115),(1001,114),
     (1000,109),(998,104),(998,113),(996,125),(993,134),(989,138),(986,137),
     (984,132),(982,127),(981,125),(978,132),(975,133),(972,130),(969,123),
     (967,114),(967,109),(963,116),(959,120),(955,120),(951,115),(948,108),
     (946,97),(946,87),(942,95),(939,99),(936,98),(932,94),(929,86),(928,76),
     (928,66),(924,74),(921,75),(918,72),(915,65),(913,57),(912,48),(909,53),
     (906,55),(903,53),(897,45),(893,37),(890,27),(889,16),(892,6)],
    (889,17),
    [(884,0),(1024,0),(1024,121),(1001,132),(990,144),(968,144),
     (952,131),(940,122),(924,90),(911,65),(894,38),(884,30)],
    (1021,112,-.46,951,22))
blend_crown_sky(166, 32)
blend_crown_sky(884, 29)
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
