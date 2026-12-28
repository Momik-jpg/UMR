"""Materials of the worn path armour, painted texel by texel like a Minecraft texture.

The texels are as large as on the 3D swords (tools/item_art/sword_refpack.py), every texel one whole tone of its ramp (0 is the
outline, 3 the colour itself, 6 the glint), light from the top left that falls off over the piece, tones that change in
clusters of two by two like forged metal. Rims are shaded like the armour of the game (``steel``), plates are drawn as breast,
lames and greaves with a form of their own per set (``harness``). Over the whole suit the ramp changes from the sole to the
helmet in bands (``Flow``), which gives each set its run of colours.

A material is a function ``surface -> (rgb or rgba floats, glow rgba or None)``; see ``Surface``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

DENSITY = 3                  # texels of the atlas per model unit, as on the held swords (2.6 to 3.1)
BANDS = 14                   # steps of colour from the sole to the top of the helmet


@dataclass
class Surface:
    """One face of a box: which texel is where, how high it is worn and how much the boxes round it take its light."""
    P: np.ndarray            # (rows, columns, 3), position in the space of its bone
    height: np.ndarray       # (rows, columns), 0 = sole, 1 = top of the helmet
    upright: bool            # False for tops and undersides
    seed: int
    dark: np.ndarray = field(default=None)       # tones lost to the contact shadow

    def __post_init__(self):
        self.shape = self.P.shape[:2]
        self.h, self.w = self.shape
        self.j, self.i = np.indices(self.shape)
        self.x, self.y = (self.i + 0.5) / self.w, (self.j + 0.5) / self.h
        self.small = min(self.h, self.w)
        self.edge = np.minimum(np.minimum(self.i, self.w - 1 - self.i), np.minimum(self.j, self.h - 1 - self.j))
        if self.dark is None:
            self.dark = np.zeros(self.shape)

    @property
    def lit(self):
        """The outermost texels that look to the light."""
        return (self.i == 0) | (self.j == 0)

    @property
    def shady(self):
        """The outermost texels that look away from it."""
        return (self.i == self.w - 1) | (self.j == self.h - 1)


# ------------------------------------------------------------------------------------------------- tools
def ramp(*colours: str) -> np.ndarray:
    return np.array([[int(c[k:k + 2], 16) for k in (0, 2, 4)] for c in colours], float)


class Flow:
    """Ramps from the sole to the top of the figure. ``lo``/``hi`` squeeze the whole change into a part of the height."""

    def __init__(self, *ramps, lo: float = 0.0, hi: float = 1.0):
        self.ramps, self.lo, self.hi = ramps, lo, hi

    def __call__(self, tone, f: Surface, height=None):
        tone = np.clip(np.floor(np.asarray(tone, float) - f.dark + 0.5), 0, len(self.ramps[0]) - 1)
        tone = tone.astype(int)
        if len(self.ramps) == 1:
            return self.ramps[0][tone]
        # one band per row of texels, so that it runs straight across a tilted plate as well
        h = np.broadcast_to((f.height if height is None else height).mean(1 if f.upright else None, keepdims=True), f.shape)
        q = np.clip(((np.floor(h * BANDS) + 0.5) / BANDS - self.lo) / (self.hi - self.lo), 0, 1) * (len(self.ramps) - 1)
        a = np.minimum(q.astype(int), len(self.ramps) - 2)
        part = (q - a)[..., None]
        ramps = np.stack(self.ramps)
        return ramps[a, tone] * (1 - part) + ramps[a + 1, tone] * part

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


def cut(colour: np.ndarray, keep) -> np.ndarray:
    return np.concatenate([colour[..., :3], np.where(keep, 255.0, 0.0)[..., None]], -1)


def lit(colour: np.ndarray) -> np.ndarray:
    return cut(colour, np.ones(colour.shape[:2], bool))


def forged(f: Surface, tone=0.0, fall=0.9, grain=0.9):
    """The tones of a hammered piece: brighter towards the light, changing in clusters of two by two texels."""
    n = chance(f.i // 2, f.j // 2, f.seed)
    t = 3 + tone + fall * (1 - f.x - f.y) + grain * (n - 0.5)
    return t if f.small > 3 else np.full(f.shape, 3.0 + tone)


def rim(f: Surface, tone, light=1, dark=1):
    """Lit upper and left edge, dark lower and right edge."""
    if f.small < 3:
        return tone + np.where(f.j == 0, light, 0) * (f.h > 1) - np.where(f.j == f.h - 1, dark, 0) * (f.h > 1)
    return np.where(f.shady, tone - dark, np.where(f.lit, tone + light, tone))


# ------------------------------------------------------------------------------------------------- metal and stone
def steel(flow, tone=0):
    """Plate shaded like the armour of the game: a dark contour all round, a bright band just inside it at the top and on
    the left with a glint in the corner, a body that darkens downwards and, on a tall plate, broad ribs across."""

    def paint(f):
        if f.small < 6:
            return flow(rim(f, forged(f, tone), 1.3, 1.3), f), None
        t = forged(f, tone, 0.7, 0.2) + 0.7 * (0.45 - f.y)
        if f.h >= 20 and f.upright:
            t = t + np.where(f.j % 9 < 4, 0.5, -0.4) * (f.j > 8)
        band = (f.edge == 1) | (f.edge == 2) & (f.small >= 10)
        inner = band & (np.minimum(f.i, f.j) <= 2)
        t = np.where(inner, 4.6 + tone - 1.2 * np.maximum(f.x, f.y) ** 2, t)
        t = np.where(band & ~inner, t - 0.7, t)
        t = np.where(inner & (f.i + f.j < 7), 6, t)
        t = np.where(f.edge == 0, np.where(f.shady, 1.2, 2) + tone, t)
        return flow(t, f), None

    return paint


# ------------------------------------------------------------------------------------------------- shaped plates
def edge_of(style, i, w):
    """How many texels lower the edge of a lame hangs in every column: the shape that tells one set from another."""
    m = abs(i - (w - 1) / 2)
    if style == "feather":                                      # round scales, mirrored about the middle
        return np.round(2.4 * np.sqrt(np.clip(1 - ((m % 7 - 3) / 3.6) ** 2, 0, 1)))
    if style == "leaf":                                         # one pointed tip in the middle
        return np.round(np.clip(4 - m * 0.55, 0, 4))
    if style == "shard":                                        # broken edge, steep on one side
        return np.round(3 - (m % 8) * 0.45)
    return np.round(np.clip(2.6 - (m / max(w, 1) * 2) ** 2 * 3.4, 0, 3))      # a plain bow


def lames(f, style, start=0):
    """Overlapping strips of metal of about eight texels: (tone, lip, lower edge, number of the strip)."""
    count = max(1, round((f.h - start) / 8))
    high = (f.h - start) / count
    drop = edge_of(style, f.i, f.w)
    row = lambda j, drop=drop: np.clip(np.floor((j - start - drop + 2) / high), 0, count - 1)
    k = row(f.j)
    foot = row(f.j + 1) > k
    for step in (1, -1):                                        # close the line where the edge jumps
        foot |= row(f.j, edge_of(style, np.clip(f.i + step, 0, f.w - 1), f.w)) > k
    lip = (row(f.j - 1) < k) & ~foot
    t = 4.0 - 1.6 * np.clip((f.j - start - drop + 2 - k * high) / high, 0, 1)
    return np.where(foot, 1, np.where(lip, 5, t)), lip, foot, k


def harness(flow, style, inlay, seam=None, part="lames", stars=None):
    """Forged plate drawn as what it is on the body, on calm surfaces: a dark contour, a bright lip on every edge that looks
    up, the shadow of the lame above. ``style`` = form of the edges (see edge_of), ``inlay`` = flow of the drawn-in line,
    ``seam`` = flow of a glowing gap, ``stars`` = flow of single sparks.
    ``part``: chest (two breast halves over lames), breast (one half, raised), lames, panel (shin with a keel) or cop (small boss)."""

    def paint(f):
        if f.small < 6:
            return flow(rim(f, np.full(f.shape, 3.0), 1.3, 1.3), f), None
        x = (f.i - (f.w - 1) / 2) / (f.w / 2)
        a = abs(x)
        line, gap = np.zeros(f.shape, bool), np.zeros(f.shape, bool)
        if not f.upright:
            t = np.where(f.edge == 1, np.where(f.lit | (f.i == 1) | (f.j == 1), 5, 2.6), 3.6 - 0.5 * (f.x + f.y))
        elif part == "chest" and f.w > 20:
            foot = np.round(f.h * 0.33 + 4 * np.sqrt(np.clip(1 - ((a - 0.47) / 0.56) ** 2, 0, 1)))
            t, _, low, _ = lames(f, style, 14)
            belly = (a < 0.7) & (f.j > foot + 1)
            t = np.where(belly, t, 2.7 - 0.8 * f.y)
            t = np.where((f.j > foot + 1) & (abs(a - 0.72) < 1.1 / f.w), 1, t)
            gap = belly & low & (a < 0.5)
            up = f.j <= foot
            t = np.where(up, 4.3 - 1.9 * (f.j / foot) ** 1.5 - 0.5 * a, t)
            t = np.where(up & (f.j == 1), 5, t)
            t = np.where(up & (a < 1.1 / f.w), np.where(x < 0, 2, 1), t)
            t = np.where(f.j == foot + 1, 1, t)
            line = (f.j == foot) & (a > 1.1 / f.w)
        elif part == "breast" and f.w > 8:
            foot = f.h - 5 + np.round(edge_of(style, f.i, f.w) * 0.75)
            t = 4.5 - 2.0 * f.y - 0.5 * a + 0.6 * (chance(f.i // 2, f.j // 2, f.seed) < 0.15) * (f.y > 0.2)
            t = np.where(f.j > foot, 2.2, t)
            t = np.where(f.j == foot + 1, 1, t)
            line = f.j == foot
        elif part == "panel" and f.w >= 9:
            foot = f.h - 4 - np.round(a * f.w * 0.28)            # a keel down the middle, over a pointed foot
            t = np.where(x < 0, 4.2, 2.9) - 1.2 * f.y + np.where((a < 1.1 / f.w) & (x < 0), 1, 0)
            t = np.where(f.j > foot, 2.0, t)
            t = np.where(f.j == foot + 1, 1, t)
            line = f.j == foot
        elif part == "cop":
            t = np.where(f.edge == 1, np.where((f.i == 1) | (f.j == 1), 5, 2), 4 - 1.2 * f.y)
            d = a * f.w / 2 + abs(f.j - (f.h - 1) / 2)
            line = (d <= max(2, f.small / 2 - 3)) & (f.small >= 7)
            t = np.where(line, 4.4 - 1.6 * (x + f.y), t)
        else:
            t, lip, _, k = lames(f, style)
            t = t - 0.5 * a
            line = lip & (k == 1)
            if k.max() == 0:                                    # a single small plate is bordered at the foot
                line = f.j == f.h - 4 + np.round(edge_of(style, f.i, f.w) * 0.6)
        t = t + np.where(x < -0.3, 0.3, np.where(x > 0.5, -0.4, 0)) * f.upright
        t = np.where((f.i + f.j == 2) & (f.edge == 1), 6, t)
        t = np.where(f.edge == 0, np.where(f.shady, 1, 4.6), t)              # bevel: bright to the light, dark away from it
        line &= f.edge > 0
        c, glow = flow(t, f), None
        if inlay is not None:
            c = np.where(line[..., None], inlay(np.where(part == "cop", t, np.where(x < 0, 4, 3)), f), c)
        if seam is not None and (gap & (f.edge > 0)).any():
            gap &= f.edge > 0
            c = np.where(gap[..., None], seam(np.where(a < 0.16, 4, 2), f), c)
            glow = cut(c, gap)
        if stars is not None:
            at = (chance(f.i, f.j, f.seed + 7) < 0.018) & (f.edge > 1) & ~line & ~gap
            c = np.where(at[..., None], stars(np.full(f.shape, 2), f), c)
            glow = cut(c, at) if glow is None else np.where(at[..., None], cut(c, at), glow)
        return c, glow

    return paint


def jewel(flow):
    """Cut stone: four facets round a bright table, one white texel. Glows."""

    def paint(f):
        x, y = f.x * 2 - 1, f.y * 2 - 1
        t = np.where(abs(y) >= abs(x), np.where(y < 0, 5, 2), np.where(x < 0, 4, 2))
        if f.small >= 5:
            t = np.where(np.maximum(abs(x), abs(y)) < 0.55, np.where(x + y < 0, 4, 3), t)
        t = np.where((f.i == min(1, f.w - 1)) & (f.j == min(1, f.h - 1)), 6, t)
        c = flow(t, f)
        return c, lit(c)

    return paint


def crystal(foot, tip, low=0.0, high=1.0, glow=0.0):
    """Grown crystal: a lit and a dark half. low/high = share of this piece of the whole one; from ``glow`` on it takes the
    colour of the tip and shines."""

    def paint(f):
        up = low + (high - low) * (1 - f.y)
        t = np.where(f.i < f.w * 0.5, 4, 2) + 0.9 * (chance(f.i // 2, f.j // 2, f.seed) - 0.5)
        t = np.where(f.lit, t + 1, t)
        shine = up >= glow
        c = np.where(shine[..., None], tip(t, f), foot(t - 1, f))
        return c, cut(c * 0.8, shine) if shine.any() else None

    return paint


def ember(flow):
    """Glowing glass or gold. Glows all over."""

    def paint(f):
        c = flow(rim(f, forged(f, 1)), f)
        return c, lit(c)

    return paint


# ------------------------------------------------------------------------------------------------- cloth and skin
def scales(flow, tone=0):
    """Hide of overlapping scales, six texels wide, each lit from the left with a dark round edge."""
    tile = np.array([[3, 2, 2, 2, 2, 3], [4, 3, 3, 3, 3, 3], [4, 4, 4, 3, 3, 2], [1, 4, 4, 3, 2, 1], [3, 1, 1, 1, 1, 2]])

    def paint(f):
        if f.small < 5:
            return flow(rim(f, np.full(f.shape, 3.0 + tone), 1, 1), f), None
        y = np.round(f.P[..., 1].mean(1, keepdims=True) * DENSITY - 0.5).astype(int) if f.upright else f.j
        a = np.floor_divide(y, 5)
        t = tile[np.mod(y, 5), (f.i - f.w // 2 + 3 * np.mod(a, 2)) % 6] + tone
        return flow(np.where(f.edge == 0, np.minimum(t, 2), t), f), None

    return paint


def mail(flow, tone=0):
    """Chain mail: rings in staggered rows, one light and one dark texel each."""

    def paint(f):
        k = (f.i + 2 * (f.j // 2 % 2)) % 4
        t = np.where(f.j % 2 == 0, np.where(k < 2, 4, 2), np.where(k < 2, 3, 1)) + tone
        return flow(np.where(f.edge == 0, np.minimum(t, 1.5), t), f), None

    return paint


def drape(flow, hem, style="cloth", stars=None):
    """Panel of a skirt, cut out at the foot: folds, a border in the colour of the set and an edge in its own form.
    ``style``: torn (long tatters), leaf (points), cloth (a shallow bow)."""

    def paint(f):
        m = abs(f.i - (f.w - 1) / 2)
        if style == "torn":
            up = np.floor(chance(f.i // 2, 0 * f.i, f.seed) * f.h * 0.35)
        elif style == "leaf":
            up = np.abs(f.i % 7 - 3) * 1.4
        else:
            up = np.floor(m * 0.45)
        foot = np.floor(f.h - 1 - up)
        keep = f.j <= foot
        t = np.where(f.i % 5 == 0, 1.6, np.where(f.i % 5 == 2, 4, 3)) - 0.7 * (f.j < 3)
        c, glow = flow(t, f), None
        if hem is not None:
            border = (foot - f.j < 2) | (style == "cloth") & ((f.i == 0) | (f.i == f.w - 1))
            c = np.where(border[..., None], hem(np.where(foot - f.j < 1, 2, 4), f), c)
        if stars is not None:
            at = (chance(f.i, f.j, f.seed) < 0.03) & (foot - f.j > 3)
            c = np.where(at[..., None], stars(np.full(f.shape, 2), f), c)
            glow = cut(c, at)
        return cut(c, keep), glow

    return paint


def cloth(flow, hem=None, stars=None, fold=4):
    """Cloth: upright folds of a few texels, a hem in one colour and single stars that glow."""

    def paint(f):
        k = np.floor((f.P[..., 0] + f.P[..., 2]) * DENSITY + 0.01).astype(int) % (2 * fold)
        t = np.where(k == 0, 2, np.where((k == fold) | (k == fold + 1), 4, 3))
        c, glow = flow(t, f), None
        if hem is not None and f.h > 8 and f.upright:
            r = f.h - 1 - f.j
            c = np.where((r < 3)[..., None], hem(np.where(r == 0, 2, np.where(r == 2, 5, 3)), f), c)
            c = np.where((r == 3)[..., None], flow(np.ones(f.shape), f), c)
        if stars is not None and f.small > 6 and f.upright:
            cell = 6
            a, b = f.i // cell, f.j // cell
            at = (f.i % cell == np.floor(chance(a, b, f.seed) * cell)) & (f.j % cell == np.floor(chance(a, b, f.seed + 1) * cell))
            at &= f.h - 1 - f.j > 3
            c = np.where(at[..., None], stars(np.full(f.shape, 3), f), c)
            glow = cut(c * at[..., None], at)
        return c, glow

    return paint


def membrane(flow, reach, spread):
    """Wing skin between two fingers that meet at the wrist (the lower right corner of the face as seen from the front):
    a wedge of ``spread`` degrees and ``reach`` units with a scalloped edge."""

    def paint(f):
        x, y = abs(f.local[..., 0]), -f.local[..., 1]
        r, a = np.hypot(x, y) / reach, np.degrees(np.arctan2(x, y)) / spread
        edge = 1 - 0.22 * np.sin(np.pi * np.clip(a, 0, 1))
        t = np.where(edge - r < 0.07, 4, np.where(a % 0.5 < 0.25, 2, 3))
        return cut(flow(t, f), (a <= 1.06) & (r <= edge)), None

    return paint


# ------------------------------------------------------------------------------------------------- grown things
def bark(flow, tone=0):
    """Wood: straight grain in strips of uneven tone with a few gaps, year rings on a sawn end."""

    def paint(f):
        if not f.upright and f.small > 5:
            d = np.maximum(abs(f.i - (f.w - 1) / 2), abs(f.j - (f.h - 1) / 2))
            ring = np.floor((f.small / 2 - d) / 2).astype(int)
            return flow(np.where(f.edge == 0, 1, 3 + tone + ring % 2), f), None
        a, b, n = (f.i, f.j, f.w) if f.h >= f.w else (f.j, f.i, f.h)
        t = 3 + tone + 2.2 * (chance(a, (b + 3 * a + f.seed) // 7, f.seed % 97) - 0.5)
        return flow(rim(f, t if n > 3 else np.full(f.shape, 3.0 + tone), 1, 1), f), None

    return paint


def moss(flow, tone=0):
    """Foliage: small leaves in rows like roof tiles, light tips over a shadow."""
    leaf_ = np.array([[1, 2, 3, 2, 1], [3, 3, 4, 3, 2], [3, 4, 4, 3, 2], [2, 4, 3, 3, 1]])

    def paint(f):
        a, b = f.j // 4, f.j % 4
        k = f.i + 2 * (a % 2) + a // 2
        t = leaf_[b, k % 5] + tone + 1.2 * (chance(k // 5, a, f.seed) - 0.5)
        return flow(t if f.small >= 6 else rim(f, forged(f, tone), 1, 1), f), None

    return paint


def leaf(flow, tone=0):
    """Leaf, cut out: light half, dark half, bright midrib, stepped tip."""

    def paint(f):
        x, y = f.x * 2 - 1, f.y
        r = np.where(y < 0.2, 0.65, np.where(y < 0.55, 1, 1 - (y - 0.55) / 0.5))
        keep = abs(x) <= np.maximum(r, 1.01 / f.w)
        t = np.where(x < 0, 3, 2) + tone + (y > 0.6)
        t = np.where((f.i == (f.w - 1) // 2) & (y < 0.8), t + 1, t)
        t = np.where((f.j < 2) & (f.h > 5), t - 1, t)              # in the shadow of the row above
        return cut(flow(t, f), keep), None

    return paint


def feather(flow, glow=None):
    """Feather, cut out: pale shaft, a light and a dark half, round tip. ``glow`` = flow of a shining tip."""

    def paint(f):
        x, y = f.x * 2 - 1, f.y
        keep = (f.h - 1 - f.j >= 1) | (abs(x) < 0.6)
        keep &= (f.h - 1 - f.j >= 2) | (abs(x) < 0.99 - 1 / f.w)
        t = np.where(x < 0, 4.0, 2.4) - 1.0 * ((f.j + abs(f.i - f.w // 2)) % 6 == 0)          # barbs
        t = np.where(f.i == 0, 4, np.where(f.i == f.w - 1, 0.6, t))
        t = np.where(f.i == (f.w - 1) // 2, 5, t)
        t = np.where((f.j < 3) & (f.h > 8), t - 1, t)
        c, shine = flow(t, f), None
        if glow is not None:
            tip = f.h - f.j <= max(3, f.h // 5)
            t = np.where(f.i == 0, 4, np.where(f.i == (f.w - 1) // 2, 5, np.where(x < 0, 4, 3)))      # no barbs in the fire
            c = np.where(tip[..., None], glow(t, f), c)
            shine = cut(c * 0.6, keep & tip)
        return cut(c, keep), shine

    return paint


def horn(flow, low=0.0, high=1.0):
    """Horn or claw: growth rings, lit along the left. low/high = share of this piece from root to tip."""

    def paint(f):
        t = np.where(f.i == 0, 4, np.where(f.i == f.w - 1, 2, 3))
        t = np.where((f.j % 4 == 3) & (f.h > 4), t - 1, t)
        return flow(t, f, low + (high - low) * (1 - f.y)), None

    return paint


def smooth(flow, tone=0, dots=None):
    """Mushroom cap or stalk. ``dots`` = flow of its spots, two by two texels."""

    def paint(f):
        c = flow(rim(f, forged(f, tone)), f)
        if dots is not None and f.small > 1:
            a, b = f.i // 2, f.j // 2
            spot = ((a + 2 * b + f.seed) % 4 == 0) & (f.i // 2 * 2 + 1 < f.w)
            c = np.where(spot[..., None], dots(np.full(f.shape, 4), f), c)
        return c, None

    return paint


def taiji(light_flow, dark_flow, ring):
    """Yin and yang in a round metal rim; what lies outside the disc is cut out."""

    def paint(f):
        yy, xx = f.j - (f.h - 1) / 2, f.i - (f.w - 1) / 2
        d, r = np.hypot(yy, xx), f.small / 2 - 1.6
        up, down = np.hypot(yy + r / 2, xx), np.hypot(yy - r / 2, xx)
        dot = [np.maximum(abs(yy + g * np.round(r / 2)), abs(xx)) < 1 for g in (1, -1)]
        m = np.where(up < r / 2, True, np.where(down < r / 2, False, xx < 0))
        m = np.where(dot[0], False, np.where(dot[1], True, m))
        flat = np.full(f.shape, 3)
        c = np.where(m[..., None], light_flow(flat + 1, f), dark_flow(flat, f))
        c = np.where((d > r)[..., None], ring(np.where(xx + yy < 0, 5, 3), f), c)
        return cut(c, d <= f.small / 2 + 0.1), None

    return paint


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
        if self.seam is not None and f.w > 8:
            line = abs(x) * DENSITY < 1.01
            out[..., :3] = np.where(line[..., None], self.seam(np.where(x < 0, 5, 3), f), out[..., :3])
        return out, glow
