import json
from pathlib import Path


def track(keys, field):
    frames = [dict(time=t, **{field: value}, curve=.28, c3=.72) for t, value in keys]
    del frames[-1]["curve"], frames[-1]["c3"]
    return frames


def rotate(bones, bone, *keys):
    bones.setdefault(bone, {})["rotate"] = track(keys, "angle")


path = Path(__file__).with_name("baba.json")
rig = json.loads(path.read_text())
clips = rig["animations"]
idle = clips["animation"]["bones"]
rotate(idle, "head", (0, 0), (1.28, 3.8), (2.42, -3.4), (3.28, -1.2), (4, 0))
rotate(idle, "chest", (0, 0), (.95, -1.5), (2.28, 1.7), (4, 0))
rotate(idle, "upperchest", (0, 0), (1.38, 2.1), (2.58, -1.2), (4, 0))
for anchored in ("hair", "bone31", "bone39"):
    idle.pop(anchored, None)
rotate(idle, "bone32", (0, 0), (1.92, -1.2), (3.12, 1.5), (4, 0))
rotate(idle, "bone41", (0, 0), (2.05, -1.3), (3.24, 1.2), (4, 0))
rotate(idle, "hand_r", (0, 0), (1.45, -3.1), (2.84, 2.8), (4, 0))


def blink(at):
    return {side + "eye": {"attachment": [
        {"time": at, "name": side + "_eye_closed"},
        {"time": at + .09, "name": side + "_eye"},
    ]} for side in ("left", "right")}


clips["animation"]["slots"] = blink(2.6)


def reaction(accent, duration, timings, poses, blink_at):
    bones = {}
    for name, angles in poses.items():
        rotate(bones, name, (0, 0), *zip(timings, angles), (duration, 0))
    clips[accent] = {"slots": blink(blink_at), "bones": bones}


reaction("win-nod", 1.55, (.24, .48, .85, 1.16), {
    "head": (-7, 8, -3, 2),
    "chest": (3, -3, 1.5, -.8),
    "upperchest": (-2, 2, -1, 1),
    "upperarm_l": (-6, -13, -9, -4),
    "forearm_l": (-7, -19, -13, -5),
    "bone32": (0, 1, -1.8, .6),
    "bone41": (0, .7, -1.4, .8),
    "hat": (-1, -3, 2, 0),
}, .46)

reaction("win-cheer", 2.45, (.23, .64, .96, 1.36, 1.8), {
    "head": (-6, 10, 4, -7, 4),
    "chest": (3, -6, -3, 5, -2),
    "upperchest": (4, 4, 1, -3, 2),
    "leftshldr": (-2, -13, -8, -7, -2),
    "upperarm_l": (8, -47, -42, -34, -14),
    "forearm_l": (-7, -43, -55, -33, -16),
    "hand_l": (1, 17, 3, 18, 6),
    "upperarm_r": (-5, 21, 16, 9, 4),
    "forearm_r": (-2, 28, 37, 21, 9),
    "bone32": (0, 1.2, -2.4, 1.6, -.7),
    "bone41": (0, .8, -2, 1.5, -.6),
    "hat": (2, -5, 3, 2, -2),
}, .93)

rig["skeleton"].pop("audio", None)
path.write_text(json.dumps(rig, separators=(",", ":")) + "\n")
