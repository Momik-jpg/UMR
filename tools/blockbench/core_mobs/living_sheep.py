"""Woolly Sheep of UMR Core: the vanilla sheep, its wool a layer of locks, with our wool cap, side ears and the horns of the rams."""
from __future__ import annotations

from core_mobs._quad import SIDES, legs, quad, ramp
from core_mobs._vanilla import Kinds, face_uv, rows, tone
from mobs.living_sheep import HORN, SKIN, WOOL
from umr_mob import Bone, box

KINDS = Kinds()
FLESH, FLEECE = ramp(SKIN), ramp(WOOL)
FACE = ("......", "bb..bb", "kw..wk", "......", "..pp..", "......")


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 14, 0), cubes=[("skin", box(-4, 12, -8, 8, 6, 16))]),
        Bone("body_fleece", "body", (0, 14, 0), cubes=[("wool", box(-4, 12, -8, 8, 6, 16, 1.75))]),
        Bone("thick_fleece", "body", (0, 14, 0), cubes=[("wool", box(-5, 11, -9, 10, 8, 18, 1.75))]),
        Bone("neck", "body", (0, 18, -8)),
        Bone("head", "neck", (0, 18, -8), cubes=[("head", box(-3, 16, -14, 6, 6, 8)), ("muzzle", box(-2, 16, -15, 4, 3, 1))]),
        Bone("head_fleece", "head", (0, 18, -8), cubes=[("wool", box(-3, 16, -12, 6, 6, 6, 0.6)), ("wool", box(-2, 22, -13, 4, 2, 5))]),
        Bone("tail", "body", (0, 17, 8), cubes=[("skin", box(-1, 13, 8, 2, 4, 1))]),
        Bone("tail_fleece", "tail", (0, 17, 8), cubes=[("wool", box(-1, 12, 9, 2, 4, 2, 0.5))]),
    ]
    for side, s in SIDES:
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [Bone(f"ear_{side}", "head", (s * 3, 20, -12), rotation=(0, 0, -16 * s), cubes=[("ear", b(3, 19, -12.7, 3, 1, 1))]),
                Bone(f"horn_{side}", "head", (s * 3, 21, -10), cubes=[("horn", b(3, 21, -11, 3, 2, 4)), ("horn", b(4, 18, -8, 2, 4, 2)), ("horn", b(4, 17, -12, 2, 2, 4))])]
    quads = legs(3, -5, 7, 12)
    for leg in tuple(quads):
        x, _, z = leg.pivot
        quads.append(Bone(f"{leg.name}_fleece", leg.name, leg.pivot, cubes=[("wool", box(x - 2, 6, z - 2, 4, 6, 4, 0.5))]))
    return KINDS.strip(out + quads)


def paint(kind, bone, p, n):
    x, y, z = p
    u, v, _ = face_uv(p, n)
    if kind == "wool":                                      # rows of locks, each with a dark lower edge
        edge = v % 2 == 0 and (u + v) % 4 < 2
        return FLEECE[max(0, 3 - edge - (n[1] < -0.5) - (y < 13 and abs(n[1]) < 0.5) + (n[1] > 0.5))]
    if kind == "horn":
        return HORN[2 if (v + round(z)) % 3 == 0 else 0 if n[1] > 0.5 else 1]
    if kind == "head" and n[2] < -0.5:
        c = rows(FACE, p, 22, 3)
        if c in "kwb":
            return {"k": "#17110e", "w": "#ffffff", "b": FLESH[1]}[c]
    if kind == "muzzle":
        return "#c98f84" if n[2] < -0.5 and y > 18 and abs(x) < 1 else FLESH[2 if y > 16.9 else 1] if n[2] < -0.5 else FLESH[3]
    if kind == "ear":
        return "#d9a294" if n[2] < -0.5 else FLESH[3]
    if kind == "leg" and y < 2:
        return "#3a2f27" if y < 1 or n[1] < -0.5 else "#4b3d33"
    return tone(FLESH, p, n, 3.0 if y > 7 else 2.3, 6)


def clips() -> dict:
    return quad("living_sheep", bones(), 12, (0.95, 0.849), (0.48, 3.581), (9, 2, 38), 5)


SPEC = {"name": "Sheep", "name_de": "Schaf", "bones": bones, "clips": clips, "materials": [("*", KINDS.material(paint))],
        "min_contrast": (40, "white wool that the renderer tints with the dye colour")}
