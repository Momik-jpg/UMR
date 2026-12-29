"""Particles of UMR Core: the silverfish throws grey stone dust instead of magenta sparks, the endermite purple motes.

Usage: python tools/blockbench/core_particles.py   (writes src/core/resources/assets/usless_mobs/textures/particle)
"""
from __future__ import annotations

import colorsys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src/main/resources/assets/usless_mobs/textures/particle"
TARGET = ROOT / "src/core/resources/assets/usless_mobs/textures/particle"


def stone(r: float, g: float, b: float) -> tuple[float, float, float]:
    light = 0.35 + 0.45 * max(r, g, b)
    return light, light, light * 0.98


def ender(r: float, g: float, b: float) -> tuple[float, float, float]:
    _, s, v = colorsys.rgb_to_hsv(r, g, b)
    return colorsys.hsv_to_rgb(0.79, s * 0.75, v)


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    for pattern, colour in (("silverfish_*.png", stone), ("crimson_mote_*.png", ender)):
        for source in sorted(SOURCE.glob(pattern)):
            image = Image.open(source).convert("RGBA")
            for x in range(image.width):
                for y in range(image.height):
                    r, g, b, a = image.getpixel((x, y))
                    if a:
                        image.putpixel((x, y), (*(round(255 * c) for c in colour(r / 255, g / 255, b / 255)), a))
            image.save(TARGET / source.name)


if __name__ == "__main__":
    main()
