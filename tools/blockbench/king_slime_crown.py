"""The King Slime's crown, a real royal crown on Andrin's approved King Slime body.

The approved body atlas (64 px) stays untouched. The crown is its own bone with its own texture
(textures/entity/king_slime_crown.png): KingSlimeRenderer overrides the texture for the "crown"
bone and GeckoLib reads that bone's UVs in the crown texture's pixels. Every face has its own
UV rect, so each face is designed (no single band image stretched over every face).

Shape and paint come from tools/item_art/crown_art.py, so the boss wears the very crown the player can win:
gold with rubies, eight texels per unit. The four corner points stand across the corner (cube rotation).

Usage: python tools/blockbench/king_slime_crown.py   (patches the runtime geo and writes the texture)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "item_art"))

from PIL import Image  # noqa: E402

import crown_art  # noqa: E402
import umr_mob  # noqa: E402
from umr_mob import Bone, box  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "src/main/resources/assets/usless_mobs"
GEO = ASSETS / "geo/king_slime.geo.json"
TEXTURE = ASSETS / "textures/entity/king_slime_crown.png"
SOURCE = ROOT / "Modelle/Blockbench/king_slime/crown_bone.json"

SIT = 13.75  # foot ring sinks a quarter pixel into the slime's top face (y 14)


PARTS = crown_art.crown_parts()


def crown_cubes() -> list:
    return [box(p.pos[0], p.pos[1] + SIT, p.pos[2], *p.size) for p in PARTS]


# the preview model looks along -z, so its west face is the wearer's left (+x)
FACE = {"north": "front", "south": "back", "west": "left", "east": "right", "up": "up", "down": "down"}


def paint(crown: dict, size: int) -> Image.Image:
    """The gold of the king's crown on every cube; crown["cubes"] keeps the order of PARTS."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for part, cube in zip(PARTS, crown["cubes"]):
        for face, uv in cube["uv"].items():
            u, v = uv["uv"]
            for (i, j), c in crown_art.paint(part, FACE[face], "gold").items():
                img.putpixel((int(u) + i, int(v) + j), (*c, 255))
    return img


def main() -> int:
    bones = [Bone("root", None, (0, 0, 0)), Bone("crown", "root", (0, 14, 0), cubes=crown_cubes())]
    geo = umr_mob.to_geo_hd(bones, "geometry.king_slime_crown", density=crown_art.D)
    crown = next(b for b in geo["minecraft:geometry"][0]["bones"] if b["name"] == "crown")
    paint(crown, geo["minecraft:geometry"][0]["description"]["texture_width"]).save(TEXTURE)
    for part, cube in zip(PARTS, crown["cubes"]):
        if part.yaw:
            cube["pivot"], cube["rotation"] = [part.pivot[0], cube["origin"][1], part.pivot[1]], [0, part.yaw, 0]
    crown["parent"] = "body"
    runtime = json.loads(GEO.read_text(encoding="utf-8"))
    g = runtime["minecraft:geometry"][0]
    g["bones"] = [b for b in g["bones"] if b["name"] != "crown"] + [crown]
    GEO.write_text(json.dumps(runtime, indent=2) + "\n", encoding="utf-8")
    SOURCE.write_text(json.dumps(crown, indent=2) + "\n", encoding="utf-8")
    size = geo["minecraft:geometry"][0]["description"]["texture_width"]
    print(f"crown: {len(crown['cubes'])} cubes, texture {size}x{size} -> {TEXTURE.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
