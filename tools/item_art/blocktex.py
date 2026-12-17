"""16x16 block materials for UMR blocks (block texture pass, 2026-12).

Every material is built from shapes (cells, facets, blobs, veins) with a small colour ramp, never from
per-pixel noise, and tiles seamlessly (cells wrap around the edges). Light comes from the top left:
cell edges facing up/left get one step lighter, edges facing down/right one step darker.

Ramps are lists dark -> light (hex strings). All functions are deterministic (seeded random.Random).
"""
from __future__ import annotations

import math
import random

from PIL import Image


def hx(h: str):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def _cells(w, h, pts, stretch=(1.0, 1.0), angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)
    lab = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            best, bi = 1e9, 0
            for i, (cx, cy) in enumerate(pts):
                dx = (x + 0.5) - cx
                dy = (y + 0.5) - cy
                dx -= w * round(dx / w)
                dy -= h * round(dy / h)
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                d = (u / stretch[0]) ** 2 + (v / stretch[1]) ** 2
                if d < best:
                    best, bi = d, i
            lab[y][x] = bi
    return lab


def _img(grid):
    im = Image.new("RGBA", (16, 16))
    im.putdata([c for row in grid for c in row])
    return im


def bevel_cells(ramp: list[str], seed: int, n: int = 9, tones=(1, 2, 3), seam=True, stretch=(1.0, 1.0),
                angle=0.0, light_edge=True) -> list[list[tuple]]:
    """Cut stone / polished slabs: each cell one tone, lit top-left seam, dark bottom-right seam."""
    rng = random.Random(seed)
    pts = [(rng.uniform(0, 16), rng.uniform(0, 16)) for _ in range(n)]
    lab = _cells(16, 16, pts, stretch, angle)
    tone = [rng.choice(tones) for _ in range(n)]
    R = [hx(c) for c in ramp]
    out = [[R[tone[lab[y][x]]] for x in range(16)] for y in range(16)]
    if seam:
        for y in range(16):
            for x in range(16):
                me = lab[y][x]
                if lab[(y + 1) % 16][x] != me or lab[y][(x + 1) % 16] != me:
                    out[y][x] = R[0]
                elif light_edge and (lab[(y - 1) % 16][x] != me or lab[y][(x - 1) % 16] != me):
                    out[y][x] = R[min(len(R) - 1, tone[me] + 1)]
    return out


def soft_cells(ramp: list[str], seed: int, n: int = 7, tones=(1, 2, 2, 3)) -> list[list[tuple]]:
    """Calm polished surface: large soft cells one tone apart, no seams."""
    rng = random.Random(seed)
    pts = [(rng.uniform(0, 16), rng.uniform(0, 16)) for _ in range(n)]
    lab = _cells(16, 16, pts, (1.0, 0.8), 0.5)
    tone = [rng.choice(tones) for _ in range(n)]
    R = [hx(c) for c in ramp]
    return [[R[tone[lab[y][x]]] for x in range(16)] for y in range(16)]


def veins(grid, colour: str, seed: int, count: int = 2, length: int = 14, shadow: str | None = None):
    """Thin marble/obsidian veins: wandering 1 px lines (diagonal steps allowed), wrap around."""
    rng = random.Random(seed)
    c = hx(colour)
    s = hx(shadow) if shadow else None
    for _ in range(count):
        x, y = rng.randrange(16), rng.randrange(16)
        dx = rng.choice((1, -1))
        for _ in range(length):
            grid[y % 16][x % 16] = c
            if s is not None:
                grid[(y + 1) % 16][x % 16] = s if grid[(y + 1) % 16][x % 16] != c else c
            r = rng.random()
            if r < 0.45:
                x += dx
            elif r < 0.8:
                x += dx
                y += 1
            else:
                y += 1
    return grid


def gold_plate(ramp: list[str], seed: int = 7) -> list[list[tuple]]:
    """Polished metal plate: bevel frame, calm face, three diagonal shine streaks, two dents.
    ramp = [outline, dark, mid, light, hi]."""
    rng = random.Random(seed)
    R = [hx(c) for c in ramp]
    g = [[R[2] for _ in range(16)] for _ in range(16)]
    for i in range(16):
        g[0][i] = R[3]
        g[i][0] = R[3]
        g[15][i] = R[1]
        g[i][15] = R[1]
    g[0][15] = R[2]
    g[15][0] = R[2]
    # lower-right half of the face one step darker (soft fall-off)
    for y in range(1, 15):
        for x in range(1, 15):
            if x + y > 21:
                g[y][x] = R[1]
            elif x + y < 7:
                g[y][x] = R[3]
    # shine streaks going up-right
    for sx, sy, ln in ((3, 7, 4), (7, 6, 5), (9, 12, 3)):
        for k in range(ln):
            x, y = sx + k, sy - k
            if 1 <= x <= 14 and 1 <= y <= 14:
                g[y][x] = R[4] if k == ln // 2 else R[3]
    for (x, y) in ((11, 3), (4, 11)):
        g[y][x] = R[1]
        g[y][x + 1] = R[2]
    g[1][1] = R[4]
    return g


def blobs(base: str, ramp: list[str], seed: int, count: int = 22, rmin=1.3, rmax=2.6):
    """Moss / foliage: overlapping round tufts, each lit top-left, shaded bottom-right."""
    rng = random.Random(seed)
    R = [hx(c) for c in ramp]
    g = [[hx(base) for _ in range(16)] for _ in range(16)]
    for _ in range(count):
        cx, cy, r = rng.uniform(0, 16), rng.uniform(0, 16), rng.uniform(rmin, rmax)
        t = rng.choice((1, 2, 2, 3))
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                if dx * dx + dy * dy <= r * r:
                    lit = (dx + dy) / max(r, 0.01)
                    tt = t + (1 if lit < -0.9 else (-1 if lit > 0.9 else 0))
                    g[y % 16][x % 16] = R[max(0, min(len(R) - 1, tt))]
    return g


def crystal(ramp: list[str], seed: int, n: int = 7, sparkle: str | None = None, sparkles: int = 3,
            stretch=(1.25, 0.95)):
    """Crystal block: long diagonal facets, each one flat tone, bright edges top-left, dark seams
    bottom-right, a few sparkles on facet corners. ramp = [seam, dark, mid, light, hi]."""
    rng = random.Random(seed)
    pts = [(rng.uniform(0, 16), rng.uniform(0, 16)) for _ in range(n)]
    lab = _cells(16, 16, pts, stretch, -math.pi / 4)
    tone = [rng.choice((1, 2, 2, 3)) for _ in range(n)]
    R = [hx(c) for c in ramp]
    # each facet: lighter towards its own upper-left part (a tilted plane), darker lower right
    g = [[None] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            i = lab[y][x]
            cx, cy = pts[i]
            dx = (x + 0.5) - cx
            dy = (y + 0.5) - cy
            dx -= 16 * round(dx / 16)
            dy -= 16 * round(dy / 16)
            t = tone[i] + (1 if dx + dy < -2.5 else (-1 if dx + dy > 3.0 else 0))
            g[y][x] = R[max(1, min(3, t))]
    corners = []
    for y in range(16):
        for x in range(16):
            me = lab[y][x]
            down, right = lab[(y + 1) % 16][x], lab[y][(x + 1) % 16]
            up, left = lab[(y - 1) % 16][x], lab[y][(x - 1) % 16]
            if down != me or right != me:
                g[y][x] = R[0]
            elif up != me or left != me:
                g[y][x] = R[min(4, tone[me] + 1)]
                if up != me and left != me:
                    corners.append((x, y))
    sp = hx(sparkle) if sparkle else R[4]
    rng.shuffle(corners)
    for (x, y) in corners[:sparkles]:
        g[y][x] = sp
    return g


def image(grid) -> Image.Image:
    return _img(grid)
