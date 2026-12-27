"""Rooted Husk: a desert nomad swallowed by an old tree spirit - half dead wanderer, half living tree.

Hitbox 1.10 x 2.15. Vanilla husk proportions (8 px head, shoulders at 24, hips at 12), drawn with plain box forms
on a half-pixel grid (mobs/_form.py, mobs/_folk.py) at two texels per pixel. Faces -Z, model left = +X.

Character:
- the nomad: a faded indigo turban of wound cloth with a brass brooch, a scarf round the neck whose point
  hangs on the chest, a wrap tail down the back; a sun-bleached robe (loose sleeves, front, back and side
  panels below an indigo sash with a knot and a hanging end); linen leg wraps and a sandal;
- the tree: root antlers as a crown out of the turban, a small sapling with a round crown between them,
  bark that creeps over one cheek and the whole left arm (moss on the shoulder), the left leg grown into a
  root foot with toes and a root dragging behind the heel;
- posture: root-bound and stiff, leaning onto the rooted left side, head cocked.
Weapon: his old stone axe in the right fist. At rest it hangs beside the leg; the attack is a two-handed
overhead chop with both fists on the haft; he dies felled like a tree.
"""
from __future__ import annotations

import math
from functools import cache

from surface import cell_spots, hash01, hexc as _c
from umr_mob import Bone, clip, kf

from mobs._ease import ease_points
from mobs._fk_gait import Rig, Sampler, plant_walk
from mobs._folk import Kinds, around, flip, folds, limb, pixels, plate, rag, rod, tag
from mobs._form import blob, egg, finish, light, loft


# ------------------------------------------------------------------------------------- rest pose
LEAN = 5.0                    # body rolls onto the rooted left side
REST_ROT = {
    "body": (4, 0, LEAN),     # hunched a little, leaning left
    "head": (3, 8, -7),       # cocked against the lean, looking a bit to its right
    "arm_left": (-50, 0, 0),  # the bark arm held out stiff (vanilla zombie arm), a little bent
    "forearm_left": (-14, 0, 0),
    "hand_left": (10, 0, 0),  # the heavy bark hand droops
    "arm_right": (-4, 0, 0),  # the axe arm hangs
    "forearm_right": (-8, 0, 0),
    "leg_left": (0, 0, -4),   # the rooted leg planted a little outwards
    "leg_right": (-2, 0, 2),
    "shin_right": (4, 0, 0),
    "wrap_tail": (-12, 0, 0),
    "wrap_tail_end": (6, 0, 0),
    "veil_drape": (-6, 0, 0),
    "sapling": (-6, 0, 7),
    "robe_front": (-2, 0, 0),
    "robe_back": (3, 0, 0),
    "robe_side_left": (0, 0, -7),
    "robe_side_right": (0, 0, 7),
    "sash_tail": (-6, 0, 0),
}
AXE_REST = (14, 0, 0)         # haft hanging down from the fist, head beside the shin, bit forward

KINDS = Kinds()
TURBAN = egg(31.2, 0, 4.9, 2.2, 4.9, 3.0, up=3.4)


def _bone(name, parent, pivot, rotation=None, cubes=()):
    return Bone(name, parent, pivot, rotation if rotation is not None else REST_ROT.get(name, (0, 0, 0)), list(cubes))


def _antlers() -> list[Bone]:
    """Root antlers: a bent beam, a side tine and a tip on each side."""
    out = []
    for side, n in ((1, "left"), (-1, "right")):
        parts = {
            "": tag("root", rod([(3, 32, 0), (3, 39.5, 0)], (1.15, 0.9))),
            "_tine": tag("root", [*rod([(3.4, 36.7, 0), (6.8, 36.9, 0)], (0.85, 0.6)), *rod([(6.4, 36.8, 0), (7, 38.8, 0)], (0.6, 0.5))]),
            "_tip": tag("root", [*rod([(3, 38.8, 0), (3, 42.5, 0)], (0.9, 0.5)), *rod([(3, 40, 0), (3.4, 41, -1.8)], (0.6, 0.5))]),
        }
        parts = {k: v if side > 0 else flip(v) for k, v in parts.items()}
        out += [
            _bone(f"antler_{n}", "head", (3 * side, 33, 0), (-8, 0, 16 * side), parts[""]),
            _bone(f"antler_{n}_tine", f"antler_{n}", (4 * side, 36.5, 0), (0, 0, -40 * side), parts["_tine"]),
            _bone(f"antler_{n}_tip", f"antler_{n}", (3 * side, 39, 0), (-12, 0, 26 * side), parts["_tip"])]
    return out


def _arms() -> list[Bone]:
    sleeve = tag("sleeve", loft(limb(0, [(17, 2.8), (20, 2.4), (22.5, 2.3), (24.3, 1.2)], 1.05), 17, 24, -3, 3, 6))
    return [
        _bone("arm_left", "body", (5, 22, 0), None, sleeve + tag("bark", loft(limb(0, [(15.5, 1.4), (17.5, 1.9), (20, 1.7)]), 15.5, 19, -2, 2, 6))),
        _bone("forearm_left", "arm_left", (6, 17.5, 0), None, tag("bark", [
            *loft(limb(0, [(13.5, 1.6), (15, 2.1), (16.5, 1.8), (18.5, 1.5)], 1.05), 13.5, 18.5, -2.5, 2.5, 6),
            *rod([(7.6, 15.4, 0), (8.8, 16.8, 0.6)], (0.7, 0.5))])),
        # a bark fist with root fingers
        _bone("hand_left", "forearm_left", (6, 13.5, 0), None, tag("bark", [
            *blob(6, 12.8, 0, 2.2, 1.7, 2.2, 2.8), *rod([(4.8, 12, -1.4), (4.6, 10.4, -1.9)], (0.7, 0.5)),
            *rod([(6.2, 12, -1.6), (6.3, 10, -2.1)], (0.7, 0.5)), *rod([(7.4, 12, -1.2), (7.8, 10.4, -1.7)], (0.65, 0.5)),
            *rod([(4.6, 12.6, 1), (4, 11, 1)], (0.6, 0.5))])),
        _bone("arm_right", "body", (-5, 22, 0), None, flip(sleeve)),
        _bone("forearm_right", "arm_right", (-6, 17.5, 0), None, tag("skin", loft(limb(0, [(13.5, 1.45), (15.5, 1.8), (18.5, 1.6)], 1.05), 13.5, 18.5, -2, 2, -6))),
        _bone("hand_right", "forearm_right", (-6, 13.5, 0), None, tag("skin", [
            *blob(-6, 12.5, 0, 1.9, 1.7, 2.0, 2.8), *blob(-4.4, 12.9, -1.3, 0.7, 1.1, 0.8, 2.2)])),
        _bone("shoulder_moss", "arm_left", (6, 24, 0), None, tag("moss", blob(6.2, 23.7, 0, 2.6, 1.3, 2.6, 2.3))),
    ]


def _blade(z: float, y: float) -> bool:
    """The stone axe head: a narrow neck at the haft that flares to a curved edge."""
    u = -z                                    # 0 at the haft, 6 at the edge
    return 0 < u < 6.2 - 0.10 * (y - 4) ** 2 and abs(y - 4) < 1.6 + 0.085 * u ** 2


@cache
def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        _bone("body", "root", (0, 12, 0), None, [
            *tag("tunic", loft(limb(0, [(11.5, 4.2), (14, 3.9), (18, 4.0), (22, 4.3), (24.3, 3.0)], 0.62, 3.1), 11.5, 24, -3, 3)),
            *tag("sash", loft(limb(0, [(12, 4.3), (13.4, 4.7), (14.8, 4.3)], 0.68, 3.0), 12, 15, -3.5, 3.5)),
            *tag("sash", blob(3, 13.4, -3.0, 1.4, 1.4, 1, 2.4))]),
        _bone("sash_tail", "body", (2.75, 12, -3.75), None, tag("sash_tail", plate(
            lambda x, y: abs(x - 3) < 0.9 + (12.5 - y) * 0.08 and y > 6.6 + 0.7 * (x - 2), 1.5, 5, 6.5, 13, -4.25, -3.25))),
        # the robe below the sash: front and back panels in two sections, two side panels
        _bone("robe_front", "body", (0, 12.5, -2.75), None, tag("robe", plate(lambda x, y: abs(x) < 3.9 + (12.5 - y) * 0.06, -4.5, 4.5, 8.5, 13, -3.25, -2.25))),
        _bone("robe_front_hem", "robe_front", (0, 9, -2.75), None, tag("robe_hem", plate(lambda x, y: abs(x) < 3.9 + (12.5 - y) * 0.06, -4.5, 4.5, 5, 9.5, -3.25, -2.25))),
        _bone("robe_back", "body", (0, 12.5, 2.75), None, tag("robe", plate(lambda x, y: abs(x) < 3.9 + (12.5 - y) * 0.06, -4.5, 4.5, 8.5, 13, 2.25, 3.25))),
        _bone("robe_back_hem", "robe_back", (0, 9, 2.75), None, tag("robe_hem", plate(lambda x, y: abs(x) < 3.9 + (12.5 - y) * 0.06, -4.5, 4.5, 4.5, 9.5, 2.25, 3.25))),
        _bone("robe_side_left", "body", (4.75, 12.5, 0), None, tag("robe_side", plate(lambda z, y: abs(z) < 2.6 + (12.5 - y) * 0.06, -3, 3, 5.5, 13, 3.75, 4.75, axis="x"))),
        _bone("robe_side_right", "body", (-4.75, 12.5, 0), None, tag("robe_side", plate(lambda z, y: abs(z) < 2.6 + (12.5 - y) * 0.06, -3, 3, 5.5, 13, -4.75, -3.75, axis="x"))),
        _bone("head", "body", (0, 24, 0), None, [
            *tag("head", loft(egg(28, 0, 4.1, 4.2, 4.1, 4.2), 24, 32, -4, 4)),
            *tag("turban", loft(lambda y, z: TURBAN(y + 0.06 * z, z) + 0.35 * math.sin(2.3 * (y + 0.06 * z)) * (30 < y < 33.5), 29, 35, -5.5, 5.5)),
            *tag("brooch", blob(0, 31.4, -5.1, 1.0, 1.1, 0.8, 2.0)),
            *tag("scarf", loft(limb(0, [(22, 4.4), (23.6, 5.0), (25.6, 4.6)], 1.0, 3.0), 22, 25.5, -5, 5)),
            *tag("turban_tail", blob(2.5, 30.8, 5, 1.8, 1.3, 1, 2.4))]),
        _bone("veil_drape", "head", (0, 23, -5), None, tag("scarf_point", plate(lambda x, y: abs(x) < (y - 18.6) * 0.8, -4, 4, 18.5, 23.5, -5.25, -4.25))),
        _bone("wrap_tail", "head", (2.5, 30, 5), None, tag("turban_tail", plate(lambda x, y: abs(x - 2.5) < 1.1 + (30 - y) * 0.06, 0.5, 4.5, 22.5, 31, 5, 6))),
        _bone("wrap_tail_end", "wrap_tail", (2.5, 23, 5.5), None, tag("turban_tail", plate(
            lambda x, y: abs(x - 2.5) < 1.6 and y > 18.6 + 0.9 * abs(x - 2.8), 0.5, 4.5, 18.5, 23.5, 5, 6))),
        # the sapling
        _bone("sapling", "head", (0, 34, 2), None, tag("stem", rod([(0, 33, 2), (0, 37.5, 2)], (0.75, 0.5)))),
        _bone("sapling_leaves", "sapling", (0, 37, 2), None, tag("leaves", [
            *blob(0, 38.6, 2, 3.0, 2.4, 3.0, 2.2), *blob(1.8, 37.6, 0.6, 1.7, 1.4, 1.7, 2.1), *blob(-1.6, 40, 2.8, 1.6, 1.4, 1.6, 2.1)])),
        *_arms(),
        _bone("axe", "hand_right", (-6, 12.5, 0), AXE_REST, [
            *tag("haft", rod([(-6, 0.5, 0), (-6, 16.5, 0)], (0.5, 0.5))),
            *tag("axe_head", plate(_blade, -6.5, 0.5, 0, 8.5, -6.5, -5.5, axis="x")),
            *tag("axe_head", loft(egg(4, -0.6, 1.0, 1.8, 2.2, 3.0), 2, 6, -3, 2, -6)),
            *tag("binding", loft(limb(0, [(5, 0.9), (8, 0.8)]), 5.5, 8, -1, 1, -6))]),
        # the rooted leg
        _bone("leg_left", "root", (1.9, 12, 0), None, tag("trousers", loft(limb(0, [(5.5, 1.9), (9, 2.0), (13, 2.0)], 1.08), 5.5, 12.5, -2.5, 2.5, 2))),
        _bone("shin_left", "leg_left", (1.9, 6.5, 0), None, tag("bark", [
            *loft(limb(0, [(0, 2.7), (1.2, 2.3), (3, 1.9), (5, 2.0), (7, 1.7)], 1.1), 0, 7, -3.5, 3.5, 2),
            *rod([(0.8, 1, -2), (0.5, 0.5, -5)], (0.75, 0.5)), *rod([(3, 1, -2), (3.4, 0.5, -5.2)], (0.75, 0.5)),
            *rod([(4, 1, 0), (5.8, 0.5, -0.6)], (0.75, 0.5))])),
        _bone("heel_root", "shin_left", (1.9, 0.5, 2), None, tag("bark", rod([(1.9, 1, 2), (1.9, 0.5, 5), (1.6, 0.5, 7.4)], (0.9, 0.6, 0.5)))),
        # the wrapped leg with a sandal
        _bone("leg_right", "root", (-1.9, 12, 0), None, tag("trousers", loft(limb(0, [(5.5, 1.9), (9, 2.0), (13, 2.0)], 1.08), 5.5, 12.5, -2.5, 2.5, -2))),
        _bone("shin_right", "leg_right", (-1.9, 6.5, 0), None, [
            *tag("wraps", loft(limb([(1, -0.3), (3, 0)], [(1, 1.7), (3, 1.7), (5, 1.95), (7, 1.7)], 1.08), 1, 7, -2.5, 2.5, -2)),
            *tag("sandal", loft(limb(-0.6, [(0, 1.95), (2, 1.75)], 1.4, 2.8), 0, 1.5, -3.5, 2.5, -2))]),
        *_antlers(),
    ]
    return KINDS.strip(out)


# ------------------------------------------------------------------------------------- texture (dark -> light)
BARK = ["#3d2814", "#5c3f22", "#7b5831", "#967043", "#b28d5c"]
MOSS = ["#4a7024", "#648d30", "#7fab3e", "#9fc856"]
STONE = ["#5c5e66", "#7e8189", "#9da0a6", "#c0c3c6", "#e4e5e2"]
WOOD = ["#5b3f25", "#7c5a35", "#9a7547"]
CLOTH = ["#2b365c", "#3b4a78", "#4f6196", "#677bb2", "#8597ca"]                 # indigo
SAND = ["#a88e5e", "#c4aa74", "#dac28c", "#ecd9a8", "#f7eac4"]                  # sun-bleached robe
TROUSER = ["#5a4930", "#776241", "#937c55", "#ad966c"]
LINEN = ["#8d8166", "#bdb08e", "#d8cdac", "#ece4c8"]
LEATHER = ["#4a3220", "#6f4e2d", "#93693f"]
SKIN = ["#655843", "#82735a", "#9d8d70", "#b8a886", "#cfc09d"]                  # dry husk skin
LEAF = ["#3a6f22", "#4f8f2d", "#68ae3a", "#8bcb52"]
BRASS = ["#8f6a26", "#cfa549", "#f3dc8a"]
GEM = ["#2f9a3a", "#a8f57a"]
EYE = {"E": "#8ee63c", "e": "#e6ffc0"}                                          # full-bright (glowmask)
SOCKET = "#33291c"

# the face, one letter per vanilla pixel, from the outer edge to the middle (mirrored); the turban covers rows 0-4
# the face of the Minecraft husk, pixel for pixel (left to right); E and e are the eye pixels, which glow green here
FACE = [row.split() for row in (
    "b09864 59503b 5d5543 b09864 b09864 d3b87d d3b87d c9ad70",
    "9e8b60 5d5543 6a5d4a 5d5543 5d5543 827455 b09864 b09864",
    "59503b 6a5d4a 6a5d4a 797061 6c6454 6c6454 6a5d4a 524835",
    "6a5d4a 5d5543 6c6454 6c6454 6c6454 6a5d4a 5d5543 6a5d4a",
    "5d5543 E e 6c6454 6a5d4a e E 5d5543",
    "59503b 6a5d4a 6a5d4a 463d2c 463d2c 6a5d4a 6a5d4a 59503b",
    "524835 59503b 4b4231 524835 524835 463d2c 59503b 524835",
    "4b4231 4b4231 463d2c 463d2c 4b4231 463d2c 524835 524835",
)]


def _bark(across: float, along: float, salt: int, base: int = 2):
    """Bark: long darker and lighter strokes that run along the limb."""
    lane = math.floor(across / 1.25)
    u = across - lane * 1.25
    along += 8 * hash01(lane, salt, 3)
    k = math.floor(along / 4.0)
    h = hash01(lane, k, salt)
    if h < 0.5 and u < 0.5 and along / 4 - k < 0.5 + 0.4 * hash01(k, lane, salt):
        return _c(BARK[base - 1])
    return _c(BARK[base + 1] if h > 0.7 and u >= 0.5 else BARK[base])


def _moss(p):
    d, _ = cell_spots(p, 1.7, salt=6)
    return _c(MOSS[3] if d < 0.24 else MOSS[2] if d < 0.6 else MOSS[1])


def _band(ramp, v: float, a: float, salt: int, width: float = 1.4, base: int = 2):
    """Wound cloth: overlapping bands with a dark lower edge and a lit upper one."""
    k = math.floor(v / width)
    u = v / width - k
    return _c(ramp[base - 1] if u < 0.34 else ramp[base + 1] if u > 0.68 and hash01(k, math.floor(a / 3), salt) < 0.7 else ramp[base])


def _paint(kind, bone, p, n):
    x, y, z = p
    side = 1 if x > 0 else -1
    if kind == "head":
        creep = 2.4 + 0.7 * math.sin(y * 1.7) - 0.25 * (z + 4)           # bark grows over the left cheek
        if n[2] < -0.5 and -4.6 < z < -3.4:
            c = FACE[min(7, max(0, math.floor(32 - y)))][min(7, max(0, math.floor(x + 4)))]
            return (_c(EYE[c]), True) if c in EYE else _c("#" + c)
        if x > creep:
            return _bark(around(p, 0, 0, 4), y, 9)
        d, _ = cell_spots(p, 2.4, salt=2)
        return _c(SKIN[3] if z < -4.6 or d < 0.26 else SKIN[2] if d < 0.75 else SKIN[1])
    if kind == "turban":
        a = around(p, 0, 0, 4.7)
        if y > 33.6:
            return _band(CLOTH, x + 0.5 * z + 20, z, 3)
        return _band(CLOTH, y + 0.10 * abs(a) + 0.06 * z + 40, a, 3)
    if kind == "turban_tail":
        if bone == "wrap_tail_end" and y < 19.8 + 0.9 * abs(x - 2.8):
            return _c(CLOTH[4])
        return _c(CLOTH[2 + folds(x, y, 4, 1.8)])
    if kind == "brooch":
        r = math.hypot(x, y - 31.4)
        return (_c(GEM[1] if x < 0.1 and y > 31.4 else GEM[0]), True) if r < 0.6 else _c(BRASS[2] if y > 31.4 else BRASS[1])
    if kind in ("scarf", "scarf_point"):
        if kind == "scarf_point":
            return _c(CLOTH[4] if (y - 18.6) * 0.8 - abs(x) < 0.6 else CLOTH[2])
        return _band(CLOTH, y + 0.14 * around(p, 0, 0, 4.7) + 30, around(p, 0, 0, 4.7), 8)
    if kind == "tunic":
        a = around(p, 0, 0, 4)
        s = (x + 4) * 0.95 - (y - 14)                                        # strap over one shoulder
        if abs(s) < 0.8:
            return _c(LEATHER[2] if abs(s) < 0.3 else LEATHER[1])
        if z < 0 and abs(x) < 0.3 and y > 18:
            return _c(SAND[0])
        return _c(SAND[2 + folds(a, y, 1, 2.8)])
    if kind == "sash":
        return _band(CLOTH, y + 0.10 * around(p, 0, 0, 4.4) + 30, around(p, 0, 0, 4.4), 5, 1.2)
    if kind == "sash_tail":
        return _c(CLOTH[4] if y < 8 + 0.7 * (x - 2) else CLOTH[2 + folds(x, y, 7, 1.5)])
    if kind in ("robe", "robe_hem", "robe_side"):
        a = x if kind != "robe_side" else z + 9 * side
        a += 5 if z > 0 and kind != "robe_side" else 0
        low = {"robe_front_hem": 5.0, "robe_back_hem": 4.5}.get(bone, 5.5)
        if kind != "robe":
            end = low + rag(a, 5, 1.5, 1.5)
            if y < end:
                return None
            if end + 0.9 < y < end + 1.5:
                return _c(CLOTH[2])                                          # woven border
        return _c(SAND[2 + folds(a, y, 2, 2.4)])
    if kind == "sleeve":
        a = around(p, 6 * side, 0, 2.4)
        if y < 17 + rag(a, 4 + side, 0.5, 1.2):
            return None
        return _c(CLOTH[2]) if 18 < y < 18.6 else _c(SAND[2 + folds(a, y, 3 + side, 2.3)])
    if kind == "skin":
        d, _ = cell_spots(p, 2.0, salt=3)
        if 13.7 < y < 14.8:
            return _c(LINEN[2 if y > 14.2 else 1])
        return _c(SKIN[3] if d < 0.3 else SKIN[2] if d < 0.8 else SKIN[1])
    if kind == "bark":
        leg = bone in ("shin_left", "heel_root")
        if leg and y < 3 and hash01(math.floor(x), math.floor(z), 4) > 0.8 and n[1] > 0.5:
            return _moss(p)
        if bone == "forearm_left" and y > 16.6 and x > 6:
            return _moss(p)
        if leg and y < 1 or bone == "heel_root" or (bone == "hand_left" and y < 11.4):
            return _c(BARK[3 if y > 0.6 and leg or n[1] > 0.5 else 2])
        cx = 2 if leg else 6
        return _bark(around(p, cx, 0, 2) + 9, y, 3)
    if kind == "root":
        ax = abs(x)
        if bone.endswith(("left", "right")) and y < 34.6 + 0.6 * math.sin(3 * z + x):
            return _moss(p)
        if bone.endswith("_tine") and y > 38.2 or bone.endswith("_tip") and (y > 41.8 or z < -1.4):
            return _c(LEAF[3])                                               # fresh buds
        return _bark(ax + z + 9, y if not bone.endswith("_tine") else ax, 7, 2 + (bone.endswith("_tip") or bone.endswith("_tine")) * 1)
    if kind == "moss":
        return _moss(p)
    if kind == "stem":
        return _c(BARK[3])
    if kind == "leaves":
        d, cid = cell_spots(p, 1.5, salt=5)
        if cid % 11 == 0 and d < 0.42:
            return _c("#fff3d6" if d > 0.2 else BRASS[1])                    # small blossoms
        return _c(LEAF[1 + cid % 3] if d < 0.6 else LEAF[0 if d > 0.82 else 1])
    if kind == "haft":
        return _c(WOOD[2 if hash01(math.floor(x * 2), math.floor(y / 2.5), 3) < 0.4 else 1])
    if kind == "binding":
        return _c(LEATHER[2 if (y + 0.4 * (x + z)) % 1 < 0.5 else 0])
    if kind == "axe_head":
        edge = 6.2 - 0.10 * (y - 4) ** 2 + z
        if edge < 0.7:
            return _c(STONE[4])
        if edge < 1.4:
            return _c(STONE[3])
        d, _ = cell_spots((0, y, z), 1.9, salt=2)
        return _c(STONE[1] if d > 0.62 else STONE[2])
    if kind == "trousers":
        return _c(TROUSER[2 + min(1, folds(around(p, 2 * side, 0, 2), y, 5, 2.4))])
    if kind == "wraps":
        return _band(LINEN, y + 0.25 * around(p, -2, 0, 1.9) + 20, 0, 4, 1.3)
    # sandal: sole, foot and straps
    if y < 0.5:
        return _c(LEATHER[0])
    return _c(LEATHER[1] if abs(z + 1.6) < 0.5 or abs(z - 0.6) < 0.5 else SKIN[3])


# ------------------------------------------------------------------------------------- clips
REST = {b.name: list(b.rotation) for b in bones()}
_BONES = {b.name: b for b in bones()}
FEET = ("leg_", "shin_", "heel_root")


def _r(name, d=(0, 0, 0)):
    r = REST.get(name, [0, 0, 0])
    return [r[0] + d[0], r[1] + d[1], r[2] + d[2]]


def clips() -> dict:
    return {"idle": _idle(), "walk": _walk(), "attack": _attack(), "hurt": _hurt(), "death": _death()}


# ---- forward kinematics (GeckoLib convention): feet on the ground, fists on the haft
def _rot(rot):
    x, y, z = (math.radians(v) for v in rot)
    cx, sx, cy, sy, cz, sz = math.cos(-x), math.sin(-x), math.cos(y), math.sin(y), math.cos(-z), math.sin(-z)
    rxm = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    rym = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    rzm = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))
    return _mm(rzm, _mm(rym, rxm))


def _mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _mv(a, v):
    return tuple(sum(a[i][k] * v[k] for k in range(3)) for i in range(3))


def _world(name, pose, pos, cache):
    if name in cache:
        return cache[name]
    b = _BONES[name]
    rl = _rot(pose.get(name, b.rotation))
    off = pos.get(name, (0, 0, 0))
    rp = _mv(rl, b.pivot)
    local_t = tuple(b.pivot[i] + off[i] - rp[i] for i in range(3))
    if b.parent:
        pr, pt = _world(b.parent, pose, pos, cache)
        lt = _mv(pr, local_t)
        out = (_mm(pr, rl), tuple(lt[i] + pt[i] for i in range(3)))
    else:
        out = (rl, local_t)
    cache[name] = out
    return out


def point(name, local, pose, pos=None):
    """World position of a rest-space point carried by bone ``name`` in a posed model."""
    r, t = _world(name, pose, pos or {}, {})
    v = _mv(r, local)
    return tuple(v[i] + t[i] for i in range(3))


def _lowest(pose, pos=None, prefixes=FEET):
    cache, low = {}, 99.0
    for name, b in _BONES.items():
        if not name.startswith(prefixes):
            continue
        r, t = _world(name, pose, pos or {}, cache)
        for (o, s, *_) in b.cubes:
            for cx in (o[0], o[0] + s[0]):
                for cy in (o[1], o[1] + s[1]):
                    for cz in (o[2], o[2] + s[2]):
                        low = min(low, _mv(r, (cx, cy, cz))[1] + t[1])
    return low


def _grounded(frames):
    return kf({t: [0, round(-_lowest(pose), 3), 0] for t, pose in frames.items()})


def _sample(length, steps, fn):
    return {i * length / steps: fn((i % steps) / steps) for i in range(steps + 1)}


def _tracks(frames):
    names = sorted({n for p in frames.values() for n in p if n != "root"})
    return {n: {"rotation": kf({t: [round(v, 2) for v in p.get(n, REST[n])] for t, p in frames.items()})} for n in names}


def _full(p):
    return {**{n: REST[n] for n in _BONES}, **p}


def _w(ph, off=0.0):
    return math.sin(2 * math.pi * (ph + off))


def _hump(ph, a, b):
    """0 outside [a, b], a smooth sin^2 bump inside (peak 1 in the middle)."""
    if not a < ph < b:
        return 0.0
    return math.sin(math.pi * (ph - a) / (b - a)) ** 2


def _antler_sway(p, ph, amp, reps=1):
    """The antler tips and tines give a little to every move (secondary motion)."""
    for side, s in (("left", 1), ("right", -1)):
        p[f"antler_{side}_tip"] = _r(f"antler_{side}_tip", (2 * amp * _w(ph * reps, 0.2), 0, s * 2.5 * amp * _w(ph * reps)))
        p[f"antler_{side}_tine"] = _r(f"antler_{side}_tine", (0, 0, s * 2 * amp * _w(ph * reps, 0.35)))


def _robe_follow(p, flutter=0.0):
    """The robe panels swing clear of the legs: the front panel goes with the leg that is forward,
    the back panel with the leg that is back (given in world pitch, the body pitch subtracted); the
    hems bend a little further at the knee line and trail (``flutter``); the side panels half-follow
    their thigh."""
    body_x = p.get("body", REST["body"])[0]
    legs = [p.get("leg_left", REST["leg_left"])[0], p.get("leg_right", REST["leg_right"])[0]]
    knees = [legs[0] + p.get("shin_left", REST["shin_left"])[0], legs[1] + p.get("shin_right", REST["shin_right"])[0]]
    p["robe_front"] = [min(0.0, *legs) * 0.95 - 2 - body_x, 0, 0]
    p["robe_back"] = [max(0.0, *legs) * 0.95 + 3 - body_x, 0, 0]
    p["robe_front_hem"] = [min(0.0, *legs) * 0.3 + min(0.0, *[k - l for k, l in zip(knees, legs)]) * 0.2 + flutter, 0, 0]
    p["robe_back_hem"] = [max(0.0, *legs) * 0.3 + max(0.0, *knees) * 0.15 + flutter, 0, 0]
    p["robe_side_left"] = [legs[0] * 0.5 - body_x * 0.6, 0, -7]
    p["robe_side_right"] = [legs[1] * 0.5 - body_x * 0.6, 0, 7]
    p["sash_tail"] = [min(0.0, legs[0]) * 0.8 - 6 - body_x + flutter * 1.5, 0, 0]


def _drag_root(p):
    """The dragging root behind the heel stays flat on the ground whatever the leg does."""
    leg = p.get("leg_left", REST["leg_left"])
    shin = p.get("shin_left", REST["shin_left"])
    p["heel_root"] = [-(leg[0] + shin[0]), 0, 0]


# ---- idle: root-bound and stiff, leaning on the rooted leg. Slow breaths; once per loop a creaking
# stretch (he arches back, the bark arm lifts and the elbow straightens, the neck rolls), later a
# sudden head twitch; the sapling's leaves rustle all the time and shiver after the twitch.
IDLE = 5.0


def _idle():
    def pose(ph):
        br = _w(ph * 3)
        st = _hump(ph, 0.12, 0.46)                           # creaking stretch
        tw = 0.0                                             # head twitch: snaps in, holds, eases back
        if 0.62 <= ph < 0.635:
            tw = (ph - 0.62) / 0.015
        elif 0.635 <= ph < 0.70:
            tw = 1.0
        elif 0.70 <= ph < 0.78:
            tw = 0.5 + 0.5 * math.cos(math.pi * (ph - 0.70) / 0.08)
        shiver = math.exp(-(ph - 0.62) * 30) * math.sin((ph - 0.62) * 2 * math.pi * 14) if ph >= 0.62 else 0.0
        look = 7 * _w(ph, 0.1)
        p = {
            "body": _r("body", (0.8 * br - 7 * st, 0, -3 * st)),
            "head": _r("head", (-0.8 * br - 9 * st, look - 4 * st + 16 * tw, 9 * st * _w(ph * 2, 0.05) - 9 * tw)),
            "arm_left": _r("arm_left", (-2 * _w(ph * 3, 0.1) - 14 * st, 0, 1.5 + 1.5 * _w(ph * 3, 0.3) - 6 * st)),
            "forearm_left": _r("forearm_left", (8 * st, 0, 0)),
            "hand_left": _r("hand_left", (1.5 * _w(ph * 3, 0.4) - 8 * st, 0, 4 * st)),
            "arm_right": _r("arm_right", (-1.2 * br, 0, -1.5 - 1.5 * _w(ph * 3, 0.3) - 7 * st)),
            "forearm_right": _r("forearm_right", (-1.5 * _w(ph * 3, 0.2) - 4 * st, 0, 0)),
            "axe": _r("axe", (2.5 * _w(ph * 3, 0.35) + 5 * st, 0, 0)),
            "wrap_tail": _r("wrap_tail", (2 * _w(ph * 2, 0.2) + 6 * st, 0, 3 * _w(ph * 2) - 6 * tw)),
            "wrap_tail_end": _r("wrap_tail_end", (3 * _w(ph * 2, 0.05) + 4 * st, 0, 2 * _w(ph * 2, 0.8) - 4 * tw)),
            "veil_drape": _r("veil_drape", (1.5 * _w(ph * 3, 0.3) + 6 * st, 0, 3 * tw)),
            "sapling": _r("sapling", (1.5 * _w(ph * 4), 0, 2 * _w(ph * 3, 0.2) + 10 * shiver)),
            "sapling_leaves": _r("sapling_leaves", (2.5 * _w(ph * 7, 0.1), 3 * _w(ph * 5), 2.5 * _w(ph * 6, 0.3) + 8 * shiver)),
        }
        _antler_sway(p, ph, 0.8 + 2.5 * abs(shiver), 3)
        _robe_follow(p, 1.2 * _w(ph * 3, 0.15))
        _drag_root(p)
        return p

    frames = _sample(IDLE, 100, pose)
    bones_ = _tracks(frames)
    bones_["root"] = {"position": _grounded({t: _full(p) for t, p in frames.items()})}
    return clip(IDLE, bones_, loop=True)


# ---- walk: a heavy, dragging zombie walk. The right leg steps (the knee bends on the swing), the
# rooted left leg stays stiff and is hauled after it (short, late swing, the heel root dragging along
# the ground); both soles stay where they touch the sand while the body passes over them (``plant_walk``, the clip's
# ground speed is the entity's ``umrClipGroundSpeed``); the body hitches over to the right to haul it and drops back onto the left. The bark
# arm is held out stiff, the axe arm hangs lower and swings the axe.
WALK = 0.76
WALK_STRIDE, WALK_DUTY = 13.0, 0.54     # px the planted foot sweeps back, share of the cycle it stands
WALK_STEPS = 28


def _walk_legs() -> Sampler:
    """Full leg poses (and the ride height) of the walk, solved so the planted feet stay put."""
    haul = {i * WALK / WALK_STEPS: _hump(i % WALK_STEPS / WALK_STEPS, 0.5, 1.0) for i in range(WALK_STEPS + 1)}
    legs = {"leg_left": {"rotation": {t: [0, 0, -2 * h] for t, h in haul.items()}}}
    plant_walk(Rig(bones()), legs, {"leg_left": "shin_left", "leg_right": "shin_right"}, WALK, WALK_DUTY, WALK_STRIDE,
               phases={"leg_left": 0.75, "leg_right": 0.25}, bend={"leg_left": 1, "leg_right": 1},
               fold={"leg_left": 26, "leg_right": 50}, steps=WALK_STEPS, clear=0.3)
    for name, channels in legs.items():
        if name != "root":
            for time, turn in channels["rotation"].items():
                channels["rotation"][time] = [v + r for v, r in zip(turn, REST[name])]
    return Sampler({"bones": legs})


def _walk():
    legs = _walk_legs()

    def pose(ph):
        sw = _w(ph)                                          # +: right leg forward, left leg back
        haul = _hump(ph, 0.5, 1.0)                           # the left leg comes forward in this half
        p = {
            "body": _r("body", (2 + 2 * _w(ph * 2, 0.1), -4 * sw, 5 * sw - 3 * haul)),
            "head": _r("head", (-1 * _w(ph * 2, 0.1), 5 * sw, -3 * sw + 2 * haul)),
            "arm_left": [-56 - 2 * _w(ph * 2, 0.15) - 2 * sw, 0, 2 + 2 * sw],
            "forearm_left": [-14 - 2 * _w(ph * 2, 0.4), 0, 0],
            "hand_left": [10 + 4 * _w(ph * 2, 0.55), 0, 0],
            "arm_right": [-28 + 8 * sw, 0, -3 - 2 * _w(ph * 2, 0.3)],
            "forearm_right": [-16 - 5 * _w(ph, 0.1), 0, 0],
            "axe": [26 + 9 * _w(ph, 0.2), 0, 0],             # the axe head lags behind the arm swing
            **{name: channels["rotation"] for name, channels in legs(ph * WALK).items() if name != "root"},
            "wrap_tail": _r("wrap_tail", (5 + 4 * _w(ph * 2, 0.3), 0, 6 * _w(ph, 0.2))),
            "wrap_tail_end": _r("wrap_tail_end", (4 + 5 * _w(ph * 2, 0.1), 0, 4 * _w(ph, 0.05))),
            "veil_drape": _r("veil_drape", (-3 + 3 * _w(ph * 2, 0.25), 0, -3 * sw)),
            "sapling": _r("sapling", (3 * _w(ph * 2, 0.25), 0, -4 * sw)),
            "sapling_leaves": _r("sapling_leaves", (4 * _w(ph * 2, 0.4), 0, -5 * _w(ph, 0.15))),
        }
        _antler_sway(p, ph, 1.4, 2)
        _robe_follow(p, 3 * _w(ph * 2, 0.2))
        _drag_root(p)
        return p

    frames = _sample(WALK, WALK_STEPS, pose)
    bones_ = _tracks(frames)
    for name in ("root", "leg_left", "leg_right"):
        bones_.setdefault(name, {})["position"] = kf({t: legs(t)[name]["position"] for t in frames})
    return clip(WALK, bones_, loop=True)


# ---- attack: the two-handed overhead chop of a wood-cutter. Both arms go up, the fists meet on the
# haft (keys solved with forward kinematics in ``solve_chop``: the left fist sits on the haft right
# below the right one), he rears back and holds the axe high behind the head for a beat, then
# brings it down in front with his whole weight.
#   0.00 carry - 0.22 wind-up - 0.30 hold, straining - 0.40 hit (the entity's contact tick) -
#   0.50 follow-through - 0.90 back to the carry
#: time: (body pitch, right fist target, haft direction fist -> axe head, bit direction), in rest
#: model space (geo units, -Z forward). The left fist closes on the haft GRIP px towards the butt.
CHOP_TARGETS = {
    0.10: (-4, (-1.5, 19.0, -7.5), (0.0, 0.55, -0.84), (0.0, -0.84, -0.55)),   # axe lifted in front, turned in the grip
    0.22: (-10, (-1.5, 25.0, -6.5), (0.0, 0.97, 0.25), (0.0, 0.25, -0.97)),    # wind-up: axe high over the head
    0.40: (18, (-2.0, 16.5, -7.0), (0.0, -0.62, -0.78), (0.0, -0.78, 0.62)),   # hit: head down in front, bit leading
    0.50: (22, (-2.0, 15.5, -6.0), (0.0, -0.9, -0.44), (0.0, -0.44, 0.9)),     # follow-through
    0.70: (10, (-3.0, 14.0, -4.5), (0.0, -0.97, -0.25), (0.0, -0.25, 0.97)),   # lowering
}
#: elbow bend (forearm pitch) per chop key: the arms are bent on the lift and nearly straight on the hit
CHOP_ELBOW = {0.10: -30, 0.22: -24, 0.40: -8, 0.50: -6, 0.70: -18}

CHOP_LENGTH = 0.9
GRIP = 3.5
FIST = 12.5           # fist centre height in rest space (the haft axis runs through it)


def _fist(side):
    return (6.0 * (1 if side == "left" else -1), FIST, 0.0)


def _solve_arm(side, pose, target, prev):
    """Upper arm rotation (pitch, yaw, roll) that puts its fist nearest ``target`` (the elbow bend is
    given): a coarse grid, then a fine one round the best; ties go to the solution nearest the
    previous key."""
    def err(rot):
        p = dict(pose)
        p[f"arm_{side}"] = list(rot)
        return math.dist(point(f"hand_{side}", _fist(side), p), target) + 0.008 * (abs(rot[1]) + abs(rot[2])) + 0.002 * math.dist(rot, prev)
    # coarse pitch sweep (yaw/roll 0 and the previous key's), then a pattern search
    starts = [(x, 0, 0) for x in range(-180, 31, 10)] + [tuple(prev)]
    best = min(starts, key=err)
    for step in (12, 6, 3, 1):
        moved = True
        while moved:
            moved = False
            for k in range(3):
                for sgn in (-1, 1):
                    cand = list(best)
                    cand[k] += sgn * step
                    if err(cand) < err(best) - 1e-9:
                        best, moved = tuple(cand), True
    return list(best), err(best)


def _euler(m):
    """GeckoLib rotation (x, y, z degrees) of a rotation matrix (inverse of ``_rot``)."""
    b = math.asin(max(-1.0, min(1.0, -m[2][0])))
    a = math.atan2(m[1][0], m[0][0])
    c = math.atan2(m[2][1], m[2][2])
    return [-math.degrees(c), math.degrees(b), -math.degrees(a)]


def _nearest_euler(e, prev):
    """The equivalent Euler triple (x+180, 180-y, z+180 and 360 wraps) nearest the previous key,
    so the interpolation between keys takes the short way round."""
    x, y, z = e
    best = None
    for cand in ((x, y, z), (x + 180, 180 - y, z + 180)):
        for kx in (-360, 0, 360):
            for ky in (-360, 0, 360):
                for kz in (-360, 0, 360):
                    c = [cand[0] + kx, cand[1] + ky, cand[2] + kz]
                    d = math.dist(c, prev)
                    if best is None or d < best[0]:
                        best = (d, c)
    return best[1]


def _axe_rotation(pose, u, b):
    """Axe rotation in the right fist that points the haft along ``u`` and the bit along ``b``."""
    n = lambda v: tuple(c / math.sqrt(sum(k * k for k in v)) for c in v)
    u, b = n(u), n(b)
    ycol = tuple(-c for c in u)                     # local +Y = towards the butt
    zcol = tuple(-c for c in b)                     # local -Z = the bit
    xcol = (ycol[1] * zcol[2] - ycol[2] * zcol[1], ycol[2] * zcol[0] - ycol[0] * zcol[2],
            ycol[0] * zcol[1] - ycol[1] * zcol[0])
    world = tuple(tuple((xcol, ycol, zcol)[j][i] for j in range(3)) for i in range(3))
    hand, _ = _world("hand_right", pose, {}, {})
    hand_t = tuple(tuple(hand[j][i] for j in range(3)) for i in range(3))
    return _euler(_mm(hand_t, world))


def solve_chop():
    """Solve the chop keys (run by hand after changing CHOP_TARGETS; prints CHOP_KEYS)."""
    keys, prev_r, prev_l, prev_axe = {}, REST["arm_right"], REST["arm_left"], REST["axe"]
    for t, (body, target_r, u, b) in CHOP_TARGETS.items():
        elbow = CHOP_ELBOW[t]
        bend = {"forearm_right": [elbow, 0, 0], "forearm_left": [elbow, 0, 0], "hand_left": [0, 0, 0], "hand_right": [0, 0, 0]}
        pose = _full({"body": [body, 0, 0], "head": [-body * 0.7, 0, 0], **bend})
        rest_body = _full({"body": [body, 0, 0]})
        r_body, t_body = _world("body", rest_body, {}, {})
        # targets ride with the body pitch (they are given for the upright body)
        world = lambda v: tuple(_mv(r_body, v)[i] + t_body[i] for i in range(3))
        target_r = world(target_r)
        u, b = _mv(r_body, u), _mv(r_body, b)
        pose["arm_right"], er = _solve_arm("right", pose, target_r, prev_r)
        pose["axe"] = _nearest_euler(_axe_rotation(pose, u, b), prev_axe)
        prev_axe = pose["axe"]
        grip = point("axe", (-6, FIST + GRIP, 0), pose)
        pose["arm_left"], el = _solve_arm("left", pose, grip, prev_l)
        prev_r, prev_l = pose["arm_right"], pose["arm_left"]
        keys[t] = {n: [round(v, 1) for v in pose[n]] for n in ("body", "head", "arm_right", "arm_left", "axe")}
        keys[t].update(bend)
        print(f"{t}: {keys[t]},  # err right {er:.2f} left {el:.2f}")
    return keys


CHOP_KEYS: dict = {   # solved by solve_chop() from CHOP_TARGETS and CHOP_ELBOW
    0.1: {'body': [-4, 0, 0], 'head': [2.8, 0, 0], 'arm_right': [-53, -30, -3], 'arm_left': [-29, 51, 18], 'axe': [39.3, -179.5, 30.1], 'forearm_right': [-30, 0, 0], 'forearm_left': [-30, 0, 0], 'hand_left': [0, 0, 0], 'hand_right': [0, 0, 0]},
    0.22: {'body': [-10, 0, 0], 'head': [7.0, 0, 0], 'arm_right': [-104, -30, 10], 'arm_left': [-78, 41, 0], 'axe': [71.7, -189.6, 30.1], 'forearm_right': [-24, 0, 0], 'forearm_left': [-24, 0, 0], 'hand_left': [0, 0, 0], 'hand_right': [0, 0, 0]},
    0.4: {'body': [18, 0, 0], 'head': [-12.6, 0, 0], 'arm_right': [-46, -22, -12], 'arm_left': [-63, 64, 0], 'axe': [-5.4, -177.3, 24.8], 'forearm_right': [-8, 0, 0], 'forearm_left': [-8, 0, 0], 'hand_left': [0, 0, 0], 'hand_right': [0, 0, 0]},
    0.5: {'body': [22, 0, 0], 'head': [-15.4, 0, 0], 'arm_right': [-38, -24, -12], 'arm_left': [-64, 63, 0], 'axe': [-22.4, -171.9, 25.5], 'forearm_right': [-6, 0, 0], 'forearm_left': [-6, 0, 0], 'hand_left': [0, 0, 0], 'hand_right': [0, 0, 0]},
    0.7: {'body': [10, 0, 0], 'head': [-7.0, 0, 0], 'arm_right': [-19, -16, -12], 'arm_left': [-53, 72, 0], 'axe': [-25.1, -174.8, 19.2], 'forearm_right': [-18, 0, 0], 'forearm_left': [-18, 0, 0], 'hand_left': [0, 0, 0], 'hand_right': [0, 0, 0]},
}


def _chop_keys():
    keys = {t: {n: list(v) for n, v in k.items()} for t, k in (CHOP_KEYS or solve_chop()).items()}
    # hold the wind-up for a beat, rearing back a little further (the arms ride on the body, so the
    # fists stay on the haft); the head looks up at the target over the axe
    hold = {n: list(v) for n, v in keys[0.22].items()}
    hold["body"] = [-14, 0, 0]
    hold["head"] = [3.0, 0, 0]
    hold["axe"] = [hold["axe"][0] + 5, hold["axe"][1], hold["axe"][2]]   # the head sags back a little: strain, no dead stop
    hold["arm_right"] = [hold["arm_right"][0] - 2, hold["arm_right"][1], hold["arm_right"][2]]
    keys[0.30] = hold
    return dict(sorted(keys.items()))


CHOP_LEGS = {   # braced stance: left foot forward (knee bent), right foot back
    0.0: (0, 0), 0.22: (-12, 10), 0.30: (-13, 12), 0.40: (-18, 14), 0.50: (-18, 14), 0.70: (-8, 6), CHOP_LENGTH: (0, 0),
}


def _attack():
    keys = {0.0: {}}
    keys.update(_chop_keys())
    keys[CHOP_LENGTH] = {}
    for t in keys:
        ts = sorted(CHOP_LEGS)
        for t0, t1 in zip(ts, ts[1:]):
            if t0 <= t <= t1:
                f = (t - t0) / (t1 - t0)
                l = CHOP_LEGS[t0][0] + (CHOP_LEGS[t1][0] - CHOP_LEGS[t0][0]) * f
                r = CHOP_LEGS[t0][1] + (CHOP_LEGS[t1][1] - CHOP_LEGS[t0][1]) * f
                keys[t]["leg_left"], keys[t]["leg_right"] = [l, 0, -4], [r - 2, 0, 2]
                keys[t]["shin_left"] = [-l * 0.9, 0, 0]             # the front knee bends, the foot stays planted
                keys[t]["shin_right"] = [4 + r * 0.3, 0, 0]
                break
    # secondary motion: everything loose trails the swing and snaps on the impact
    trail = {0: 0, 0.10: -4, 0.22: -10, 0.30: -12, 0.40: 16, 0.50: 8, 0.70: -3, CHOP_LENGTH: 0}
    for t, p in keys.items():
        v = trail[min(trail, key=lambda k: abs(k - t))]
        full = {**{n: REST[n] for n in ("body", "leg_left", "leg_right", "shin_left", "shin_right")}, **p}
        p["wrap_tail"] = _r("wrap_tail", (-v * 1.2, 0, 0))
        p["wrap_tail_end"] = _r("wrap_tail_end", (-v * 0.8, 0, 0))
        p["veil_drape"] = _r("veil_drape", (v * 0.8, 0, 0))
        p["sapling"] = _r("sapling", (v * 0.5, 0, 0))
        p["sapling_leaves"] = _r("sapling_leaves", (v * 0.6, 0, v * 0.3))
        for side in ("left", "right"):
            p[f"antler_{side}_tip"] = _r(f"antler_{side}_tip", (v, 0, 0))
        _robe_follow(full, v * 0.4)
        for n in ("robe_front", "robe_back", "robe_front_hem", "robe_back_hem", "robe_side_left", "robe_side_right", "sash_tail"):
            p[n] = full[n]
        _drag_root(full)
        p["heel_root"] = full["heel_root"]
    names = sorted({n for p in keys.values() for n in p})
    frames = {CHOP_WARP(t): {n: p.get(n, REST[n]) for n in names} for t, p in keys.items()}
    frames = _eased_frames(frames)
    bones_ = _tracks(frames)
    bones_["root"] = {"position": _grounded({t: _full(p) for t, p in frames.items()})}
    return clip(CHOP_LENGTH, bones_)


# Java: AXE_DURATION 12 ticks, the hit lands with 4 ticks left (tick 8) and the action controller
# blends 2 ticks in, so the bit must strike at clip time 0.30 s. The keys were authored with the hit
# at 0.40: the warp shortens the lift and the strain hold and gives the time to the heavy recovery.
_CHOP_WARP = ((0.0, 0.0), (0.10, 0.07), (0.22, 0.16), (0.30, 0.22), (0.40, 0.30), (0.50, 0.38), (0.70, 0.60),
              (CHOP_LENGTH, CHOP_LENGTH))


def CHOP_WARP(t):
    for (a, wa), (b, wb) in zip(_CHOP_WARP, _CHOP_WARP[1:]):
        if a <= t <= b:
            return round(wa + (wb - wa) * (t - a) / (b - a), 4)
    return t


def _eased_frames(frames, step=0.05):
    """Key poses -> dense poses along eased (monotone cubic) rotation curves, one per ``step``, so
    GeckoLib's linear interpolation no longer starts and stops dead on every key; the root is
    re-grounded on every dense frame by the caller."""
    names = sorted({n for p in frames.values() for n in p})
    curves = {n: ease_points({t: p[n] for t, p in frames.items()}, step) for n in names}
    times = sorted(curves[names[0]])
    return {t: {n: [round(v, 2) for v in curves[n][t]] for n in names} for t in times}


# ---- hurt: the wood takes the blow - a hard creaking shake through the whole trunk (bark
# splinters), the head snaps aside, leaves and antlers shiver
def _hurt():
    def pose(ph):
        t = ph * 0.3
        hit = min(t / 0.04, 1.0) * math.exp(-max(t - 0.04, 0) * 12)
        shake = math.sin(t * 2 * math.pi * 11) * math.exp(-t * 9)
        p = {
            "body": _r("body", (-7 * hit, 3 * shake, 5 * shake)),
            "head": _r("head", (-9 * hit, -10 * hit + 4 * shake, 6 * hit - 4 * shake)),
            "arm_left": _r("arm_left", (-6 * hit, 0, 5 * hit + 3 * shake)),
            "forearm_left": _r("forearm_left", (-6 * hit, 0, 0)),
            "arm_right": _r("arm_right", (-10 * hit, 0, -7 * hit - 3 * shake)),
            "forearm_right": _r("forearm_right", (-12 * hit, 0, 0)),
            "axe": _r("axe", (12 * hit, 0, 0)),
            "wrap_tail": _r("wrap_tail", (10 * hit, 0, 8 * shake)),
            "wrap_tail_end": _r("wrap_tail_end", (8 * hit, 0, 6 * shake)),
            "veil_drape": _r("veil_drape", (-8 * hit, 0, 5 * shake)),
            "sapling": _r("sapling", (6 * hit, 0, 10 * shake)),
            "sapling_leaves": _r("sapling_leaves", (8 * shake, 0, -10 * shake)),
        }
        for side, s in (("left", 1), ("right", -1)):
            p[f"antler_{side}_tip"] = _r(f"antler_{side}_tip", (-8 * hit, 0, s * 6 * shake))
            p[f"antler_{side}_tine"] = _r(f"antler_{side}_tine", (0, 0, -s * 5 * shake))
        _robe_follow(p, 6 * shake)
        _drag_root(p)
        return p

    frames = {i * 0.3 / 15: pose(i / 15) for i in range(15)}
    frames[0.3] = {n: REST[n] for n in frames[0.0]}
    _robe_follow(frames[0.3])
    _drag_root(frames[0.3])
    bones_ = _tracks(frames)
    bones_["root"] = {"position": _grounded({t: _full(p) for t, p in frames.items()})}
    return clip(0.3, bones_)


# ---- death: felled like a tree. A creak as he rocks back, the arms drop to his sides, then he goes
# over stiff as a trunk, forward on his face, slowly at first and then fast; he hits the ground,
# bounces once and lies still. The toes are the hinge (they stay where they stand).
DEATH = 1.4
FALL = {0.0: 0, 0.12: -3, 0.22: -4, 0.32: 4, 0.42: 15, 0.52: 33, 0.6: 55, 0.67: 78, 0.72: 92,
        0.78: 84, 0.86: 90, DEATH: 90}
HINGE = (0.0, 0.0, -2.75)


def _death():
    def pose(t):
        drop = min(max((t - 0.05) / 0.2, 0.0), 1.0)
        impact = math.exp(-max(t - 0.72, 0) * 10) * (t >= 0.72)
        fall = min(max((t - 0.4) / 0.3, 0), 1)
        return {
            "body": [REST["body"][0] * (1 - drop), 0, REST["body"][2] * (1 - drop)],
            "head": [REST["head"][0] - 6 * drop - 10 * impact, REST["head"][1] * (1 - drop), REST["head"][2] * (1 - drop)],
            "arm_left": [-50 + 46 * drop - 25 * impact, 0, 2 * drop],
            "forearm_left": [-14 * (1 - drop) - 10 * impact, 0, 0],
            "hand_left": [10 * (1 - drop), 0, 0],
            "arm_right": [-4 - 8 * impact, 0, -2 * drop],
            "forearm_right": [-8 * (1 - drop) - 6 * impact, 0, 0],
            "axe": [14 + 30 * drop + 40 * impact, 0, 10 * drop],
            "leg_left": [0, 0, -4 * (1 - drop)],
            "leg_right": [-2 * (1 - drop), 0, 2 * (1 - drop)],
            "shin_right": [4 * (1 - drop), 0, 0],
            "sapling": _r("sapling", (-14 * impact, 0, 0)),
            "sapling_leaves": _r("sapling_leaves", (-10 * impact, 0, 6 * impact)),
            "wrap_tail": _r("wrap_tail", (-30 * fall + 20 * impact, 0, 0)),
            "wrap_tail_end": _r("wrap_tail_end", (-20 * fall + 15 * impact, 0, 0)),
            "veil_drape": _r("veil_drape", (-50 * fall + 20 * impact, 0, 0)),
            **{f"antler_{s}_tip": _r(f"antler_{s}_tip", (-10 * impact, 0, 0)) for s in ("left", "right")},
        }

    frames = {}
    for t in FALL:
        p = pose(t)
        _robe_follow(p, -6 * min(max((t - 0.4) / 0.3, 0), 1))
        p["robe_front"][0] += -10 * min(max((t - 0.4) / 0.3, 0), 1)
        _drag_root(p)
        frames[t] = p
    bones_ = _tracks(frames)
    solid = tuple(n for n in _BONES if _BONES[n].cubes)
    rot, pos = {}, {}
    for t, p in frames.items():
        roll = [FALL[t], 0, 0]
        full = {**_full(p), "root": roll}
        h = point("root", HINGE, full)
        dz = HINGE[2] - h[2]
        lift = -_lowest(full, {"root": (0, 0, dz)}, prefixes=solid)
        rot[t], pos[t] = roll, [0, round(lift, 2), round(dz, 2)]
    bones_["root"] = {"rotation": kf(rot), "position": kf(pos)}
    # the entity is removed 20 ticks after death (the action controller blends 2 ticks in), so only
    # 0.9 s are ever seen: the fall is played 15 % faster so the impact (0.61 s), the bounce and the
    # still body (0.73 s) all happen on screen
    sc = DEATH_SPEED
    bones_ = {b: {ch: {f"{float(t) * sc:.4g}": v for t, v in keys.items()} for ch, keys in tr.items()} for b, tr in bones_.items()}
    return clip(round(DEATH * sc, 3), bones_, loop="hold_on_last_frame")


DEATH_SPEED = 0.85


SPEC = {
    "name": "Rooted Husk", "name_de": "Verwurzelter Wüstenzombie", "faction": "Living",
    "summary": "Ein Wüstenwanderer, den ein uralter Baumgeist verschluckt hat: halb toter Nomade, halb lebender Baum. Unter dem verblichenen Indigo-Turban glühen nur noch zwei grüne Augen, aus dem Kopf wachsen ein Wurzelgeweih und ein kleiner Eichensetzling, Rinde kriecht den linken Arm hinauf und das verwurzelte linke Bein schleift er hinter sich her. Mit seiner alten Holzfälleraxt holt er beidhändig über den Kopf aus – und fällt am Ende selbst wie ein gefällter Baum.",
    "abilities": ["Beidhändiger Holzfällerhieb über den Kopf", "Wurzelgeweih und Setzling", "Leuchtende grüne Augen"],
    "sounds": ["rooted_husk/ambient", "rooted_husk/hurt", "rooted_husk/death"],
    "density": 2, "post_geo": finish, "details": light(folds=True), "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 3),
    "clips_absolute": True,
    "materials": [("*", KINDS.material(_paint))],
}
