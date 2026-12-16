from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter


HERE = Path(__file__).resolve().parent
original = Image.open(HERE / "beach-scene6.jpg").convert("RGB")
W, H = 2048, round(2048 * original.height / original.width)
original = original.resize((W, H), Image.Resampling.LANCZOS)
source = np.asarray(original)
plate = source.copy()
positions = {}


def selection(points, feather=0):
    mask = Image.new("L", (W, H))
    ImageDraw.Draw(mask).polygon([(round(x * W / 1024), round(y * H / 578)) for x, y in points], fill=255)
    return mask.filter(ImageFilter.GaussianBlur(feather)) if feather else mask


def layer(name, mask):
    crop = mask.getbbox()
    sprite = original.convert("RGBA")
    sprite.putalpha(mask)
    sprite.crop(crop).save(HERE / f"{name}.webp", lossless=True)
    x, y, right, bottom = crop
    positions[name] = [x / W, y / H, (right - x) / W, (bottom - y) / H]


def cloud(name, points):
    mask = selection(points, 6)
    x, y, right, bottom = mask.getbbox()
    area = source[y:bottom, x:right].astype(float)
    alpha = np.asarray(mask)[y:bottom, x:right] / 255
    t = np.linspace(0, 1, bottom - y)[:, None, None]
    sky = area[:1] * (1 - t) + area[-1:] * t
    plate[y:bottom, x:right] = (area + (sky - area) * alpha[:, :, None]).round().clip(0, 255)
    layer(name, mask)


def frond(name, points, anchor):
    shape = np.asarray(selection(points)) > 0
    r, g, b = source.astype(np.int16).transpose(2, 0, 1)
    # The dusk sky is red/purple; the blue, green and gold fronds are not.
    leaf = shape & ((g > r * .68) | (b < r * .85) | (r < 39))
    nearest = distance_transform_edt(leaf, return_distances=False, return_indices=True)
    repaired = source[tuple(nearest)].astype(float)
    x, y, right, bottom = selection(points).getbbox()
    region = np.s_[y:bottom, x:right]
    soft = gaussian_filter(repaired[region], (4, 4, 0))
    ramp = np.clip((np.arange(H) - anchor * H / 578) / 40, 0, 1)[:, None]
    a = gaussian_filter(leaf.astype(float), .7) * ramp
    a = a[region][..., None]
    plate[region] = (source[region] * (1 - a) + soft * a).round().clip(0, 255)
    layer(name, Image.fromarray((gaussian_filter(leaf.astype(float), .7) * ramp * 255).round().astype('uint8')))


cloud("cloud-west", [(271,128),(300,122),(326,142),(335,147),(422,167),(423,177),(303,171),(271,159)])
cloud("cloud-east", [(551,147),(578,145),(601,134),(625,121),(649,120),(671,115),(688,119),(746,122),(746,131),(687,145),(552,159)])
cloud("cloud-edge-west", [(148,180),(167,173),(184,184),(199,192),(208,210),(224,219),(225,238),(192,235),(141,221)])
cloud("cloud-edge-east", [(822,214),(845,196),(856,179),(868,158),(886,152),(903,163),(912,185),(915,223),(890,241),(839,253),(813,254)])
frond("frond-west", [(163,19),(230,14),(280,66),(270,143),(254,186),(227,199),(222,155),(196,109),(178,63)], 25)
frond("frond-east", [(799,32),(865,22),(900,57),(871,114),(851,149),(815,213),(786,212),(767,158),(768,108)], 46)

Image.fromarray(plate).save(HERE / "beach-motion.webp", quality=90, method=6)
for name, values in positions.items():
    print(name, *(round(value * 100, 4) for value in values))
