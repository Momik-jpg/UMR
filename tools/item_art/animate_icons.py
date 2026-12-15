"""Animated item/block textures (icon pass 2026-12): crystals sparkle, cores and hearts pulse.

Vanilla animates textures with a vertical frame strip plus a ``.png.mcmeta`` (prismarine, sea lantern,
magma, compass). Here the still icon stays frame 0 and is shown most of the time; extra frames add
a short sparkle (one bright pixel with a small cross glint, at a few spots in turn) or a slow pulse
(the inner colours brighten a little and back, interpolated).

The script is idempotent: frame 0 of an existing strip is used as the still image.

Run it LAST, after build_item_icons_16.py and build_block_textures.py (those write still images).
Usage: python tools/item_art/animate_icons.py [--root <repo>]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
if "--root" in sys.argv:
    ROOT = Path(sys.argv[sys.argv.index("--root") + 1])
ASSETS = [ROOT / "src/main/resources/assets/usless_mobs/textures",
          ROOT / "src/main/mobs/endermite/resources/assets/usless_mobs/textures"]

SPARKLE = [  # crystals and gems: (texture path below textures/, number of sparkle spots)
    ("item/celestial_crystal", 3), ("item/living_crystal", 3), ("item/void_crystal", 3),
    ("item/nature_crystal", 3), ("item/soul_crystal", 3),
    ("item/dark_crystal", 2), ("item/awakened_celestial_crystal", 4), ("item/awakened_living_crystal", 4),
    ("item/awakened_void_crystal", 4), ("item/balance_catalyst", 3), ("item/corrupted_crystal", 3),
    ("item/corrupted_shard", 2), ("item/soul_fragment", 2), ("item/frost_core", 3),
    ("block/living_crystal_block", 3), ("block/celestial_aether_block", 4),
]
PULSE = [  # living things and cores: slow breathing glow
    ("item/giant_ink_heart", 0.16), ("item/living_core", 0.12), ("item/void_core", 0.14),
    ("item/schleimkern", 0.10), ("item/netherite_schleimkern", 0.10), ("item/helping_soul", 0.14),
    ("item/glow_flare", 0.18),
]


def find(rel: str) -> Path:
    for a in ASSETS:
        p = a / f"{rel}.png"
        if p.exists():
            return p
    raise FileNotFoundError(rel)


def still(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    w = im.width
    return im.crop((0, 0, w, w))


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def lerp(c, t, k):
    return tuple(int(round(c[i] + (t[i] - c[i]) * k)) for i in range(3)) + (c[3],)


def interior(im, x, y):
    w, h = im.size
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        xx, yy = x + dx, y + dy
        if not (0 <= xx < w and 0 <= yy < h) or im.getpixel((xx, yy))[3] == 0:
            return False
    return True


def spots(im: Image.Image, n: int):
    """Brightest interior pixels, spread apart (greedy, at least 4 px between spots)."""
    w, h = im.size
    cand = sorted(((lum(im.getpixel((x, y))), x, y) for y in range(h) for x in range(w)
                   if im.getpixel((x, y))[3] > 0 and interior(im, x, y)), reverse=True)
    cand = cand[: max(n * 6, 12)]
    picked = []
    for _, x, y in cand:
        if all(abs(x - px) + abs(y - py) >= 4 * max(1, w // 16) for px, py in picked):
            picked.append((x, y))
        if len(picked) == n:
            break
    return picked


def sparkle(rel: str, n: int):
    path = find(rel)
    base = still(path)
    frames = [base]
    seq = [{"index": 0, "time": 34}]
    for i, (x, y) in enumerate(spots(base, n)):
        a = base.copy()  # flash: white core + lit cross
        b = base.copy()  # fade
        white = (255, 255, 255, 255)
        k = max(1, base.width // 16)          # HD icons: the glint covers one 16-grid texel

        def put(img, xx, yy, amount):
            if 0 <= xx < base.width and 0 <= yy < base.height and base.getpixel((xx, yy))[3] > 0:
                img.putpixel((xx, yy), lerp(base.getpixel((xx, yy)), white, amount))
        for dy in range(k):
            for dx in range(k):
                put(a, x + dx, y + dy, 0.9)
                put(b, x + dx, y + dy, 0.45)
        for ox, oy in ((k, 0), (-k, 0), (0, k), (0, -k)):
            for dy in range(k):
                for dx in range(k):
                    put(a, x + ox + dx, y + oy + dy, 0.4)
        frames += [a, b]
        seq += [{"index": 1 + 2 * i, "time": 3}, {"index": 2 + 2 * i, "time": 3}, {"index": 0, "time": 22 + 7 * i}]
    write(path, frames, {"animation": {"frames": seq}})


def pulse(rel: str, amount: float):
    path = find(rel)
    base = still(path)
    frames = [base]
    for k in (0.5, 1.0):
        f = base.copy()
        for y in range(base.height):
            for x in range(base.width):
                c = base.getpixel((x, y))
                mx, mn = max(c[:3]), min(c[:3])
                sat = (mx - mn) / mx if mx else 0
                if c[3] > 0 and sat > 0.35 and mx > 70:  # only the glowing, coloured parts breathe
                    g = 1 + amount * 1.6 * k
                    f.putpixel((x, y), tuple(min(255, int(round(v * g + 18 * amount * k))) for v in c[:3]) + (c[3],))
        frames.append(f)
    write(path, frames, {"animation": {"interpolate": True, "frames": [
        {"index": 0, "time": 18}, {"index": 1, "time": 8}, {"index": 2, "time": 10}, {"index": 1, "time": 8}]}})


def write(path: Path, frames, meta):
    w = frames[0].width
    strip = Image.new("RGBA", (w, w * len(frames)))
    for i, f in enumerate(frames):
        strip.paste(f, (0, i * w))
    strip.save(path)
    Path(str(path) + ".mcmeta").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def main():
    for rel, n in SPARKLE:
        sparkle(rel, n)
    for rel, a in PULSE:
        pulse(rel, a)
    print("animated:", len(SPARKLE) + len(PULSE))


if __name__ == "__main__":
    main()
