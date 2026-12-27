"""The King Slime's crown, a real royal crown on Andrin's approved King Slime body.

The approved body atlas (64 px) stays untouched. The crown is its own bone with its own texture
(textures/entity/king_slime_crown.png): KingSlimeRenderer overrides the texture for the "crown"
bone and GeckoLib reads that bone's UVs in the crown texture's pixels. Every face has its own
UV rect, so each face is designed (no single band image stretched over every face).

Shape and paint come from tools/item_art/crown_art.py, so the boss wears the very crown the player can win:
gold with rubies, sixteen texels per unit. The four corner points stand across the corner (cube rotation).

Usage: python tools/blockbench/king_slime_crown.py   (patches the runtime geo and writes the texture)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "item_art"))

import build_royal_crowns  # noqa: E402
import crown_art  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "src/main/resources/assets/usless_mobs"
GEO = ASSETS / "geo/king_slime.geo.json"
TEXTURE = ASSETS / "textures/entity/king_slime_crown.png"
SOURCE = ROOT / "Modelle/Blockbench/king_slime/crown_bone.json"

SIT = 13.75  # foot ring sinks a quarter pixel into the slime's top face (y 14)


BOXES = build_royal_crowns.crown("gold")
build_royal_crowns.pack(BOXES)

# the model looks along -z, so its west face is the wearer's left (+x)
FACE = {"north": "front", "south": "back", "west": "left", "east": "right", "up": "up", "down": "down"}


def cube(worn) -> dict:
    """One box of the worn crown as a GeckoLib cube; every face reads the same texels as on the worn crown."""
    part, d = worn.part, crown_art.D
    rects = {build_royal_crowns.SIDE[name]: rect for name, rect in build_royal_crowns.face_rects(worn).items()}
    uv = {name: {"uv": [round(v * d) for v in rects[face][:2]], "uv_size": [round(v * d) for v in rects[face][2:]]}
          for name, face in FACE.items()}
    x, y, z = part.pos
    out = {"origin": [x, y + SIT, z], "size": list(part.size), "uv": uv}
    if part.yaw:
        out["pivot"], out["rotation"] = [part.pivot[0], y + SIT, part.pivot[1]], [0, part.yaw, 0]
    return out


def main() -> int:
    texture, glow = build_royal_crowns.paint(BOXES)
    texture.save(TEXTURE)
    glow.save(TEXTURE.with_name("king_slime_crown_glow.png"))
    crown = {"name": "crown", "parent": "body", "pivot": [0, 14, 0], "cubes": [cube(b) for b in BOXES]}
    runtime = json.loads(GEO.read_text(encoding="utf-8"))
    g = runtime["minecraft:geometry"][0]
    g["bones"] = [b for b in g["bones"] if b["name"] != "crown"] + [crown]
    GEO.write_text(json.dumps(runtime, indent=2) + "\n", encoding="utf-8")
    SOURCE.write_text(json.dumps(crown, indent=2) + "\n", encoding="utf-8")
    print(f"crown: {len(crown['cubes'])} cubes, texture {texture.width} px -> {TEXTURE.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
