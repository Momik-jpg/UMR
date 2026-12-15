"""Writes Bedrock geo files for the vanilla Java models that UMR mobs reuse (wolf, rabbit, vex,
Minecraft 1.20.1 layer definitions), so the clean-sheet rebuild can read their cubes and UVs."""
import json
import math
from pathlib import Path

PI = math.pi
# part: (parent, java offset, java rotation rad, [(u, v, x, y, z, w, h, d, inflate)])
WOLF = (64, 32, {
    "head": (None, (-1, 13.5, -7), (0, 0, 0), [(0, 0, -2, -3, -2, 6, 6, 4, 0), (16, 14, -2, -5, 0, 2, 2, 1, 0),
                                              (16, 14, 2, -5, 0, 2, 2, 1, 0), (0, 10, -0.5, -0.001, -5, 3, 3, 4, 0)]),
    "body": (None, (0, 14, 2), (PI / 2, 0, 0), [(18, 14, -3, -2, -3, 6, 9, 6, 0)]),
    "upper_body": (None, (-1, 14, -3), (PI / 2, 0, 0), [(21, 0, -3, -3, -3, 8, 6, 7, 0)]),
    "right_hind_leg": (None, (-2.5, 16, 7), (0, 0, 0), [(0, 18, 0, 0, -1, 2, 8, 2, 0)]),
    "left_hind_leg": (None, (0.5, 16, 7), (0, 0, 0), [(0, 18, 0, 0, -1, 2, 8, 2, 0)]),
    "right_front_leg": (None, (-2.5, 16, -4), (0, 0, 0), [(0, 18, 0, 0, -1, 2, 8, 2, 0)]),
    "left_front_leg": (None, (0.5, 16, -4), (0, 0, 0), [(0, 18, 0, 0, -1, 2, 8, 2, 0)]),
    "tail": (None, (-1, 12, 8), (PI / 5, 0, 0), [(9, 18, 0, 0, -1, 2, 8, 2, 0)]),
})
R20 = -0.34906584
RABBIT = (64, 32, {
    "body": (None, (0, 19, 8), (R20, 0, 0), [(0, 0, -3, -2, -10, 6, 5, 10, 0)]),
    "left_hind_foot": (None, (3, 17.5, 3.7), (0, 0, 0), [(26, 24, -1, 5.5, -3.7, 2, 1, 7, 0)]),
    "right_hind_foot": (None, (-3, 17.5, 3.7), (0, 0, 0), [(8, 24, -1, 5.5, -3.7, 2, 1, 7, 0)]),
    "left_haunch": (None, (3, 17.5, 3.7), (R20, 0, 0), [(30, 15, -1, 0, 0, 2, 4, 5, 0)]),
    "right_haunch": (None, (-3, 17.5, 3.7), (R20, 0, 0), [(16, 15, -1, 0, 0, 2, 4, 5, 0)]),
    "left_front_leg": (None, (3, 17, -1), (-0.17453292, 0, 0), [(8, 15, -1, 0, -1, 2, 7, 2, 0)]),
    "right_front_leg": (None, (-3, 17, -1), (-0.17453292, 0, 0), [(0, 15, -1, 0, -1, 2, 7, 2, 0)]),
    "head": (None, (0, 16, -1), (0, 0, 0), [(32, 0, -2.5, -4, -5, 5, 4, 5, 0), (32, 9, -0.5, -2.5, -5.5, 1, 1, 1, 0)]),
    "right_ear": ("head", (0, 16, -1), (0, -0.2617994, 0), [(52, 0, -2.5, -9, -1, 2, 5, 1, 0)]),
    "left_ear": ("head", (0, 16, -1), (0, 0.2617994, 0), [(58, 0, 0.5, -9, -1, 2, 5, 1, 0)]),
    "tail": (None, (0, 20, 7), (-0.3490659, 0, 0), [(52, 6, -1.5, -1.5, 0, 3, 3, 2, 0)]),
})
VEX = (32, 32, {
    "root": (None, (0, -2.5, 0), (0, 0, 0), []),
    "body": ("root", (0, 17.5, 0), (0, 0, 0), [(0, 10, -1.5, 0, -1, 3, 4, 2, 0), (0, 16, -1.5, 1, -1, 3, 5, 2, -0.2)]),
    "head": ("root", (0, 17.5, 0), (0, 0, 0), [(0, 0, -2.5, -5, -2.5, 5, 5, 5, 0)]),
    "right_arm": ("body", (-1.75, 17.75, 0), (0, 0, 0), [(23, 0, -1.25, -0.5, -1, 2, 4, 2, -0.1)]),
    "left_arm": ("body", (1.75, 17.75, 0), (0, 0, 0), [(23, 6, -0.75, -0.5, -1, 2, 4, 2, -0.1)]),
    "left_wing": ("body", (0.5, 18.5, 1), (0, 0, 0), [(16, 14, 0, 0, 0, 0, 5, 8, 0)]),
    "right_wing": ("body", (-0.5, 18.5, 1), (0, 0, 0), [(16, 14, 0, 0, 0, 0, 5, 8, 0)]),
})


def geo(name, model):
    tw, th, parts = model
    bones = []
    for n, (par, (px, py, pz), (rx, ry, rz), cubes) in parts.items():
        b = {"name": n, "pivot": [-px, 24 - py, pz]}
        if par:
            b["parent"] = par
        if rx or ry or rz:
            b["rotation"] = [round(-math.degrees(rx), 4), round(-math.degrees(ry), 4), round(math.degrees(rz), 4)]
        b["cubes"] = [dict({"origin": [-(px + x + w), 24 - (py + y + h), pz + z], "size": [w, h, d], "uv": [u, v]},
                           **({"inflate": inf} if inf else {})) for u, v, x, y, z, w, h, d, inf in cubes]
        bones.append(b)
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
        "identifier": f"geometry.{name}", "texture_width": tw, "texture_height": th}, "bones": bones}]}


if __name__ == "__main__":
    here = Path(__file__).parent
    for n, m in (("wolf", WOLF), ("rabbit", RABBIT), ("vex", VEX)):
        (here / f"{n}.geo.json").write_text(json.dumps(geo(n, m), indent=1))
