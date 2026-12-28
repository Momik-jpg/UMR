"""Paints the spikes that bosses raise out of the ground: boss_spike_root.png and boss_spike_thorn.png.

The boxes are those of BossSpikeRenderer.createLayer(); that model is drawn with y pointing up, so the first texel row
of every side is its lowest one.
    python tools/item_art/build_boss_spikes.py
"""
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "src/main/resources/assets/usless_mobs/textures/entity"
# u, v, width, height, depth of every box, from the ground up
BOXES = [(0, 0, 10, 10, 10), (0, 20, 6, 9, 6), (24, 20, 3, 9, 3), (40, 0, 3, 8, 3)]
ROOT = [(46, 31, 20), (66, 45, 28), (88, 62, 38), (112, 82, 50), (140, 106, 66)]
MOSS = [(52, 84, 34), (72, 110, 42), (98, 138, 54)]
STEM = [(24, 30, 26), (36, 48, 34), (50, 68, 42), (68, 92, 52), (92, 122, 66)]
THORNS = [(116, 26, 78), (178, 48, 118), (226, 104, 164)]


def sides(box):
    """(u, v, width, height, light) of the four sides; light 0 is the brightest."""
    u, v, w, h, d = box
    x = u
    for width, light in ((d, 1), (w, 0), (d, 1), (w, 0)):
        yield x, v + d, width, h, light
        x += width


def caps(box):
    u, v, w, _, d = box
    return (u + d, v, w, d), (u + d + w, v, w, d)


def root(rng, x, y, width, height, light, level):
    """Bark: upright grain two texels wide, darker towards the ground, moss at the foot."""
    tone = {}
    for column in range(width):
        tone[column] = tone[column - 1] if column % 2 and rng.random() < 0.6 else rng.choice((1, 2, 2, 3))
    moss = level == 0 and [rng.randint(1, 4) for _ in range(width)]
    for column in range(width):
        for row in range(height):
            if moss and row < moss[column]:
                yield x + column, y + row, MOSS[min(2, row // 2 + (light == 0))]
                continue
            shade = tone[column] - light + (row > height * 0.6) + (level > 0 and row > height * 0.7)
            if column in (0, width - 1):
                shade += 1 if light == 0 else 0
            if rng.random() < 0.07:
                shade -= 1
            yield x + column, y + row, ROOT[max(0, min(4, shade))]


def thorn(rng, x, y, width, height, light, level):
    """A dark briar: smooth stem with a lit ridge, and thorns two texels wide in a slanting row; the tip is all thorn."""
    for column in range(width):
        for row in range(height):
            along = (row + column // 2) % 5
            if level == 2 and row > height * 0.4:
                yield x + column, y + row, THORNS[min(2, (row > height * 0.7) + (light == 0))]
            elif along == 0 and column % 4 in (1, 2):
                yield x + column, y + row, THORNS[(column % 4 == 2) + (light == 0)]
            elif along == 4 and column % 4 in (1, 2):
                yield x + column, y + row, STEM[0]
            else:
                shade = 2 - light + (column == width // 2) - (column in (0, width - 1)) + (row > height * 0.6)
                yield x + column, y + row, STEM[max(0, min(4, shade))]


def build(name, paint, cap):
    image = Image.new("RGBA", (64, 64))
    rng = random.Random(name)
    for level, box in enumerate(BOXES):
        for x, y, width, height, light in sides(box):
            for px, py, colour in paint(rng, x, y, width, height, light, level):
                image.putpixel((px, py), colour + (255,))
        for x, y, width, height in caps(box):
            for px in range(width):
                for py in range(height):
                    edge = px in (0, width - 1) or py in (0, height - 1)
                    image.putpixel((x + px, y + py), cap[1 if edge else 0] + (255,))
    image.save(OUT / f"boss_spike_{name}.png")


if __name__ == "__main__":
    build("root", root, (ROOT[4], ROOT[2]))
    build("thorn", thorn, (THORNS[1], STEM[1]))
