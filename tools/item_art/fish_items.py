"""Pixel art (16 x 16) for the fish rework items: Lebertran, Lachsrogen, Giftstachel.

Usage: python tools/item_art/fish_items.py  (writes into src/main/resources/assets/usless_mobs/textures/item)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "src/main/resources/assets/usless_mobs/textures/item"

# one character per pixel; '.' = transparent
COD_LIVER_OIL = (
    "................",
    "......kkkk......",
    "......kcck......",
    ".......gg.......",
    "......gwwg......",
    ".....gwyyyg.....",
    "....gwyyyyyg....",
    "....gwyYYyyg....",
    "....gyYYyyog....",
    "....gyyyyyog....",
    "....gyyyyoog....",
    "....gyyyooog....",
    ".....gyoooog....",
    "......gggggg....",
    "................",
    "................",
)
SALMON_ROE = (
    "................",
    "................",
    "......ab..ab....",
    ".....aRba.Rba...",
    "....ab.ab.aba...",
    "...aRba.aRba....",
    "...abaab.ab.ab..",
    "..ab.aRba..aRba.",
    "..aRb.aba.ab.ab.",
    "...ab..ab.aRba..",
    "....aRba.ab.ab..",
    ".....ab..aRba...",
    "..........ab....",
    "................",
    "................",
    "................",
)
PUFFER_SPINE = (
    "................",
    "..............dd",
    ".............dD.",
    "............sD..",
    "...........sS...",
    "..........sS....",
    ".........sS.....",
    "........sS......",
    ".......sS.......",
    "......sS........",
    ".....yS.........",
    "....yYy.........",
    "...yYy..........",
    "..oYy...........",
    "..oo............",
    "................",
)
PALETTES = {
    "cod_liver_oil": {"k": "#5a3e22", "c": "#8a6238", "g": "#9fb8c4", "w": "#e8f2f6", "y": "#e0b23a",
                      "Y": "#f8e48a", "o": "#b07a1e"},
    "salmon_roe": {"a": "#c2402a", "b": "#8a2416", "R": "#ffb070"},
    "puffer_spine": {"d": "#3a2c10", "D": "#5a4618", "s": "#f4ecc8", "S": "#c8b886", "y": "#e8c03a",
                     "Y": "#f6dc6a", "o": "#9a7a1c"},
}
ART = {"cod_liver_oil": COD_LIVER_OIL, "salmon_roe": SALMON_ROE, "puffer_spine": PUFFER_SPINE}


def hexc(h: str) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255


def render(name: str) -> Image.Image:
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(ART[name]):
        assert len(row) == 16, (name, y, row)
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), hexc(PALETTES[name][ch]))
    return im


def main() -> None:
    for name in ART:
        render(name).save(OUT / f"{name}.png")
        print("wrote", name)


if __name__ == "__main__":
    main()
