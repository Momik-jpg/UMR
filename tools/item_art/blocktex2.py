"""Vanilla-grade 16x16 block materials (block texture pass, round 2, 2026-12).

Round 1 (blocktex.py) drew cells with dark seams: up close that read as cobblestone, everywhere.
Vanilla blocks of the same kind (quartz, calcite, gold, obsidian, amethyst, packed ice, moss,
logs) build their surface differently, and these helpers follow that:

* soft tileable value noise at 3-6 px scale, quantised to a 4-6 tone ramp (soft clusters,
  never single random pixels),
* shapes defined by tone steps, not by black outlines,
* light from the top left: a lit top/left edge, a darker bottom/right edge where a face has a rim,
* a few 1 px accents (glints) placed on purpose.

Ramps are lists dark -> light (hex). Everything is seeded and tiles seamlessly.
"""
from __future__ import annotations

import math
import random

from PIL import Image

N = 16


def hx(h: str):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def image(grid) -> Image.Image:
    im = Image.new("RGBA", (len(grid[0]), len(grid)))
    im.putdata([c for row in grid for c in row])
    return im


# ---------------------------------------------------------------- noise
def _lattice(seed, period):
    rng = random.Random(seed)
    return [[rng.random() for _ in range(period)] for _ in range(period)]


def vnoise(seed: int, cell: float = 4.0, octaves: int = 2, gain: float = 0.45, sx: float = 1.0, sy: float = 1.0):
    """Tileable smooth value noise on 16x16 in [0,1]. cell = feature size in px (16 must divide
    into whole lattice steps, so the period is round(16/cell)). sx/sy stretch the features."""
    out = [[0.0] * N for _ in range(N)]
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        per = max(1, round(N / (cell / (2 ** o))))
        px_, py_ = max(1, round(per / sx)), max(1, round(per / sy))
        lat = _lattice(seed * 31 + o, max(px_, py_))
        for y in range(N):
            for x in range(N):
                fx = (x + 0.5) / N * px_
                fy = (y + 0.5) / N * py_
                x0, y0 = int(math.floor(fx)), int(math.floor(fy))
                tx, ty = fx - x0, fy - y0
                tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
                a = lat[y0 % py_][x0 % px_]
                b = lat[y0 % py_][(x0 + 1) % px_]
                c = lat[(y0 + 1) % py_][x0 % px_]
                d = lat[(y0 + 1) % py_][(x0 + 1) % px_]
                out[y][x] += amp * ((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty)
        tot += amp
        amp *= gain
    lo = min(min(r) for r in out)
    hi = max(max(r) for r in out)
    return [[(v - lo) / (hi - lo + 1e-9) for v in r] for r in out]


def quant(field, ramp, lo=0, hi=None, bias=0.0):
    """Field [0,1] -> ramp colours lo..hi (inclusive), evenly spaced by rank (equalised), so every
    tone covers a similar share of the face."""
    R = [hx(c) for c in ramp]
    hi = len(R) - 1 if hi is None else hi
    vals = sorted(v for r in field for v in r)
    n = hi - lo + 1
    cuts = [vals[min(len(vals) - 1, int(len(vals) * (k + 1) / n))] for k in range(n - 1)]
    out = []
    for r in field:
        row = []
        for v in r:
            v = v + bias
            i = sum(1 for c in cuts if v > c)
            row.append(R[lo + i])
        out.append(row)
    return out


def blend(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3)) + (255,)


# ---------------------------------------------------------------- materials
def stone(ramp, seed, cell=5.0, streak=0.0, sy=1.0):
    """Quartz / calcite / polished stone: soft low-contrast clusters, optional horizontal streaks."""
    f = vnoise(seed, cell, 2, 0.5, sy=sy)
    if streak:
        g = vnoise(seed + 7, 8.0, 1, sx=4.0)
        f = [[f[y][x] * (1 - streak) + g[y][x] * streak for x in range(N)] for y in range(N)]
    return quant(f, ramp)


def metal_block(ramp, seed, rim=True):
    """Vanilla gold_block language: lit rim top/left, dark rim bottom/right, several soft diagonal
    streaks (rising to the top right) and a few bright glints on the lit streaks."""
    R = [hx(c) for c in ramp]
    f = vnoise(seed, 5.0, 2, 0.45)
    out = [[None] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            s = 0.5 + 0.5 * math.sin((x + y) * 0.62 + 2.2 * f[y][x])
            v = 0.45 * s + 0.35 * f[y][x] + 0.2 * (1 - (x + y) / 30)
            i = 1 + min(len(R) - 3, int(v * (len(R) - 2.2)))
            out[y][x] = R[i]
    if rim:
        for i in range(N):
            out[0][i] = R[-2]
            out[i][0] = R[-2]
            out[N - 1][i] = R[1]
            out[i][N - 1] = R[1]
        out[0][0] = R[-1]
    rng = random.Random(seed)
    k = 0
    while k < 4:
        x, y = rng.randrange(2, N - 2), rng.randrange(2, N - 2)
        if out[y][x] == R[len(R) - 2]:
            out[y][x] = R[-1]
            k += 1
        elif rng.random() < 0.02:
            k += 1
    return out


def obsidian(ramp, seed, glow=None, glow_share=0.0):
    """Vanilla obsidian / crying obsidian: dark, mid-scale clusters, a few lighter flecks;
    optional glowing pockets (crying-obsidian like) as small clusters."""
    f = vnoise(seed, 3.0, 2, 0.6)
    out = quant(f, ramp)
    if glow:
        G = [hx(c) for c in glow]
        g = vnoise(seed + 13, 4.0, 2, 0.5)
        vals = sorted(v for r in g for v in r)
        cut = vals[int(len(vals) * (1 - glow_share))]
        cut2 = vals[int(len(vals) * (1 - glow_share * 0.35))]
        for y in range(N):
            for x in range(N):
                if g[y][x] > cut2:
                    out[y][x] = G[-1]
                elif g[y][x] > cut:
                    out[y][x] = G[0]
    return out


def crystal_cluster(ramp, seed, n=10, stretch=(1.0, 1.0), highlight=None, angle=0.0, outline=True):
    """Vanilla amethyst_block language: crystal cells, each lit toward its top-left corner and
    shaded toward its bottom-right, separated only by one darker tone on the shadow side.
    stretch > 1 in y gives standing prisms (for the altar focus crystals)."""
    rng = random.Random(seed)
    R = [hx(c) for c in ramp]
    pts = [(rng.uniform(0, 16), rng.uniform(0, 16)) for _ in range(n)]
    ca, sa = math.cos(angle), math.sin(angle)
    lab = [[0] * N for _ in range(N)]
    rel = [[(0.0, 0.0)] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            best, bi, br = 1e9, 0, (0, 0)
            for i, (cx, cy) in enumerate(pts):
                dx = (x + 0.5) - cx
                dy = (y + 0.5) - cy
                dx -= N * round(dx / N)
                dy -= N * round(dy / N)
                u, v = dx * ca + dy * sa, -dx * sa + dy * ca
                d = (u / stretch[0]) ** 2 + (v / stretch[1]) ** 2
                if d < best:
                    best, bi, br = d, i, (dx, dy)
            lab[y][x] = bi
            rel[y][x] = br
    base = [rng.choice((1, 2, 2, 3)) for _ in range(n)]
    top = len(R) - 1 - (1 if highlight else 0)
    out = [[None] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            me = lab[y][x]
            dx, dy = rel[y][x]
            shade = -(dx + dy) / 6.0          # lit toward the top-left of each crystal
            t = max(0, min(top, int(round(base[me] + shade))))
            out[y][x] = R[t]
            if outline and (lab[(y + 1) % N][x] != me or lab[y][(x + 1) % N] != me):
                out[y][x] = R[max(0, min(t, base[me]) - 1)]
    if highlight:
        H = hx(highlight)
        # one glint per crystal on its lit corner
        seen = set()
        for y in range(N):
            for x in range(N):
                me = lab[y][x]
                if me in seen:
                    continue
                dx, dy = rel[y][x]
                if dx + dy < -2.2 and (lab[(y - 1) % N][x] == me) and (lab[y][(x - 1) % N] == me):
                    out[y][x] = H
                    seen.add(me)
    return out


def ice(ramp, seed, stars=None, star_count=0):
    """Vanilla packed/blue ice language: soft diagonal streaks, lighter cracks along the diagonal."""
    f = vnoise(seed, 6.0, 2, 0.5)
    g = vnoise(seed + 3, 4.0, 1)
    fld = [[0.65 * f[y][x] + 0.35 * (0.5 + 0.5 * math.sin((x - y) * 0.7 + 6 * g[y][x])) for x in range(N)]
           for y in range(N)]
    out = quant(fld, ramp, 0, len(ramp) - 2)
    R = [hx(c) for c in ramp]
    rng = random.Random(seed)
    # two light crack lines running down-left (like packed ice)
    for _ in range(2):
        x, y = rng.randrange(N), rng.randrange(N)
        for _ in range(rng.randint(5, 8)):
            out[y % N][x % N] = R[-1] if rng.random() < 0.35 else R[-2]
            x -= 1
            y += 1 if rng.random() < 0.8 else 0
    if stars:
        S = hx(stars)
        for _ in range(star_count):
            x, y = rng.randrange(1, N - 1), rng.randrange(1, N - 1)
            out[y][x] = S
    return out


def vine(grid, leaf: str, dark: str, seed: int, count: int = 2):
    """Thin climbing vine with a few leaves (living altar bark)."""
    L, D = hx(leaf), hx(dark)
    rng = random.Random(seed)
    for _ in range(count):
        x = rng.randrange(N)
        for y in range(N - 1, -1, -1):
            grid[y][x % N] = D
            if rng.random() < 0.3:
                x += rng.choice((-1, 1))
            if rng.random() < 0.22:
                grid[y][(x + rng.choice((-1, 1))) % N] = L
    return grid


def bark(ramp, seed, groove=None):
    """Vanilla log side language: vertical plates of varying width, darker grooves between them,
    each plate slightly lit on its left edge, noise stretched along the grain."""
    R = [hx(c) for c in ramp]
    rng = random.Random(seed)
    f = vnoise(seed, 5.0, 2, 0.5, sy=0.25)
    cols = []
    x = 0
    while x < N:
        w = rng.choice((2, 3, 3, 4))
        cols.append((x, min(N, x + w)))
        x += w
    out = [[None] * N for _ in range(N)]
    for (a, b) in cols:
        tone = rng.choice((2, 2, 3))
        for x in range(a, b):
            for y in range(N):
                t = tone + (1 if x == a else 0) - (1 if f[y][x] < 0.3 else 0)
                out[y][x] = R[max(1, min(len(R) - 1, t))]
        # groove on the right edge of each plate, broken here and there
        for y in range(N):
            if f[y][b - 1] > 0.18:
                out[y][b - 1] = R[0] if groove is None else hx(groove)
    return out


def moss(ramp, seed):
    """Vanilla moss_block language: small soft clumps (2-3 px), five greens, no single dots."""
    f = vnoise(seed, 2.7, 2, 0.55)
    return quant(f, ramp)


def bevel_frame(grid, light, dark, inset=0):
    """Lit top/left rim, dark bottom/right rim (one texel), like vanilla polished blocks."""
    L, D = hx(light), hx(dark)
    a, b = inset, N - 1 - inset
    for i in range(a, b + 1):
        grid[a][i] = L
        grid[i][a] = L
        grid[b][i] = D
        grid[i][b] = D
    return grid


def retexture(layout: Image.Image, material, tol: float = 0.12, ltol: float = 0.2) -> Image.Image:
    """Keep a hand-laid layout (bands, pillars, rings) but give its base material a surface:
    pixels close in colour to the layout's most common colour take the material pixel at the same
    spot, scaled by how much lighter/darker the layout pixel is than that base colour."""
    im = layout.convert("RGBA")
    px = im.load()
    w, h = im.size
    counts = {}
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if c[3]:
                counts[c[:3]] = counts.get(c[:3], 0) + 1
    base = max(counts, key=counts.get)

    def lum(c):
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] + 1e-6

    def chroma(c):
        l = lum(c)
        return tuple(v / l for v in c[:3])

    bc, bl = chroma(base), lum(base)
    out = im.copy()
    o = out.load()
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            if not c[3]:
                continue
            cc = chroma(c)
            if max(abs(cc[i] - bc[i]) for i in range(3)) > tol or abs(lum(c) / bl - 1) > ltol:
                continue
            m = material[y % N][x % N]
            k = lum(c) / bl
            o[x, y] = tuple(max(0, min(255, int(m[i] * k))) for i in range(3)) + (c[3],)
    return out


# ---------------------------------------------------------------- round 3: calm vanilla surfaces
CALM = (0.08, 0.27, 0.80, 0.93)   # share below each cut: dark, shade, BASE (53 %), light, glint


def calm(ramp, seed, cell=2.6, shares=CALM, sx=1.0, sy=1.0, octaves=2):
    """The vanilla slime/quartz/moss recipe: one dominant base tone (~half the face), small soft
    clumps one step darker/lighter, rare darkest/lightest clumps. 5-tone ramp dark -> light."""
    R = [hx(c) for c in ramp]
    f = vnoise(seed, cell, octaves, 0.5, sx=sx, sy=sy)
    vals = sorted(v for r in f for v in r)
    cuts = [vals[int(len(vals) * q)] for q in shares]
    return [[R[sum(1 for c in cuts if v >= c)] for v in r] for r in f]


def calm_streaks(grid, ramp, seed, count=3, length=6, tone=-1, direction=(1, -1)):
    """A few soft 1 px streaks (lighter for ice/gold, darker for bark grooves), broken."""
    R = [hx(c) for c in ramp]
    rng = random.Random(seed)
    for _ in range(count):
        x, y = rng.randrange(N), rng.randrange(N)
        for _ in range(length):
            if rng.random() < 0.8:
                grid[y % N][x % N] = R[tone]
            x += direction[0]
            y += direction[1]
    return grid


def calm_glints(grid, ramp, seed, count=3, tone=-1):
    """2-3 px glints (a lit pixel with a half-lit neighbour), the vanilla crystal sparkle."""
    R = [hx(c) for c in ramp]
    rng = random.Random(seed)
    for _ in range(count):
        x, y = rng.randrange(1, N - 1), rng.randrange(1, N - 1)
        grid[y][x] = R[tone]
        grid[y][x + 1] = R[tone - 1]
        grid[y + 1][x] = R[tone - 1]
    return grid
