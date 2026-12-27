"""Shape and paint of every UMR crown: worn crowns, crown items and the crown on the King Slime are the same piece.

crown_parts() is the one shape, paint() the one goldsmith's hand; THEMES only says which metals and stones go in.

  shape    a band between two polished mouldings, eight blades that taper in fine steps to a crystal (those on the corners
           stand across the corner), low bows with a pearl between them, one cut stone in a setting with four claws
  paint    eight texels per unit. Light comes from the top left and every tone belongs to a shape: no noise, no
           pattern without a reason. One motif, the cut lozenge, on the band and on the blades, with calm metal around
"""
from __future__ import annotations

import itertools
import math
import zlib
from dataclasses import dataclass, field

D = 8  # texels per model unit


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


def _mix(r, k):
    """Tone k (0..7) of a ramp in quarter steps, so polished metal rolls from light to shadow without hard stripes.
    Stones have fewer tones; k runs over the whole ramp all the same."""
    k = max(0.0, min(7.0, round(k * 4) / 4)) * (len(r) - 1) / 7
    a, b = r[int(k)], r[min(len(r) - 1, int(k) + 1)]
    return tuple(round(x + (y - x) * (k - int(k))) for x, y in zip(a, b))


# fine = the crown itself, rim = mouldings, setting and bows, inlay = lozenges of the band, drop = lozenges of the
# blades (each default: the metal of the crown), gem = the stone and the splinters on the blades, glow = parts that shine in the dark
THEMES = {
    "gold": dict(fine=FINE["gold"], drop=GEMS["ruby"], gem="ruby"),
    "netherite": dict(fine=FINE["netherite"], drop=GEMS["ruby"], gem="ruby"),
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
CRYSTAL = ((.5, .25), (.75, .5), (.5, .5), (.25, .5))  # a cut splinter, set on every blade


def _steps(foot, top, height, bow=.0):
    """A blade as (width, height) steps, foot first: every step one texel narrower on each side. The foot flares, so
    the lowest steps are flat and the upper ones long. On top the splinter."""
    n = round((foot - top) * 4) + 1
    weight = [1 + bow * i for i in range(n)]
    ends = [round(sum(weight[:i + 1]) / sum(weight) * height * D) for i in range(n)]
    return [(foot - .25 * i, (e - (ends[i - 1] if i else 0)) / D) for i, e in enumerate(ends)] + list(CRYSTAL)


FRONT, SIDE, CORNER = _steps(3, .75, 3.25, .3), _steps(2.75, .75, 2.25, .3), _steps(2.25, .75, 1.625, .3)


def _blade(name, steps, x, z, turned=False, yaw=0):
    """turned = the broad side looks along x. Every step is a little thinner than the one below."""
    out, y, blade = [], 0.0, steps[:-len(CRYSTAL)]
    art = dict(steps=blade)
    for i, (w, h) in enumerate(steps):
        crystal = i >= len(blade)
        d = w if crystal else 1 - .125 * (i // 3)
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


def _lozenge(x, y, a, b):
    """Tone of a cut lozenge with half axes a, b at (x, y) from its middle (y down); 0 = the groove round it, None = outside."""
    r = abs(x) / a + abs(y) / b
    if r > 1:
        return 0.0 if r <= 1 + 1.1 / min(a, b) else None
    if r < .3:
        return 6.5 if x + y < 0 else 4.5                # the little table
    return (5.75 if y < 0 else 3.75) if x < 0 else (4.5 if y < 0 else 2.25)


def _ball(i, j, w, h):
    x, y = (i + .5) / w * 2 - 1, (j + .5) / h * 2 - 1
    if abs(x + .35) < .3 and abs(y + .35) < .3:
        return 7.0
    return 4.5 - 1.6 * (x * .6 + y) - .8 * max(0, x * x + y * y - 1)


def _cloud(x, y, z):
    """Soft patches in polished metal, -1..1: value noise about one unit wide, drawn out sideways."""
    def corner(*c):
        return zlib.crc32(repr(c).encode()) / 0x7fffffff - 1

    cell, part = zip(*((math.floor(v), v % 1) for v in (x / 1.5 + 40, y / .8 + 40, z / 1.5 + 40)))
    ease = [f * f * (3 - 2 * f) for f in part]
    return sum(corner(*(c + b for c, b in zip(cell, bits))) * math.prod(e if b else 1 - e for e, b in zip(ease, bits))
               for bits in itertools.product((0, 1), repeat=3))


def _tone(p, face, i, j, w, h):
    """(tone, material key) of one texel; i from the viewer's left, j from the top of the face."""
    k = p.kind
    if face == "down":
        return 1.0, "fine" if k in ("band", "blade") else "gem" if k in ("splinter", "stone") else "rim"
    if k == "edge":                                     # polished round moulding, one long soft highlight per side
        if face == "up":
            return (5.5 if min(i, j) == 0 else 4.5), "rim"
        if face == OPPOSITE[p.art["side"]]:
            return 2.5 - j * .25, "rim"
        shine = max(0.0, 1 - abs((i + .5) / w - .3) / .16) if w > 16 else 0.0
        return (5.75, 5.0, 3.75, 2.25)[min(3, j)] + shine, "rim"
    if k == "band":
        if face == OPPOSITE[p.art["side"]] or face == "up":
            return 2.0, "fine"
        x = i + .5 - w / 2
        front = p.art["side"] == "front"
        if w <= D:                                      # end of the front or back piece, the last eighth of a side
            x = 36 + x
        # the setting covers the middle of the front, so its lozenges move out a little
        big, small = ((25.5,), (14.5, 36.5)) if front else ((0, 24), (12, 36))
        for cx, a, b, key in [(c, 9, 5, "inlay") for c in big] + [(c, 2, 2, "rim") for c in small]:
            mark = _lozenge(abs(x) - cx if x > 0 else cx - abs(x), j + .5 - 6, a, b)
            if mark is not None:
                return (mark, key) if mark else (.75, "fine")
        if j in (1, 10):                                # a fine wire along both edges
            return (5.5 if j == 1 else 4.5), "rim"
        shine = max(0.0, 1 - abs((i + .5) / w - .3) / .16) if w > 16 else 0.0
        return (.75 if j in (0, 2) else 4.0 if j == 11 else 2.25 + (j - 3) * .125 + .75 * shine), "fine"
    if k == "blade":
        broad = face in (("left", "right") if p.art["turned"] else ("front", "back"))
        if face == "up":
            return (5.5 if min(i, j) == 0 else 4.0), "fine"
        if not broad:
            edge = 1.25 if i == 0 else -.75 if i == w - 1 else 0    # a narrow bevel along both edges
            return (4.0 if face in ("front", "right") else 3.0) + edge, "fine"
        steps = p.art["steps"]
        total = sum(s[1] for s in steps) * D
        y = p.art["y"] * D + h - j - .5                 # texels above the foot of the blade
        x = i + .5 - w / 2
        foot, half = 0.0, steps[-1][0] * D / 2
        for n, (sw, sh) in enumerate(steps):            # the smooth outline the steps stand for
            if y <= foot + sh * D:
                nxt = steps[n + 1][0] if n + 1 < len(steps) else .5
                half = (sw + (nxt - sw) * (y - foot) / (sh * D)) * D / 2
                break
            foot += sh * D
        inside = half - abs(x)
        if inside < -.25:
            return (3.0 if x < 0 else 1.5), "fine"      # shoulder of the step, lies back
        a = steps[0][0] * 1.45
        mark = _lozenge(x, total * .36 - y, a, a * 1.75)
        if mark is not None:
            glass = 1.5 * (y / total - .3)              # cut glass, light gathers towards its upper point
            return (min(7, mark + glass), "drop") if mark else (1.0, "fine")
        if inside < 1:                                  # polished rim, a groove beside it, then the plate
            return (6.25 if x < 0 else 5.0), "lip"
        if inside < 2 and half > 3:
            return 1.25, "fine"
        if half <= 3 and abs(x) < .6:
            return 5.5, "fine"
        return (4.25 if x < 0 else 2.75) + 1.0 * y / total, "fine"
    if k == "splinter":                                 # two facets per side, light gathers in the point
        up = (p.art["y"] - sum(s[1] for s in p.art["steps"]) + (h - j - .5) / D) / sum(c[1] for c in CRYSTAL) if face != "up" else .8
        facet = 1.25 if i < w / 2 else -.75
        ridge = 1.25 if abs(i + .5 - w / 2) < 1 and w > 4 and i < w / 2 else 0
        return 3.0 + facet + ridge + 3.0 * up, "gem"
    if k in ("bow", "pearl"):
        return (5.5 if face == "up" else _ball(i, j, w, h) if k == "pearl" else (5.0, 3.0)[min(1, j)]), "rim"
    if k == "setting":
        if face != "front":
            return (5.5 if face == "up" else 3.5), "rim"
        near = min(i, j, w - 1 - i, h - 1 - j)
        lit = min(i, j) <= min(w - 1 - i, h - 1 - j)
        return ((6.5 if lit else 3.0) if near == 0 else (5.0 if lit else 4.0) if near == 1 else .5), "rim"
    if k == "stone":
        if face != "front":
            return {"up": 4.75, "left": 2.0, "right": 3.5}.get(face, 1.5), "gem"
        left, top, right, bottom = i, j, w - 1 - i, h - 1 - j
        near = min(left, top, right, bottom)
        x, y = (i + .5) / w, (j + .5) / h
        if p.art.get("table"):
            if near == 0:
                return (5.5 if near == top else 4.75 if near == left else 2.0 if near == bottom else 2.5), "gem"
            if (i, j) in ((2, 2), (3, 2), (2, 3)):
                return 7.0, "gem"
            s = x + y
            return (4.0 if .55 < s < .8 else 2.5 if s < 1.15 else 3.25 if s < 1.45 else 4.25), "gem"
        tone = 4.75 if near == top else 3.75 if near == left else .5 if near == bottom else 1.5
        return tone + (.75 if near == 0 and tone > 3 else 0), "gem"
    raise ValueError(k)


def material(theme, key):
    t = THEMES[theme]
    if key == "gem":
        return GEMS[t["gem"]]
    return t.get(key) or t["fine"]


def _run(theme, key, v, tone):
    """One texel of a colour run; v = 0 at its deep end, 1 at its bright end, in sixteen steps like hand-set pixels."""
    stops = RUNS[theme].get(key)
    if not stops:
        return _mix(material(theme, key), tone)
    v = round(max(0.0, min(1.0, v)) * 16) / 8
    a, b = _mix(stops[min(1, int(v))], tone), _mix(stops[min(2, int(v) + 1)], tone)
    k = v - min(1, int(v))
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def _at(p, face, i, j):
    """Head position (x, z) of a texel, on the surface of the face it belongs to."""
    (x, _, z), (w, _, d) = p.pos, p.size
    u = (i + .5) / D
    return {"front": (x + u, z), "back": (x + w - u, z + d), "left": (x + w, z + d - u), "right": (x, z + u)}.get(
        face, (x + u, z + (j + .5) / D))


def _place(p, face, i, j):
    """Where the texel lies in the colour run of its crown."""
    if p.kind == "blade":
        y = p.art["y"] + p.size[1] - ((j + .5) / D if face not in ("up", "down") else 0)
        return (y / sum(s[1] for s in p.art["steps"])) ** 1.25
    along = 1 - min(map(abs, _at(p, face, i, j))) / 5   # 0 at the corners, 1 in the middle of a side
    return along * (.5 if p.kind == "band" else .85)


def paint(p, face, theme):
    """Texels {(i, j): rgb} of one face at D per unit. face as seen by the wearer: front, back, left, right, up, down.
    Balance is ivory on the wearer's right and onyx on the left, cut clean through the middle."""
    w, h, d = p.size
    fw, fh = {"front": (w, h), "back": (w, h), "left": (d, h), "right": (d, h)}.get(face, (w, d))
    fw, fh = round(fw * D), round(fh * D)
    out = {}
    for j in range(fh):
        for i in range(fw):
            tone, key = _tone(p, face, i, j, fw, fh)
            name = theme
            if theme == "balance":
                if (p.pivot[0] if p.yaw else _at(p, face, i, j)[0]) > 0:
                    name = "balance_dark"
            if key == "fine" and THEMES[name].get("wood") and face != "down" and (i + (j // 6) * 3) % 7 in (2, 3) and tone > 1:
                tone -= .5                              # long fibres in the bare wood
            elif key == "fine" and p.kind in ("band", "blade") and 2 <= tone <= 5.25 and face not in ("up", "down"):
                x, z = _at(p, face, i, j)
                tone += round(_cloud(x, p.pos[1] + h - (j + .5) / D, z) * 2.6) / 2   # hammered by hand, polished after
            v = _place(p, face, i, j)
            out[i, j] = _run(name, "fine", v + .4, tone) if key == "lip" else _run(name, key, v, tone)
    return out
