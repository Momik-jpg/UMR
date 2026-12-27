"""Silberfisch-Königin: the 16x16 icon of the Verderbter Lockruf (a bone whistle with a corrupted crystal). Her model and
texture come from tools/silverfish/build_queen_model.py.

    python tools/item_art/build_queen_assets.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
LURE = ROOT / "src/main/resources/assets/usless_mobs/textures/item/corrupted_lure.png"


LURE_GRID = [
    "................",
    "................",
    "..........cc....",
    ".........cCCc...",
    "........cCWCc...",
    ".......bbcCc....",
    "......bBBbc.....",
    ".....bBWBb......",
    "....bBBBb.......",
    "...bBBBb........",
    "..bBhBb.........",
    "..bBBb..........",
    "..obb...........",
    ".oo.............",
    "................",
    "................",
]
LURE_COLOURS = {
    ".": (0, 0, 0, 0), "b": (120, 104, 86, 255), "B": (214, 200, 172, 255), "W": (246, 240, 226, 255),
    "h": (70, 58, 50, 255), "c": (74, 36, 112, 255), "C": (168, 96, 232, 255), "o": (96, 70, 40, 255),
}


def main() -> None:
    icon = Image.new("RGBA", (16, 16))
    for y, row in enumerate(LURE_GRID):
        for x, ch in enumerate(row):
            icon.putpixel((x, y), LURE_COLOURS[ch])
    icon.save(LURE)


if __name__ == "__main__":
    main()
