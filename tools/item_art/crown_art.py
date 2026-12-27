"""Shared goldsmith look of every UMR crown: the King Slime's own crown, the crown items and the worn crowns.

One face painter for all of them, so the crown on the boss, in the inventory and on the player's head is the same
piece of jewellery. It has to sit next to the mob textures, so it follows their rules: two texels per pixel (king_face
paints at half the density of the sheet), one metal in few tones, one colour of stone, no noise and no patterns:

  metal    solid cast plate like a vanilla metal block: lit upper and left edge, calm body, dark foot, one soft shine
  gem      square cut: light top, full colour, dark foot, one spark
  velvet   plain cloth, lit from above
"""
from __future__ import annotations


def ramp(*cols):
    return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in cols]


# dark -> light, the hue wanders (brown red -> amber -> lemon -> cream), which is what makes gold look like gold
GOLD = ramp("5e2c07", "8c4f0e", "b47411", "d99a1b", "eebb2e", "f9d549", "fdec78", "fffbd2")
NETHERITE = ramp("171417", "242023", "332d30", "423b3e", "51494c", "62595c", "7b7174", "a39a9b")
SILVER = ramp("4a5478", "6f7fa6", "98a9c9", "bccae0", "d8e2ef", "ecf2f8", "f9fcff", "ffffff")
OBSIDIAN = ramp("07040f", "120a20", "1f1236", "31204f", "48326e", "664a96", "9470c8", "d3b4f6")
AMETHYST = ramp("24103a", "3a1c5c", "532c80", "6f42a4", "8d5cc4", "ab7ee0", "c9a6f4", "eadcff")
BARK = ramp("1a0d08", "2e190d", "472a15", "633e20", "80562f", "9f7343", "c0955f", "e2c08a")

LEAF = ramp("08240c", "11400f", "1f6418", "378a24", "5cb234", "8cd650", "c4f286", "f0ffd0")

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
VELVET = {
    "crimson": ramp("2c0416", "4e0a22", "771230", "a01e3c", "c8384c"),
    "wine": ramp("1c0414", "340820", "50102c", "6e1a38", "8e2c48"),
    "violet": ramp("160628", "2c0e4a", "47186e", "652a94", "8644b8"),
    "sky": ramp("081e48", "103674", "1c56a4", "347cc8", "60a8e6"),
    "forest": ramp("061e14", "0c3620", "17542c", "2a7438", "4a984a"),
}

# Polished versions for forged(): deep warm shadows, a full body colour and few very light tones. The game darkens the
# sides of a block, so a gold that starts as lemon ends as mustard; this one stays gold.
FINE = {
    "gold": ramp("401804", "743608", "ac680e", "daa01c", "f5c432", "fedb5e", "fff0a2", "fffce6"),
    "netherite": ramp("0e0c10", "1a171c", "29252b", "3b363e", "524c56", "726b78", "a29cac", "e2deea"),
    "ivory": ramp("5a5470", "8a8398", "b8b0b6", "dad2cc", "eee8dd", "f8f4ea", "fefcf5", "ffffff"),
    "onyx": ramp("07050d", "100c1a", "1a1528", "282138", "3b3250", "594d74", "8e80ae", "d4c8ec"),
    "obsidian": ramp("06030e", "0f0820", "1c1038", "2e1a58", "46297e", "693fac", "a070e0", "e2c6ff"),
    "walnut": ramp("180a06", "2c140a", "472210", "663618", "854c24", "a46836", "c88e54", "efc88e"),
    "leaf": ramp("04200f", "093a18", "125824", "217c2e", "3da23c", "6cc650", "aae67c", "eaffc8"),
}


def _at(r, k):
    return r[max(0, min(len(r) - 1, int(k)))]


def _mix(r, k):
    """Tone k of a ramp in half steps, so polished metal rolls from light to shadow without hard stripes."""
    k = max(0.0, min(len(r) - 1.0, round(k * 2) / 2))
    a, b = r[int(k)], r[min(len(r) - 1, int(k) + 1)]
    return tuple(round(x + (y - x) * (k - int(k))) for x, y in zip(a, b))


def metal(face, w, h, r=GOLD, deep=False, phase=0):
    """Solid plate, shaded like a vanilla metal block. deep = inner wall, two steps darker."""
    out = {}
    for j in range(h):
        for i in range(w):
            if face == "down":
                k = 1
            elif face == "up":
                k = 6 if min(i, j) == 0 else 4 if i == w - 1 or j == h - 1 else 5
            elif h <= 2:
                k = 5 if j == 0 else 3
            else:
                k = 6 if j == 0 else 2 if j == h - 1 else 4 if j < (h + 1) * 0.55 else 3
                if w > 2 and 0 < j < h - 1:
                    k += 1 if i == 0 else -1 if i == w - 1 else 0
            if w >= 8 and face != "down" and 0 < j < h - 1 and (i + j + phase) % 11 in (3, 4):
                k += 1                                  # one soft diagonal shine
            out[i, j] = _at(r, k - (2 if deep else 0))
    return out


def _forge(name, part, face, w, h):
    """Goldsmith's work as tones {(i, j): 0..7} at full texel density, light from the top left.

    edge   mirror-polished round moulding, plain, with one long soft highlight
    band   sunk between the edges: a calm polished ground, a row of cut lozenges let into it
    point  ground to a ridge like a blade: lit flank, bright ridge, shaded flank; each step carries the cut on
    """
    side = name.rsplit("_", 1)[-1]
    out = {}
    if face == "down":
        return {(i, j): 1.0 for j in range(h) for i in range(w)}
    if face == "up":                                    # bevelled top: bright rim, calm middle
        return {(i, j): 6.0 if min(i, j) == 0 else 4.0 if i == w - 1 or j == h - 1 else 4.5 for j in range(h) for i in range(w)}
    inner = part != "point" and face == {"front": "back", "back": "front", "left": "right", "right": "left"}.get(side)
    for j in range(h):
        for i in range(w):
            x = i + 0.5 - w / 2
            shine = max(0.0, 1 - abs((i + 0.5) / w - 0.3) / 0.16) if w > 8 else 0.0    # one highlight per side
            if inner:
                k = 2.0 if j else 1.0
            elif part == "edge":
                k = 5.5 + 1.5 * shine if j == 0 else 3.5 + shine
            elif part == "band":
                k = (1.0, 2.0, 2.5, 2.5, 3.0, 4.0)[j] if h == 6 else 2.5
                if h == len(CHASING) and w >= 8:
                    mark = CHASING[j][(i - w // 2 + 4) % 8]
                    k = {"#": 6.5, "o": 5.0, "x": 3.5}.get(mark, k + 0.5 * shine)
            else:
                k = 5.5 if i == 0 else 2.5 if i == w - 1 else 4.5 if x < 0 else 3.0
                if x == -0.5:
                    k = 6.0 if w <= 4 else 7.0          # the ridge
                k += 0.5 if j == 0 else -1.0 if j >= h - 1 else 0.0
                if w > 4 or len(side) == 2 or (face in ("front", "back")) == (side in ("front", "back")):
                    top = {12: 8, 8: 4}.get(w, 2)       # the cut runs from this step's foot to the foot of the next one
                    if abs(x) > (top + (w - top) * (j + 1) / h) / 2:
                        k = 3.5 if x < 0 else 2.0
            if part != "point" and side == face == "front":
                d = abs(x)                              # painted setting: bright frame round the stone, then its shadow
                k = 7.0 if 4 < d < 5 and x < 0 else 5.5 if 4 < d < 5 else 1.0 if 5 < d < 6 else k
            out[i, j] = k
    return out


# the band, eight texels wide, a lozenge in the middle of every side: # lit, o body, x shade, . ground
CHASING = ("........",
           "...#o...",
           "..##ox..",
           "..#oxx..",
           "...ox...",
           "........")


def forged(name, part, face, w, h, r, rim=None, inlay=None):
    """rim = metal of the polished edges, inlay = what the lozenges of the band are made of (default: the same metal)."""
    out = {}
    for (i, j), k in _forge(name, part, face, w, h).items():
        c = r
        setting = part == "band" and name.endswith("front") and face == "front" and 4 < abs(i + 0.5 - w / 2) < 5
        if face != "down" and rim and (part == "edge" or setting):
            c = rim
        elif part == "band" and h == len(CHASING) and w >= 8 and face not in ("up", "down") and inlay:
            c = inlay if CHASING[j][(i - w // 2 + 4) % 8] != "." and k in (6.5, 5.0, 3.5) else r
        out[i, j] = _mix(c, k)
    return out


def gem(face, w, h, g):
    """Step-cut stone: four bevels lit from the top left around a table that glows towards its lower right."""
    out = {}
    e = 0 if min(w, h) < 4 else 1 if min(w, h) < 6 else 2 if min(w, h) < 12 else min(w, h) // 5
    for j in range(h):
        for i in range(w):
            left, top, right, foot = i, j, w - 1 - i, h - 1 - j
            near = min(left, top, right, foot)
            if face == "down":
                k = 1
            elif e == 0:
                k = 4 if i + j == 0 else 2
            elif near < e:                              # bevels meet in the corners like a cut stone
                k = 4 if near == top else 3 if near == left else 0 if near == foot else 1
            else:
                x, y = (i - e + 0.5) / (w - 2 * e), (j - e + 0.5) / (h - 2 * e)
                k = 2 if x + y < 1.25 else 3            # light that went through the stone and comes back
                if 0.45 < x + y < 0.8:
                    k = 4                               # sheen across the table
            out[i, j] = _at(g, k)
    if face != "down" and e:
        out[e, e] = _at(g, 5)
        if e > 1:
            out[e + 1, e] = out[e, e + 1] = _at(g, 5)
            out[w - 1 - e, h - 1 - e] = _at(g, 4)
    return out


def stone(face, w, h, g):
    """A single noble stone: slim bevels, a deep clear table, one spark at the top left and the light that went
    through the stone coming back at the lower right."""
    out = {}
    for j in range(h):
        for i in range(w):
            left, top, right, foot = i, j, w - 1 - i, h - 1 - j
            near = min(left, top, right, foot)
            x, y = (i + 0.5) / w, (j + 0.5) / h
            if face == "down":
                k = 0.5
            elif min(w, h) < 6:
                k = 3.5 if top == 0 else 2.5 if left == 0 else 1.0 if foot == 0 or right == 0 else 2.0
            elif near == 0:
                k = 3.5 if near == top else 3.0 if near == left else 0.5 if near == foot else 1.0
            else:
                k = 2.5 if x + y < 0.8 else 1.5 if x + y < 1.2 else 2.0 if x + y < 1.45 else 3.0
            out[i, j] = _mix(g, k)
    if face in ("front", "back") and min(w, h) >= 6:
        out[2, 2] = _mix(g, 5)
        out[3, 2] = out[2, 3] = _mix(g, 4)
    return out


def table(face, w, h, g):
    """The raised top of a big stone: clear colour, a sheen from the top left, light coming back at the lower right."""
    out = {}
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w, (j + 0.5) / h
            k = {"down": 1, "up": 4, "left": 3, "right": 2}.get(face, 2)
            if face in ("front", "back") or w > 4 and face in ("left", "right"):
                k = 5 if x + y < 0.42 else 4 if x + y < 0.85 else 2 if x + y < 1.45 else 3
            out[i, j] = _at(g, k)
    return out


def velvet(face, w, h, v):
    """Plain cloth: soft light on top, darker towards the seam."""
    return {(i, j): _at(v, 0 if face == "down" else (3 if min(i, j) > 0 and i < w - 1 and j < h - 1 else 2) if face == "up"
                        else 2 if j < h / 2 else 1) for j in range(h) for i in range(w)}


def bark(face, w, h, r=BARK):
    """Living wood: long fibres, lit from the left, a few knots of moss on top."""
    out = {}
    for j in range(h):
        for i in range(w):
            if face == "down":
                k = 1
            elif face == "up":
                k = 5 if (i + 2 * j) % 5 else 3
            else:
                k = (5, 4, 4, 2, 3, 5, 3)[(i + (j // 5) * 2) % 7]
                k += 1 if j == 0 else -1 if j == h - 1 else 0
                if w > 2:
                    k += 1 if i == 0 else -1 if i == w - 1 else 0
            out[i, j] = _at(r, k)
            if face not in ("down",) and w > 6 and h > 3 and (i + 3) % 11 < 3 and j < 1 + (i + 3) % 11 % 2 + (face == "up"):
                out[i, j] = _at(LEAF, 4 + (i + j) % 2)
    return out


PLAIN = {"plain_band": "band", "plain_edge": "edge", "plain_point": "point"}   # metal of the path crowns -> forged()


def grown(name, part, face, w, h, r, rim=None, inlay=None):
    """forged() in polished wood: the same work with a few long fibres in the bare wood."""
    out = forged(name, part, face, w, h, r, rim, inlay)
    for (i, j), k in _forge(name, part, face, w, h).items():
        if face != "down" and out[i, j] == _mix(r, k) and (i + (j // 5) * 2) % 5 == 3:
            out[i, j] = _mix(r, k - 0.5)
    return out


def bezel(face, w, h, r=GOLD):
    """Setting behind a stone: lit frame, dark gap towards the stone."""
    if face in ("up", "down") or min(w, h) < 4:
        return metal(face, w, h, r)
    return {(i, j): _at(r, 6 if j == 0 or i == 0 else 2 if j == h - 1 or i == w - 1 else 1) for j in range(h) for i in range(w)}


# ------------------------------------------------------------------------------------------------ the king's crown
# metal = the crown itself, cord = its rim, settings and balls (default: the same metal), gem = every stone
THEMES = {
    "gold": dict(metal=GOLD, fine=FINE["gold"], velvet=VELVET["crimson"], gem="ruby"),
    "netherite": dict(metal=NETHERITE, fine=FINE["netherite"], velvet=VELVET["wine"], gem="ruby"),
    "void": dict(metal=OBSIDIAN, fine=FINE["obsidian"], inlay=AMETHYST, velvet=VELVET["violet"], gem="void", tip="void", cord=AMETHYST, glow=("stone", "jewel", "table", "tip", "heart", "orb")),
    "celestial": dict(metal=GOLD, fine=FINE["gold"], inlay=FINE["ivory"], velvet=VELVET["sky"], gem="diamond", tip="topaz", cord=GOLD, glow=("stone", "jewel", "table", "tip", "orb")),
    "living": dict(metal=BARK, fine=FINE["walnut"], rim=FINE["gold"], inlay=FINE["leaf"], velvet=VELVET["forest"], gem="emerald", tip="slime", cord=LEAF, wood=True,
                   glow=("stone", "jewel", "table", "tip", "heart")),
    "balance": dict(metal=SILVER, fine=FINE["ivory"], rim=FINE["gold"], inlay=FINE["gold"], velvet=VELVET["violet"], gem="diamond", tip="topaz", cord=GOLD, glow=("stone", "jewel", "table", "tip", "orb")),
}
THEMES["balance_dark"] = dict(THEMES["balance"], metal=OBSIDIAN, fine=FINE["onyx"], tip="void")


def king_boxes(tall=True):
    """The crown as (name, kind, (x, y, z), (w, h, d)); y up from the foot ring, front -z, centred on x = z = 0."""
    b = []

    def ring(name, kind, y, h, r, t):
        for side, o, s in (("front", (-r, y, -r), (2 * r, h, t)), ("back", (-r, y, r - t), (2 * r, h, t)),
                           ("left", (r - t, y, -r + t), (t, h, 2 * r - 2 * t)), ("right", (-r, y, -r + t), (t, h, 2 * r - 2 * t))):
            b.append((f"{name}_{side}", kind, o, s))

    def around(name, kind, x, y, w, h, out, d):
        """The same piece on all four sides: x along the side, out = how far its outer face stands from the centre."""
        for side, o, s in (("front", (x - w / 2, y, -out), (w, h, d)), ("back", (-x - w / 2, y, out - d), (w, h, d)),
                           ("left", (out - d, y, x - w / 2), (d, h, w)), ("right", (-out, y, -x - w / 2), (d, h, w))):
            b.append((f"{name}_{side}", kind, o, s))

    ring("lip", "lip", 0, 1, 5.5, 1.5)
    ring("band", "band", 1, 3, 5, 1)
    ring("rim", "rope", 3.5, 0.5, 5.25, 1)
    around("bezel", "bezel", 0, 1, 3, 2.5, 5.25, 0.5)
    around("jewel", "jewel", 0, 1.25, 2.5, 2, 5.75, 0.75)
    around("jewel_table", "table", 0, 1.75, 1.5, 1, 6, 0.5)
    around("stone_a", "stone_a", -3.25, 1.5, 1.5, 1.5, 5.25, 0.5)
    around("stone_b", "stone_b", 3.25, 1.5, 1.5, 1.5, 5.25, 0.5)
    lift = 1 if tall else 0
    around("stem", "point", 0, 4, 2, 2 + lift, 5, 1)                    # lily: stem, two leaves, spike, gem heart
    around("leaves", "point", 0, 4.75 + lift, 4, 1, 5.25, 1.5)
    around("spike", "point", 0, 5.75 + lift, 1.5, 1.25, 5, 1)
    around("heart", "heart", 0, 4.5 + lift, 1.5, 1.5, 5.5, 0.75)
    around("tip", "point", 0, 7 + lift, 0.75, 0.75, 4.75, 0.5)
    for sx in (-1, 1):
        for sz in (-1, 1):
            n = f"{'l' if sx > 0 else 'r'}{'f' if sz < 0 else 'b'}"
            b.append((f"corner_{n}", "point", (4 if sx > 0 else -5, 4, 4 if sz > 0 else -5), (1, 1 + lift, 1)))
            b.append((f"pearl_{n}", "pearl", (3.75 if sx > 0 else -5.25, 5 + lift, 3.75 if sz > 0 else -5.25), (1.5, 1.5, 1.5)))
    b += [("cap", "velvet", (-4, 3, -4), (8, 2, 8)), ("cap_top", "velvet", (-3, 5, -3), (6, 1, 6)),
          ("arch_x", "point", (-4.25, 4, -0.5), (8.5, 1.5, 1)), ("arch_z", "point", (-0.5, 4, -4.25), (1, 1.5, 8.5)),
          ("arch_x_top", "point", (-3.25, 5.25, -0.5), (6.5, 1.25, 1)), ("arch_z_top", "point", (-0.5, 5.25, -3.25), (1, 1.25, 6.5)),
          ("orb", "orb", (-1, 6.25, -1), (2, 2, 2))]
    if tall:
        b += [("cross", "point", (-0.5, 8.25, -0.5), (1, 2.25, 1)), ("cross_arm", "point", (-1.5, 9, -0.5), (3, 0.75, 1))]
    return b


STONES = ("stone", "jewel", "table", "stone_a", "stone_b", "heart", "tip")


def king_face(name, kind, face, w, h, theme="gold"):
    """Texels {(i, j): rgb} of one face, w x h sheet texels; drawn at half that density like the mobs (two per pixel).
    Only the stones use every texel, their facets need it."""
    if kind in STONES or kind in PLAIN or kind in ("gold", "leaf") or kind == "orb" and "glow" in THEMES[theme]:
        return _king_face(name, kind, face, w, h, theme)
    lw, lh = max(1, (w + 1) // 2), max(1, (h + 1) // 2)
    art = _king_face(name, kind, face, lw, lh, theme)
    return {(i, j): art[min(lw - 1, i // 2), min(lh - 1, j // 2)] for j in range(h) for i in range(w)}


def _king_face(name, kind, face, w, h, theme):
    t = THEMES[theme]
    r = t["metal"]
    trim = t.get("cord", r)
    side = name.rsplit("_", 1)[-1]
    if kind in ("band", "lip"):
        opposite = {"front": "back", "back": "front", "left": "right", "right": "left"}[side]
        if face == opposite:
            return metal(face, w, h, r, deep=True)
    if kind in PLAIN:
        return (grown if t.get("wood") else forged)(name, PLAIN[kind], face, w, h, t["fine"], t.get("rim"), t.get("inlay"))
    if kind == "stone":
        return stone(face, w, h, GEMS[t["gem"]])
    if kind in ("jewel", "stone_a", "stone_b", "heart"):
        return gem(face, w, h, GEMS[t["gem"]])
    if kind == "table":
        return table(face, w, h, GEMS[t["gem"]])
    if kind == "tip" or kind == "orb" and "glow" in t:
        return gem(face, w, h, GEMS[t["tip"]])
    if kind == "bezel":
        return bezel(face, w, h, trim)
    if kind == "velvet":
        return velvet(face, w, h, t["velvet"])
    if kind == "gold":
        return forged(name, "point", face, w, h, FINE["gold"])
    if kind == "leaf":
        return forged(name, "point", face, w, h, FINE["leaf"])
    if kind in ("rope", "pearl", "orb"):
        return metal(face, w, h, trim)
    return bark(face, w, h, r) if t.get("wood") else metal(face, w, h, r)
