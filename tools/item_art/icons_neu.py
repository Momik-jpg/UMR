"""Key item icons drawn from scratch (2026-12, "von null"): faceted shapes instead of the shared crystal crown.

Every icon is built from flat facets (polygons on the 16x16 grid). Each facet gets one tone of a 5-step
ramp chosen by which way it faces (light from the top left, like vanilla items), then a 1-texel outline
in the darkest ramp tone (not black) and a few highlight texels. No noise.

The old icons all used the same four-spike crystal crown; here every crystal family gets its own silhouette:
living = tall hex prism with a leaf, celestial = two-pointed star gem, void = diagonal shard pair,
nature = crystal growing out of a moss clump, dark = obsidian blade shard, soul = teardrop flame crystal,
frost = hexagonal ice gem with a glowing heart; slime balls = soft blob with a visible inner core.

Writes still 16x16 PNGs; run tools/item_art/animate_icons.py afterwards (it re-animates the sparkle/pulse
icons from frame 0).
Usage: python tools/item_art/icons_neu.py [--out <dir>]
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "src/main/resources/assets/usless_mobs/textures/item"
if "--out" in sys.argv:
    OUT = Path(sys.argv[sys.argv.index("--out") + 1])


def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def inside(poly, x, y):
    """Point in polygon (even-odd), pixel centre x+0.5, y+0.5."""
    px, py, hit = x + 0.5, y + 0.5, False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


SCALE = 4 if "--hd64" in sys.argv else (2 if "--hd" in sys.argv else 1)   # 2 = 32 px, 4 = 64 px; shapes in 16-unit coords


class Icon:
    """Tone grid of 16*SCALE pixels; all shape coordinates are given on the 16 grid."""

    def __init__(self, scale=None):
        self.s = scale or SCALE
        self.n = 16 * self.s
        self.tone = [[None] * self.n for _ in range(self.n)]   # ramp index per pixel
        self.col = [[None] * self.n for _ in range(self.n)]    # final colour

    def _cells(self):
        s = self.s
        for y in range(self.n):
            for x in range(self.n):
                yield x, y, (x + 0.5) / s, (y + 0.5) / s

    def where(self, pred, t):
        """Set tone t where pred(u, v, tone) is true (u, v = 16-grid coordinates of the pixel centre)."""
        for x, y, u, v in self._cells():
            if pred(u, v, self.tone[y][x]):
                self.tone[y][x] = t

    def facet(self, poly, t):
        self.where(lambda u, v, _: inside(poly, u - 0.5, v - 0.5), t)

    def disc(self, cx, cy, r, t, squash=1.0):
        self.where(lambda u, v, _: (u - cx) ** 2 + ((v - cy) / squash) ** 2 <= r * r, t)

    def px(self, pts, t):
        s = self.s
        for x, y in pts:
            if 0 <= x < 16 and 0 <= y < 16:
                for dy in range(s):
                    for dx in range(s):
                        self.tone[y * s + dy][x * s + dx] = t

    def paint(self, ramp, outline=None, extra=None):
        """ramp: 5 hex colours dark..light (+ optional 6th highlight). extra: {tone: hex} for accents.
        HD (scale > 1): 1-pixel outline plus a lit rim on top/left edges and a shaded rim bottom/right."""
        if self.s >= 4:
            return self._paint_lit(ramp, outline, extra)
        cols = [hx(c) for c in ramp]
        extra = {k: hx(v) for k, v in (extra or {}).items()}
        n, T = self.n, self.tone

        def filled(x, y):
            return 0 <= x < n and 0 <= y < n and T[y][x] is not None

        for y in range(n):
            for x in range(n):
                t = T[y][x]
                if t is None:
                    continue
                if t in extra:
                    self.col[y][x] = extra[t]
                    continue
                if self.s > 1 and t < len(cols) - 1:
                    if not filled(x, y - 1) or not filled(x - 1, y):
                        t = min(t + 1, len(cols) - 1)
                    elif not filled(x, y + 1) or not filled(x + 1, y):
                        t = max(t - 1, 0)
                self.col[y][x] = cols[t]
        oc = hx(outline) if outline else cols[0]
        line = [(x, y) for y in range(n) for x in range(n) if T[y][x] is None and any(
            filled(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, y in line:
            self.col[y][x] = oc
        return self

    def _paint_lit(self, ramp, outline, extra):
        """64 px mode: flat facet colours get a rounded bevel lit from the top left (normal from the
        distance to the silhouette), a soft diagonal gradient, a specular glint on the lit bevel,
        a faint material grain and a 2-pixel outline. Facet borders stay crisp."""
        import numpy as np
        from scipy import ndimage
        cols = [hx(c) for c in ramp]
        ex = {k: hx(v) for k, v in (extra or {}).items()}
        n, s = self.n, self.s
        base = np.zeros((n, n, 3))
        mask = np.zeros((n, n), bool)
        for y in range(n):
            for x in range(n):
                t = self.tone[y][x]
                if t is not None:
                    mask[y, x] = True
                    base[y, x] = (ex[t] if t in ex else cols[min(t, len(cols) - 1)])[:3]
        D = 1.6 * s                                          # bevel width (pixels)
        dist = ndimage.distance_transform_edt(mask)
        h = np.clip(dist / D, 0, 1)
        h = np.sin(h * np.pi / 2)                            # rounded profile
        gy, gx = np.gradient(ndimage.gaussian_filter(h, 0.8))
        nz = 1.0 / D
        nrm = np.sqrt(gx * gx + gy * gy + nz * nz)
        L = np.array([-0.55, -0.62, 0.56])                   # light from the top left, a bit from the front
        lam = (-gx * L[0] - gy * L[1] + nz * L[2]) / nrm     # gradient points inward
        yy, xx = np.mgrid[0:n, 0:n] / (n - 1)
        diag = 1.06 - 0.14 * (xx + yy) / 2                   # whole icon: lit top left
        shade = (0.62 + 0.52 * lam) * diag
        rng = np.random.default_rng(len(ramp) * 7919 + n)
        grain = 1 + 0.035 * ndimage.gaussian_filter(rng.standard_normal((n, n)), 0.7)
        rgb = base * shade[..., None] * grain[..., None]
        spec = np.clip((lam - 0.78) / 0.22, 0, 1) * (h < 0.95)
        rgb = rgb + (255 - rgb) * (0.55 * spec)[..., None]
        rgb = np.clip(rgb, 0, 255)
        oc = np.array((hx(outline) if outline else cols[0])[:3], float)
        ring = ndimage.binary_dilation(mask, iterations=max(1, s // 2)) & ~mask
        out = np.zeros((n, n, 4), np.uint8)
        out[mask, :3] = rgb[mask].round().astype(np.uint8)
        out[mask, 3] = 255
        out[ring, :3] = oc.astype(np.uint8)
        out[ring, 3] = 255
        self._img = Image.fromarray(out, "RGBA")
        return self

    def image(self):
        if getattr(self, "_img", None) is not None:
            return self._img
        im = Image.new("RGBA", (self.n, self.n), (0, 0, 0, 0))
        for y in range(self.n):
            for x in range(self.n):
                if self.col[y][x]:
                    im.putpixel((x, y), self.col[y][x])
        return im


def slime_ball(ramp, outline):
    i = Icon()
    i.disc(8, 8.6, 6.2, 1, squash=0.92)          # soft blob, slightly flattened by weight
    i.disc(7.4, 8.0, 5.2, 2, squash=0.92)
    i.facet([(6, 7), (10, 7), (10, 11), (6, 11)], 3)   # inner core cube, like vanilla slime
    i.facet([(6, 7), (10, 7), (10, 8), (6, 8)], 4)
    i.facet([(9, 8), (10, 8), (10, 11), (9, 11)], 1)
    i.px([(4, 5), (5, 4), (4, 6), (6, 4)], 4)            # gloss top left
    i.px([(5, 5)], 5)
    i.px([(11, 13), (12, 12), (10, 13)], 0)               # heavy bottom right
    return i.paint(ramp, outline)


def living_crystal():
    i = Icon()
    # tall hexagonal prism standing slightly to the right, pointed tip
    i.facet([(7, 4), (9, 1), (9, 13), (7, 14)], 4)        # lit left face
    i.facet([(9, 1), (11, 4), (11, 13), (9, 13)], 2)      # shaded right face
    i.facet([(7, 4), (9, 1), (9, 4)], 5)                  # tip highlight
    i.facet([(9, 13), (11, 13), (10, 14), (7, 14)], 1)
    # small side crystal
    i.facet([(11, 9), (13, 7), (14, 9), (14, 14), (11, 14)], 2)
    i.facet([(13, 7), (14, 9), (14, 14), (13, 14)], 1)
    # leaf curling from the base to the left
    i.facet([(2, 9), (5, 8), (7, 11), (7, 14), (4, 13)], 6)
    i.facet([(3, 10), (5, 9), (6, 12)], 7)
    i.px([(5, 11), (6, 12)], 8)
    return i.paint(["1f5a24", "2e7a2c", "4aa23a", "6ec44c", "98e070", "e8ffd0"], "174018",
                   {6: "3f8a2a", 7: "5aa838", 8: "2a6020"})


def celestial_crystal():
    i = Icon()
    # four-pointed star gem: vertical long, horizontal short, faceted in quarters
    c = (8, 8)
    i.facet([(8, 1), c, (5, 8)], 5)
    i.facet([(8, 1), (11, 8), c], 3)
    i.facet([(5, 8), c, (8, 15)], 2)
    i.facet([c, (11, 8), (8, 15)], 1)
    i.facet([(2, 8), (6, 6), c, (6, 10)], 4)
    i.facet([(14, 8), (10, 6), c, (10, 10)], 2)
    i.px([(7, 6), (7, 7), (8, 7)], 6)                     # bright heart
    i.px([(3, 3), (13, 12)], 7)                            # gold twinkles
    i.px([(12, 3)], 7)
    return i.paint(["2a4c86", "4a7cc2", "78aee6", "a6d2f6", "cfe8fc", "ffffff", "ffffff"], "1c3364",
                   {6: "ffffff", 7: "f8d24a"})


def void_crystal():
    i = Icon()
    # big shard leaning to the top right
    i.facet([(4, 13), (10, 2), (12, 4), (7, 14)], 3)
    i.facet([(10, 2), (12, 4), (12, 2)], 5)
    i.facet([(7, 14), (12, 4), (12, 7), (9, 14)], 1)
    # smaller shard leaning left
    i.facet([(2, 7), (4, 5), (7, 12), (5, 14)], 2)
    i.facet([(2, 7), (4, 5), (3, 5)], 4)
    # dark base and a portal fleck
    i.facet([(3, 13), (11, 13), (10, 15), (4, 15)], 0)
    i.px([(8, 8), (9, 7)], 6)
    return i.paint(["231033", "4a1f72", "6e34a6", "9452cc", "c08ef0", "f2e0ff", "e8b8ff"], "160a22",
                   {6: "e8b8ff"})


def nature_crystal():
    i = Icon()
    i.disc(8, 12.5, 5.8, 6, squash=0.55)                  # moss clump
    i.disc(7, 12, 4.2, 7, squash=0.5)
    i.facet([(6, 11), (8, 2), (10, 11)], 3)               # emerald spike
    i.facet([(6, 11), (8, 2), (8, 11)], 4)
    i.facet([(8, 2), (8, 5), (7, 6)], 5)
    i.facet([(3, 11), (4, 6), (6, 11)], 2)               # side spikes
    i.facet([(10, 11), (12, 7), (13, 11)], 2)
    i.facet([(12, 7), (13, 11), (12, 11)], 1)
    i.px([(4, 14), (11, 13), (6, 14)], 8)
    return i.paint(["0f4a2a", "1a6e3a", "28a050", "48c870", "8ae8a8", "e0fff0"], "0c3520",
                   {6: "3c6a1e", 7: "5a8c2c", 8: "a08048"})


def dark_crystal():
    i = Icon()
    # obsidian blade shard, diagonal like a sword in the inventory
    i.facet([(2, 14), (12, 3), (14, 2), (13, 5), (4, 15)], 2)
    i.facet([(2, 14), (12, 3), (14, 2), (3, 13)], 3)
    i.facet([(12, 3), (14, 2), (13, 4)], 4)
    i.px([(5, 11), (6, 10), (9, 7), (10, 6)], 5)          # purple vein
    i.px([(7, 9)], 6)
    return i.paint(["0e0a16", "1c1528", "2c2240", "463a62", "7a6aa0"], "08060c", {5: "7a3ab8", 6: "c27af0"})


def soul_crystal():
    i = Icon()
    # teardrop crystal with a flame-like tip
    i.disc(8, 10.5, 4.4, 2)
    i.facet([(4, 10), (8, 1), (12, 10)], 2)
    i.facet([(4, 10), (8, 1), (8, 10)], 3)
    i.disc(6.8, 10.5, 2.6, 3)
    i.facet([(8, 1), (8, 5), (7, 5)], 4)
    i.px([(6, 9), (6, 10)], 5)
    i.px([(10, 13), (9, 14)], 1)
    i.px([(8, 11), (7, 12)], 6)
    return i.paint(["4a0e14", "7a1620", "b02a30", "dc4a44", "f68a76", "ffd8c8"], "300810", {6: "ffd060"})


def frost_core():
    i = Icon()
    # hexagonal ice gem, glowing heart
    hexo = [(8, 1), (14, 4.5), (14, 11.5), (8, 15), (2, 11.5), (2, 4.5)]
    i.facet(hexo, 2)
    i.facet([(8, 1), (8, 8), (2, 4.5)], 4)
    i.facet([(8, 1), (14, 4.5), (8, 8)], 3)
    i.facet([(2, 4.5), (8, 8), (2, 11.5)], 3)
    i.facet([(14, 11.5), (8, 8), (8, 15)], 1)
    i.disc(8, 8, 2.3, 5)
    i.px([(8, 8), (7, 7)], 6)
    i.px([(4, 4)], 6)
    return i.paint(["1e4a78", "3878b0", "64a6d8", "9accf0", "cfe8fa", "7ad8ff", "ffffff"], "143456",
                   {5: "7ad8ff", 6: "ffffff"})


ICONS = {
    "blauer_schleimball": lambda: slime_ball(["2a55a6", "3570c0", "3f82d6", "74b4f2", "d2f0ff", "ffffff"], "17285c"),
    "goldener_schleimball": lambda: slime_ball(["c2810e", "d8980f", "e9b115", "fdf55f", "fff7a8", "ffffff"], "8a5a06"),
    "living_crystal": living_crystal,
    "celestial_crystal": celestial_crystal,
    "void_crystal": void_crystal,
    "nature_crystal": nature_crystal,
    # dark_crystal: the from-scratch blade shard read thinner than the current icon -> current kept
    "soul_crystal": soul_crystal,
    "frost_core": frost_core,
}


# ------------------------------------------------------------------ variants B / C (for comparison only)
def slime_drip(ramp, outline):
    i = Icon()
    i.disc(8, 7.5, 5.6, 2)
    i.disc(7, 6.8, 4.2, 3)
    i.facet([(6, 11), (10, 11), (9, 14), (7, 14)], 2)          # drip hanging below
    i.disc(8, 14.2, 1.4, 1)
    i.px([(5, 4), (4, 5), (5, 5)], 4)
    i.px([(4, 4)], 5)
    i.px([(9, 6), (10, 7), (6, 9)], 4)                          # bubbles
    i.px([(11, 10), (12, 9)], 1)
    return i.paint(ramp, outline)


def slime_gel(ramp, outline):
    i = Icon()
    i.facet([(3, 4), (13, 4), (14, 5), (14, 13), (13, 14), (3, 14), (2, 13), (2, 5)], 2)   # soft gel cube
    i.facet([(3, 4), (13, 4), (12, 6), (4, 6)], 4)
    i.facet([(12, 6), (14, 5), (14, 13), (12, 13)], 1)
    i.facet([(5, 8), (9, 8), (9, 12), (5, 12)], 3)                                       # core
    i.px([(4, 5), (5, 5)], 5)
    i.px([(10, 9), (6, 7)], 4)
    return i.paint(ramp, outline)


def living_cluster():
    i = Icon()
    i.facet([(6, 12), (7, 3), (9, 3), (10, 12)], 4)
    i.facet([(8, 3), (9, 3), (10, 12), (8, 12)], 2)
    i.facet([(2, 12), (3, 7), (5, 6), (6, 12)], 3)
    i.facet([(10, 12), (12, 6), (14, 8), (13, 12)], 2)
    i.facet([(1, 11), (5, 10), (8, 12), (12, 10), (15, 11), (12, 15), (4, 15)], 6)        # leaf cup
    i.facet([(3, 12), (8, 13), (12, 12), (10, 14), (5, 14)], 7)
    i.px([(7, 4), (7, 5)], 5)
    return i.paint(["1f5a24", "2e7a2c", "4aa23a", "6ec44c", "98e070", "e8ffd0"], "174018",
                   {6: "3f8a2a", 7: "5aa838"})


def living_vine():
    i = Icon()
    i.facet([(5, 4), (8, 1), (11, 4), (11, 13), (8, 15), (5, 13)], 3)
    i.facet([(5, 4), (8, 1), (8, 15), (5, 13)], 4)
    i.facet([(8, 1), (11, 4), (8, 4)], 5)
    i.px([(4, 12), (5, 11), (6, 10), (7, 10), (8, 9), (9, 8), (10, 7), (11, 6), (12, 5), (12, 4)], 6)   # vine
    i.px([(3, 13), (13, 3), (11, 5), (6, 9)], 7)
    return i.paint(["1f5a24", "2e7a2c", "4aa23a", "6ec44c", "98e070", "e8ffd0"], "174018",
                   {6: "5a3c1e", 7: "52a030"})


def celestial_moon():
    i = Icon()
    i.disc(8, 8, 6.4, 3)
    i.disc(10.6, 6.6, 5.2, None)                   # carve the crescent
    i.where(lambda u, v, t: t is not None and (u - 10.6) ** 2 + (v - 6.6) ** 2 <= 27, None)
    i.disc(5.2, 8, 2.2, 4)
    i.px([(3, 6), (4, 5)], 5)
    i.px([(12, 11), (13, 4)], 7)
    i.px([(11, 3)], 7)
    return i.paint(["2a4c86", "4a7cc2", "78aee6", "a6d2f6", "cfe8fc", "ffffff", "ffffff", "f8d24a"], "1c3364",
                   {7: "f8d24a"})


def celestial_octa():
    i = Icon()
    i.facet([(8, 1), (3, 8), (8, 8)], 5)
    i.facet([(8, 1), (13, 8), (8, 8)], 3)
    i.facet([(3, 8), (8, 15), (8, 8)], 2)
    i.facet([(13, 8), (8, 15), (8, 8)], 1)
    i.px([(1, 8), (2, 8), (14, 8), (15, 8), (2, 7), (13, 9)], 7)   # gold ring through the waist
    i.px([(6, 5)], 6)
    return i.paint(["2a4c86", "4a7cc2", "78aee6", "a6d2f6", "cfe8fc", "ffffff", "ffffff", "f8d24a"], "1c3364",
                   {7: "f0c430", 6: "ffffff"})


def void_cube():
    i = Icon()
    i.facet([(3, 6), (8, 3), (13, 6), (8, 9)], 4)
    i.facet([(3, 6), (8, 9), (8, 15), (3, 12)], 2)
    i.facet([(8, 9), (13, 6), (13, 12), (8, 15)], 1)
    i.px([(5, 10), (6, 10), (5, 11)], 6)
    i.px([(10, 10), (11, 10), (10, 11)], 6)
    i.px([(8, 5), (7, 5)], 5)
    return i.paint(["231033", "4a1f72", "6e34a6", "9452cc", "c08ef0", "f2e0ff", "e8b8ff"], "160a22",
                   {6: "e8b8ff"})


def void_crescent():
    i = Icon()
    i.facet([(3, 13), (5, 6), (9, 2), (13, 1), (10, 4), (8, 8), (7, 13)], 3)
    i.facet([(9, 2), (13, 1), (10, 4)], 5)
    i.facet([(5, 6), (8, 8), (7, 13), (3, 13)], 1)
    i.px([(12, 8), (13, 11), (11, 13)], 6)
    i.px([(6, 6)], 4)
    return i.paint(["231033", "4a1f72", "6e34a6", "9452cc", "c08ef0", "f2e0ff", "e8b8ff"], "160a22",
                   {6: "c27af0"})


def nature_flower():
    i = Icon()
    for cx, cy in ((8, 3.5), (4, 7), (12, 7), (5.5, 11), (10.5, 11)):
        i.disc(cx, cy, 2.6, 3)
    i.disc(8, 7.8, 2.4, 5)
    i.px([(7, 7)], 6)
    i.facet([(7, 12), (9, 12), (9, 16), (7, 16)], 7)
    return i.paint(["0f4a2a", "1a6e3a", "28a050", "48c870", "8ae8a8", "e0fff0", "ffffff"], "0c3520",
                   {5: "f0d860", 6: "fff6c0", 7: "3c6a1e"})


def nature_acorn():
    i = Icon()
    i.disc(8, 10, 4.6, 3, squash=1.15)
    i.disc(6.8, 9.2, 2.6, 4)
    i.facet([(3, 7), (13, 7), (12, 4), (4, 4)], 6)              # wooden cap
    i.facet([(4, 4), (12, 4), (11, 3), (5, 3)], 7)
    i.facet([(7, 1), (9, 1), (9, 3), (7, 3)], 6)
    i.px([(6, 8)], 5)
    return i.paint(["0f4a2a", "1a6e3a", "28a050", "48c870", "8ae8a8", "e0fff0"], "0c3520",
                   {6: "6a4626", 7: "8c6a3e"})


def soul_wisp():
    i = Icon()
    i.disc(8, 11, 4, 2)
    i.facet([(4, 11), (6, 5), (8, 8), (9, 2), (11, 7), (12, 11)], 2)
    i.facet([(5, 11), (6, 7), (8, 10), (9, 5), (10, 11)], 3)
    i.disc(8, 11.5, 2, 4)
    i.px([(8, 11)], 5)
    return i.paint(["4a0e14", "7a1620", "b02a30", "dc4a44", "f68a76", "ffd8c8"], "300810")


def soul_heart():
    i = Icon()
    i.disc(5.5, 6, 3.4, 2)
    i.disc(10.5, 6, 3.4, 2)
    i.facet([(2, 7), (14, 7), (8, 14)], 2)
    i.facet([(2, 7), (8, 7), (8, 14)], 3)
    i.disc(5, 5.4, 1.8, 4)
    i.px([(4, 4)], 5)
    i.px([(8, 7), (8, 8)], 1)
    return i.paint(["4a0e14", "7a1620", "b02a30", "dc4a44", "f68a76", "ffd8c8"], "300810")


def frost_flake():
    i = Icon()
    for (x0, y0, x1, y1) in ((8, 1, 8, 15), (2, 4, 14, 12), (2, 12, 14, 4)):
        n = 30
        for k in range(n + 1):
            x = round(x0 + (x1 - x0) * k / n - 0.01)
            y = round(y0 + (y1 - y0) * k / n - 0.01)
            i.px([(x, y)], 3)
    i.px([(7, 3), (9, 3), (7, 13), (9, 13), (4, 6), (12, 10), (4, 10), (12, 6)], 4)
    i.disc(8.5, 8.5, 1.6, 5)
    return i.paint(["1e4a78", "3878b0", "64a6d8", "9accf0", "cfe8fa", "ffffff"], "143456")


def frost_icicles():
    i = Icon()
    i.facet([(1, 2), (15, 2), (15, 4), (1, 4)], 4)
    for x, ln in ((2, 7), (5, 12), (8, 9), (11, 13), (14, 6)):
        i.facet([(x - 1, 4), (x + 2, 4), (x + 0.5, 4 + ln)], 3)
        i.facet([(x - 1, 4), (x + 0.5, 4), (x + 0.5, 4 + ln)], 4)
    i.px([(5, 6), (11, 7)], 6)
    return i.paint(["1e4a78", "3878b0", "64a6d8", "9accf0", "cfe8fa", "7ad8ff", "ffffff"], "143456")


BLUE = (["2a55a6", "3570c0", "3f82d6", "74b4f2", "d2f0ff", "ffffff"], "17285c")
GOLDR = (["c2810e", "d8980f", "e9b115", "fdf55f", "fff7a8", "ffffff"], "8a5a06")
VARIANTS = {
    "blauer_schleimball": (lambda: slime_drip(*BLUE), lambda: slime_gel(*BLUE)),
    "goldener_schleimball": (lambda: slime_drip(*GOLDR), lambda: slime_gel(*GOLDR)),
    "living_crystal": (living_cluster, living_vine),
    "celestial_crystal": (celestial_moon, celestial_octa),
    "void_crystal": (void_cube, void_crescent),
    "nature_crystal": (nature_flower, nature_acorn),
    "soul_crystal": (soul_wisp, soul_heart),
    "frost_core": (frost_flake, frost_icicles),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if "--varianten" in sys.argv:      # B/C designs, only into --out (never over the game icons)
        for name, (b, c) in VARIANTS.items():
            b().image().save(OUT / f"{name}_b.png")
            c().image().save(OUT / f"{name}_c.png")
        print("icon variants written:", 2 * len(VARIANTS), OUT)
        return
    for name, fn in ICONS.items():
        target = OUT / f"{name}.png"
        fn().image().save(target)
        meta = Path(str(target) + ".mcmeta")
        if meta.exists() and OUT == ROOT / "src/main/resources/assets/usless_mobs/textures/item":
            meta.unlink()     # animate_icons.py writes the strip + mcmeta again from this still
    print("icons (from scratch) written:", len(ICONS), OUT)


if __name__ == "__main__":
    main()
