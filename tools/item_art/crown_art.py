"""Shared goldsmith look of every UMR crown: the King Slime's own crown, the crown items and the worn crowns.

One face painter for all of them, so the crown on the boss, in the inventory and on the player's head is the same
piece of jewellery. All art is drawn per face in whole texels, light from the top left, no noise:

  metal    polished plate: lit rim, bright upper half, dark mirror line, warm bounce light, one diagonal sheen
  enamel   coloured glass panel in the band with a gold vine
  gem      cushion cut: four facets around a table, light leaving the stone at the bottom right, one spark
  pearl    cream ball with a rose shadow
  velvet   quilted cloth with gold stitches
"""
from __future__ import annotations


def ramp(*cols):
    return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in cols]


# dark -> light, the hue wanders (brown red -> amber -> lemon -> cream), which is what makes gold look like gold
GOLD = ramp("4a1f0a", "7d3b0b", "b0660e", "d8921a", "f0b92e", "fbdc55", "fff296", "fffde0")
NETHERITE = ramp("120d12", "1f181d", "2f272c", "42383d", "57494b", "74625f", "9c8579", "d6bfa4")
SILVER = ramp("4a5478", "6f7fa6", "98a9c9", "bccae0", "d8e2ef", "ecf2f8", "f9fcff", "ffffff")
OBSIDIAN = ramp("07040f", "120a20", "1f1236", "31204f", "48326e", "664a96", "9470c8", "d3b4f6")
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
PEARL = ramp("8a6a78", "c2a0a6", "e8d2cc", "fbf0e4", "ffffff")
VELVET = {
    "crimson": ramp("2c0416", "4e0a22", "771230", "a01e3c", "c8384c"),
    "wine": ramp("1c0414", "340820", "50102c", "6e1a38", "8e2c48"),
    "violet": ramp("160628", "2c0e4a", "47186e", "652a94", "8644b8"),
    "sky": ramp("081e48", "103674", "1c56a4", "347cc8", "60a8e6"),
    "forest": ramp("061e14", "0c3620", "17542c", "2a7438", "4a984a"),
}
ENAMEL = {
    "royal": ramp("0c0e44", "161c70", "22309c", "3650c6"),
    "ember": ramp("24060a", "48100e", "761f12", "a83a18"),
    "night": ramp("0c0320", "1d083e", "33105e", "521c86"),
    "sky": ramp("0e3a70", "1c5fa0", "3488cc", "62b2ea"),
    "moss": ramp("0a2410", "143e18", "235e22", "3a822e"),
}


def _at(r, k):
    return r[max(0, min(len(r) - 1, int(k)))]


def metal(face, w, h, r=GOLD, deep=False, phase=0):
    """Polished plate. deep = recessed inner wall, one step darker."""
    out = {}
    for j in range(h):
        for i in range(w):
            if face == "down":
                k = 1
            elif face == "up":
                k = 5
                if j == 0 or i == 0:
                    k = 7
                elif j == h - 1 or i == w - 1:
                    k = 4
                elif (i + j + phase) % 13 in (4, 5):
                    k = 6
            else:
                f = (j + 0.5) / h
                k = 5 if f < 0.30 else 4 if f < 0.50 else 3 if f < 0.66 else 2 if f < 0.76 else 4
                if h <= 4:
                    k = (6, 4, 3, 2)[min(3, j * 4 // h)]
                else:
                    if j == 0:
                        k = 7
                    elif j == h - 1:
                        k = 2
                if h > 2 and w > 6 and 0 < j < h - 1 and (i + j + phase) % 17 in (5, 6, 9):
                    k += 2 if (i + j + phase) % 17 != 9 else 1   # sheen: a broad and a thin stripe
                if w > 2:
                    k += 1 if i == 0 else -1 if i == w - 1 else 0
            out[i, j] = _at(r, k - (2 if deep else 0))
    return out


def rope(face, w, h, r=GOLD):
    """Twisted cord for rims: slanted strands."""
    if face in ("up", "down"):
        return metal(face, w, h, r)
    return {(i, j): _at(r, (6, 6, 5, 3)[(i + 2 * j) % 4] - (1 if j == h - 1 else 0)) for j in range(h) for i in range(w)}


def lip(face, w, h, r=GOLD, studs=None):
    """Heavy foot ring, with alternating coloured studs."""
    out = metal(face, w, h, r)
    if face in ("up", "down") or h < 4 or w < 8:
        return out
    studs = studs or []
    n = max(1, w // 8)
    for k in range(n):
        x = int((k + 0.5) * w / n) - 1
        for a in (-1, 2):                               # claws left and right, the stone between them
            out[x + a, 1] = out[x + a, 2] = _at(r, 6 if a < 0 else 2)
        if studs:
            g = studs[k % len(studs)]
            for (a, b), t in {(0, 0): 4, (1, 0): 3, (0, 1): 3, (1, 1): 2}.items():
                out[x + a, 1 + b] = _at(g, t)
    return out


def enamel(face, w, h, e, r=GOLD, top=0):
    """Band: glass panel with a soft light at the top, gold base line and small gold blossoms between the stones."""
    if face in ("up", "down") or w < 12:
        return metal(face, w, h, r)
    out = {}
    for j in range(h):
        for i in range(w):
            f = (j - top) / max(1, h - 1 - top)
            k = 3 if f < 0.15 else 2 if f < 0.5 else 1
            if (i + j) % 19 in (5, 6, 7):
                k += 1
            out[i, j] = _at(e, k) if j < h - 1 else _at(r, 3)
    mid = (top + h - 2) // 2
    for off in (-18, -8, 8, 18):
        x = w // 2 + off - (1 if off > 0 else 0)
        for a, b, k in ((0, -1, 6), (-1, 0, 6), (1, 0, 4), (0, 1, 3), (0, 0, 7), (0, -3, 5), (0, 3, 4)):
            if 0 <= x + a < w and 0 <= mid + b < h - 1:
                out[x + a, mid + b] = _at(r, k)
    return out


def gem(face, w, h, g):
    """Cushion cut. Side faces of the stone are plain dark facets."""
    out = {}
    if face == "down":
        return {(i, j): _at(g, 1) for j in range(h) for i in range(w)}
    if min(w, h) <= 2:
        return {(i, j): _at(g, 4 if i + j == 0 else 3 if j == 0 else 2) for j in range(h) for i in range(w)}
    b = 2 if min(w, h) >= 7 else 1
    for j in range(h):
        for i in range(w):
            l, t, rr, d = i, j, w - 1 - i, h - 1 - j
            m = min(l, t, rr, d)
            if m < b:                                   # the four facets around the table
                k = 4 if t == m else 3 if l == m else 1 if rr == m else 0
            else:                                       # table: dark top left, light leaves at the bottom right
                f = ((i - b) + (j - b)) / max(1, (w - 2 * b - 1) + (h - 2 * b - 1))
                k = 2 if f < 0.45 else 3 if f < 0.8 else 4
            out[i, j] = _at(g, k)
    out[b, b] = _at(g, 5)
    if min(w, h) >= 5:
        out[b + 1, b] = out[b, b + 1] = _at(g, 5 if w >= 8 else 4)
    if min(w, h) >= 8:
        out[b + 2, b] = _at(g, 4)
        out[w - b - 2, h - b - 2] = _at(g, 5)
    return out


def pearl(face, w, h):
    out = {}
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w - 0.36, (j + 0.5) / h - 0.34
            d = (x * x + y * y) ** 0.5
            k = 4 if d < 0.17 else 3 if d < 0.38 else 2 if d < 0.6 else 1
            if face == "down":
                k = 0 if d > 0.4 else 1
            elif face == "up":
                k = max(k, 3)
            out[i, j] = _at(PEARL, k)
    return out


def velvet(face, w, h, v, thread=GOLD):
    """Quilted cushion: soft diamonds, a gold stitch where the seams cross."""
    out = {}
    for j in range(h):
        for i in range(w):
            a, b = (i + j) % 8, (i - j) % 8
            if face == "down":
                k = 0
            else:
                k = 3 if (a in (2, 3, 4) and b in (2, 3, 4)) else 2
                if a == 0 or b == 0:
                    k = 1
                if a == 3 and b == 3:
                    k = 4
                if face != "up":
                    k = min(3, k) - (1 if j > h * 0.6 else 0) + (1 if j == 0 else 0)
            out[i, j] = _at(v, k)
            if a == 0 and b == 0 and face == "up":
                out[i, j] = _at(thread, 5)
    return out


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


def bezel(face, w, h, r=GOLD):
    """Setting behind a stone: bright claws at the corners, dark gap towards the gem."""
    out = metal(face, w, h, r)
    if face in ("up", "down") or min(w, h) < 5:
        return out
    for j in range(h):
        for i in range(w):
            m = min(i, j, w - 1 - i, h - 1 - j)
            if m == 0:
                out[i, j] = _at(r, 6 if j == 0 or i == 0 else 3)
            else:
                out[i, j] = _at(r, 0)
    for i, j in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        out[i, j] = _at(r, 7)
    return out


# ------------------------------------------------------------------------------------------------ the king's crown
THEMES = {
    "gold": dict(metal=GOLD, enamel=ENAMEL["royal"], velvet=VELVET["crimson"], front="slime", side="ruby", back="ruby",
                 flank=("sapphire", "amethyst"), heart="ruby", studs=("ruby", "emerald", "sapphire", "amethyst")),
    "netherite": dict(metal=NETHERITE, enamel=ENAMEL["ember"], velvet=VELVET["wine"], front="diamond", side="diamond",
                      back="diamond", flank=("topaz", "topaz"), heart="diamond", studs=("topaz", "diamond"),
                      cord=GOLD, ball=GOLD),
    "void": dict(metal=OBSIDIAN, enamel=ENAMEL["night"], velvet=VELVET["violet"], front="void", side="amethyst",
                 back="void", flank=("amethyst", "amethyst"), heart="void", tip="void", studs=("void",),
                 glow=("jewel", "tip", "heart", "orb")),
    "celestial": dict(metal=SILVER, enamel=ENAMEL["sky"], velvet=VELVET["sky"], front="diamond", side="sapphire",
                      back="sapphire", flank=("topaz", "topaz"), heart="topaz", tip="topaz", studs=("sapphire", "topaz"),
                      cord=GOLD, glow=("jewel", "tip", "orb")),
    "living": dict(metal=BARK, enamel=ENAMEL["moss"], velvet=VELVET["forest"], front="emerald", side="emerald",
                   back="emerald", flank=("ruby", "ruby"), heart="emerald", tip="slime", studs=("ruby", "slime"),
                   cord=LEAF, wood=True, glow=("jewel", "tip", "heart")),
    "balance": dict(metal=SILVER, enamel=ENAMEL["night"], velvet=VELVET["violet"], front="diamond", side="topaz",
                    back="diamond", flank=("amethyst", "emerald"), heart="diamond", tip="topaz",
                    studs=("amethyst", "topaz", "emerald"), cord=GOLD, glow=("jewel", "tip", "orb")),
}
THEMES["balance_dark"] = dict(THEMES["balance"], metal=OBSIDIAN, tip="void")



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


def king_face(name, kind, face, w, h, theme="gold"):
    """Texels {(i, j): rgb} of one crown face. face: up, down, front, back, left, right (seen from outside)."""
    t = THEMES[theme]
    r = t["metal"]
    trim = t.get("cord", r)                             # second metal: cord, settings, orb
    side = name.rsplit("_", 1)[-1]
    if side in ("front", "back", "left", "right") and face not in ("up", "down", side) and kind != "rope":
        opposite = {"front": "back", "back": "front", "left": "right", "right": "left"}[side]
        if kind in ("band", "lip") and face == opposite:
            return metal(face, w, h, r, deep=True)
    big = {"front": t["front"], "back": t["back"]}.get(side, t["side"])
    if kind == "lip":
        return lip(face, w, h, r, [GEMS[g] for g in t["studs"]])
    if kind == "band":
        return enamel(face, w, h, t["enamel"], trim, top=2)
    if kind == "rope":
        return rope(face, w, h, trim)
    if kind == "bezel":
        return bezel(face, w, h, trim)
    if kind == "jewel":
        return gem(face, w, h, GEMS[big])
    if kind == "stone_a":
        return gem(face, w, h, GEMS[t["flank"][0]])
    if kind == "stone_b":
        return gem(face, w, h, GEMS[t["flank"][1]])
    if kind == "heart":
        return gem(face, w, h, GEMS[t["heart"]])
    if kind == "tip":
        return gem(face, w, h, GEMS[t["tip"]])
    if kind == "gold":
        return metal(face, w, h, GOLD)
    if kind == "leaf":
        return metal(face, w, h, LEAF)
    if kind == "pearl" and "ball" in t:
        return metal(face, w, h, t["ball"])
    if kind == "pearl":
        return pearl(face, w, h)
    if kind == "velvet":
        return velvet(face, w, h, t["velvet"], trim)
    if kind == "orb" and "glow" in t:
        return gem(face, w, h, GEMS[t["tip"]])
    if kind == "orb":
        out = metal(face, w, h, trim)
        if face not in ("up", "down"):                  # coloured belt around the orb
            for i in range(w):
                for j, k in ((h // 2, 3), (h // 2 + 1, 1)):
                    out[i, j] = _at(GEMS[t["heart"]], k + (1 if i % 3 == 0 else 0))
        return out
    return bark(face, w, h, r) if t.get("wood") else metal(face, w, h, r)
