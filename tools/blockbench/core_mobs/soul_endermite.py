"""Endermite of UMR Core: the vanilla endermite with two short feelers, the glowing eyes of an enderman and the red plate edges of ours."""
from __future__ import annotations

import math

from core_mobs import _crawler
from core_mobs._vanilla import Kinds, tone
from umr_mob import Bone, box

KINDS = Kinds()
PURPLE = ("#21172a", "#372747", "#3f2d52", "#4a355f", "#5a4272")
RED = ("#5e1226", "#86182f", "#ad2239")
SIZES = ((4, 3, 2), (6, 4, 5), (3, 3, 1), (1, 2, 1))
NAMES = ["head", "segment_1", "segment_2", "segment_3"]


def bones() -> list[Bone]:
    out = _crawler.segments(SIZES)
    for side, s in (("left", 1), ("right", -1)):
        x = 1 if s > 0 else -2
        out.append(Bone(f"antenna_{side}", "head", (s * 1.5, 3, -3), (-25, s * -14, 0), [("feeler", box(x, 3, -5, 1, 1, 2))]))
    return KINDS.strip(out)


def paint(kind, bone, p, n):
    x, y, z = p
    if kind == "feeler":
        return PURPLE[4 if n[1] > 0.5 else 1]
    if bone == "head" and n[2] < -0.5 and 1 < y < 2 and abs(x) > 1:
        return "#e079fa", True
    if bone != "head" and n[1] > -0.5 and abs(n[2]) < 0.5 and math.floor(z) % 3 == 0 and (n[1] > 0.5 or y > 2):
        return RED[1 + (n[1] > 0.5 and abs(x) > 1)]
    if n[1] > 0.5 and abs(x) < 1:                               # the darker line along the back
        return PURPLE[1]
    return tone(PURPLE, p, n, 2.3 if y > 2 else 1.7, 9 + len(bone), (2, 1))


def clips() -> dict:
    return _crawler.clips(NAMES, "move", 2.5, 0.4, 4, 0.5, 1.0)


SPEC = {"name": "Endermite", "name_de": "Endermite", "bones": bones, "clips": clips, "bounds": (2, 1), "materials": [("*", KINDS.material(paint))],
        "min_contrast": (14, "the dark purple of the vanilla endermite")}
