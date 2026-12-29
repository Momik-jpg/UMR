"""Storm Steed of UMR Core: the vanilla skeleton horse, see-through between the ribs, with the spark of its lightning in the eyes.

``charge`` lights up inside the ribs while a thunderstorm feeds it."""
from __future__ import annotations

import math

from core_mobs import grave_steed
from core_mobs._quad import SIDES, ramp
from core_mobs._vanilla import Kinds, Z, clip, face_uv, rot, tone
from mobs.storm_steed import BONE as TONES, FLASH
from umr_mob import Bone, box

KINDS = Kinds()
BONE = ramp(TONES)


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 13, 8), cubes=[("ribs", box(-5, 11, -12, 10, 10, 22)), ("spine", box(-1, 19, -11, 2, 1, 20))]),
        Bone("charge", "body", (0, 15, 0), cubes=[("charge", box(-4, 13, -7, 8, 6, 12))]),
        Bone("saddle", "body", (0, 21, 0), cubes=[("seat", box(-5, 12, -4, 10, 9, 9, 0.5)), *[("iron", box(5.5 if s > 0 else -6.5, 10, -1, 1, 3, 2)) for _, s in SIDES]]),
        Bone("neck", "body", (0, 20, -12), rotation=(30, 0, 0), cubes=[("neck", box(-2, 14, -14, 4, 12, 7)), ("spur", box(-1, 15, -7, 2, 16, 1))]),
        Bone("head", "neck", (0, 26, -10), cubes=[("skull", box(-3, 26, -14, 6, 5, 7)), ("snout", box(-2, 27, -19, 4, 4, 5))]),
        Bone("jaw", "head", (0, 27, -13), cubes=[("jaw", box(-2, 26, -18, 4, 1, 5))]),
        Bone("tail", "body", (0, 18, 10), rotation=(30, 0, 0), cubes=[("tail", box(-1, 7, 10, 2, 11, 2))]),
    ]
    for side, s in SIDES:
        x = 3 * s
        out.append(Bone(f"ear_{side}", "head", (s * 1.5, 31, -7.5), rotation=(0, 0, -5 * s), cubes=[("ear", box(0.5 if s > 0 else -2.5, 30, -8, 2, 3, 1))]))
        for part, z, parent in (("front", -11.75, "body"), ("back", 7.75, "root")):
            out.append(Bone(f"leg_{part}_{side}", parent, (x, 11, z + 0.75 * (part == "front")), cubes=[
                ("shank", box(x - 1, 2, z - 1, 2, 9, 2)), ("joint", box(x - 1.5, 5, z - 1.5, 3, 2, 3)), ("joint", box(x - 2, 9, z - 2, 4, 2, 4)), ("hoof", box(x - 2, 0, z - 2, 4, 3, 4))]))
    return KINDS.strip(out)


def paint(kind, bone, p, n):
    x, y, z = p
    up, down, side = n[1] > 0.5, n[1] < -0.5, abs(n[0]) > 0.5
    u, v, _ = face_uv(p, n)
    if kind == "charge":
        return FLASH[(0, 1, 1, 2, 2)[(u + v // 2) % 5]], True
    if kind in ("seat", "iron"):
        return grave_steed.paint(kind, bone, p, n)
    if kind == "ribs":
        i = math.floor(z + 12)
        if side:
            if y >= 19:                                                   # the edge of the back
                return tone(BONE, p, n, 3.2, 1)
            if i < 5 or i >= 17:                                          # shoulder blade and pelvis
                inside = (2 <= i - 0 < 3 or i in (19, 20)) and 12 <= y < 14
                return None if inside or y < 12 and i in (4, 17) else tone(BONE, p, n, 3.0 if y > 14 else 2.3, 2)
            if y < 12:
                return BONE[1] if i < 13 else None
            return (tone(BONE, p, n, 2.8 if y > 15 else 2.0, 3) if y > 12 + max(0, (i - 12) // 2) else None) if i % 3 == 0 else None
        if up:
            return tone(BONE, p, n, 3.4, 4) if abs(x) < 2 or i < 5 or i >= 17 or i % 3 == 0 else None
        if down:
            return BONE[1] if abs(x) < 1 or i < 5 or i >= 17 or i % 3 == 0 and i < 13 else None
        return tone(BONE, p, n, 2.6, 5) if abs(x) > 2 or y > 16 or y < 13 else None
    if kind == "hoof":
        return ("#333137", "#46444a", "#5c5a5e")[2 if up else 0 if y < 1 or down else 1]
    if kind == "skull" and side and 28 <= y < 30 and -13 <= z < -10:       # the socket with a spark in it
        return (FLASH[1], True) if y >= 29 and -12 <= z < -10 else "#1b1a20"
    if kind == "snout" and (n[2] < -0.5 and abs(x) > 1 or side and z < -18) and 28 <= y < 30:
        return "#2b292e"
    if kind == "jaw" or kind == "snout" and y < 28 and not down:           # rows of teeth
        return BONE[4 if u % 2 else 1]
    if kind == "neck" and not up and v % 4 == 0 or kind in ("tail", "spur") and v % 3 == 0:
        return BONE[1 if kind == "spur" else 2]                                                    # between the vertebrae
    return tone(BONE, p, n, 3.0, 6)


def clips() -> dict:
    out = grave_steed.clips()
    a = 0.5                                                               # the hoof lands at 0.12 s
    out["attack"] = clip(a, {"body": rot({0: Z, 0.05: [-14, 0, 0], 0.12: [6, 0, 0], a: Z}), "neck": rot({0: Z, 0.12: [16, 0, 0], a: Z}), "head": rot({0: Z, a: Z}),
                             "leg_front_left": rot({0: Z, 0.05: [-58, 0, 0], 0.12: [-26, 0, 0], a: Z})})
    return out


SPEC = {"name": "Skeleton Horse", "name_de": "Skelettpferd", "bones": bones, "clips": clips, "bounds": (4, 3), "materials": [("*", KINDS.material(paint))]}
