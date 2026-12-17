"""Second 16x16 pixel-art engine (icon polish pass, 2026-12): volume shading instead of a flat
diagonal gradient.

Grids are 16 strings of 16 chars. '.' is transparent, a key of ``mats`` is an auto-shaded material,
a key of ``pal`` an explicit colour. Each material has a ramp ``[outline, darkest, ..., lightest]``
(6-8 entries). The height of a pixel is its distance to the silhouette edge (or to the edge of its own
part for materials with ``own=True``); the normal of that height field is lit from the top left, so
round things read as round and flat parts (``flat=True``) keep one tone with a lit top-left rim.

Rules carried over from the vanilla measurements (see skill "modelle-und-texturen", section 5b):
dark outline from the material's own hue, light from the top left, 0 % semi-transparent pixels,
roughly 8-16 colours per icon, highlights as single pixels or short streaks, no per-pixel noise.
"""
from __future__ import annotations

import colorsys
import math
import zlib

from PIL import Image


def hx(h: str):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def ramp(base: str, n: int = 7, lo: float = 0.22, hi: float = 1.0, shift: float = 0.035,
         sat_lo: float = 1.12, sat_hi: float = 0.72, outline: float = 0.42) -> list[tuple]:
    """Colour ramp from one base colour: [outline, dark ... light]. Darks drift slightly towards
    blue/purple and get a bit more saturated, lights drift towards warm and lose saturation
    (how vanilla shades), with at most a few degrees of hue shift per step."""
    r, g, b, _ = hx(base)
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    out = []

    def towards(hh, target, amt):
        dd = ((target - hh + 0.5) % 1) - 0.5
        return (hh + max(-amt, min(amt, dd))) % 1

    o = colorsys.hls_to_rgb(towards(h, 0.70, shift * 1.5), max(0.04, l * outline), min(1, s * 1.1))
    out.append(tuple(int(round(c * 255)) for c in o) + (255,))
    for i in range(n - 1):
        t = i / (n - 2)
        li = lo + (hi - lo) * t
        ll = min(0.97, l * (0.38 + 0.98 * li) if l < 0.5 else l * (0.55 + 0.5 * li))
        hh = towards(h, 0.70, shift * (0.55 - t) * 2) if t < 0.55 else towards(h, 0.13, shift * (t - 0.55) * 2)
        ss = min(1, s * (sat_lo + (sat_hi - sat_lo) * t))
        c = colorsys.hls_to_rgb(hh, ll, ss)
        out.append(tuple(int(round(v * 255)) for v in c) + (255,))
    return out


def ramp_hex(*hexes: str) -> list[tuple]:
    return [hx(h) for h in hexes]


class M:
    """Material: ramp [outline, dark..light]; ``flat`` = one tone (index ``tone``) plus rim;
    ``own`` = height field from its own part (separate object); ``bias`` shifts brightness;
    ``spec`` = add a specular pixel at the brightest spot; ``soft`` = gentler normals."""

    def __init__(self, r: list[tuple], flat=False, tone=None, own=False, bias=0.0, spec=True, soft=1.0,
                 outline=True):
        self.r = r
        self.flat = flat
        self.tone = tone
        self.own = own
        self.bias = bias
        self.spec = spec
        self.soft = soft
        self.outline = outline


def _dist(mask):
    INF = 99
    d = [[0 if not mask[y][x] else INF for x in range(16)] for y in range(16)]
    for y in range(16):
        for x in range(16):
            if mask[y][x] and (x in (0, 15) or y in (0, 15)):
                d[y][x] = 1
    for _ in range(2):
        for y in range(16):
            for x in range(16):
                if not mask[y][x]:
                    continue
                best = d[y][x]
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < 16 and 0 <= xx < 16:
                            w = 1.0 if dx == 0 or dy == 0 else 1.414
                            best = min(best, d[yy][xx] + w)
                d[y][x] = best
        for y in range(15, -1, -1):
            for x in range(15, -1, -1):
                if not mask[y][x]:
                    continue
                best = d[y][x]
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < 16 and 0 <= xx < 16:
                            w = 1.0 if dx == 0 or dy == 0 else 1.414
                            best = min(best, d[yy][xx] + w)
                d[y][x] = best
    return d


def render(grid: list[str], mats: dict[str, M], pal: dict[str, str] | None = None,
           light=(-0.62, -0.72, 0.62), outline_mode="dark") -> Image.Image:
    pal = pal or {}
    assert len(grid) == 16, len(grid)
    for row in grid:
        assert len(row) == 16, (row, len(row))
    solid = [[grid[y][x] != "." for x in range(16)] for y in range(16)]
    full = _dist(solid)
    own = {}
    for ch, m in mats.items():
        if m.own:
            own[ch] = _dist([[grid[y][x] == ch for x in range(16)] for y in range(16)])
    rmax = {None: max(v for row in full for v in row if v < 90)}
    for ch, dd in own.items():
        vals = [v for row in dd for v in row if 0 < v < 90]
        rmax[ch] = max(vals) if vals else 1
    lx, ly, lz = light
    ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    best = {}
    for y in range(16):
        for x in range(16):
            ch = grid[y][x]
            if ch == ".":
                continue
            if ch in pal:
                px[x, y] = hx(pal[ch])
                continue
            m = mats[ch]
            edge = any(not (0 <= x + dx < 16 and 0 <= y + dy < 16) or not solid[y + dy][x + dx]
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            n = len(m.r) - 1
            if edge and m.outline:
                lit = (x == 0 or not solid[y][x - 1]) or (y == 0 or not solid[y - 1][x])
                dark_side = (x == 15 or not solid[y][x + 1]) or (y == 15 or not solid[y + 1][x])
                px[x, y] = m.r[1] if (outline_mode == "sel" and lit and not dark_side) else m.r[0]
                continue
            if m.flat:
                t = m.tone if m.tone is not None else n // 2 + 1
                # lit rim on the top-left, shade on the bottom-right of the part
                up = y > 0 and grid[y - 1][x] != ch
                left = x > 0 and grid[y][x - 1] != ch
                down = y < 15 and grid[y + 1][x] != ch
                right = x < 15 and grid[y][x + 1] != ch
                if (up or left) and not (down or right):
                    t += 1
                elif (down or right) and not (up or left):
                    t -= 1
                px[x, y] = m.r[max(1, min(n, t))]
                continue
            d = own[ch] if ch in own else full

            rad = rmax[ch] if ch in own else rmax[None]

            def h(xx, yy):
                if 0 <= xx < 16 and 0 <= yy < 16 and d[yy][xx] < 90:
                    q = min(d[yy][xx], rad) - 0.5
                    return math.sqrt(max(0.0, rad * rad - (rad - q) ** 2))
                return 0.0

            gx = (h(x + 1, y) - h(x - 1, y)) * 0.5
            gy = (h(x, y + 1) - h(x, y - 1)) * 0.5
            nz = 0.9 / m.soft
            nl = math.sqrt(gx * gx + gy * gy + nz * nz)
            nx, ny, nzz = -gx / nl, -gy / nl, nz / nl
            dot = nx * lx + ny * ly + nzz * lz
            v = 0.5 + 0.55 * dot + m.bias
            # slight overall gradient so big flat interiors still read lit from the top left
            v += 0.10 * ((7.5 - x) + (7.5 - y)) / 15
            idx = 1 + int(round(max(0.0, min(1.0, v)) * (n - 1)))
            idx = max(1, min(n - (1 if m.spec else 0), idx))
            px[x, y] = m.r[idx]
            score = dot + 0.02 * (d[y][x] if d[y][x] < 90 else 0)
            if m.spec and (ch not in best or score > best[ch][0]):
                best[ch] = (score, x, y)
    for ch, (_, x, y) in best.items():
        px[x, y] = mats[ch].r[-1]
    return img


def put(img: Image.Image, pts: dict[tuple[int, int], str]) -> Image.Image:
    """Overwrite single pixels after shading (sparkles, eyes, symbols)."""
    px = img.load()
    for (x, y), c in pts.items():
        px[x, y] = hx(c) if isinstance(c, str) else c
    return img


def colours(img: Image.Image) -> int:
    return len({p[:3] for p in img.getdata() if p[3] > 0})


def h32(key) -> int:
    return zlib.crc32(repr(key).encode())
