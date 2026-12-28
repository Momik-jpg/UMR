"""Materials of the worn path armour.

Every material draws a relief (bevel, seam, grain, barbs, facets) and is lit once from the top left, so edges and
engravings are sharp and nothing is a flat patch of colour. A material looks its tone up in a ``Flow``: ramps for the
sole, the middle and the top of the figure, blended by the height at which the texel is worn. That is what makes one
colour run into the next over the whole suit.

A material is a function ``surface -> (rgb or rgba floats, glow rgba or None)``; see ``Surface``. All marks are given in
strokes, ``STROKES`` to a model unit. They are painted ``FINE`` samples to the unit and then drawn down to the ``DENSITY``
texels of the atlas, so every line and every cut edge comes out smooth. The way of working follows the armour of
Glutwildnis.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter

STROKES = 12                 # the measure the marks are given in
DENSITY = 16                 # texels of the atlas per model unit
FINE = 2 * DENSITY           # samples the materials are painted with
RATE = FINE / STROKES        # samples per stroke


@dataclass
class Surface:
    """One face of a box: its size in strokes, position of every sample in the space of its bone, height on the figure.
    i, j count strokes from the middle of the first one, so 0 is the outermost stroke and -0.5 the edge itself."""
    P: np.ndarray            # (rows, columns, 3)
    height: np.ndarray       # (rows, columns), 0 = sole, 1 = top of the helmet
    upright: bool            # False for tops and undersides
    seed: int

    def __post_init__(self):
        self.shape = self.P.shape[:2]
        self.h, self.w = (n / RATE for n in self.shape)
        self.j, self.i = (np.indices(self.shape) + 0.5) / RATE - 0.5
        self.x, self.y = (self.i + 0.5) / self.w, (self.j + 0.5) / self.h
        self.edge = np.minimum(np.minimum(self.i, self.w - 1 - self.i), np.minimum(self.j, self.h - 1 - self.j))
        self.small = min(self.h, self.w)

    def random(self, key: int = 0):
        return np.random.default_rng([self.seed, key])


# ------------------------------------------------------------------------------------------------- tools
def ramp(*colours: str) -> np.ndarray:
    return np.array([[int(c[k:k + 2], 16) for k in (0, 2, 4)] for c in colours], float)


def look_up(r: np.ndarray, t: np.ndarray) -> np.ndarray:
    q = np.clip(np.asarray(t), 0, 1) * (len(r) - 1)
    a = np.minimum(q.astype(int), len(r) - 2)
    f = (q - a)[..., None]
    return r[a] * (1 - f) + r[a + 1] * f


class Flow:
    """Ramps from the sole to the top of the figure. ``lo``/``hi`` squeeze the whole change into a part of the height."""

    def __init__(self, *ramps, lo: float = 0.0, hi: float = 1.0):
        self.ramps, self.lo, self.hi = ramps, lo, hi

    def __call__(self, t, f: Surface, height=None):
        if len(self.ramps) == 1:
            return look_up(self.ramps[0], t)
        q = np.clip(((f.height if height is None else height) - self.lo) / (self.hi - self.lo), 0, 1)
        q = q * (len(self.ramps) - 1)
        a = np.minimum(q.astype(int), len(self.ramps) - 2)
        looked = np.stack([look_up(r, t) for r in self.ramps])
        part = (q - a)[..., None]
        rows, cols = np.indices(a.shape)
        return looked[a, rows, cols] * (1 - part) + looked[a + 1, rows, cols] * part

    def within(self, lo: float, hi: float) -> "Flow":
        return Flow(*self.ramps, lo=lo, hi=hi)

    def at(self, q: float) -> "Flow":
        """The ramp worn at height q, everywhere the same."""
        k = min(max(q, 0.0), 1.0) * (len(self.ramps) - 1)
        a = min(int(k), max(0, len(self.ramps) - 2))
        return Flow(self.ramps[0] if len(self.ramps) == 1 else self.ramps[a] * (1 - (k - a)) + self.ramps[a + 1] * (k - a))


def chance(*key) -> np.ndarray:
    """0..1 per whole position, the same in every run."""
    h = sum(np.round(k).astype(np.int64) * p for k, p in zip(key, (73856093, 19349663, 83492791))) & 0x7fffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
    return ((h >> 8) & 0xffff) / 65535


def noise(p, size: float, seed: int = 0) -> np.ndarray:
    """Smooth value noise, -1..1, over points p (..., 3)."""
    q = np.asarray(p, float) / size
    k = np.floor(q).astype(np.int64)
    t = q - k
    t = t * t * (3 - 2 * t)
    out = 0.0
    for a in range(8):
        d = [(a >> n) & 1 for n in range(3)]
        h = (k[..., 0] + d[0]) * 73856093 ^ (k[..., 1] + d[1]) * 19349663 ^ (k[..., 2] + d[2]) * 83492791 ^ seed * 2654435
        h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
        weight = np.prod([t[..., n] if d[n] else 1 - t[..., n] for n in range(3)], 0)
        out = out + weight * ((h >> 8) & 0xffff) / 65535
    return out * 2 - 1


def light(relief: np.ndarray, gain: float = 1.0) -> np.ndarray:
    p = np.pad(relief, 1, "edge")
    return gain * RATE * ((p[1:-1, 2:] - p[1:-1, :-2]) * 0.4 + (p[2:, 1:-1] - p[:-2, 1:-1]) * 0.6)


def bevel(f: Surface, width: float) -> np.ndarray:
    return np.clip(f.edge + 0.5, 0, width)


def streaks(f: Surface, across: float, along: float, size: float, seed: int) -> np.ndarray:
    """Noise drawn out along the piece; across/along = steps per stroke."""
    return noise(np.stack([f.i * across, f.j * along, f.i * 0.0 + f.seed % 97], -1), size, seed)


def cut(colour: np.ndarray, keep: np.ndarray) -> np.ndarray:
    return np.concatenate([colour[..., :3], np.where(keep, 255.0, 0.0)[..., None]], -1)


def lit(colour: np.ndarray) -> np.ndarray:
    return cut(colour, np.ones(colour.shape[:2], bool))


def polish(c: np.ndarray) -> np.ndarray:
    """Last pass over everything that does not glow: cooler shadows, warmer lights, slightly crisper marks."""
    c = np.clip(c, 0, 255)
    lum = (c @ np.array([0.3, 0.59, 0.11]) / 255)[..., None]
    k = np.clip((lum - 0.42) * 2.2, -1, 1)
    c = c * (1 + k * np.array([0.05, 0.015, -0.05]))
    soft = np.stack([gaussian_filter(c[..., q], 1.1 * RATE, mode="nearest") for q in range(3)], -1)
    return np.clip(c + 0.4 * (c - soft), 0, 255)


def pixels(c: np.ndarray, step: float = 13.0) -> np.ndarray:
    """Brightness in clear steps with a dithered seam between two of them, as on hand-drawn Minecraft textures. Works on
    the texels of the atlas; the hue keeps running from sole to crown."""
    lum = c @ np.array([0.3, 0.59, 0.11])
    y, x = np.indices(lum.shape)
    seam = np.array([[0.3, 0.6], [0.7, 0.4]])[y % 2, x % 2]
    drawn = np.floor(lum / step + seam) * step
    return np.clip(c * (np.maximum(drawn, 3) / np.maximum(lum, 3))[..., None], 0, 255)


# ------------------------------------------------------------------------------------------------- engraving
def stroke(u, v, *points, width=1.0) -> np.ndarray:
    """A line through points, 1 on the line and 0 beside it."""
    d = np.full(np.shape(u), 1e9)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        s = np.clip(((u - ax) * dx + (v - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(u - ax - s * dx, v - ay - s * dy))
    return np.clip(width + 0.5 - d, 0, 1)


RUNES = (
    (((0, -1), (0, 1)), ((0, -0.7), (0.6, -0.1)), ((0, -0.1), (0.6, 0.5))),
    (((-0.5, 1), (-0.5, -1), (0.5, 0.1), (0.5, -1)), ((0.5, 0.5), (0.5, 1))),
    (((0, -1), (0.6, -0.3), (0, 0.4), (-0.6, -0.3), (0, -1)), ((0, 0.4), (0.5, 1)), ((0, 0.4), (-0.5, 1))),
    (((0.5, -1), (-0.4, 0), (0.5, 1)), ((-0.05, -0.4), (0.6, 0.1))),
    (((-0.5, -1), (0.5, 1)), ((0.5, -1), (-0.5, 1)), ((-0.6, 0), (0.6, 0))),
)


def ornament(kind: str, u, v, r: float, seed: int) -> np.ndarray:
    """Sign engraved in the middle of a plate, reaching r strokes from its centre."""
    d, a = np.hypot(u, v), np.arctan2(v, u)
    if kind == "rune":
        return np.max([stroke(u, v, *((x * r, y * r) for x, y in line)) for line in RUNES[seed % len(RUNES)]], 0)
    if kind == "sun":
        spoke = abs((a / np.pi * 8 + 0.5) % 1 - 0.5) * d * np.pi / 8
        long = np.where(np.floor(a / np.pi * 8 + 0.5) % 2 == 0, 1.0, 0.78) * r
        rays = np.clip(1.4 * (1 - (d - r * 0.55) / (r * 0.5)) + 0.4 - spoke, 0, 1) * (d > r * 0.55) * (d < long)
        return np.maximum.reduce([np.clip(1.4 - abs(d - r * 0.42), 0, 1), rays, np.clip(r * 0.2 + 0.5 - (abs(u) + abs(v)), 0, 1)])
    if kind == "moon":
        sickle = np.clip(r * 0.8 - d + 0.5, 0, 1) * np.clip(np.hypot(u - r * 0.4, v + r * 0.12) - r * 0.62 + 0.5, 0, 1)
        stars = [np.clip(1.6 - np.sqrt(abs(u - x * r)) * 0.9 - np.sqrt(abs(v - y * r)) * 0.9, 0, 1) for x, y in ((0.42, -0.1), (0.85, -0.55), (0.8, 0.5))]
        return np.maximum.reduce([sickle, *stars])
    # scrolls: two curls that grow out of one stem
    out = stroke(u, v, (0, -r), (0, r))
    for side in (1, -1):
        for y, turn_ in ((-0.42 * r, 1), (0.42 * r, -1)):
            x, z = u * side - r * 0.5, (v - y) * turn_
            e, w = np.hypot(x, z), (np.arctan2(z, -x) / (2 * np.pi)) % 1
            for k in range(2):
                out = np.maximum(out, np.clip(1.3 - abs(e - r * 0.25 * (2 - k - w)), 0, 1) * (k + w < 1.8))
    return out


def rivets(f: Surface, places) -> tuple[np.ndarray, np.ndarray]:
    """Round heads: their dome for the relief and the dark ring round them."""
    dome, ring = np.zeros(f.shape), np.zeros(f.shape)
    for x, y in places:
        d = np.hypot(f.i - x, f.j - y)
        dome = np.maximum(dome, np.sqrt(np.clip(1 - (d / 1.9) ** 2, 0, 1)))
        ring = np.maximum(ring, np.clip(1 - abs(d - 2.3) / 0.8, 0, 1))
    return dome, ring


# ------------------------------------------------------------------------------------------------- metal and stone
def steel(flow, tone=0.0, engrave=True, shine=1.0, scratches=1.0, sign=None, inlay=None, band=None):
    """Forged plate: sky, dark horizon and ground light as clear bands, a filed edge, hammer marks, riveted corners,
    bright scratches and a worn rim. Large plates carry an engraved ``sign``, laid out in ``inlay``; narrow strips a
    ``band``: "rope" or "teeth"."""

    def paint(f):
        yy = f.y + 0.07 * np.sin(f.x * 3.1 + f.seed % 7) + 0.1 * (f.x - 0.5)
        if f.h > 9 and f.upright:
            t = np.interp(yy, [-0.1, 0.1, 0.4, 0.5, 0.6, 1.1], [0.64, 0.74, 0.46, 0.22, 0.29, 0.52])
        else:
            t = 0.6 - 0.22 * yy
        t = 0.46 + (t - 0.46) * shine + tone * 0.09
        t = t + 0.035 * streaks(f, 0.05, 0.55, 1, 3) + 0.06 * noise(f.P, 1.6, 5)
        d = (f.i + f.j * 0.7) / (f.w + f.h * 0.7)
        t = t + 0.13 * shine * np.exp(-((d - 0.32) / 0.055) ** 2) + 0.07 * shine * np.exp(-((d - 0.45) / 0.018) ** 2)
        relief = bevel(f, 1.5 if f.small < 9 else 2.5) * 0.17
        a, c = np.minimum(f.i, f.w - 1 - f.i), np.minimum(f.j, f.h - 1 - f.j)
        long, across = (f.i, f.j) if f.w >= f.h else (f.j, f.i)
        mark, heads = np.zeros(f.shape), []
        if f.small > 12:
            relief = relief + 0.08 * noise(f.P, 0.34, 21)                        # hammer marks
        if engrave and f.small > 28:
            mark = np.clip(1.2 - abs(f.edge - 3.2), 0, 1) * (np.maximum(a, c) < 0.34 * f.small)
            heads = [(x, y) for x in (6.5, f.w - 7.5) for y in (6.5, f.h - 7.5)]
            if sign is not None:
                cx, cy = (f.w - 1) / 2, (f.h - 1) / 2
                mark = np.maximum(mark, ornament(sign, f.i - cx, f.j - cy, f.small / 2 - 6.5, f.seed))
        elif engrave and f.small > 13:
            middle, n = (f.small - 1) / 2, max(f.w, f.h)
            mark = np.clip(1.0 - abs(f.edge - 3.0), 0, 1) * (np.minimum(long, n - 1 - long) > 7) * (n > 32)
            # a small scale has one rivet; two and a groove below would look like a face
            heads = [(p, middle) if f.w >= f.h else (middle, p) for p in ((3.6, n - 4.6) if n > 32 else ((n - 1) / 2,))]
        elif band == "rope" and 3.5 < f.small <= 13:
            relief = relief + 0.17 * abs(np.sin((long + across * 0.8) * np.pi / 6.0))
        elif band == "teeth" and 3.5 < f.small <= 13:
            relief = relief - 0.2 * np.clip(1.5 - abs(across / f.small * 5 - abs(long % 6 - 3) * 1.2), 0, 1)
        dome, ring = rivets(f, heads)
        relief = relief - 0.3 * mark + 0.55 * dome
        t = t + 0.12 * dome - 0.2 * ring
        if scratches and f.small > 12:
            z = f.random(1)
            for _ in range(int(scratches * f.w * f.h / 700) + 1):
                a, c, n, s = z.uniform(3, f.w - 3), z.uniform(3, f.h - 3), z.uniform(3, 9), z.uniform(-0.45, 0.45)
                relief = relief - 0.09 * z.uniform(0.4, 1) * np.exp(-((f.j - c - s * (f.i - a)) / 0.55) ** 2) * (abs(f.i - a) < n / 2)
        t = t + light(relief, 0.95)
        t = np.where((f.edge < 0.5) & (noise(f.P, 0.42, 11) > 0.3) & (f.small > 5), t + 0.16, t)
        chip = (f.edge < 1.6 + noise(f.P, 0.3, 17)) & (noise(f.P, 0.5, 19) > 0.42) & (f.small > 12)
        t = np.where(chip, t - 0.16, t)
        rgb = flow(t, f)
        if inlay is not None:
            m = np.maximum(mark, dome)[..., None]
            rgb = rgb * (1 - m) + inlay(np.clip(t + 0.12, 0.3, 0.95), f) * m
        return rgb, None

    return paint


def by_width(narrow, wide, strokes):
    """One material for the faces below that width and another for the broad ones."""
    return lambda f: (wide if f.w >= strokes else narrow)(f)


def jewel(flow):
    """Cut stone: bright table, eight facets, one flash. Glows."""

    def paint(f):
        x, y = f.x * 2 - 1, f.y * 2 - 1
        d = np.maximum(abs(x), abs(y))
        facet = np.floor(np.arctan2(y, x) / np.pi * 4 + 0.5).astype(int) % 8
        t = np.where(d < 0.5, 0.74 - 0.16 * (x + y), np.array([0.42, 0.3, 0.36, 0.5, 0.7, 0.95, 0.82, 0.55])[facet])
        t = t + 0.22 * (abs(d - 0.5) < 1.1 / f.w) + 0.3 * (abs(x - y * 0.2 + 0.1) < 0.06) * (d < 0.5) - 0.25 * (d > 1 - 2.2 / f.w)
        c = flow(t, f)
        return c, lit(c)

    return paint


def crystal(foot, tip, low=0.0, high=1.0, glow=0.0):
    """Grown crystal: broken faces, inner light, bright ground edges. low/high = share of this piece of the whole one;
    what lies above ``glow`` shines."""

    def paint(f):
        up = low + (high - low) * (1 - f.y)
        z = f.random(3)
        t = 0.12 + 0.3 * up + 0.2 * np.exp(-((f.x - 0.45) / 0.24) ** 2)
        for _ in range(3 + int(f.h // 14)):
            a, b, s, side = z.uniform(0, 1), z.uniform(0, 1), z.uniform(-1.6, 1.6), z.choice((-1, 1))
            d = ((f.j - b * f.h) - s * (f.i - a * f.w)) / np.hypot(1, s) * side
            t = t + z.uniform(0.1, 0.24) * (d > 0) * np.exp(-np.clip(d, 0, None) / (0.16 * f.h + 3)) + 0.16 * (abs(d) < 0.6) * (z.uniform() < 0.5)
        r = np.minimum(f.i, f.w - 1 - f.i)
        t = t + np.interp(r, [0.3, 0.7, 1.3, 1.7, 2.3, 2.7], [0.34, 0.1, 0.1, -0.1, -0.1, 0]) + np.interp(f.j, [0.3, 0.7, 1.3, 1.7], [0.3, 0.08, 0.08, 0])
        t = t + 0.1 * (f.i < f.w * 0.3) - 0.1 * (f.i > f.w * 0.72)
        m = np.clip(up + 0.1 * np.sin(f.x * 5), 0, 1)[..., None]
        c = foot(t, f) * (1 - m) + tip(t, f) * m
        if low == 0:
            c = c * (1 - 0.4 * np.exp(-(f.h - 1 - f.j) / 6.0))[..., None]
        shine = up >= glow
        return c, cut(c * np.clip((up - glow) / 0.3 + 0.35, 0, 1)[..., None], shine) if shine.any() else None

    return paint


def ember(flow, tone=0.0):
    """Glowing glass or gold: bright heart, rich rim, sharp ground edge. Glows all over."""

    def paint(f):
        x, y = f.x * 2 - 1, f.y * 2 - 1
        t = 0.72 + tone * 0.08 - 0.3 * np.maximum(abs(x), abs(y)) ** 2.5 - 0.1 * y + 0.05 * noise(f.P, 0.5, 3)
        t = t + 0.22 * ((f.i < 0.5) | (f.j < 0.5)) - 0.14 * ((f.i > f.w - 1.5) | (f.j > f.h - 1.5)) - 0.1 * (abs(f.edge - 1) <= 0.5)
        t = t + 0.18 * (abs(x + y * 0.6 + 0.35) < 1.3 / f.w + 0.05) * (f.small > 8)
        c = flow(t, f)
        return c, lit(c)

    return paint


def arc(flow, centre, outer, width):
    """Glowing sickle put together from many boxes: shaded by the distance from its centre, so no seams show."""

    def paint(f):
        r = np.hypot(f.P[..., 1] - centre[1], f.P[..., 2] - centre[2])
        t = 0.34 + 0.4 * np.clip((r - outer + width) / width, 0, 1) + 0.09 * noise(f.P, 0.7, 5)
        t = np.where(r > outer - 0.3, 0.95, t)
        c = flow(t, f)
        return c, lit(c * 0.7)

    return paint


def shard(flow, glow=True):
    """Splinter: a kite with four ground sides, bright edges and lines where it broke. The rest of the face is cut out."""

    def paint(f):
        x, y = f.x * 2 - 1, f.y
        e = abs(x)
        r = np.where(y < 0.3, 0.45 + y / 0.3 * 0.55, 1 - (y - 0.3) / 0.7)
        keep = e <= r + 0.02
        z = f.random(4)
        t = np.where(e < r * 0.52, 0.56 - 0.2 * y - 0.08 * x, np.where(x < 0, np.where(y < 0.3, 0.8, 0.62), np.where(y < 0.3, 0.5, 0.28)))
        for _ in range(3):
            b, s, side = z.uniform(0.1, 0.8), z.uniform(-0.8, 0.8), z.choice((-1, 1))
            d = (y - b - s * x * f.w / f.h * 0.5) * f.h * side
            t = t + 0.13 * (d > 0) * np.exp(-np.clip(d, 0, None) / 6) + 0.12 * (abs(d) < 0.6)
        rim = (r - e) * f.w / 2
        t = np.where(rim < 1.4, t + 0.34, np.where(abs(e - r * 0.52) * f.w / 2 < 0.6, t + 0.16, t))
        c = flow(t, f)
        return cut(c, keep), cut(c * 0.8, keep & (rim < 1.4)) if glow else None

    return paint


# ------------------------------------------------------------------------------------------------- cloth and skin
def leather(flow, tone=0.0, seam=True, thread=(196, 158, 104), quilt=False):
    """Waxed leather: grain and creases in the relief, polished edge, saddle stitch with its shadow. ``quilt`` sews it
    into padded lozenges with a stud on every crossing."""

    def paint(f):
        relief = bevel(f, 2.5 if f.small > 8 else 1.5) * 0.15
        grain = noise(f.P, 0.2, 4) * 0.22 + noise(f.P, 0.42, 9) * 0.16
        crease = abs(noise(f.P + 7, 0.95, 6))
        relief = relief + grain * 0.55 - 0.07 * np.exp(-(crease / 0.03) ** 2) * (f.small > 10)
        stud = np.zeros(f.shape)
        if quilt and f.small > 20:
            p, q = ((f.i - f.w / 2 + s * (f.j - f.h / 2)) / 12 for s in (1, -1))
            dp, dq = (abs(k - np.round(k)) for k in (p, q))
            inner = np.clip(f.edge - 5.5, 0, 1)
            relief = relief + inner * (0.8 * np.sqrt(np.clip(np.minimum(dp, dq) * 2, 0, 1)) - 0.25 * (np.minimum(dp, dq) < 0.05))
            stud = np.clip(1.6 - np.hypot(dp, dq) * 8.5, 0, 1) * inner
            relief = relief + 0.5 * stud
        t = 0.5 + tone * 0.1 + 0.14 * (0.5 - f.y) + 0.15 * noise(f.P, 2.2, 3)
        t = t - 0.12 * np.exp(-((f.edge - 2.5) / 1.6) ** 2) * (f.small > 14) + light(relief, 0.85)
        c = flow(t, f)
        c = c * (1 - stud[..., None]) + np.array(thread, float) * (0.75 + 0.3 * t)[..., None] * stud[..., None]
        if seam and f.small > 20:
            along = np.where(np.minimum(f.i, f.w - 1 - f.i) < np.minimum(f.j, f.h - 1 - f.j), f.j, f.i)
            line = abs(f.edge - 4) <= 0.5
            stitch = line & (along % 6 < 3.6)
            shade = np.roll(stitch, round(RATE * 0.8), 0) & ~stitch & (f.edge >= 2.5)
            c = np.where(shade[..., None], c * 0.5, np.where((line & ~stitch)[..., None], c * 0.6, c))
            bright = (0.8 + 0.3 * np.sin(np.clip(along % 6, 0, 3.6) / 3.6 * np.pi)) * (1.05 - 0.3 * f.y)
            c = np.where(stitch[..., None], np.array(thread, float) * bright[..., None], c)
        return c, None

    return paint


def cloth(flow, fold=2.2, depth=0.17, hem=None, stars=None, tone=0.0):
    """Heavy cloth: round folds with a sharp valley, fine weave, an embroidered hem and stars that glow."""

    def paint(f):
        ph = (f.P[..., 0] + f.P[..., 2] * 0.9) * fold + 0.5 * np.sin(f.P[..., 1] * 0.5) + f.seed % 7 * 0.2
        q = (ph / 6.283) % 1
        wave = np.sin(np.pi * np.clip(q / 0.8, 0, 1)) - 0.55 * np.exp(-((q - 0.9) / 0.08) ** 2)
        weave = 0.028 * np.sin(np.pi * f.i) * np.sin(np.pi * f.j) + 0.03 * (chance(f.i, f.j // 5, f.seed) - 0.5) + 0.03 * (chance(f.i // 5, f.j, f.seed + 2) - 0.5)
        t = 0.4 + tone * 0.1 + depth * 1.25 * wave * (1 if f.upright else 0.3) + weave + 0.07 * noise(f.P, 1.8, 4)
        if f.small > 14:                 # damask: lozenges with a small cross, woven tone in tone
            p, q = ((f.P[..., 0] + f.P[..., 2]) * STROKES / 7 % 2 - 1, f.P[..., 1] * STROKES / 9 % 2 - 1)
            t = t + 0.075 * (abs(abs(p) + abs(q) - 0.98) < 0.09) + 0.075 * (np.minimum(abs(p), abs(q)) < 0.1) * (np.maximum(abs(p), abs(q)) < 0.4)
        c, glow = flow(t, f), None
        if hem is not None and f.h > 14 and f.upright:
            r = f.h - 1 - f.j
            zig = abs((f.i % 8) - 4) * 0.9 + 1.6
            mark = abs(r - zig) < 1
            line = (abs(r - 7) <= 0.5) | (r <= 0.5)
            b = hem(t * 0.6 + 0.3 + 0.16 * line + light(np.where(mark, 0.3, 0.0), 1.1), f)
            b = np.where((mark & (r > 0.5) & (r < 6.5))[..., None], b, b * np.where(line, 1, 0.66)[..., None])
            c = np.where((r < 7.5)[..., None], b, np.where((r < 9.5)[..., None], c * 0.55, c))
        if stars is not None and f.small > 10 and f.upright:
            z, shine = f.random(6), np.zeros(f.shape)
            for _ in range(max(1, int(f.w * f.h / 420))):
                a, b, big = z.uniform(4, f.w - 4), z.uniform(4, max(5, f.h - 13)), z.uniform()
                reach = 3.6 if big > 0.8 else 2.6 if big > 0.45 else 1.0
                dx, dy = abs(f.i - a), abs(f.j - b)
                ray = np.clip(1 - np.maximum(dx, dy) / reach, 0, 1) * np.clip(1.4 - np.minimum(dx, dy) / (0.5 if reach > 1 else 1), 0, 1)
                shine = np.maximum(shine, np.clip(ray + 0.9 * np.exp(-(dx ** 2 + dy ** 2) / 0.7), 0, 1) * (1 if reach > 1 else 0.75))
            m = shine[..., None]
            colour = look_up(stars.ramps[0], 0.5 + 0.5 * shine)
            c = c * (1 - m) + colour * m
            glow = cut(colour * m, shine > 0.05)
        return c, glow

    return paint


def membrane(flow, reach, spread, tone=0.0):
    """Wing skin between two fingers that meet at the wrist (the lower right corner of the face as seen from the front):
    a wedge of ``spread`` degrees and ``reach`` units with a scalloped edge, long folds and thin branching veins."""

    def paint(f):
        x, y = abs(f.local[..., 0]), -f.local[..., 1]
        r, a = np.hypot(x, y) / reach, np.degrees(np.arctan2(x, y)) / spread
        edge = 1 - 0.2 * np.sin(np.pi * np.clip(a, 0, 1)) - 0.012 * (np.floor(a * 9) % 2)
        keep = (a <= 1.04) & (r <= edge)
        t = 0.3 + tone * 0.1 + 0.13 * np.sin(a * np.pi * 4 + 0.8) + 0.16 * r + 0.07 * noise(f.local, 1.4, 3)
        vein = abs(noise(np.stack([a * 3.0, r * 5.0, 0 * r + spread + reach], -1), 1, 7))
        t = t + 0.13 * (vein < 0.035) - 0.07 * ((vein >= 0.035) & (vein < 0.08))
        t = np.where(edge - r < 0.02, t + 0.28, np.where(edge - r < 0.05, t - 0.12, t))
        return cut(flow(t, f), keep), None

    return paint


# ------------------------------------------------------------------------------------------------- grown things
def bark(flow, tone=0.0):
    """Bark, wood, antler: deep swinging cracks, fine fibres, now and then a knot."""

    def paint(f):
        s, z = f.seed % 97, f.random(5)
        a, b, wide, long = (f.i, f.j, f.w, f.h) if f.h >= f.w else (f.j, f.i, f.h, f.w)
        a = a + 1.6 * np.sin(b * 0.09 + s) + 0.8 * np.sin(b * 0.23 + s * 2)
        knot = 0.0
        if wide > 15 and long > 20:
            cx, cy = z.uniform(0.3, 0.7) * wide, z.uniform(0.25, 0.75) * long
            e = np.hypot(a - cx, (b - cy) * 0.55)
            a = a + np.sign(a - cx) * 3.2 * np.exp(-(e / 4.5) ** 2)
            knot = np.exp(-(e / 2.2) ** 2)
        r = noise(np.stack([a * 0.24, b * 0.022, a * 0.0 + s], -1), 1, 3)
        fibre = noise(np.stack([a * 0.8, b * 0.05, a * 0.0 + s], -1), 1, 8)
        plank = np.clip(abs(r) * 6, 0, 1)
        relief = 0.5 * plank + 0.14 * fibre + bevel(f, 2) * 0.1
        if not f.upright and f.small > 20:   # sawn end: year rings round the heart, a dry crack, bark along the edge
            d = np.hypot(f.i - f.w * 0.46, (f.j - f.h * 0.53) * f.w / f.h) + 1.4 * noise(f.P, 1.1, 12)
            crack = abs(np.arctan2(f.j - f.h * 0.53, f.i - f.w * 0.46) - (s % 6 - 3)) * d
            t = 0.62 + tone * 0.1 + 0.16 * np.sin(d * 1.7) + 0.05 * fibre - 0.35 * (crack < 0.7) * (d > 2) - 0.3 * (d < 1.3)
            return flow(np.where(f.edge < 2.6, 0.3 + 0.1 * fibre + light(relief, 0.75), t), f), None
        t = 0.4 + tone * 0.1 + 0.16 * plank + 0.1 * fibre + 0.12 * (0.5 - f.y) - 0.3 * knot + light(relief, 0.75)
        return flow(t, f), None

    return paint


def moss(flow, tone=0.0):
    """Small dense cushions, each lit on top and dark below, with a tiny blossom here and there."""

    def paint(f):
        s, t = f.seed % 997, np.full(f.shape, 0.2)
        for z in range(-1, int(f.h // 4) + 2):
            x = f.i + (z % 2) * 3.5 + s % 7
            k = np.floor(x / 7).astype(int)
            a = (x / 7 - k) * 2 - 1 + 0.5 * (chance(k, z + 9, s) - 0.5)
            b = (f.j - z * 4 - 3 * (chance(k, z + 9, s + 1) - 0.5)) / (3.6 + 2 * chance(k, z + 9, s + 2))
            t = np.where(a * a + b * b < 1, 0.52 - 0.3 * b - 0.12 * a + 0.22 * (chance(k, z + 9, s + 4) - 0.5) + 0.12 * (chance(f.i, f.j, s) - 0.5), t)
        c, z = flow(t + tone * 0.1 + 0.1 * noise(f.P, 1.6, 3), f), f.random(8)
        for _ in range(int(f.w * f.h / 900) if f.small > 12 else 0):
            d = np.hypot(f.i - z.uniform(3, f.w - 4), f.j - z.uniform(3, f.h - 4))
            c = np.where((d < 2.1)[..., None], (255, 246, 214), c)
            c = np.where((d < 0.9)[..., None], (246, 190, 60), c)
        return c, None

    return paint


def leaf(flow, lo=0.25, hi=0.8):
    """Leaf, cut out: arched between the veins, bright midrib, toothed rim, long tip."""

    def paint(f):
        x, y = f.x * 2 - 1, f.y
        e, vein = abs(x), (y * 5.2 - abs(x) * 1.3) % 1
        r = np.where(y < 0.38, np.sqrt(np.clip(y / 0.38, 0, 1)) * 0.98, 1 - np.clip((y - 0.38) / 0.62, 0, 1) ** 1.6)
        r = r * (1 - 0.16 * ((y * 10.4 - 0.5) % 1)) + 0.05
        t = lo + (hi - lo) * y - 0.1 * x + 0.1 * np.sin(np.pi * vein) - 0.13 * (vein < 0.16) + 0.04 * noise(f.P, 0.3, 5)
        t = t - 0.05 * (abs((y * 20.8 + abs(x) * 2.0) % 1 - 0.5) < 0.12)
        t = np.where(e < 1.6 / f.w, t + 0.2, np.where((e < 3.4 / f.w) & (x > 0), t - 0.14, t))
        t = np.where(e > r - 2.4 / f.w, t - 0.12 + 0.2 * (x < 0), t)
        return cut(flow(t, f), e <= r), None

    return paint


def feather(flow, lo=0.2, hi=0.8, glow=None):
    """Feather, cut out: pale shaft, slanting barbs, two splits in the vane, round tip. ``glow`` = flow of a shining tip."""

    def paint(f):
        s, x, y = f.seed % 997, f.x * 2 - 1, f.y
        e = abs(x)
        barb = f.j - e * f.w * 0.55
        t = lo + (hi - lo) * y - 0.1 * x + 0.06 * np.sin(barb * 1.55)
        t = t - 0.07 * (barb % 3 < 0.9)
        t = t + 0.06 * (chance(np.floor(barb / 2).astype(int) + 99, (x > 0) * 1, s) - 0.5) - 0.12 * (e > 0.8)
        t = np.where((e < 1.43 / f.w) & (y < 0.92), t + 0.26, np.where((e < 3.2 / f.w) & (x > 0), t - 0.13, t))
        keep = e <= np.sqrt(np.clip(1 - (np.clip(y - 0.55, 0, 1) / 0.45) ** 2, 0, 1)) * 0.98 + 0.02
        for at, side in ((0.42 + 0.04 * (s % 5), 1), (0.62 + 0.0667 * (s % 3), -1)):
            keep &= ~((x * side > 0.35) & (abs(y - at + (e - 0.35) * f.w * 0.55 / f.h) * f.h < 0.3 + 1.3 * (e - 0.35)))
        c, shine = flow(t, f), None
        if glow is not None:
            m = np.clip((y - 0.62) / 0.3, 0, 1)[..., None]
            c = c * (1 - m) + glow(t - 0.12, f) * m
            shine = cut(c * m * 0.5, keep & (m[..., 0] > 0.05))
        return cut(c, keep), shine

    return paint


def horn(flow, low=0.0, high=1.0, rings=True):
    """Horn or claw: growth rings, a polished light along one side. low/high = share of this piece from root to tip."""

    def paint(f):
        up = low + (high - low) * (1 - f.y)
        ring = ((f.j + 1.5 * abs(f.x - 0.5) * 2) % 6) / 6
        relief = (0.5 * np.sin(np.pi * ring) if rings and f.h > 10 else 0) + bevel(f, 2) * 0.12
        t = 0.34 + 0.16 * up + 0.32 * np.exp(-((f.x - 0.3) / 0.14) ** 2) - 0.22 * np.clip(f.x - 0.6, 0, 1) + light(relief, 0.7) + 0.05 * streaks(f, 0.7, 0.08, 1, 2)
        return flow(t, f, up), None

    return paint


def smooth(flow, tone=0.0, dots=None):
    """Mushroom cap, berry, claw: softly rounded with a wet light. ``dots`` = flow of its speckles."""

    def paint(f):
        t = 0.5 + tone * 0.1 + 0.2 * (0.5 - f.y) - 0.4 * (f.x - 0.4) ** 2 + 0.09 * noise(f.P, 0.8, 4) + 0.04 * noise(f.P, 0.25, 7)
        t = t + light(bevel(f, 2.5) * 0.12)
        c = flow(t, f)
        if dots is not None:
            k = np.clip((noise(f.P, 0.45, 13) - 0.3) / 0.08, 0, 1)[..., None]
            c = c * (1 - k) + dots(0.35 + t * 0.6, f) * k
        g = np.exp(-((f.x - 0.3) / 0.13) ** 2 - ((f.y - 0.2) / 0.08) ** 2) * (f.small > 16)
        return c + (255 - c) * (0.75 * np.clip((g - 0.15) / 0.5, 0, 1))[..., None], None

    return paint


def taiji(light_flow, dark_flow, rim):
    """Yin and yang in a round metal rim; what lies outside the disc is cut out."""

    def paint(f):
        size = f.small
        yy, xx = f.j - (f.h - 1) / 2, f.i - (f.w - 1) / 2
        d = np.hypot(yy, xx)
        r = size / 2 - 5
        up, down = np.hypot(yy + r / 2, xx), np.hypot(yy - r / 2, xx)
        m = xx < 0
        m = np.where(up < r / 2, True, np.where(down < r / 2, False, m))
        m = np.where(up < r / 6, False, np.where(down < r / 6, True, m))
        dome = 0.62 - 0.22 * (xx + yy) / size + 0.12 * np.exp(-((xx + yy + r * 0.7) / 3.0) ** 2)
        c = np.where(m[..., None], light_flow(dome + 0.12, f), dark_flow(dome - 0.12, f))
        ring = np.clip(1 - abs(d - r - 2.4) / 2.6, 0, 1)
        c = np.where((d > r)[..., None], rim(0.45 + 0.35 * -(xx + yy) / size + 0.3 * ring, f), c)
        return cut(c, d <= size / 2), None

    return paint


def bare(rgb):
    return lambda f: (np.broadcast_to(np.array(rgb, float), (*f.shape, 3)).copy(), None)


class Halves:
    """Two materials for one armour: the wearer's right side wears ``right``, the left side ``left``. A box across the
    middle is painted half and half with a line of ``seam`` between them."""

    def __init__(self, right, left, seam=None):
        self.right, self.left, self.seam = right, left, seam

    def for_box(self, bone, lo, hi):
        if bone.startswith("right") or bone in ("head", "body") and hi <= 0.01:
            return self.right
        if bone.startswith("left") or bone in ("head", "body") and lo >= -0.01:
            return self.left
        return self.both

    def both(self, f):
        (a, ga), (b, gb) = self.right(f), self.left(f)
        x = f.P[..., 0]
        a, b = (c if c.shape[2] == 4 else lit(c) for c in (a, b))
        out = np.where((x < 0)[..., None], a, b)
        glow = None
        if ga is not None or gb is not None:
            none = np.zeros((*f.shape, 4))
            glow = np.where((x < 0)[..., None], none if ga is None else ga, none if gb is None else gb)
        if self.seam is not None and f.w > 20:
            d = abs(x) * STROKES
            line = self.seam(0.75 - 0.12 * d + 0.1 * (x < 0), f)
            out[..., :3] = np.where((d < 3)[..., None], line, np.where((d < 5)[..., None], out[..., :3] * 0.55, out[..., :3]))
        return out, glow
