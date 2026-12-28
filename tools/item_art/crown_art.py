"""Shape and paint of every UMR crown: worn crowns, crown items and the crown on the King Slime are the same piece.

crown_parts() is the one shape, paint() the one hand; THEMES only says which metals and stones go in.

  shape    a band between two mouldings, eight upright rectangles with a square crystal on top (those on the
           corners stand across the corner) and one square stone in front
           inside lies a red velvet cushion of two steps and on it the charm of the crown (CHARMS), the only part that differs:
           void an eye, celestial a sun, living a small tree, balance a pair of scales, King Slime and netherite one
           cube each, painted as a slime and as a skull
  paint    four texels per unit, plain Minecraft pixels: a few flat tones per material, light from the top left, a dark
           lower edge. No noise and no engraving, one motif: the square stone with bevelled edges, small on the band and
           on the tall point, large in front
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

D = 4  # texels per model unit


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


VELVET = ramp("2e040c", "560817", "820f22", "a8182e", "c8283c", "de4350", "ef6a70", "fba6a2")    # the cushion of every crown

# Materials that stay the same on every crown: cushion and charms.
OWN = {"velvet": VELVET, "gold": FINE["gold"], "ivory": FINE["ivory"], "onyx": FINE["onyx"], "wood": FINE["walnut"], "leaf": FINE["leaf"],
       "obsidian": FINE["obsidian"], "diamond": GEMS["diamond"], "eye": GEMS["void"], "ruby": GEMS["ruby"],
       "slime": ramp("060a2c", "0f1a58", "1c3088", "2c4cb4", "4470dc", "6c98f4", "a4c6ff", "eef6ff"),       # the King Slime's own blue
       "bone": ramp("0a080c", "1e1a22", "38333e", "544e5c", "726b7a", "948c9c", "bab4c0", "e6e2ea")}

# fine = the crown itself, rim = mouldings and setting, inlay = studs of the band, drop = studs of the
# points (each default: the metal of the crown), gem = the stone and the crystals on the points, glow = parts that shine in the dark
THEMES = {
    "gold": dict(fine=FINE["gold"], inlay=GEMS["ruby"], drop=GEMS["ruby"], gem="ruby", glow=("stone", "crystal", "core")),
    "netherite": dict(fine=FINE["netherite"], inlay=GEMS["ruby"], drop=GEMS["ruby"], gem="ruby", glow=("stone", "crystal", "core")),
    "void": dict(fine=FINE["obsidian"], rim=FINE["amethyst"], inlay=FINE["amethyst"], drop=GEMS["void"], gem="void",
                 glow=("stone", "crystal", "core")),
    "celestial": dict(fine=FINE["gold"], inlay=FINE["ivory"], drop=FINE["ivory"], gem="diamond", glow=("stone", "crystal", "core")),
    "living": dict(fine=FINE["walnut"], rim=FINE["gold"], inlay=FINE["leaf"], drop=FINE["leaf"], gem="emerald",
                   glow=("stone", "crystal", "core")),
    "balance": dict(fine=FINE["ivory"], rim=FINE["gold"], inlay=FINE["gold"], drop=FINE["gold"], gem="diamond",
                    glow=("stone", "crystal", "core")),
}
THEMES["balance_dark"] = dict(THEMES["balance"], fine=FINE["onyx"])

# Colour runs, three ramps each. "fine" climbs every point from foot to crystal and lies on the band from the corners to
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
FRONT, SIDE, CORNER = (2, 2.75, 1), (2, 1.75, 1), (1.5, 1.25, .75)     # width, height of the metal, height of the crystal


def _point(name, sizes, x, z, turned=False, yaw=0):
    """turned = the broad side looks along x."""
    w, high, tip = sizes
    sx, sz = (1, w) if turned else (w, 1)
    return [Part(f"{kind}_{name}", kind, (x - sx / 2, y, z - sz / 2), (sx, h, sz), yaw, (x, z), dict(turned=turned))
            for kind, y, h in (("blade", TOP, high), ("crystal", TOP + high, tip))]


CUSHION = 4.25                                          # upper edge of the cushion


def _charm(theme):
    """(name, x, y above the cushion, z, w, h, d, material); core = it shines in the dark."""
    y = CUSHION
    boxes = {
        "void": (("charm_base", 3.5, 0, .5, 3.5, "obsidian"), ("core_eye", 2.5, .5, 2.5, 2.5, "obsidian")),
        "celestial": (("core_star", 2, .5, 2, 2, "diamond"), ("charm_ray_x", 3.5, 1, 1, 1, "gold"), ("charm_ray_y", 1, 0, 3, 1, "gold"),
                      ("charm_ray_z", 1, 1, 1, 3.5, "gold"), ("charm_ray_lf", 4, 1.25, .5, .5, "gold"), ("charm_ray_rf", .5, 1.25, .5, 4, "gold")),
        "living": (("charm_trunk", 1, 0, 1.25, 1, "wood"), ("charm_crown", 3.5, 1, 1.5, 3.5, "leaf"), ("charm_top", 2, 2.5, 1, 2, "leaf")),
        "balance": (("charm_base", 2, 0, .5, 2, "gold"), ("charm_post", .5, .5, 2, .5, "gold"), ("charm_beam", 4.5, 2.5, .5, .5, "gold")),
    }.get(theme.split("_")[0], (("charm_cube", 3, 0, 2.5, 3, "slime" if theme == "gold" else "bone"),))
    out = [Part(name, name.split("_")[0], (-w / 2, y + up, -d / 2), (w, h, d), 45 if name[-2:] in ("lf", "rf") else 0,
                art=dict(key=key)) for name, w, up, h, d, key in boxes]
    if theme.startswith("balance"):                     # the same weight on both arms, ivory on the wearer's right
        out += [Part(f"charm_{key}", "charm", (x - .75, y + 1, -.75), (1.5, 1.5, 1.5), art=dict(key=key)) for key, x in (("ivory", -1.75), ("onyx", 1.75))]
    return out


def crown_parts(theme):
    out = []
    for name, kind, y, h, r in (("foot", "edge", 0, .5, 5.25), ("band", "band", .5, 1.5, 5), ("rim", "edge", 2, .5, 5.25)):
        t = r - 4
        for side, pos, size in (("front", (-r, y, -r), (2 * r, h, t)), ("back", (-r, y, r - t), (2 * r, h, t)),
                                ("left", (r - t, y, -r + t), (t, h, 2 * r - 2 * t)), ("right", (-r, y, -r + t), (t, h, 2 * r - 2 * t))):
            out.append(Part(f"{name}_{side}", kind, pos, size, art=dict(side=side)))
    out += _point("front", FRONT, 0, -4.5) + _point("back", SIDE, 0, 4.5)
    out += _point("left", SIDE, 4.5, 0, turned=True) + _point("right", SIDE, -4.5, 0, turned=True)
    for name, sx, sz in (("lf", 1, -1), ("rf", -1, -1), ("lb", 1, 1), ("rb", -1, 1)):
        out += _point(name, CORNER, 4.25 * sx, 4.25 * sz, yaw=45 * sx * sz)
    out.append(Part("setting", "setting", (-1.25, 0, -5.5), (2.5, 2.5, .5)))
    out.append(Part("stone", "stone", (-.75, .5, -5.75), (1.5, 1.5, .5)))
    out.append(Part("cushion_low", "cushion", (-4, 1.5, -4), (8, 1.5, 8)))
    out.append(Part("cushion_high", "cushion", (-3, 3, -3), (6, 1.25, 6)))
    return out + _charm(theme)


# ------------------------------------------------------------------------------------------------------- paint
OPPOSITE = {"front": "back", "back": "front", "left": "right", "right": "left"}


def material(theme, key):
    t = THEMES[theme]
    if key in OWN:
        return OWN[key]
    if key == "gem":
        return GEMS[t["gem"]]
    return t.get(key) or t["fine"]


class _Face:
    """One face under the brush: col, row = texels from the viewer's left and from the top; hx, hy, hz = where they lie
    on the crown."""

    def __init__(self, p, face, theme):
        w, h, d = p.size
        across, down = {"front": (w, h), "back": (w, h), "left": (d, h), "right": (d, h)}.get(face, (w, d))
        self.p, self.face, self.theme = p, face, theme
        self.nx, self.ny = round(across * D), round(down * D)
        self.row, self.col = np.indices((self.ny, self.nx))
        x, y = (self.col + .5) / D, (self.row + .5) / D
        x0, y0, z0 = p.pos
        self.hx, self.hz = {"front": (x0 + x, z0 + 0 * x), "back": (x0 + w - x, z0 + d + 0 * x), "left": (x0 + w + 0 * x, z0 + d - x),
                            "right": (x0 + 0 * x, z0 + x)}.get(face, (x0 + x, z0 + y))
        self.hy = y0 + (h if face == "up" else 0 if face == "down" else h - y) + 0 * x
        # where the texel lies in the colour run of its crown: up the points, along the sides of band and mouldings
        if p.kind == "blade":                           # even steps of two texels
            self.run = np.clip((h * D - 1 - self.row) // 2 / max(1, (round(h * D) - 1) // 2), 0, 1) if face not in ("up", "down") else np.ones(self.row.shape)
        elif p.kind == "band":                          # two fields a side, the change lies hidden under a stone
            self.run = np.where(np.minimum(abs(self.hx), abs(self.hz)) < 3, .5, .375)
        else:
            self.run = np.full(self.row.shape, .5)
        self.rgb = np.zeros((self.ny, self.nx, 3))

    def _colour(self, name, key, tone):
        stops = RUNS[name].get("fine" if key == "lip" else key)
        if not stops:
            stops = [material(name, key)] * 3
        ramps = np.array([[r[round(i * (len(r) - 1) / 7)] for i in range(8)] for r in stops], float)
        v = np.clip(self.run + (.25 if key == "lip" else 0), 0, 1) * 2
        low = np.minimum(v.astype(int), 1)
        part = (v - low)[..., None]
        return ramps[low, tone] * (1 - part) + ramps[low + 1, tone] * part

    def lay(self, key, tone, mask=True):
        tone = np.broadcast_to(np.asarray(tone).astype(int), self.col.shape)
        colour = self._colour(self.theme, key, tone)
        if self.theme == "balance":                     # ivory on the wearer's right, onyx on the left, cut clean through
            left = (self.p.pivot[0] if self.p.yaw else self.hx) > 0
            colour = np.where(np.broadcast_to(left, self.col.shape)[..., None], self._colour("balance_dark", key, tone), colour)
        self.rgb = np.where(np.broadcast_to(mask, self.col.shape)[..., None], colour, self.rgb)

    def inlay(self, key, col, row, w, h):
        """The motif: a square cut stone, w by h texels, lit on top and left, shaded opposite. col, row = its first
        texel, may lie outside the face."""
        c, r = self.col - col, self.row - row
        inside = (c >= 0) & (c < w) & (r >= 0) & (r < h)
        tone = np.where((c == w - 1) | (r == h - 1), 2, 4)
        tone = np.where((c == 0) | (r == 0), 6, tone)
        self.lay(key, np.where(c + r == 0, 7, tone), inside)


def _paint_edge(f):
    if f.face == OPPOSITE[f.p.art["side"]]:
        return f.lay("rim", 2)
    if f.face == "up":
        return f.lay("rim", 5)
    f.lay("rim", np.where(f.row == 0, 6, 3) if f.p.name.startswith("rim") else np.where(f.row == 0, 5, 2))


def _paint_band(f):
    side = f.p.art["side"]
    if f.face in (OPPOSITE[side], "up"):
        return f.lay("fine", 2)
    f.lay("fine", np.choose(f.row, (2, 4, 4, 3, 3, 2)))  # shadow under the rim, then the light falls off downwards
    # texels from the middle of the crown's side, whichever box this face belongs to
    along = np.round((f.hx if f.face in ("front", "back") else f.hz) * D - .5).astype(int)
    if f.face in ("front", "left"):
        along = along if f.face == "front" else -1 - along
    else:
        along = -1 - along if f.face == "back" else along
    first = along[0, 0]
    for c in (-14, -2, 10):
        if f.face != "front" or c != -2:                # there the stone sits
            f.lay("fine", 2, (abs(along - c - 1.5) < 3) & (f.row > 0) & (f.row < 5))      # its dark seat
            f.inlay("inlay", c - first, 1, 4, 4)


def _paint_blade(f):
    p, broad = f.p, ("left", "right") if f.p.art["turned"] else ("front", "back")
    if f.face == "up":
        return f.lay("lip", 5)
    last = f.nx - 1
    if f.face not in broad:
        return f.lay("lip", np.where(f.col == 0, 5, np.where(f.col == last, 2, 3)))
    f.lay("fine", 4)
    f.lay("lip", 6, f.col == 0)
    f.lay("fine", 2, f.col == last)
    f.lay("lip", 6, f.row == 0)                         # a bright collar carries the crystal
    if f.p.name == "blade_front":                       # the tall point carries one more stone
        f.inlay("drop", 2, 4, 4, 4)


def _paint_stone(f):
    """Crystals too. Lit edge on top and on the left, a shaded one on the right, the light falling in at a slant."""
    if f.face == "up":
        return f.lay("gem", 6)
    slant = f.col + f.row < (f.nx + f.ny) / 2 - 1
    f.lay("gem", np.where(slant, 4, 3))
    f.lay("gem", 2, (f.col == f.nx - 1) | ((f.row == f.ny - 1) & (f.p.kind == "stone")))
    f.lay("gem", 6, (f.col == 0) | (f.row == 0))
    if f.p.kind == "stone" and f.face == "front":
        f.lay("gem", 7, (f.row + f.col < 4) & (f.row > 0) & (f.col > 0))


def _paint_setting(f):
    if f.face != "front":
        return f.lay("rim", 5 if f.face == "up" else 3)
    f.lay("rim", np.where((f.col == f.nx - 1) | (f.row == f.ny - 1), 3, 4))
    f.lay("rim", 6, (f.col == 0) | (f.row == 0))
    f.lay("rim", 1, (abs(f.col - 4.5) < 4) & (abs(f.row - 4.5) < 4))


def _paint_cushion(f):
    """Plain cloth: lit edge at the back and on the left, shaded opposite, on top two seams that meet under the button."""
    if f.face != "up":
        return f.lay("velvet", np.where(f.row == 0, 5, np.where(f.row < f.ny - 1, 4, 3)))
    f.lay("velvet", 3)                                  # the game lights the top fully, so the cloth stays deep
    if f.p.name == "cushion_high":
        f.lay("velvet", 2, (abs(f.hx) < .25) | (abs(f.hz) < .25))
    f.lay("velvet", 2, (f.col == f.nx - 1) | (f.row == f.ny - 1))
    f.lay("velvet", 4, (f.col == 0) | (f.row == 0))


EYE = ("..........", "...2222...", ".22344322.", "2234004322", "2345005432", "2345005432", "2234004322", ".22344322.", "...2222...", "..........")
SLIME = ("............", "............", "..00....00..", "..07....07..", "..00....00..", "............", ".....00.....", "............",
         "............", "............")
SKULL = ("............", "............", "............", ".000....000.", ".0r0....0r0.", ".000.00.000.", ".....00.....", "............",
         "..07077070..", "............")


def _draw(f, art, key, extra=None):
    """Pixel picture: digits are tones of key, letters colours of their own (extra)."""
    for row, line in enumerate(art):
        for col, c in enumerate(line):
            if c != ".":
                k, tone = (extra or {}).get(c) or (key, int(c))
                f.lay(k, tone, (f.row == row) & (f.col == col))


def _paint_charm(f):
    """Bevelled like the stones: lit edge on top and on the left, a dark one opposite; then the picture."""
    key, name = f.p.art["key"], f.p.name
    f.lay(key, 5 if f.face == "up" and key != "obsidian" else 4)
    f.lay(key, 2, (f.col == f.nx - 1) | (f.row == f.ny - 1))
    f.lay(key, 6, (f.col == 0) | (f.row == 0))
    if name == "core_eye":
        _draw(f, EYE, "eye", {"0": ("obsidian", 0)})
    elif name == "charm_cube" and f.face == "front":
        _draw(f, SLIME if key == "slime" else SKULL, key, {"r": ("ruby", 4)})
    elif key == "leaf":                                 # calm leaves, a shaded clump here and there, two golden fruits
        c, r = f.col // 2, f.row // 2
        f.lay(key, 3, ((c + 2 * r) % 5 == 3) & (f.row > 0) & (f.col > 0))
        if name == "charm_crown":
            f.lay("gold", 5, ((c == 1) & (r == 1)) | ((c == 5) & (r == (4 if f.face == "up" else 2))))


PAINTERS = {"cushion": _paint_cushion, "charm": _paint_charm, "core": _paint_charm, "edge": _paint_edge, "band": _paint_band, "blade": _paint_blade, "crystal": _paint_stone, "stone": _paint_stone,
            "setting": _paint_setting}


def paint(p, face, theme):
    """RGB texels [row, column] of one face at D per unit. face as seen by the wearer: front, back, left, right, up, down."""
    f = _Face(p, face, theme)
    if face == "down":
        f.lay("fine" if p.kind in ("band", "blade") else "gem" if p.kind in ("crystal", "stone") else "velvet" if p.kind == "cushion" else p.art["key"] if "key" in p.art else "rim", 1)
    else:
        PAINTERS[p.kind](f)
    return np.clip(np.rint(f.rgb), 0, 255).astype(np.uint8)
