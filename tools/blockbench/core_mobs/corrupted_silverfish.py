"""Silverfish of UMR Core: the vanilla silverfish, with three crumbs of stone and ore stuck to the bristles on the back.

The renderer reads the file names of the old silverfish, see ``install_as``."""
from __future__ import annotations

import math

from core_mobs import _crawler
from core_mobs._vanilla import Kinds, face_uv, tone
from surface import hash01
from umr_mob import Bone, box

KINDS = Kinds()
GREY = ("#6b6c6b", "#7b7c7c", "#8a8b8b", "#999b99", "#a9aca8")
BRISTLE = ("#8e9485", "#7a7e8b", "#a5aa9c")
SIZES = ((3, 2, 2), (4, 3, 2), (6, 4, 3), (3, 3, 3), (2, 2, 3), (2, 1, 2), (1, 1, 2))
NAMES = ["head"] + [f"segment_{i}" for i in range(1, 7)]


def bones() -> list[Bone]:
    out = _crawler.segments(SIZES)
    at = {b.name: b for b in out}
    at["segment_1"].cubes.append(("bristle", box(-3, 0, -1, 6, 4, 1)))
    at["segment_2"].cubes += [("bristle", box(-4, 0, 1, 8, 6, 1)), ("ore", box(0, 4, 2, 2, 1, 2)), ("stone", box(-2, 4, 1, 1, 1, 1))]
    at["segment_3"].cubes.append(("stone", box(-1, 3, 5, 1, 1, 1)))
    at["segment_4"].cubes.append(("bristle", box(-3, 0, 8, 6, 4, 1)))
    return KINDS.strip(out)


def paint(kind, bone, p, n):
    x, y, z = p
    if kind == "bristle":                                       # single hairs in a half circle, seen from both sides
        if abs(n[2]) < 0.5:
            return None
        u, v = abs(math.floor(x) + 0.5), math.floor(y)
        top = {"segment_1": 4, "segment_2": 6, "segment_4": 4}[bone]
        wide = {"segment_1": 3, "segment_2": 4, "segment_4": 3}[bone]
        r = math.hypot(u / wide, (v + 0.5) / top)
        return BRISTLE[int(u + v) % 3] if 0.8 < r < 1.05 and hash01(int(u), v, 3) < 0.5 else None
    if kind == "ore":
        return "#d8af93" if (math.floor(x) + math.floor(z)) % 2 or n[1] > 0.5 else "#a77f64"
    if kind == "stone":
        return "#6d6d6d" if n[1] < 0.5 else "#8f8f8f"
    if bone == "head" and n[2] < -0.5 and y > 1 and abs(x) > 0.6:
        return "#1e1e1e"
    u, v, _ = face_uv(p, n)
    return tone(GREY, p, n, 2.4 if n[1] > 0.5 else 1.8, 5 + len(bone), (2, 1))


def clips() -> dict:
    return _crawler.clips(NAMES, "walk", 9, 0.6, 4, 0.4, 1.8)


SPEC = {"name": "Silverfish", "name_de": "Silberfischchen", "bones": bones, "clips": clips, "bounds": (2, 1), "materials": [("*", KINDS.material(paint))],
        "install_as": {"geo": "silverfish_v07.geo.json", "animations": "silverfish_v08.animation.json", "textures/entity": "silverfish_v06.png"},
        "min_contrast": (40, "the quiet greys of the vanilla silverfish")}
