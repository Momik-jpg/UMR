"""Shape and paint of every UMR crown: worn crowns, crown items and the crown on the King Slime are the same piece.

crown_parts() is the one shape, paint() the one goldsmith's hand; THEMES only says which metals and stones go in.

  shape    a band between two polished mouldings, eight blades that taper in fine steps to a crystal (those on the corners
           stand across the corner), low bows with a pearl between them, one cut stone in a setting with four claws
  paint    sixteen texels per unit, drawn as pixels: light falls in clear steps (_pixels) and is shown unsmoothed. It comes
           from the top left and every tone belongs to a shape: no noise, no pattern without a reason. The cut lozenge is
           on the band and on the blades of every crown; between the lozenges sits the emblem of its path (EMBLEMS)
"""
from __future__ import annotations

import itertools
import zlib
from dataclasses import dataclass, field

import numpy as np

D = 16  # texels per model unit
FINER = 3  # samples per texel and axis


def ramp(*cols):
    return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in cols]


# dark -> light
GEMS = {
    "ruby": ramp("3a0418", "7c0a2c", "bd1433", "ec3a48", "ff8272", "ffe3d2"),
    "sapphire": ramp("0c1250", "17299a", "2453dc", "4a8df8", "8fd0ff", "e6faff"),
    "emerald": ramp("03302c", "076044", "109a55", "34cf66", "92f58c", "efffd6"),
    "amethyst": ramp("26084e", "50168c", "8330cc", "b45cf0", "e09cff", "fbe6ff"),
    "slime": ramp("123a08", "276e10", "48a81e", "7bdc38", "bbf870", "f6ffd2"),
    "topaz": ramp("5a1c02", "a34406", "e07a10", "ffb030", "ffdf7a", "fffbe0"),
    "diamond": ramp("0e3a5c", "1f74a4", "3fb2dc", "80e2f4", "c4f8fc", "ffffff"),
    "void": ramp("34044e", "780c98", "bb28d6", "e85cf4", "fba6ff", "fff0ff"),
}

# Polished versions for every crown: deep warm shadows, a full body colour and few very light tones. The game darkens the
# sides of a block, so a gold that starts as lemon ends as mustard; this one stays gold.
FINE = {
    "gold": ramp("401804", "743608", "ac680e", "daa01c", "f5c432", "fedb5e", "fff0a2", "fffce6"),
    "netherite": ramp("0e0c10", "1a171c", "29252b", "3b363e", "524c56", "726b78", "a29cac", "e2deea"),
    "ivory": ramp("5a5470", "8a8398", "b8b0b6", "dad2cc", "eee8dd", "f8f4ea", "fefcf5", "ffffff"),
    "onyx": ramp("07050d", "100c1a", "1a1528", "282138", "3b3250", "594d74", "8e80ae", "d4c8ec"),
    "obsidian": ramp("06030e", "0f0820", "1c1038", "2e1a58", "46297e", "693fac", "a070e0", "e2c6ff"),
    "walnut": ramp("180a06", "2c140a", "472210", "663618", "854c24", "a46836", "c88e54", "efc88e"),
    "amethyst": ramp("1e0c34", "381a5c", "57308a", "7a4ab4", "9a68d4", "bb8eee", "dabafc", "f6e8ff"),
    "leaf": ramp("04200f", "093a18", "125824", "217c2e", "3da23c", "6cc650", "aae67c", "eaffc8"),
}


# fine = the crown itself, rim = mouldings, setting and bows, inlay = lozenges of the band, drop = lozenges of the
# blades (each default: the metal of the crown), gem = the stone and the splinters on the blades, glow = parts that shine in the dark
THEMES = {
    "gold": dict(fine=FINE["gold"], drop=GEMS["ruby"], gem="ruby", glow=("stone", "splinter")),
    "netherite": dict(fine=FINE["netherite"], drop=GEMS["ruby"], gem="ruby", glow=("stone", "splinter")),
    "void": dict(fine=FINE["obsidian"], rim=FINE["amethyst"], inlay=FINE["amethyst"], drop=GEMS["void"], gem="void",
                 glow=("stone", "splinter")),
    "celestial": dict(fine=FINE["gold"], inlay=FINE["ivory"], drop=FINE["ivory"], gem="diamond", glow=("stone", "splinter")),
    "living": dict(fine=FINE["walnut"], rim=FINE["gold"], inlay=FINE["leaf"], drop=FINE["leaf"], gem="emerald",
                   wood=True, glow=("stone", "splinter")),
    "balance": dict(fine=FINE["ivory"], rim=FINE["gold"], inlay=FINE["gold"], drop=FINE["gold"], gem="diamond",
                    glow=("stone", "splinter")),
}
THEMES["balance_dark"] = dict(THEMES["balance"], fine=FINE["onyx"])

# Colour runs, three ramps each. "fine" climbs every blade from foot to crystal and lies on the band from the corners to
# the middle of each side; "rim" runs along the mouldings the same way. All ramps of a run stay in one family.
_GOLD = (ramp("300804", "5c1606", "923008", "c2540e", "e67c1c", "f8a63c", "ffd07a", "fff0cc"), FINE["gold"],
         ramp("7a5210", "b0841c", "dcb438", "f6d858", "ffec84", "fff6b0", "fffcdc", "ffffff"))
RUNS = {
    "gold": dict(fine=_GOLD, rim=_GOLD),
    "netherite": dict(fine=(ramp("0c0306", "1c060c", "340c16", "501624", "6e2636", "90404e", "ba747c", "ecc0c2"), FINE["netherite"],
                            ramp("22222c", "3c3e4c", "5c6072", "7e869a", "a2acc0", "c4cedc", "e2eaf2", "ffffff"))),
    "void": dict(fine=(ramp("02030c", "060a1e", "0b1436", "142254", "213678", "3854a2", "6a8cd6", "bcd4ff"),
                       ramp("0e0420", "1e0a42", "361270", "5420a0", "7836cc", "a05cea", "ca94ff", "f0d8ff"),
                       ramp("2a0430", "540a58", "86128a", "bc22b4", "e444cc", "ff78dc", "ffb2ec", "ffe8fb"))),
    "celestial": dict(fine=(_GOLD[0], FINE["gold"],
                            ramp("7a5420", "b08a48", "dcc07c", "f4e0a8", "fff0c8", "fff8e0", "fffdf2", "ffffff")), rim=_GOLD),
    "living": dict(fine=(ramp("0c0504", "180a08", "2a120c", "3e1c12", "54281a", "6e3a26", "96583c", "c89468"), FINE["walnut"],
                         ramp("0c2008", "1c3c0e", "34601a", "508a26", "74b03a", "9cd056", "c8ee86", "f0ffd0")), rim=_GOLD),
    "balance": dict(fine=(ramp("4a3418", "7c5c30", "ac8a50", "d0b078", "e8d0a0", "f6e6c6", "fdf6e6", "ffffff"), FINE["ivory"],
                          ramp("7c84a4", "a8b0c8", "ccd4e4", "e6ecf6", "f4f8fe", "fcfeff", "ffffff", "ffffff")), rim=_GOLD),
    "balance_dark": dict(fine=(FINE["onyx"], ramp("0c0a24", "1a1644", "2c2668", "423a90", "5c54b6", "8480d8", "b4b2f4", "e4e4ff"),
                               ramp("1c1440", "34286c", "52429a", "7460c4", "9a86e4", "bcaef6", "dcd4ff", "f6f2ff")), rim=_GOLD),
}
RUNS["netherite"]["rim"], RUNS["void"]["rim"] = RUNS["netherite"]["fine"], RUNS["void"]["fine"]


# Raised emblems on the band, one letter per texel, light and shadow come from _emblem()
EMBLEMS = {
    "void": """
        ....####....
        ..######....
        .####.......
        .###.....#..
        ###.....###.
        ###......#..
        ###.........
        ###.........
        .###......#.
        .####...###.
        ..########..
        ....####....""",
    "celestial": """
        .....##.....
        .#...##...#.
        ..#......#..
        ....####....
        ...######...
        ##.######.##
        ##.######.##
        ...######...
        ....####....
        ..#......#..
        .#...##...#.
        .....##.....""",
    "living": """
        .....##.....
        ....####....
        ...##.###...
        ..###.####..
        .####.#.###.
        .##.#..####.
        .###..#####.
        .####.#.###.
        ..###..###..
        ...##.###...
        .....##.....
        .....##.....""",
    "balance": """
        ....####....
        ..##....##..
        .#....####.#
        .#...######.
        #....##.###.
        #.....#####.
        #.##...####.
        #.##....###.
        .#......###.
        .#.....###..
        ..##..###...
        ....####....""",
    "gold": """
        .....##.....
        .....##.....
        .#..####..#.
        ##..####..##
        ###.####.###
        ############
        ############
        .##########.
        ............
        .##########.
        .##########.
        ............""",
    "netherite": """
        .....##.....
        ....####....
        ...##..##...
        ..##....##..
        .##..##..##.
        ##..####..##
        ##..####..##
        .##..##..##.
        ..##....##..
        ...##..##...
        ....####....
        .....##.....""",
}


# ------------------------------------------------------------------------------------------------------- shape
@dataclass
class Part:
    """One box: y up from the foot of the crown, front -z, +x = the wearer's left, centred on x = z = 0.
    yaw turns it round the upright axis through pivot (x, z), in degrees, as the vanilla model does."""
    name: str
    kind: str
    pos: tuple
    size: tuple
    yaw: float = 0
    pivot: tuple = (0, 0)
    art: dict = field(default_factory=dict)             # what paint() has to know about the piece this box belongs to


TOP = 2.5                                               # upper edge of the band; the points stand on it
# a cut splinter, set on every blade: (width, height) steps
CRYSTAL = ((.375, .125), (.5, .125), (.625, .1875), (.75, .3125), (.625, .1875), (.5, .1875), (.375, .1875), (.25, .1875), (.125, .125))


def _steps(foot, top, height, bow=.0):
    """A blade as (width, height) steps, foot first: every step one texel narrower on each side. The foot flares, so
    the lowest steps are flat and the upper ones long. On top the splinter."""
    n = round((foot - top) * 8) + 1
    weight = [1 + bow * i for i in range(n)]
    ends = [round(sum(weight[:i + 1]) / sum(weight) * height * D) for i in range(n)]
    return [(foot - .125 * i, (e - (ends[i - 1] if i else 0)) / D) for i, e in enumerate(ends)] + list(CRYSTAL)


FRONT, SIDE, CORNER = _steps(3, .75, 3.25, .15), _steps(2.75, .75, 2.25, .1), _steps(2.25, .75, 1.625, .1)


def _blade(name, steps, x, z, turned=False, yaw=0):
    """turned = the broad side looks along x. The blade gets a little thinner towards its top."""
    out, y, blade = [], 0.0, steps[:-len(CRYSTAL)]
    art = dict(steps=blade)
    for i, (w, h) in enumerate(steps):
        crystal = i >= len(blade)
        d = w if crystal else 1 - .125 * (i // 6)
        sx, sz = (d, w) if turned else (w, d)
        out.append(Part(f"{'splinter' if crystal else 'blade'}{i}_{name}", "splinter" if crystal else "blade", (x - sx / 2, TOP + y, z - sz / 2),
                        (sx, h, sz), yaw, (x, z), dict(art, y=y, turned=turned)))
        y += h
    return out


def crown_parts():
    out = []
    for name, kind, y, h, r in (("foot", "edge", 0, .5, 5.25), ("band", "band", .5, 1.5, 5), ("rim", "edge", 2, .5, 5.25)):
        t = r - 4
        for side, pos, size in (("front", (-r, y, -r), (2 * r, h, t)), ("back", (-r, y, r - t), (2 * r, h, t)),
                                ("left", (r - t, y, -r + t), (t, h, 2 * r - 2 * t)), ("right", (-r, y, -r + t), (t, h, 2 * r - 2 * t))):
            out.append(Part(f"{name}_{side}", kind, pos, size, art=dict(side=side)))
    out += _blade("front", FRONT, 0, -4.5) + _blade("back", SIDE, 0, 4.5)
    out += _blade("left", SIDE, 4.5, 0, turned=True) + _blade("right", SIDE, -4.5, 0, turned=True)
    for name, sx, sz in (("lf", 1, -1), ("rf", -1, -1), ("lb", 1, 1), ("rb", -1, 1)):
        out += _blade(name, CORNER, 4.25 * sx, 4.25 * sz, yaw=45 * sx * sz)
    for side, sx, sz in (("front", 1, -1), ("back", 1, 1), ("left", 1, 1), ("right", -1, 1)):
        for n, s in (("a", -1), ("b", 1)):              # a low bow from blade to blade, a pearl on its middle
            along, across = 2.4375 * s, 4.625 * (sz if side in ("front", "back") else sx)
            for kind, y, w, h, d in (("bow", 0, 1.875, .25, .5), ("pearl", .25, .5, .5, .5)):
                size = (w, h, d) if side in ("front", "back") else (d, h, w)
                x, z = (along, across) if side in ("front", "back") else (across, along)
                out.append(Part(f"{kind}_{side}_{n}", kind, (x - size[0] / 2, TOP + y, z - size[2] / 2), size))
    out.append(Part("setting", "setting", (-1.375, 0, -5.5), (2.75, 2.625, .5)))
    out.append(Part("stone", "stone", (-1, .3125, -5.875), (2, 2, .5)))
    out.append(Part("stone_table", "stone", (-.625, .6875, -6.125), (1.25, 1.25, .5), art=dict(table=True)))
    for sx in (-1, 1):
        for y in (.125, 2.125):
            out.append(Part(f"claw_{'l' if sx > 0 else 'r'}{'o' if y > 1 else 'u'}", "pearl", (sx - .1875, y, -6), (.375, .375, .5)))
    return out


# ------------------------------------------------------------------------------------------------------- paint
OPPOSITE = {"front": "back", "back": "front", "left": "right", "right": "left"}


def _slope(a, b, x):
    """0 below a, 1 above b, a soft slope between."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _spot(x, middle, width):
    return np.exp(-((x - middle) / width) ** 2)


def _cloud(x, y, z):
    """Soft patches in polished metal, -1..1: value noise about one unit wide, drawn out sideways."""
    corner = np.vectorize(lambda *c: zlib.crc32(repr(tuple(map(int, c))).encode()) / 0x7fffffff - 1, otypes=[float])
    where = [np.asarray(v, float) for v in (x / 1.5 + 40, y / .8 + 40, z / 1.5 + 40)]
    cell = [np.floor(v).astype(int) for v in where]
    ease = [(f := v - c) * f * (3 - 2 * f) for v, c in zip(where, cell)]
    total = 0.0
    for bits in itertools.product((0, 1), repeat=3):
        spots, back = np.unique(np.stack([(c + b).ravel() for c, b in zip(cell, bits)]), axis=1, return_inverse=True)
        value = corner(*spots)[np.ravel(back)].reshape(cell[0].shape)
        for e, b in zip(ease, bits):
            value = value * (e if b else 1 - e)
        total = total + value
    return total


def _tones(stops, tone):
    """Colour of every tone (0..7) of a ramp; stones have fewer tones, tone runs over the whole ramp all the same."""
    at = np.linspace(0, 7, len(stops))
    return np.stack([np.interp(tone, at, [c[n] for c in stops]) for n in range(3)], -1)


class _Face:
    """One face under the brush. x, y = units from the viewer's left and from the top; colours are laid on top of
    each other through masks (0..1)."""

    def __init__(self, p, face, theme):
        w, h, d = p.size
        self.w, self.h = {"front": (w, h), "back": (w, h), "left": (d, h), "right": (d, h)}.get(face, (w, d))
        self.p, self.face, self.theme = p, face, theme
        self.nx, self.ny = max(1, round(self.w * D)), max(1, round(self.h * D))
        self.x, self.y = np.meshgrid((np.arange(self.nx * FINER) + .5) / D / FINER, (np.arange(self.ny * FINER) + .5) / D / FINER)
        x0, y0, z0 = p.pos
        self.hx, self.hz = {"front": (x0 + self.x, z0 + 0 * self.x), "back": (x0 + w - self.x, z0 + d + 0 * self.x),
                            "left": (x0 + w + 0 * self.x, z0 + d - self.x), "right": (x0 + 0 * self.x, z0 + self.x)}.get(
                                face, (x0 + self.x, z0 + self.y))
        self.hy = y0 + (h if face == "up" else 0 if face == "down" else h - self.y) + 0 * self.x
        # where the point lies in the colour run of its crown: up the blades, along the sides of band and mouldings
        along = 1 - np.minimum(abs(self.hx), abs(self.hz)) / 5
        self.run = (np.clip((self.hy - TOP) / sum(s[1] for s in p.art["steps"]), 0, 1) ** 1.25 if p.kind == "blade"
                    else along * (.5 if p.kind == "band" else .85))
        self.rgb = np.zeros((*self.x.shape, 3))

    def _colour(self, name, key, tone, run):
        stops = RUNS[name].get("fine" if key == "lip" else key)
        if not stops:
            return _tones(material(name, key), tone)
        v = np.clip(run + (.4 if key == "lip" else 0), 0, 1)[..., None] * 2
        low, mid, high = (_tones(s, tone) for s in stops)
        return np.where(v < 1, low + (mid - low) * v, mid + (high - mid) * (v - 1))

    def lay(self, key, tone, mask=1.0):
        tone = np.broadcast_to(np.clip(tone, 0, 7), self.x.shape)
        colour = self._colour(self.theme, key, tone, self.run)
        if self.theme == "balance":                     # ivory on the wearer's right, onyx on the left, cut clean through
            left = (self.p.pivot[0] if self.p.yaw else self.hx) > 0
            colour = np.where(np.broadcast_to(left, self.x.shape)[..., None], self._colour("balance_dark", key, tone, self.run), colour)
        mask = np.broadcast_to(np.asarray(mask, float), self.x.shape)[..., None]
        self.rgb = self.rgb * (1 - mask) + colour * mask

    def texels(self):
        fine = self.rgb.reshape(self.ny, FINER, self.nx, FINER, 3).mean((1, 3))
        return np.clip(np.rint(_pixels(fine)), 0, 255).astype(np.uint8)


STEP = 13                                               # brightness between two steps of light, of 255


def _pixels(rgb):
    """Light in clear steps instead of a haze; where two steps meet they mesh in a pattern of two by two texels."""
    bright = rgb @ (.3, .59, .11)
    row, col = np.indices(bright.shape)
    mesh = np.array([[.42, .58], [.66, .5]])[row % 2, col % 2]
    level = np.floor(bright / STEP) + (bright / STEP % 1 > mesh)
    return rgb * (np.maximum(level, .5) * STEP / np.maximum(bright, 1))[..., None]


def material(theme, key):
    t = THEMES[theme]
    if key == "gem":
        return GEMS[t["gem"]]
    return t.get(key) or t["fine"]


def _metal(f, tone):
    """The plain metal under everything: hammered by hand and polished after, wood with its long fibres."""
    tone = tone + _cloud(f.hx, f.hy, f.hz) * .55
    if THEMES[f.theme].get("wood"):
        across = f.x + .12 * np.sin(f.hy * 2.1 + f.hx) + .05 * np.sin(f.hy * 5.3)
        tone = tone - .55 * _slope(.35, .95, np.sin(across * 17)) - .35 * _slope(.5, .95, np.sin(across * 41 + 1))
    f.lay("fine", tone)


def _lozenge(f, key, x, y, a, b, light=0.0):
    """A cut lozenge with half axes a, b in a round bezel; x, y from its middle, y down."""
    r = abs(x) / a + abs(y) / b
    px = 1 / min(a, b)                                  # one unit measured in r
    f.lay("fine", .6, 1 - _slope(1 + .13 * px, 1 + .2 * px, r))
    bezel = 1 + .065 * px
    lit = _slope(-.5, .5, -(x / a + y / b))
    f.lay("rim" if key != "rim" else "lip", 2.4 + 4.2 * lit, 1 - _slope(bezel + .045 * px, bezel + .065 * px, r))
    f.lay(key, .3, 1 - _slope(1, 1 + .02 * px, r))
    side = np.where(y < 0, np.where(x < 0, 5.3, 4.1), np.where(x < 0, 3.0, 1.7))
    side = side + 1.1 * (r - .6) * np.where(y < 0, 1, -1) + light
    table = 3.4 + 1.6 * _slope(-.35, .35, (x / a + y / b)) + light
    glint = 3.2 * _spot(x / a, -.16, .11) * _spot(y / b, -.16, .13)
    f.lay(key, side + .9 * _spot(r, .44, .05) * (lit - .2), 1 - _slope(.94, 1, r))
    f.lay(key, table + glint, 1 - _slope(.38, .42, r))


def _bead(f, key, x, y, r):
    """A polished ball of radius r in a dark seat."""
    d = np.hypot(x, y) / r
    f.lay("fine", .5, 1 - _slope(1.05, 1.35, d))
    tone = 5.2 - 2.6 * (x * .6 + y) / r - 1.4 * d ** 3 + 3.4 * _spot(x / r, -.35, .28) * _spot(y / r, -.38, .28) + 1.2 * _spot(d, .85, .15) * (y > 0)
    f.lay(key, tone, 1 - _slope(.92, 1.08, d))


def _emblem(f, x, y):
    """The emblem of the path, raised from the band: lit from the top left, with a dark seat to the lower right."""
    rows = np.array([[c == "#" for c in line.strip()] for line in EMBLEMS[f.theme].split()])
    col, row = np.floor(x * D).astype(int) + 6, np.floor(y * D).astype(int) + 6

    def there(dx, dy):
        c, r = col - dx, row - dy
        return rows[np.clip(r, 0, 11), np.clip(c, 0, 11)] & (c >= 0) & (c < 12) & (r >= 0) & (r < 12)

    here = there(0, 0)
    if f.theme == "balance":                            # its two halves need a dark disc to be read
        f.lay("fine", .4, np.hypot(x, y) < .42)
    f.lay("fine", .4, there(1, 1) | there(1, 0) | there(0, 1) | there(-1, 0) | there(0, -1))
    tone = 5.0 - 1.2 * y / .375 + 1.3 * (~there(1, 1)) - 1.5 * (~there(-1, -1))
    f.lay("rim", tone, here)


def _moulding(f, t, long):
    """Round polished moulding: t runs over its height, 0 on top. The sky is a bright line, the ground a warm return."""
    tone = 5.4 - 4.6 * _slope(.15, .85, t) + 1.5 * _spot(t, .95, .16) + 2.0 * _spot(t, .24, .11) * (.45 + long)
    f.lay("rim", tone)


def _gleam(f):
    """Long soft highlights where the light meets a side."""
    s = f.x / f.w
    return _spot(s, .3, .11) + .45 * _spot(s, .74, .06) if f.w > 2 else 0 * f.x


def _paint_edge(f):
    p, face = f.p, f.face
    if face == OPPOSITE[p.art["side"]]:
        return f.lay("rim", 2.4 - 1.4 * f.y / f.h)
    if face == "up":                                    # a flat top with a bevelled edge
        near = np.minimum(np.minimum(f.x, f.y), np.minimum(f.w - f.x, f.h - f.y))
        return f.lay("rim", 4.0 + 1.9 * (1 - _slope(.02, .16, near)) + .5 * _cloud(f.hx, f.hy, f.hz))
    _moulding(f, f.y / f.h, _gleam(f))
    if p.name.startswith("foot"):                       # the foot is a twisted cord of gold
        along = np.where(abs(abs(f.hx) - 5.25) < 1e-6, f.hz, f.hx)
        t = f.y / f.h
        turn = ((along + .2 * np.sin((t - .5) * 2.4)) / .4375) % 1
        cord = 5.0 - 3.4 * _slope(.2, .95, t) + 1.7 * np.sin(turn * np.pi) - 1.0 + 1.8 * _spot(turn, .38, .13) * _spot(t, .3, .2)
        cord = cord - 2.6 * (1 - _slope(0, .14, np.minimum(turn, 1 - turn)))
        f.lay("rim", cord + .8 * _gleam(f), _slope(.06, .12, t) * (1 - _slope(.88, .94, t)))
    elif f.w > 1:                                       # rivets hold the upper moulding
        _bead(f, "rim", (f.x - f.w / 2) % 1 - .5, f.y - f.h * .5, .13)


def _paint_band(f):
    p, face = f.p, f.face
    if face in (OPPOSITE[p.art["side"]], "up"):
        return f.lay("fine", 2.0 - .5 * f.y / f.h)
    front = p.art["side"] == "front"
    x = f.x - f.w / 2
    if f.w <= 1:                                        # end of the front or back piece, the last eighth of a side
        x = 4.5 + x if front == (face == "right") else -4.5 + x
    y, t = f.y - f.h / 2, f.y / f.h
    _metal(f, 1.7 + 1.5 * t + 1.1 * _gleam(f) - 1.6 * (1 - _slope(.1, .24, t)))
    for at in (.115, .885):                             # a fine wire along both edges
        f.lay("fine", .5, _spot(t, at, .075))
        f.lay("rim", 6.2 - 3.6 * _slope(at - .045, at + .045, t), 1 - _slope(.036, .05, abs(t - at)))
    # the setting covers the middle of the front, so its lozenges move out a little
    big, small = ((3.1875,), (1.8125, 4.5625)) if front else ((0, 3), (1.5, 4.5))
    for c in big:
        for s in ((-1, 1) if c else (1,)):
            _lozenge(f, "inlay", x - c * s, y, .95, .46)
    for c in small:
        for s in (-1, 1):
            _emblem(f, x - c * s, y)


def _outline(steps, y):
    """Half width at height y of the smooth outline the steps stand for."""
    ends = np.cumsum([0] + [s[1] for s in steps])
    return np.interp(y, ends, [s[0] / 2 for s in steps] + [.3])


def _paint_blade(f):
    p, face = f.p, f.face
    steps = p.art["steps"]
    total = sum(s[1] for s in steps)
    if face == "up":
        return f.lay("lip", 4.2)
    if face not in (("left", "right") if p.art["turned"] else ("front", "back")):
        s = f.x / f.w                                   # the narrow side: rounded, with a bright front edge
        base = 4.4 if face in ("front", "right") else 3.6
        f.lay("lip", base + 1.9 * (1 - _slope(.03, .16, s)) - 1.4 * _slope(.8, 1, s))
        f.lay("fine", 1.4 + 1.6 * s, _slope(.24, .3, s) * (1 - _slope(.7, .76, s)))     # let in between two rims
        return f.lay("lip", 6.0 - 5 * abs(s - .5), 1 - _slope(.05, .09, abs(s - .5)))
    y, x = p.art["y"] + f.h - f.y, f.x - f.w / 2
    half, up = _outline(steps, y), y / total
    inside = half - abs(x)
    ridge = _slope(-.09, .09, x)                        # the plate folds along its middle
    sheen = 1.5 * _spot(x + (up - .62) * 1.1, 0, .2)    # light falling across it
    _metal(f, 4.5 - 1.9 * ridge + .9 * up - 1.1 * (1 - _slope(0, .22, up)) + sheen)
    f.lay("fine", 6.0, .55 * _spot(x, -.03, .035) * _slope(.5, .75, up))
    for n in range(3):                                  # chevrons engraved towards the crystal
        fold = y + abs(x) * 1.2 - total * (.74 + .085 * n)
        room = _slope(.24, .3, inside) * (total > 2)
        f.lay("fine", .8, _spot(fold, 0, .04) * room)
        f.lay("lip", 6.0, .8 * _spot(fold, -.07, .03) * room)
    f.lay("fine", .7, 1 - _slope(.17, .3, inside))      # groove and polished rim
    t = inside / .19
    f.lay("lip", np.where(x < 0, 6.6, 5.0) - 2.6 * (t - .4) ** 2 * 2 + .8 * _spot(t, .45, .25), 1 - _slope(.17, .2, inside))
    grain = np.hypot((y / .1875) % 1 - .5, (inside - .3) / .16)     # a row of tiny grains follows the rim
    f.lay("lip", 6.4 - 3.4 * _slope(.1, .5, grain) - .8 * ridge, (1 - _slope(.36, .46, grain)) * _slope(.55, .65, half))
    a = steps[0][0] * .185
    _lozenge(f, "drop", x, total * .36 - y, a, a * 1.75, light=1.3 * (up - .35))
    _bead(f, "lip", x, total * .36 + a * 1.75 + .32 - y, .1)


def _paint_splinter(f):
    """A cut crystal: one bright and one deep facet per side, light gathers in the point."""
    p = f.p
    height = sum(c[1] for c in CRYSTAL)
    y = p.art["y"] - sum(s[1] for s in p.art["steps"]) + f.h - f.y
    up = np.clip(y / height, 0, 1) if f.face != "up" else .8
    x = f.x - f.w / 2
    seam = x + .09 * np.sin(up * 6)
    tone = 1.5 + 4.2 * up ** 1.2 + 1.35 * (1 - _slope(-.03, .03, seam)) - .3
    tone = tone + 1.6 * _spot(seam, -.02, .035) + 1.0 * _spot(up, .34, .05) - .9 * _spot(up, .42, .04)
    tone = tone + 2.2 * _spot(x, -.17, .06) * _spot(up, .55, .16)
    f.lay("gem", tone)


def _paint_setting(f):
    if f.face != "front":
        return f.lay("rim", 5.5 if f.face == "up" else 4.2 - 1.6 * f.x / f.w)
    left, top, right, bottom = f.x, f.y, f.w - f.x, f.h - f.y
    near = np.minimum(np.minimum(left, top), np.minimum(right, bottom))
    lit = _slope(-.08, .08, np.minimum(right, bottom) - np.minimum(left, top))
    t = near / .34                                      # a rounded frame with a row of tiny grains on it
    f.lay("rim", 2.2 + 3.4 * lit + 1.6 * _spot(t, .3, .22) - 2.2 * _slope(.65, 1, t))
    along = np.where(np.minimum(top, bottom) < np.minimum(left, right), f.x, f.y)
    grain = np.hypot((along / .1875) % 1 - .5, (near - .19) / .1875)
    f.lay("rim", 1.2, 1 - _slope(.42, .56, grain))
    f.lay("rim", 6.6 - 3.0 * _slope(.1, .5, grain) + .4 * lit, 1 - _slope(.36, .46, grain))
    f.lay("rim", .4, _slope(.3, .36, near))


def _paint_stone(f):
    if f.face != "front":
        base = {"up": 5.2, "left": 2.2, "right": 3.8}.get(f.face, 1.6)
        return f.lay("gem", base + .8 * (1 - f.y / f.h))
    x, y = f.x / f.w * 2 - 1, f.y / f.h * 2 - 1
    near = 1 - np.maximum(abs(x), abs(y))
    if not f.p.art.get("table"):                        # crown facets: eight planes round the table, each its own light
        turn = np.arctan2(y, x)
        plane = np.floor((turn + np.pi) / (np.pi / 4))
        light = np.array([4.4, 5.4, 6.0, 4.9, 3.4, 1.5, 1.0, 2.6])[plane.astype(int) % 8]
        f.lay("gem", light + 1.1 * (near - .2) + .9 * (1 - _slope(.02, .07, near)))
        crease = abs((turn / (np.pi / 4) + .5) % 1 - .5) * np.hypot(x, y)
        return f.lay("gem", 6.2, .45 * (1 - _slope(.02, .05, crease)))
    # the table: a look into the deep stone, a star of pavilion facets, the window of the sky on top
    r, turn = np.hypot(x, y), np.arctan2(y, x)
    star = np.cos(turn * 4 + .4) * _slope(.12, .6, r)
    tone = 2.1 + 2.6 * _slope(-.7, 1.3, x * .5 + y) + 1.0 * star + .9 * (1 - _slope(.1, .5, r))
    f.lay("gem", tone)
    f.lay("gem", np.where(y + x < 0, 6.2, 2.8), 1 - _slope(.06, .11, near))
    window = (1 - _slope(.24, .3, np.maximum(abs(x + .42 + .12 * y), abs(y + .42)))) * (abs(x + .4) > .03)
    f.lay("gem", 6.9 - 1.1 * _slope(-.7, -.1, y), .85 * window)
    f.lay("gem", 7.0, .8 * _spot(x, .42, .13) * _spot(y, .48, .09))


def _paint_small(f):
    """Bows and pearls."""
    if f.face == "up":
        return f.lay("rim", 5.6)
    if f.p.kind == "bow":
        return _moulding(f, f.y / f.h, _gleam(f))
    x, y = f.x / f.w * 2 - 1, f.y / f.h * 2 - 1
    f.lay("rim", 4.4 - 1.7 * (x * .6 + y) - .9 * np.maximum(0, x * x + y * y - .8) + 3 * _spot(x, -.35, .3) * _spot(y, -.38, .3) + .9 * _spot(y, .8, .25))


PAINTERS = {"edge": _paint_edge, "band": _paint_band, "blade": _paint_blade, "splinter": _paint_splinter,
            "setting": _paint_setting, "stone": _paint_stone, "bow": _paint_small, "pearl": _paint_small}


def paint(p, face, theme):
    """RGB texels [row, column] of one face at D per unit. face as seen by the wearer: front, back, left, right, up, down."""
    f = _Face(p, face, theme)
    if face == "down":
        f.lay("fine" if p.kind in ("band", "blade") else "gem" if p.kind in ("splinter", "stone") else "rim", 1.2)
    else:
        PAINTERS[p.kind](f)
    return f.texels()
