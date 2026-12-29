"""Zombie horse of UMR Core: the vanilla horse body in the greens of the vanilla zombie horse, black mane.

Bare bone shines white on its face and on two of its legs. It came out of the ground: a little moss grows on its back and croup, and one flank is open down to the ribs."""
from __future__ import annotations

import math

from core_mobs._vanilla import Kinds, Z, clip, kf, rot, tone, torn
from umr_mob import Bone, box, cycle, wave

KINDS = Kinds()
HIDE = ("#23452d", "#2f5a38", "#40693f", "#4b7d50", "#588a52", "#6c9c5d")
MANE = ("#050d07", "#08130b", "#0d1c11")
MOSS = ("#4d5f24", "#5d7430", "#70893b", "#839c47")
BONE = ("#7fa777", "#9dc48f", "#b2d6a4")
SKULL = ("#a8a48c", "#c6c2a8", "#dcd9c2", "#ece9d6")
LEATHER = ("#3f2410", "#543018", "#6b401f", "#7c4b27")
IRON = ("#4c4c4c", "#6e6e6e")
SIDES = (("left", 1), ("right", -1))
RIBS = ("..........", ".b.b.b.b..", ".b.b.b.b.b", ".b.b.b.b.b", ".b.b.b.b..", "...b.b....")


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 13, 8), cubes=[("hide", box(-5, 11, -12, 10, 10, 22)), ("moss", box(-5, 11, -12, 10, 10, 22, 0.25))]),
        Bone("saddle", "body", (0, 21, 0), cubes=[
            ("seat", box(-5, 12, -4, 10, 9, 9, 0.5)),
            *[("iron", box(5.5 if s > 0 else -6.5, 10, -1, 1, 3, 2)) for _, s in SIDES]]),
        Bone("neck", "body", (0, 20, -12), rotation=(30, 0, 0), cubes=[("neck", box(-2, 14, -14, 4, 12, 7)), ("mane", box(-1, 15, -7, 2, 16, 2))]),
        Bone("head", "neck", (0, 26, -10), cubes=[("head", box(-3, 26, -14, 6, 5, 7)), ("snout", box(-2, 26, -19, 4, 5, 5))]),
        Bone("tail", "body", (0, 18, 10), rotation=(30, 0, 0), cubes=[("mane", box(-1.5, 4, 8, 3, 14, 4))]),
    ]
    for side, s in SIDES:
        out.append(Bone(f"ear_{side}", "head", (s * 1.5, 31, -7.5), rotation=(0, 0, -5 * s), cubes=[("ear", box(0.5 if s > 0 else -2.5, 30, -8, 2, 3, 1))]))
        x = 1 if s > 0 else -5
        out.append(Bone(f"leg_front_{side}", "body", (s * 3, 11, -11), cubes=[("leg", box(x, 0, -13.75, 4, 11, 4))]))
        out.append(Bone(f"leg_back_{side}", "root", (s * 3, 11, 8), cubes=[("leg", box(x, 0, 5.75, 4, 11, 4))]))
    return KINDS.strip(out)


def paint(kind, bone, p, n):
    x, y, z = p
    side = abs(n[0]) > 0.5
    if kind == "mane":
        return tone(MANE, p, n, 1.0, 11, (2, 3))
    if kind == "iron":
        return IRON[1 if y > 11 or n[1] > 0.5 else 0]
    if kind == "seat":
        if n[1] < -0.5:
            return None
        if n[1] > 0.5:
            return tone(LEATHER, p, n, 1.4 if abs(x) < 3 else 0.6, 12, (3, 3), 0.6)
        if side:                                              # the flap, then the girth
            return tone(LEATHER, p, n, 1.6, 13, (3, 3), 0.6) if y > 18 else LEATHER[1] if -1 <= z < 1 else None
        return LEATHER[1] if y > 18 else None
    if kind == "moss":
        if n[1] > 0.5:
            pads = ((-1, -7, 4.2, 4.0), (2.5, 6, 3.6, 3.4))
            if any(((x - a) / u) ** 2 + ((z - b) / v) ** 2 < 0.75 + 0.35 * math.sin(3.1 * x + 1.7 * z) for a, b, u, v in pads):
                return tone(MOSS, p, n, 1.0, 14)
        elif side and y > 18 and ((x < 0 and -10 < z < -4) or (x > 0 and 3 < z < 9)) and torn(p, n, 18, 2, 15):
            return tone(MOSS, p, n, 1.2, 14)
        return None
    if kind == "head" and side:                               # the vanilla eye: two dark texels
        if 28 <= y < 30 and -13 <= z < -10:
            return ("#c03a2c" if z >= -12 else "#050806") if y >= 29 and z < -11 else SKULL[0]
    if kind == "head" and (n[1] > 0.5 and z < -9 - abs(x) or side and y > 27 and z < -10 or n[2] < -0.5) or kind == "snout" and y > 28 and z > -18.9:
        return tone(SKULL, p, n, 2.2 if n[1] > 0.5 or y > 29 else 1.5, 21)
    if kind == "snout":
        if n[2] < -0.5:
            return "#070a06" if abs(x) > 1 and 28 <= y < 30 else ("#262f20" if y > 27 else "#1c2318")
        if z < -17 + (0.9 if y > 28 else 0) and not n[1] > 0.5:
            return "#262f20" if y > 27 else "#1c2318"
        return tone(HIDE, p, n, 2.4 if y > 28 else 1.6, 16)
    if kind == "ear":
        return "#33402c" if n[2] < -0.5 and 31 <= y < 32 and 1 < abs(x) < 2 else tone(HIDE, p, n, 2.6, 17)
    if kind == "leg":
        if y < 2:
            return "#14150f" if y >= 1 else "#0b0c08"
        if bone in ("leg_front_left", "leg_back_right") and torn(p, n, 9, 2, 22) is False and y < 5:
            return tone(SKULL, p, n, 1.2, 23)
        return tone(HIDE, p, n, 3.2 if y > 7 else 2.6, 18, (2, 3)) if y >= 3 else HIDE[1]
    if kind == "hide":
        if side:
            i, j = math.floor(z + 5), math.floor(19 - y)
            if 0 <= i < 10 and 0 <= j < 6 and RIBS[j][i] == "b":
                return BONE[2 if j < 3 else 1]
            if x > 0 and 0 <= i < 9 and 1 <= j < 5:           # the open flank between the ribs
                return "#1c2f1f" if j < 4 else HIDE[0]
        if n[1] > 0.5:                                        # the spine shows through
            if abs(x) < 1 and math.floor(z) % 3 == 0 and z > -4:
                return BONE[0]
            return tone(HIDE, p, n, 1.6 if abs(x) < 3 else 2.4, 19, (3, 2))
        return tone(HIDE, p, n, 3.4 if y > 16 else 2.6 if y > 13 else 1.4, 19, (3, 2))
    return tone(HIDE, p, n, 2.8 if abs(n[1]) < 0.5 and y > 20 else 2.0, 20, (2, 3))


def _gait(period: float, swing: float, hop: float) -> dict:
    out = {"body": {"position": cycle(period, 16, lambda ph: [0, hop * abs(wave(ph)), 0])},
           "neck": {"rotation": cycle(period, 16, lambda ph: [2 + 2 * hop * wave(2 * ph), 0, 0])}, "head": rot({0: Z, period: Z}),
           "tail": {"rotation": cycle(period, 16, lambda ph: [6 + 16 * hop, 0, 4 * wave(ph)])}}
    for side, s in SIDES:
        for part, d in (("front", 1), ("back", -1)):
            out[f"leg_{part}_{side}"] = {"rotation": cycle(period, 16, lambda ph, k=s * d: [k * swing * wave(ph, 0.25), 0, 0])}
    return clip(period, out, loop=True)


def clips() -> dict:
    hold = lambda a, b, end, t0=0.3, t1=0.8: {0: Z, t0: a, t1: b, end: Z}
    rear = {"body": rot(hold([-42, 0, 0], [-38, 0, 0], 1.2)), "neck": rot(hold([18, 0, 0], [22, 0, 0], 1.2)), "head": rot({0: Z, 1.2: Z}),
            "tail": rot(hold([34, 0, 0], [30, 0, 0], 1.2))}
    for side, d in (("left", 0.0), ("right", 0.12)):
        rear[f"leg_front_{side}"] = rot({0: Z, 0.28: [-10, 0, 0], 0.45 + d: [-52, 0, 0], 0.62 + d: [-8, 0, 0], 1.2: Z})
    steps = 6
    roll = {i * 0.65 / steps: [0, 0, 90 * math.sqrt(i / steps)] for i in range(steps + 1)}
    return {
        "idle": clip(6.0, {"neck": {"rotation": cycle(6.0, 16, lambda ph: [1.5 * wave(2 * ph), 0, 0])}, "head": rot({0: Z, 6.0: Z}),
                           "tail": {"rotation": cycle(6.0, 24, lambda ph: [0, 0, 6 * wave(2 * ph)])},
                           "ear_left": rot({0: Z, 1.8: Z, 1.9: [0, 0, 18], 2.05: Z, 6.0: Z}), "ear_right": rot({0: Z, 4.3: Z, 4.4: [0, 0, -18], 4.55: Z, 6.0: Z})}, loop=True),
        "walk": _gait(1.0, 19, 0.15), "run": _gait(0.42, 45, 0.9),
        "graze": clip(3.0, {"neck": rot({0: Z, 0.55: [88, 0, 0], 0.9: [80, 0, 0], 1.25: [88, 0, 0], 1.6: [80, 0, 0], 2.0: [88, 0, 0], 2.3: [84, 0, 0], 3.0: Z}),
                            "head": rot({0: Z, 0.55: [-22, 0, 0], 2.3: [-22, 0, 0], 3.0: Z})}),
        "hurt": clip(0.35, {"body": rot({0: Z, 0.08: [-3, 0, 2], 0.35: Z}), "neck": rot({0: Z, 0.08: [-9, 0, 0], 0.35: Z}), "head": rot({0: Z, 0.35: Z})}),
        "death": clip(1.0, {"root": {"rotation": kf({**roll, 1.0: [0, 0, 90]}), "position": kf({k: [0, 5 * v[2] / 90, 0] for k, v in roll.items()} | {1.0: [0, 5, 0]})},
                            "head": rot({0: Z, 1.0: Z})}, loop="hold_on_last_frame"),
        "rear": clip(1.2, rear),
    }


SPEC = {"name": "Zombie Horse", "name_de": "Zombiepferd", "bones": bones, "clips": clips, "bounds": (4, 3), "materials": [("*", KINDS.material(paint))],
        "min_contrast": (60, "the green hide of the vanilla zombie horse")}
