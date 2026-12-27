"""The King Slime's crown, a real royal crown on Andrin's approved King Slime body.

The approved body atlas (64 px) stays untouched. The crown is its own bone with its own texture
(textures/entity/king_slime_crown.png): KingSlimeRenderer overrides the texture for the "crown"
bone and GeckoLib reads that bone's UVs in the crown texture's pixels. Every face has its own
UV rect, so each face is designed (no single band image stretched over every face).

Shape and paint come from tools/item_art/crown_art.py, so the boss wears the very crown the player can win:
gold ring, gold band with rubies in bezels, four gold lilies, crimson velvet, two arches, orb and cross. Only gold,
ruby and velvet, so it stays as calm as the mob textures. At density 4 one texel is 1/16 block on the King rendered
at size 8 (scale 4), i.e. vanilla block texel size in the world.

Usage: python tools/blockbench/king_slime_crown.py   (patches the runtime geo and writes the texture)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "item_art"))

import crown_art  # noqa: E402
import umr_mob  # noqa: E402
from umr_mob import Bone, box  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "src/main/resources/assets/usless_mobs"
GEO = ASSETS / "geo/king_slime.geo.json"
TEXTURE = ASSETS / "textures/entity/king_slime_crown.png"
SOURCE = ROOT / "Modelle/Blockbench/king_slime/crown_bone.json"

SIT = 13.75  # foot ring sinks a quarter pixel into the slime's top face (y 14)


def crown_cubes() -> list:
    return [box(x, y + SIT, z, w, h, d) for _, _, (x, y, z), (w, h, d) in crown_art.king_boxes(tall=True)]


# the preview model looks along -z, so its west face is the wearer's left (+x)
FACE = {"north": "front", "south": "back", "west": "left", "east": "right", "up": "up", "down": "down"}


def main_faces():
    """Paint function for umr_mob.paint: cubes keep the order of king_boxes()."""
    names = {tuple(round(v, 3) for v in (x, y + SIT, z, w, h, d)): (n, k)
             for n, k, (x, y, z), (w, h, d) in crown_art.king_boxes(tall=True)}

    def material(p, cube, name):
        n, kind = names[tuple(round(v, 3) for v in (*cube["origin"], *cube["size"]))]
        for face, uv in cube["uv"].items():
            (u0, v0), (w, h) = uv["uv"], uv["uv_size"]
            for (i, j), c in crown_art.king_face(n, kind, FACE[face], int(abs(w)), int(abs(h))).items():
                p.img.putpixel((int(u0) + i, int(v0) + j), (*c, 255))
    return material


def main() -> int:
    bones = [Bone("root", None, (0, 0, 0)), Bone("crown", "root", (0, 14, 0), cubes=crown_cubes())]
    geo = umr_mob.to_geo_hd(bones, "geometry.king_slime_crown", density=4)
    painter = umr_mob.paint(geo, [("crown", main_faces())])
    TEXTURE.parent.mkdir(parents=True, exist_ok=True)
    painter.img.save(TEXTURE)
    crown = next(b for b in geo["minecraft:geometry"][0]["bones"] if b["name"] == "crown")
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
