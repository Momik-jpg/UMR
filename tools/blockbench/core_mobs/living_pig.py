"""Truffle Pig of UMR Core: the vanilla pig with our flopping ears, dusky spots, curled tail and dark trotters.

The three coats of the Complete pig stay: pink, red-brown with a dark face, and the curly cream Mangalitza."""
from __future__ import annotations

import math

from core_mobs._quad import SIDES, legs, quad, ramp
from core_mobs._vanilla import Kinds, face_uv, rows, tone
from mobs.living_pig import COATS
from umr_mob import Bone, box

KINDS = Kinds()
LEATHER, IRON = ("#4a2411", "#5a2a14", "#74391c", "#8a4a26"), ("#8d8d8d", "#b9b9b9")
FACE = ("........", "........", "bb....bb", "kw....wk", "........", "........", "........", "........")
SPOTS = {1: ((3, 11, 2, 2), (-5, 8, 1.5, 1)), -1: ((-3, 10.5, 2, 2), (5, 8, 1.5, 1.5))}         # left and right flank: z, y, half sizes


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 9, 0), cubes=[("coat", box(-5, 6, -8, 10, 8, 16))]),
        Bone("saddle", "body", (0, 14, 0), cubes=[("saddle", box(-5, 6, -8, 10, 8, 16, 0.5))]),
        Bone("head", "body", (0, 12, -6), cubes=[("head", box(-4, 8, -14, 8, 8, 8)), ("snout", box(-2, 9, -16, 4, 3, 2))]),
        Bone("tail", "body", (0, 11, 8), cubes=[("tail", box(-0.5, 10, 8, 1, 1, 1)), ("tail", box(-0.5, 11, 8.5, 1, 1, 1)), ("tail", box(0.5, 10.5, 8.75, 1, 1, 1))]),
    ]
    for side, s in SIDES:
        out.append(Bone(f"ear_{side}", "head", (s * 4, 16, -11), rotation=(0, 0, -14 * s), cubes=[("ear", box(4 if s > 0 else -5, 12, -13, 1, 4, 3))]))
    return KINDS.strip(out + legs(3, -5, 7, 6))


def painter(name: str):
    coat, skin, hoof = COATS[name]
    fur, snout = ramp(coat), ramp(skin)

    def paint(kind, bone, p, n):
        x, y, z = p
        side = abs(n[0]) > 0.5
        if kind == "saddle":
            if n[1] > 0.5:
                return tone(LEATHER, p, n, 1.8 if abs(x) < 3 else 1.0, 5, (3, 3), 0.6) if -5 <= z < 3 else None
            if side and -4 <= z < 2 and y > 10:
                return tone(LEATHER, p, n, 1.2, 6, (3, 3), 0.6)
            if side and -2 <= z < 0:
                return IRON[y > 7.5] if y < 9 else LEATHER[0]
            return LEATHER[0] if n[1] < -0.5 and -2 <= z < 0 else None
        if kind == "snout":
            if n[2] < -0.5:
                return snout[0] if 1 < abs(x) and 10 <= y < 11 else snout[2]
            return snout[1]
        if kind == "ear":
            return snout[1] if n[0] * x < 0 else fur[1 if y < 13 else 2]
        if kind == "tail":
            return fur[2]
        if kind == "leg":
            return hoof if y < 1 or n[1] < -0.5 else tone(fur, p, n, 2.2 if name else 2.8, 7) if y >= 2 else fur[1]
        if kind == "head" and n[2] < -0.5:
            c = rows(FACE, p, 16)
            if c != ".":
                return {"k": "#1c1212", "w": "#ffffff", "b": fur[1]}[c]
        if name == "_warm" and kind == "head" and (n[2] < -0.5 and y < 12 or side and z < -12 and y < 11):
            return snout[1]                                                 # the dark face
        if name == "_cold":                                                 # rows of curls
            u, v, _ = face_uv(p, n)
            return fur[3 - (v % 3 == 0 and (u + v // 3) % 3 != 0) + (n[1] > 0.5) - (n[1] < -0.5)]
        if name == "" and kind == "coat" and side:
            if any(abs(z - a) < u and abs(y - b) < v and not (abs(z - a) > u - 1 and abs(y - b) > v - 1 and math.floor(z) % 2) for a, b, u, v in SPOTS[1 if x > 0 else -1]):
                return fur[1]
        return tone(fur, p, n, 3.1 if y > 9 else 2.5, 9, (3, 2), 0.6)
    return KINDS.material(paint)


def clips() -> dict:
    return quad("living_pig", bones(), 6, (0.7, 0.792), (0.42, 2.834), (3, 1, 34))


SPEC = {"name": "Pig", "name_de": "Schwein", "bones": bones, "clips": clips, "materials": [("*", painter(""))],
        "texture_variants": {k: [("*", painter(k))] for k in ("_warm", "_cold")}, "min_contrast": (40, "the even pink of the vanilla pig")}
