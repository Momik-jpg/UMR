"""Particle sprites of the UMR weapon effects (WeaponFxParticle):

- weapon_slash_0..7 (64x64): a glowing crescent revealed quickly from its left end to its right end, bright core line,
  soft falloff, tapered ends, fading out in the last frames;
- weapon_glint_0..3 (8x8): a plus-shaped twinkle (grow, peak, shrink);
- weapon_blood_0..1 (8x8): an opaque blood drop (long while falling, round splat); drawn in its own colours.

Grey on purpose: the particle tints them with the weapon colour and draws them additively.
Run: python tools/item_art/weapon_fx_sprites.py src/main/resources/assets/usless_mobs/textures/particle
"""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
S = 64
yy, xx = np.mgrid[0:S, 0:S] + 0.5
cx, cy, R = 32.0, 60.0, 40.0   # band centred in the sprite (apex y 20, ends y 45)
r = np.hypot(xx - cx, yy - cy)
ang = np.degrees(np.arctan2(cy - yy, xx - cx))         # 90 = up
A0, A1 = 158.0, 22.0                                    # arc from the left end to the right end
pos = np.clip((A0 - ang) / (A0 - A1), -1, 2)            # 0 left end .. 1 right end
for f in range(8):
    t = (f + 0.5) / 8.0
    # a cut is fast: half the crescent shows in the first frame, all of it in the second,
    # then the tail follows the head and the crescent fades
    head = min(1.15, 0.6 + f * 0.55)                    # leading edge sweeps left -> right
    tail = -0.15 + max(0, f - 1) * 0.14                 # trailing edge follows
    seg = (pos - tail) / max(1e-3, head - tail)          # 0 at the tail, 1 at the head
    inside = (seg >= 0) & (seg <= 1) & (pos >= 0) & (pos <= 1)
    taper = np.sin(np.pi * np.clip(pos, 0, 1)) ** 0.6   # ends of the crescent thin out
    fresh = np.clip(seg, 0, 1) ** 0.7                    # brighter near the head
    w = (1.4 + 6.5 * taper) * (1.0 - 0.3 * t)
    headsoft = np.clip((1.0 - seg) / 0.12, 0, 1)        # no hard cut at the leading edge
    headsoft = headsoft * headsoft * (3 - 2 * headsoft)
    d = r - R
    glow = np.exp(-(d / (w * 1.25)) ** 2)
    core = np.exp(-((d - w * 0.35) / (w * 0.32 + 0.35)) ** 2)
    a = inside * headsoft * (0.55 * glow + 0.75 * core) * (0.35 + 0.65 * fresh) * taper
    fade = (1.0, 1.0, 0.95, 0.85, 0.7, 0.52, 0.35, 0.2)[f]
    a = np.clip(a * fade, 0, 1)
    lum = np.clip(0.62 + 0.38 * core / np.maximum(1e-3, 0.55 * glow + 0.75 * core) * 1.4, 0, 1)
    img = np.zeros((S, S, 4), np.uint8)
    img[..., 0] = img[..., 1] = img[..., 2] = (lum * 255).astype(np.uint8)
    img[..., 3] = (a * 255).astype(np.uint8)
    img[img[..., 3] < 6] = 0
    Image.fromarray(img).save(out / f"weapon_slash_{f}.png")
# glint: plus-shaped twinkle on a 7x7 centre, 4 frames (grow, peak, shrink)
for f, arm in enumerate([1, 2, 3, 1]):
    img = np.zeros((8, 8, 4), np.uint8)
    c = 3
    for i in range(-arm, arm + 1):
        v = 255 if i == 0 else (200 if abs(i) == 1 else 150)
        img[c, c + i] = (v, v, v, 255); img[c + i, c] = (v, v, v, 255)
    if arm >= 2:
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            img[c + dy, c + dx] = (140, 140, 140, 150)
    Image.fromarray(img).save(out / f"weapon_glint_{f}.png")
# blood drop: dark red, light glint upper left; frame 0 long drop, frame 1 round
BLOOD = [(58, 2, 6), (96, 6, 10), (138, 12, 16), (176, 30, 28), (226, 92, 80)]
drops = [
    ["...#....", "...#....", "..###...", "..###...", ".#####..", ".#####..", "..###...", "........"],
    ["........", "........", "..###...", ".#####..", ".#####..", ".#####..", "..###...", "........"],
]
for f, rows in enumerate(drops):
    img = np.zeros((8, 8, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "#":
                edge = x == 0 or row[x - 1] != "#" or x == 7 or row[x + 1] != "#"
                c = BLOOD[1] if (edge and x > 2) or y >= 5 else BLOOD[2]
                img[y, x] = c + (255,)
    gy, gx = (3, 2) if f == 0 else (3, 2)
    img[gy, gx] = BLOOD[4] + (255,)
    Image.fromarray(img).save(out / f"weapon_blood_{f}.png")
print("ok")
