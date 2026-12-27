"""Witch Boss / Hexenmeisterin: an articulated old witch, drawn with plain box forms at two texels per pixel.

Owner direction: still Minecraft, not horror. So the head keeps the proportions of the vanilla witch (8 x 10 x 8)
with the big nose and its wart, bushy grey brows and simple eyes; limbs are chunky.
Faces -Z, model left = +X, hitbox 1.15 x 1.95. Every part is a real bone:
* posture: pelvis -> waist -> chest in a gentle stoop with a rounded upper back, head kept level;
* head: rounded skull with pointed ears, the hooked nose (+ wart) and a hinged lower jaw with a small chin
  (mutters, cackles, drinks); the open mouth shows a dark roof;
* long pale hair: a cap, three back strands and two side locks, each with a swinging lower segment;
* the tall bent hat: a round brim, a smooth cone with a banded crown and a gold buckle, then four ever
  smaller drooping segments (hat_mid, hat_upper, hat_tip, hat_point), charms on strings under the brim;
* arms: puffed shoulder, upper sleeve, elbow, forearm, a flared bell sleeve with a hanging drape as
  its own cloth bone, wrist with palm, fingers, an index finger and a thumb. The left
  hand points and splays; the right fingers are curled into a fist round the potion;
* robe: laced bodice, a shoulder shawl with V points and a brooch, a round skirt cut into separately
  swinging panels (two in front with a slit that shows the plum underskirt, two sides, one back) with a
  gold-trimmed, worn hem and embroidered moons;
* a leather belt with a buckle, three swinging potion flasks and a pouch;
* legs: thigh, shin (striped stockings), foot with a pointed, curled shoe.

The held potion (Java: HeldItemAnchor.fist("hand_right")) is drawn at bone ``hand_right``, an empty
grip bone inside the right fist that is never rotated: GeckoLib's item layer applies that bone's
rotation a second time, so the wrist (``wrist_right``) does the turning and the item simply follows
the fist. The grip pivot puts the bottle's body in the fist; it stands upright when the X offsets of
arm_right + arm_right_lower + wrist_right sum to -90 (HOLD). Brew poses are FK-solved against the
item layer (neck of the bottle at the right mouth corner beside the nose).
"""
from __future__ import annotations

import math as _m
from functools import cache

from surface import hash01, hexc as _c
from umr_mob import Bone, box, clip, cycle, kf, wave

from mobs._ease import ease_clip_bones, lag_bones, warp_clip_bones
from mobs._folk import Kinds, around, folds, limb, pixels, plate, rag, rod, tag
from mobs._form import blob, egg, finish, light, loft

KINDS = Kinds()

# rest posture (offsets in clips are added to these): a gentle old-woman stoop, head level
R_WAIST, R_CHEST, R_HEAD = 5, 11, -16
R_ARM = (-14, 0, -3)


# ============================================================================== geometry
def _cut(cubes, x0=-99.0, x1=99.0, z0=-99.0, z1=99.0) -> list:
    """The part of ``cubes`` inside a box; slivers under one pixel are left to the neighbouring panel."""
    out = []
    for o, s, *_ in cubes:
        a, b = max(o[0], x0), min(o[0] + s[0], x1)
        c, d = max(o[2], z0), min(o[2] + s[2], z1)
        if b - a >= 1 and d - c >= 1:
            out.append(box(a, o[1], c, b - a, s[1], d - c))
    return out


SKIRT = limb([(1, 0.1), (13, 0)], [(1, 6.3), (3, 5.9), (7, 5.1), (11, 4.5), (13.5, 4.2)], 0.8, 2.5)
UNDER_SKIRT = limb(0, [(1.5, 5.2), (7, 4.3), (13, 3.7)], 0.8, 2.5)
SKULL = egg(28.6, 0, 4.15, 6, 4.15, 4.5, up=5.5)
JAW = egg(25.4, -0.5, 3.8, 3.1, 3.75, 3.2)


def _panels() -> dict[str, list]:
    """The round skirt as panels that overlap a little, so they can swing without opening a gap."""
    skirt = loft(SKIRT, 1, 13.5, -5.5, 5.5)
    return {
        "skirt_front_left": _cut(skirt, x0=1, z1=-1), "skirt_front_right": _cut(skirt, x1=-1, z1=-1),
        "skirt_side_left": _cut(skirt, x0=2.5, z0=-3, z1=3), "skirt_side_right": _cut(skirt, x1=-2.5, z0=-3, z1=3),
        "skirt_back": _cut(skirt, z0=1),
    }


def _flask(x: float, y: float, z: float, r: float, kind: str) -> list:
    """A round flask that hangs by its neck: ``y`` is the top of the cork."""
    return [*tag(kind, blob(x, y - 2.2 - r, z, r, r, r, 2.6)),
            *tag("glass", rod([(x, y - 2.8, z), (x, y - 1, z)], (0.75, 0.6))),
            *tag("cork", box(x - 0.5, y - 1, z - 0.5, 1, 1, 1))]


def _cone(y0: float, y1: float, r0: float, r1: float) -> list:
    """A piece of the hat; it starts a little deeper and narrower inside the piece below."""
    return tag("hat", loft(limb(0, [(y0 - 1.5, r0 - 0.7), (y0, r0), (y1, r1)], 1, 2.2), y0 - 1.5, y1, -r0 - 0.5, r0 + 0.5))


def _string(x: float, y: float, z: float, h: float) -> list:
    return tag("string", box(x - 0.5, y, z, 1, h, 0))


def _arm(side: int) -> list[Bone]:
    """Puffed shoulder, upper sleeve, elbow, forearm in a bell sleeve (own cloth bone), hand."""
    s, x = ("left", 5.5) if side > 0 else ("right", -5.5)
    curl = 0 if side > 0 else -80                  # the right hand is a fist round the potion
    return [
        Bone(f"arm_{s}", "chest", (x, 21, 0), rotation=(R_ARM[0], 0, R_ARM[2] * side), cubes=[
            *tag("sleeve", blob(x, 21, 0, 2.6, 2.4, 2.5, 2.6)),
            *tag("sleeve", loft(limb(0, [(14, 1.7), (17, 1.8), (21, 2.2)], 1), 14, 21, -2.5, 2.5, x))]),
        Bone(f"arm_{s}_lower", f"arm_{s}", (x, 15, 0), rotation=(-6, 0, 0), cubes=tag("skin", loft(limb(0, [(10, 0.9), (12, 1.0), (15.5, 1.2)], 1), 10, 15.5, -1.5, 1.5, x))),
        Bone(f"sleeve_{s}", f"arm_{s}_lower", (x, 15, 0), cubes=[
            *tag("bell", loft(limb([(9.5, 0.3), (15, 0)], [(9.5, 3.0), (11, 2.6), (13.5, 2.0), (16, 1.6)], 1), 9.5, 16, -3, 3.5, x)),
            *tag("drape", loft(limb([(6, 2.6), (10, 1.8)], [(5.8, 0.6), (7.5, 1.4), (10, 2.3)], 0.55), 6, 10.5, 0.5, 3.5, x))]),
        Bone(f"wrist_{s}", f"arm_{s}_lower", (x, 11, 0), cubes=tag("skin", blob(x, 9.4, 0, 1.4, 1.7, 1.6, 2.8))),
        Bone(f"index_{s}", f"wrist_{s}", (x, 8, -1), rotation=(0, 0, curl), cubes=tag("finger", rod([(x, 8.5, -1), (x, 5.4, -1)], (0.6, 0.5)))),
        Bone(f"fingers_{s}", f"wrist_{s}", (x, 8, 0.5), rotation=(0, 0, curl), cubes=[
            *tag("finger", rod([(x, 8.5, 0.2), (x, 5.8, 0.2)], (0.6, 0.5))), *tag("finger", rod([(x, 8.5, 1.3), (x, 6.3, 1.4)], (0.6, 0.5)))]),
        Bone(f"thumb_{s}", f"wrist_{s}", (4 * side, 9, -1), rotation=(0, 0, 0) if side > 0 else (-30, 0, -20),
             cubes=tag("finger", rod([(4.4 * side, 9.4, -1), (4.1 * side, 7, -1.4)], (0.6, 0.5)))),
        # empty grip bone (see module doc); the right one carries the held potion
        Bone(f"hand_{s}", f"wrist_{s}", (4.5 * side, 6, 3.9)),
    ]


def _leg(side: int) -> list[Bone]:
    """Slightly bent knees under the robe, a striped stocking and a curled shoe."""
    s, x = ("left", 2) if side > 0 else ("right", -2)
    return [
        Bone(f"leg_{s}", "hips", (x, 12, 0), rotation=(-6, 0, -2 * side), cubes=tag("thigh", loft(limb(0, [(6.5, 1.5), (12, 1.8)], 1), 6.5, 12, -2, 2, x))),
        Bone(f"leg_{s}_lower", f"leg_{s}", (x, 7, 0), rotation=(10, 0, 0), cubes=tag("stocking", loft(limb(0, [(1, 1.0), (4, 1.3), (7.5, 1.5)], 1), 1, 7.5, -2, 2, x))),
        Bone(f"foot_{s}", f"leg_{s}_lower", (x, 2, 0), rotation=(-4, 0, 2 * side), cubes=[
            *tag("shoe", loft(limb([(0, -0.6), (2.5, 0)], [(0, 1.75), (1.2, 1.7), (3, 1.35)], 1.35, 2.8), 0, 3, -3.5, 2.5, x)),
            *tag("shoe", rod([(x, 0.9, -2.4), (x, 0.8, -4.4), (x, 1.6, -5.4), (x, 2.6, -5.6)], (0.95, 0.7, 0.5, 0.5))),
            *tag("gold", box(x - 1, 1.5, -3, 2, 1, 1))]),
    ]


def _hair(side: int) -> list[Bone]:
    """Two strands of one side, each with a swinging tip."""
    s, x, b = ("left", 4.4, 3) if side > 0 else ("right", -4.4, -3)
    return [
        Bone(f"hair_back_{s}", "head", (b, 32, 4.5), cubes=tag("hair", loft(limb([(21, 4.7), (31, 4)], [(21, 1.5), (26, 1.75), (32, 1.2)], 0.8), 21, 32, 2.5, 6.5, b))),
        Bone(f"hair_back_{s}_tip", f"hair_back_{s}", (b, 22, 4.5), cubes=tag("hair", loft(limb(4.8, [(18, 0.5), (19.5, 1.0), (22.5, 1.45)], 0.8), 18, 22.5, 3, 6.5, b))),
        Bone(f"hair_{s}", "head", (4.5 * side, 31, 0), cubes=tag("hair", loft(limb([(22, 0.6), (31, 0.8)], [(22, 0.9), (26, 1.15), (32, 0.9)], 2.0), 22, 32, -2, 3.5, x))),
        Bone(f"hair_{s}_tip", f"hair_{s}", (4.5 * side, 23, 0), cubes=tag("hair", loft(limb([(18.5, -0.2), (23, 0.6)], [(18.5, 0.5), (20.5, 0.8), (23.5, 0.85)], 1.7), 18.5, 23.5, -2, 3, x))),
    ]


@cache
def bones() -> list[Bone]:
    panel = _panels()
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("hips", "root", (0, 12, 0), cubes=tag("under", loft(limb(0, [(10, 3.6), (13.5, 3.5)], 0.75), 10, 13.5, -3, 3))),
        Bone("skirt_under", "hips", (0, 13, -2.5), cubes=tag("under", _cut(loft(UNDER_SKIRT, 1.5, 13, -4.5, 4.5), -3, 3, z1=-1))),
        Bone("skirt_back", "hips", (0, 13, 3), cubes=tag("robe", panel["skirt_back"])),
        Bone("belt", "hips", (0, 13, 0), cubes=[
            *tag("belt", loft(limb(0, [(12, 4.75), (14, 4.55)], 0.82, 2.5), 12, 14, -4, 4)),
            *tag("buckle", box(-1.5, 11.5, -4.75, 3, 3, 1)),
            # a short strap holds the big flask at her side
            *tag("belt", box(4, 12, 0, 2.5, 1, 1))]),
        Bone("vial_green", "belt", (2.5, 12, -4.5), rotation=(0, 0, 4), cubes=_flask(2.9, 12.5, -5, 1.5, "vial_green")),
        Bone("vial_red", "belt", (-3, 12, -4.5), rotation=(0, 0, -5), cubes=_flask(-3.2, 12.5, -4.9, 1.3, "vial_red")),
        Bone("vial_violet", "belt", (5.5, 12, 0.5), cubes=_flask(6.2, 12.5, 0.5, 1.6, "vial_violet")),
        Bone("pouch", "belt", (-5.5, 12, 1.5), cubes=[
            *tag("pouch", blob(-5.7, 9.7, 1.5, 1.6, 2.2, 2.1, 2.8)), *tag("flap", blob(-5.8, 11, 1.5, 1.8, 1, 2.3, 3)),
            *tag("gold", box(-8.5, 9.75, 1, 1, 1, 1))]),
        # torso: waist, a broader chest, a rounded upper back
        Bone("waist", "hips", (0, 13, 0), rotation=(R_WAIST, 0, 0), cubes=tag("bodice", loft(limb(0, [(13, 4.1), (15.5, 3.7), (18, 4.0)], 0.76, 2.7), 13, 18, -3.5, 3.5))),
        Bone("chest", "waist", (0, 17, 0), rotation=(R_CHEST, 0, 0), cubes=[
            *tag("bodice", loft(limb([(17, 0), (21, 0.4)], [(16.5, 3.8), (20, 4.4), (23, 4.2)], 0.78, 2.7), 16.5, 23, -4, 4.5)),
            *tag("bodice", blob(0, 20.5, 2.6, 3.6, 2.6, 1.9))]),
        Bone("shawl", "chest", (0, 23, 0), cubes=[
            *tag("shawl", loft(egg(21.4, 0.2, 6.3, 2.2, 4.4, 2.5, up=2.6), 19.5, 24, -4.5, 5)),
            *tag("shawl", plate(lambda x, y: y > 17.4 + 0.75 * abs(x), -4, 4, 17, 22, -4.75, -3.5)),
            *tag("shawl", plate(lambda x, y: y > 16.9 + 0.75 * abs(x), -4.5, 4.5, 16.5, 22, 3.75, 5)),
            *tag("brooch", blob(0, 21.2, -4.7, 1.1, 1.1, 0.75, 2.2))]),
        # head: the proportions of the vanilla witch, rounded; the hinged jaw, brows, nose and wart
        Bone("head", "chest", (0, 23, 0), rotation=(R_HEAD, 0, 0), cubes=[
            *tag("skull", loft(SKULL, 25, 33, -4.5, 4.5)),
            *tag("hair", loft(egg(29, 0.6, 4.6, 5, 4.5, 3.4, up=5.5), 24.5, 33, -1.5, 5.5)),
            *[c for s in (1, -1) for c in tag("brow", rod([(0.9 * s, 29.6, -4.1), (2.6 * s, 30, -4.1), (3.6 * s, 30.4, -3.8)], (0.5, 0.5, 0.5)))],
            *[c for s in (1, -1) for c in tag("skin", rod([(3.8 * s, 27.6, -1.6), (5.4 * s, 28.4, -1.3), (6.6 * s, 29.4, -0.9)], (1.1, 0.8, 0.5)))]]),
        Bone("jaw", "head", (0, 25, 3), cubes=[
            *tag("jaw", loft(JAW, 22.5, 25, -4.5, 3.5)), *tag("jaw", blob(0, 23, -4, 1.5, 0.9, 1.0, 2.2))]),
        Bone("nose", "head", (0, 27, -4), cubes=[
            *tag("nose", rod([(0, 28.6, -4), (0, 27, -5), (0, 25.4, -6), (0, 24.2, -6.2)], (0.6, 1.0, 1.15, 0.75))),
            *tag("wart", box(0.75, 25.5, -6.75, 1, 1, 1))]),
        Bone("hair_back_mid", "head", (0, 32, 4.5), cubes=tag("hair", loft(limb([(20, 5.2), (31, 4.4)], [(20, 1.9), (26, 2.4), (32, 2)], 0.7), 20, 32, 2.5, 7))),
        Bone("hair_back_mid_tip", "hair_back_mid", (0, 21, 4.5), cubes=tag("hair", loft(limb(5.3, [(15.5, 0.5), (18, 1.2), (21.5, 1.85)], 0.7), 15.5, 21.5, 3.5, 7))),
        # hat: brim, banded crown, four ever smaller drooping segments
        Bone("hat", "head", (0, 33, 0), cubes=[
            *tag("brim", loft(egg(33.5, 0, 7.6, 1.2, 7.6, 2.2), 33, 34, -8, 8)),
            *tag("brim", loft(lambda y, z: max(0.0, 5.9 ** 2 - z * z) ** 0.5, 33.5, 34.5, -6, 6)),
            *_cone(34, 38, 4.7, 3.7), *tag("band", loft(limb(0, [(34, 5.1), (36, 4.7)], 1, 2.2), 34, 36, -5.5, 5.5)),
            *tag("buckle", box(-1.5, 33.75, -5.75, 3, 3, 1))]),
        Bone("hat_mid", "hat", (0, 38, 0), rotation=(-12, 0, 6), cubes=_cone(37.5, 41.5, 3.8, 2.8)),
        Bone("hat_upper", "hat_mid", (0, 41.5, 0), rotation=(-14, 0, 7), cubes=_cone(41, 44, 2.9, 2.0)),
        Bone("hat_tip", "hat_upper", (0, 44, 0), rotation=(-22, 0, 9), cubes=_cone(43.5, 46.5, 2.1, 1.3)),
        Bone("hat_point", "hat_tip", (0, 46.5, 0), rotation=(-34, 0, 12), cubes=tag("hat", rod([(0, 45.5, 0), (0, 46.5, 0), (0, 49.5, 0)], (1.0, 1.1, 0.5)))),
        # charms on strings: a glowing crystal, a fang, a gold coin
        Bone("charm_left", "hat", (5.5, 33, -5), rotation=(0, 45, 0), cubes=[*_string(5.5, 31, -5, 2), *tag("crystal", rod([(5.5, 31.5, -5), (5.5, 30.3, -5), (5.5, 28.8, -5)], (0.5, 0.7, 0.5)))]),
        Bone("charm_right", "hat", (-5.5, 33, -5), rotation=(0, -45, 0), cubes=[*_string(-5.5, 31, -5, 2), *tag("fang", rod([(-5.5, 31.4, -5), (-5.5, 30.4, -5), (-5.5, 29, -5.3)], (0.6, 0.5, 0.5)))]),
        Bone("charm_back", "hat", (0, 33, 6.5), cubes=[*_string(0, 30.5, 6.75, 2.5), *tag("gold", plate(lambda x, y: x * x + (y - 29.4) ** 2 < 1.7, -1.5, 1.5, 28, 31, 6.25, 7.25))]),
    ]
    for side, s, px in ((1, "left", 1), (-1, "right", -1)):
        out += [Bone(f"skirt_front_{s}", "hips", (2.5 * px, 13, -3), cubes=tag("robe", panel[f"skirt_front_{s}"])),
                Bone(f"skirt_side_{s}", "hips", (4 * px, 13, 0), cubes=tag("robe", panel[f"skirt_side_{s}"])),
                *_hair(side), *_arm(side), *_leg(side)]
    return KINDS.strip(out)


# ============================================================================== clips
# Potion hold: the X offsets of arm_right + arm_right_lower + wrist_right sum to -90 (the rest
# posture of the chain sums to 0), so the bottle in the fist stands upright; forearm about level.
HOLD_ARM, HOLD_LOWER, HOLD_WRIST = [-6, 4, -3], [-84, 0, 0], [0, 0, 0]
# Drinking (FK-solved with GeckoLib's item layer, see module doc): lift at 0.35, drink 0.5..0.9.
BREW_ARM_LIFT, BREW_LOWER_LIFT, BREW_WRIST_LIFT = [-71, 6, 6], [-74, 0, 0], [7, -52, 10]
BREW_ARM, BREW_LOWER, BREW_WRIST = [-98, 25, 11], [-63, 0, 0], [-14, -30, -5]
HOLD_KEYS = {"arm_right": HOLD_ARM, "arm_right_lower": HOLD_LOWER, "wrist_right": HOLD_WRIST}


def _from_hold(bones: dict, length: float) -> dict:
    """Start and end an action clip in the potion hold."""
    for name, hold in HOLD_KEYS.items():
        track = bones.setdefault(name, {}).get("rotation")
        if not track:
            bones[name]["rotation"] = kf({0: hold, length: hold})
            continue
        keys = {float(t): v for t, v in track.items()}
        times = sorted(keys)
        keys[times[0]] = hold
        keys[times[-1]] = hold
        bones[name]["rotation"] = kf(keys)
    return bones


def _k(points: dict, ch: str = "rotation") -> dict:
    return {ch: kf(points)}


def _hold_cycle(period: float, steps: int, body_pitch) -> dict:
    """Right arm in the potion hold; the wrist cancels the torso's pitch so the bottle stays upright."""
    return {"arm_right": {"rotation": cycle(period, steps, lambda ph: [HOLD_ARM[0] + 2 * wave(ph, 0.4), HOLD_ARM[1], HOLD_ARM[2]])},
            "arm_right_lower": {"rotation": cycle(period, steps, lambda ph: [HOLD_LOWER[0] - 2 * wave(ph, 0.4), 0, 0])},
            "wrist_right": {"rotation": cycle(period, steps, lambda ph: [-body_pitch(ph), 0, 0])}}


def clips() -> dict:
    # ---------------------------------------------------------------- idle: breathing, sway, glances
    L = 4.0
    breath = lambda ph: 1.6 * wave(2 * ph)                    # two breaths per loop (chest + waist)
    idle = {
        "hips": {"rotation": cycle(L, 12, lambda ph: [0, 0, 1.5 * wave(ph)])},
        "waist": {"rotation": cycle(L, 12, lambda ph: [0.6 * wave(2 * ph, 0.1), 0, -1 * wave(ph)])},
        "chest": {"rotation": cycle(L, 12, lambda ph: [breath(ph), 0, -0.6 * wave(ph, 0.1)])},
        # head: glance left, back, glance right, a little cock of the head
        "head": _k({0: [0, 0, 0], 0.5: [0, 0, 0], 0.8: [-3, 28, 4], 1.4: [-2, 26, 5], 1.7: [0, 0, 0],
                    2.3: [2, 0, 0], 2.6: [-1, -24, -6], 3.2: [0, -22, -5], 3.6: [0, 0, 0], L: [0, 0, 0]}),
        # muttering: the jaw works twice
        "jaw": _k({0: [0, 0, 0], 1.0: [0, 0, 0], 1.1: [7, 0, 0], 1.2: [2, 0, 0], 1.3: [6, 0, 0], 1.42: [0, 0, 0],
                   2.8: [0, 0, 0], 2.9: [8, 0, 0], 3.05: [1, 0, 0], 3.15: [5, 0, 0], 3.3: [0, 0, 0], L: [0, 0, 0]}),
        "arm_left": {"rotation": cycle(L, 12, lambda ph: [-4 + 2 * wave(ph, 0.2), 0, 1.5 * wave(ph)])},
        "arm_left_lower": {"rotation": cycle(L, 12, lambda ph: [-16 + 3 * wave(ph, 0.3), 0, 0])},
        "wrist_left": {"rotation": cycle(L, 12, lambda ph: [6 + 3 * wave(ph, 0.4), 0, -3])},
        # fidgeting fingers: they rub and curl one after the other
        "index_left": {"rotation": cycle(L / 2, 8, lambda ph: [-10 - 14 * max(0.0, wave(ph)), 0, 8 * max(0.0, wave(ph))])},
        "fingers_left": {"rotation": cycle(L / 2, 8, lambda ph: [-6 - 16 * max(0.0, wave(ph, -0.15)), 0, 10 * max(0.0, wave(ph, -0.15))])},
        "thumb_left": {"rotation": cycle(L / 2, 8, lambda ph: [-4 - 12 * max(0.0, wave(ph, -0.3)), 0, 10 * max(0.0, wave(ph, -0.3))])},
        "sleeve_left": {"rotation": cycle(L, 12, lambda ph: [2 * wave(ph, 0.35), 0, 0])},
        "sleeve_right": {"rotation": cycle(L, 12, lambda ph: [2 * wave(ph, 0.6), 0, 0])},
        "skirt_back": {"rotation": cycle(L, 12, lambda ph: [1 * wave(ph, 0.3), 0, 0])},
        "skirt_side_left": {"rotation": cycle(L, 12, lambda ph: [0, 0, -1.2 * wave(ph, 0.2)])},
        "skirt_side_right": {"rotation": cycle(L, 12, lambda ph: [0, 0, -1.2 * wave(ph, 0.2)])},
        "hat_mid": {"rotation": cycle(L, 12, lambda ph: [1 * wave(ph, 0.3), 0, 1 * wave(ph)])},
        "hat_upper": {"rotation": cycle(L, 12, lambda ph: [2 * wave(ph, 0.4), 0, 2 * wave(ph, 0.1)])},
        "hat_tip": {"rotation": cycle(L, 12, lambda ph: [3 * wave(ph, 0.5), 0, 3 * wave(ph, 0.2)])},
        "hat_point": {"rotation": cycle(L, 12, lambda ph: [5 * wave(ph, 0.6), 0, 5 * wave(ph, 0.3)])},
        "vial_green": {"rotation": cycle(L, 12, lambda ph: [2 * wave(ph, 0.2), 0, 2 * wave(ph, 0.1)])},
        "vial_red": {"rotation": cycle(L, 12, lambda ph: [2 * wave(ph, 0.4), 0, 2 * wave(ph, 0.3)])},
        "vial_violet": {"rotation": cycle(L, 12, lambda ph: [0, 0, 3 * wave(ph, 0.15)])},
        "pouch": {"rotation": cycle(L, 12, lambda ph: [0, 0, -2 * wave(ph, 0.25)])},
    }
    for name, off in (("hair_back_mid", 0.1), ("hair_back_left", 0.25), ("hair_back_right", 0.0),
                      ("hair_left", 0.35), ("hair_right", 0.6)):
        idle[name] = {"rotation": cycle(L, 12, lambda ph, off=off: [1.5 * wave(ph, off), 0, 1.2 * wave(ph, off + 0.25)])}
        idle[f"{name}_tip"] = {"rotation": cycle(L, 12, lambda ph, off=off: [2.5 * wave(ph, off - 0.12), 0, 2 * wave(ph, off + 0.1)])}
    for name, off in (("charm_left", 0.1), ("charm_right", 0.6), ("charm_back", 0.35)):
        idle[name] = {"rotation": cycle(L, 12, lambda ph, off=off: [5 * wave(ph, off), 0, 3 * wave(ph, off + 0.3)])}
    idle.update(_hold_cycle(L, 12, lambda ph: breath(ph) + 0.6 * wave(2 * ph, 0.1)))

    # ---------------------------------------------------------------- walk: an old woman's hobble
    # The right (bad) leg takes a shorter, stiffer step; she dips onto the left (good) leg. The knee
    # folds in the swing phase, the foot rolls heel to toe, hips twist against the shoulders.
    P = 1.4
    sw = lambda ph, off=0.0: max(0.0, _m.sin(2 * _m.pi * (ph - 0.25 + off)))  # swing phase of a leg
    walk = {
        "leg_left": {"rotation": cycle(P, 12, lambda ph: [-18 * wave(ph), 0, 0])},
        "leg_right": {"rotation": cycle(P, 12, lambda ph: [12 * wave(ph), 0, 0])},
        "leg_left_lower": {"rotation": cycle(P, 12, lambda ph: [34 * sw(ph, 0.5), 0, 0])},
        "leg_right_lower": {"rotation": cycle(P, 12, lambda ph: [22 * sw(ph), 0, 0])},
        "foot_left": {"rotation": cycle(P, 12, lambda ph: [10 * wave(ph, 0.05) - 12 * sw(ph, 0.5), 0, 0])},
        "foot_right": {"rotation": cycle(P, 12, lambda ph: [-8 * wave(ph, 0.05) - 8 * sw(ph), 0, 0])},
        "hips": {"rotation": cycle(P, 12, lambda ph: [0, 6 * wave(ph), 3 * wave(ph, 0.05)])},
        "root": {"position": cycle(P, 12, lambda ph: [0, 0.6 * max(0.0, wave(ph, 0.25)) - 0.9 * max(0.0, -wave(ph, 0.25)), 0])},
        "waist": {"rotation": cycle(P, 12, lambda ph: [1 + 1.5 * wave(2 * ph, 0.1), -3 * wave(ph), -1.5 * wave(ph, 0.05)])},
        "chest": {"rotation": cycle(P, 12, lambda ph: [2 + 1.5 * wave(2 * ph, 0.15), -5 * wave(ph), -2 * wave(ph, 0.1)])},
        "head": {"rotation": cycle(P, 12, lambda ph: [-1.5 * wave(2 * ph, 0.25), 6 * wave(ph), 2.5 * wave(ph, 0.15)])},
        "jaw": {"rotation": cycle(P, 12, lambda ph: [2 + 2 * max(0.0, wave(2 * ph, 0.3)), 0, 0])},
        "arm_left": {"rotation": cycle(P, 12, lambda ph: [16 * wave(ph), 0, 2])},
        "arm_left_lower": {"rotation": cycle(P, 12, lambda ph: [-18 - 12 * max(0.0, -wave(ph, -0.1)), 0, 0])},
        "wrist_left": {"rotation": cycle(P, 12, lambda ph: [10 * wave(ph, -0.2), 0, -3])},
        "sleeve_left": {"rotation": cycle(P, 12, lambda ph: [6 + 6 * wave(ph, -0.15), 0, 0])},
        "sleeve_right": {"rotation": cycle(P, 12, lambda ph: [4 + 3 * wave(2 * ph, -0.1), 0, 0])},
        "index_left": {"rotation": cycle(P, 12, lambda ph: [6 * wave(ph, -0.3), 0, 0])},
        "fingers_left": {"rotation": cycle(P, 12, lambda ph: [7 * wave(ph, -0.35), 0, 0])},
        "thumb_left": {"rotation": cycle(P, 12, lambda ph: [6 * wave(ph, -0.4), 0, 0])},
        # skirt: the front panels are kicked by the knees, the back panel trails, the sides sway
        "skirt_front_left": {"rotation": cycle(P, 12, lambda ph: [-14 * max(0.0, -wave(ph, -0.05)), 0, 0])},
        "skirt_front_right": {"rotation": cycle(P, 12, lambda ph: [-10 * max(0.0, wave(ph, -0.05)), 0, 0])},
        "skirt_under": {"rotation": cycle(P, 12, lambda ph: [-4 * abs(wave(ph, -0.05)), 0, 0])},
        "skirt_back": {"rotation": cycle(P, 12, lambda ph: [8 + 4 * wave(2 * ph, -0.1), 0, 2 * wave(ph, -0.1)])},
        "skirt_side_left": {"rotation": cycle(P, 12, lambda ph: [3 * wave(ph, -0.1), 0, -4 * max(0.0, wave(ph, -0.15))])},
        "skirt_side_right": {"rotation": cycle(P, 12, lambda ph: [-3 * wave(ph, -0.1), 0, 4 * max(0.0, -wave(ph, -0.15))])},
        "hat_mid": {"rotation": cycle(P, 12, lambda ph: [2 * wave(2 * ph, -0.1), 0, 1.5 * wave(ph)])},
        "hat_upper": {"rotation": cycle(P, 12, lambda ph: [3 * wave(2 * ph, -0.2), 0, 2.5 * wave(ph, -0.1)])},
        "hat_tip": {"rotation": cycle(P, 12, lambda ph: [5 * wave(2 * ph, -0.3), 0, 4 * wave(ph, -0.2)])},
        "hat_point": {"rotation": cycle(P, 12, lambda ph: [8 * wave(2 * ph, -0.4), 0, 6 * wave(ph, -0.3)])},
        "vial_green": {"rotation": cycle(P, 12, lambda ph: [6 * wave(2 * ph, -0.2), 0, 5 * wave(ph, -0.15)])},
        "vial_red": {"rotation": cycle(P, 12, lambda ph: [6 * wave(2 * ph, -0.3), 0, 5 * wave(ph, -0.35)])},
        "vial_violet": {"rotation": cycle(P, 12, lambda ph: [8 * wave(ph, -0.2), 0, 3 * wave(2 * ph, -0.2)])},
        "pouch": {"rotation": cycle(P, 12, lambda ph: [-8 * wave(ph, -0.2), 0, -3 * wave(2 * ph, -0.2)])},
    }
    for name, off in (("hair_back_mid", 0.1), ("hair_back_left", 0.2), ("hair_back_right", 0.0),
                      ("hair_left", 0.3), ("hair_right", 0.5)):
        walk[name] = {"rotation": cycle(P, 12, lambda ph, off=off: [4 + 3 * wave(2 * ph, -0.1 - off / 4), 0, 3 * wave(ph, -off)])}
        walk[f"{name}_tip"] = {"rotation": cycle(P, 12, lambda ph, off=off: [3 + 5 * wave(2 * ph, -0.25 - off / 4), 0, 4 * wave(ph, -0.15 - off)])}
    for name, off in (("charm_left", 0.0), ("charm_right", 0.5), ("charm_back", 0.25)):
        walk[name] = {"rotation": cycle(P, 12, lambda ph, off=off: [10 * wave(2 * ph, off - 0.2), 0, 8 * wave(ph, off)])}
    walk.update(_hold_cycle(P, 12, lambda ph: 3 + 1.5 * wave(2 * ph, 0.1) + 1.5 * wave(2 * ph, 0.15)))

    # ---------------------------------------------------------------- attack: overhead smash with the potion arm
    T1, T2, T3, T4 = 0.22, 0.34, 0.45, 0.7
    strike = {
        "arm_right": _k({0: HOLD_ARM, T1: [-165, -10, 18], T2: [-40, 15, -6], T3: [-30, 10, -4], T4: HOLD_ARM}),
        "arm_right_lower": _k({0: HOLD_LOWER, T1: [-55, 0, 0], T2: [-8, 0, 0], T3: [-14, 0, 0], T4: HOLD_LOWER}),
        "wrist_right": _k({0: HOLD_WRIST, T1: [-25, 0, 0], T2: [15, 0, 0], T3: [5, 0, 0], T4: HOLD_WRIST}),
        "waist": _k({0: [0, 0, 0], T1: [-6, 12, 0], T2: [8, -14, 0], T3: [6, -8, 0], T4: [0, 0, 0]}),
        "chest": _k({0: [0, 0, 0], T1: [-8, 10, 0], T2: [12, -10, 0], T3: [9, -5, 0], T4: [0, 0, 0]}),
        "head": _k({0: [0, 0, 0], T1: [-6, -8, 0], T2: [4, 8, 0], T3: [0, 4, 0], T4: [0, 0, 0]}),
        "jaw": _k({0: [0, 0, 0], T1: [6, 0, 0], T2: [22, 0, 0], T3: [14, 0, 0], T4: [0, 0, 0]}),
        "arm_left": _k({0: [0, 0, 0], T1: [18, 0, -10], T2: [-24, 0, -6], T3: [-16, 0, -4], T4: [0, 0, 0]}),
        "arm_left_lower": _k({0: [0, 0, 0], T1: [-30, 0, 0], T2: [-10, 0, 0], T4: [0, 0, 0]}),
        "index_left": _k({0: [0, 0, 0], T2: [-20, 0, 18], T4: [0, 0, 0]}),
        "thumb_left": _k({0: [0, 0, 0], T2: [-20, 0, -14], T4: [0, 0, 0]}),
        "leg_left": _k({0: [0, 0, 0], T1: [6, 0, 0], T2: [-14, 0, 0], T4: [0, 0, 0]}),
        "leg_left_lower": _k({0: [0, 0, 0], T2: [16, 0, 0], T4: [0, 0, 0]}),
        "sleeve_right": _k({0: [0, 0, 0], T1: [20, 0, 0], T2: [-30, 0, 0], T3: [12, 0, 0], T4: [0, 0, 0]}),
        "skirt_front_left": _k({0: [0, 0, 0], T2: [-10, 0, 0], T4: [0, 0, 0]}),
        "skirt_back": _k({0: [0, 0, 0], T2: [10, 0, 0], T4: [0, 0, 0]}),
        "hat_tip": _k({0: [0, 0, 0], T1: [-10, 0, 0], T2: [16, 0, 0], T3: [-6, 0, 0], T4: [0, 0, 0]}),
        "hat_point": _k({0: [0, 0, 0], T1: [-18, 0, 0], T2: [28, 0, 0], T3: [-10, 0, 0], T4: [0, 0, 0]}),
        "hair_back_mid": _k({0: [0, 0, 0], T1: [6, 0, 0], T2: [-6, 0, 0], T4: [0, 0, 0]}),
        "hair_back_mid_tip": _k({0: [0, 0, 0], T2: [10, 0, 0], T3: [-6, 0, 0], T4: [0, 0, 0]}),
    }

    # ---------------------------------------------------------------- pulse: crouch, then fling everything out
    A, B, E = 0.35, 0.5, 1.0
    pulse = {
        "root": _k({0: [0, 0, 0], A: [0, -1.2, 0], B: [0, 0.6, 0], 0.7: [0, 0, 0], E: [0, 0, 0]}, "position"),
        "leg_left": _k({0: [0, 0, 0], A: [-14, 0, 0], B: [4, 0, -4], E: [0, 0, 0]}),
        "leg_right": _k({0: [0, 0, 0], A: [-14, 0, 0], B: [4, 0, 4], E: [0, 0, 0]}),
        "leg_left_lower": _k({0: [0, 0, 0], A: [26, 0, 0], B: [-6, 0, 0], E: [0, 0, 0]}),
        "leg_right_lower": _k({0: [0, 0, 0], A: [26, 0, 0], B: [-6, 0, 0], E: [0, 0, 0]}),
        "foot_left": _k({0: [0, 0, 0], A: [-10, 0, 0], B: [2, 0, 0], E: [0, 0, 0]}),
        "foot_right": _k({0: [0, 0, 0], A: [-10, 0, 0], B: [2, 0, 0], E: [0, 0, 0]}),
        "waist": _k({0: [0, 0, 0], A: [10, 0, 0], B: [-14, 0, 0], 0.75: [-8, 0, 0], E: [0, 0, 0]}),
        "chest": _k({0: [0, 0, 0], A: [12, 0, 0], B: [-18, 0, 0], 0.75: [-10, 0, 0], E: [0, 0, 0]}),
        "head": _k({0: [0, 0, 0], A: [12, 0, 0], B: [-20, 0, 0], 0.75: [-12, 0, 0], E: [0, 0, 0]}),
        "jaw": _k({0: [0, 0, 0], A: [2, 0, 0], B: [28, 0, 0], 0.75: [22, 0, 0], E: [0, 0, 0]}),
        "arm_left": _k({0: [0, 0, 0], A: [-30, 0, 20], B: [-10, 0, -100], 0.75: [-12, 0, -90], E: [0, 0, 0]}),
        "arm_right": _k({0: HOLD_ARM, A: [-30, 0, -20], B: [-10, 0, 100], 0.75: [-12, 0, 90], E: HOLD_ARM}),
        "arm_left_lower": _k({0: [0, 0, 0], A: [-70, 0, 0], B: [-4, 0, 0], E: [0, 0, 0]}),
        "arm_right_lower": _k({0: HOLD_LOWER, A: [-70, 0, 0], B: [-4, 0, 0], E: HOLD_LOWER}),
        "wrist_left": _k({0: [0, 0, 0], A: [-20, 0, 0], B: [0, 0, 20], E: [0, 0, 0]}),
        "index_left": _k({0: [0, 0, 0], A: [-40, 0, 0], B: [-10, 0, 25], E: [0, 0, 0]}),
        "fingers_left": _k({0: [0, 0, 0], A: [-40, 0, 0], B: [0, 0, 10], E: [0, 0, 0]}),
        "thumb_left": _k({0: [0, 0, 0], A: [-40, 0, 0], B: [10, 0, 0], E: [0, 0, 0]}),
        "sleeve_left": _k({0: [0, 0, 0], A: [-10, 0, 0], B: [30, 0, 0], 0.7: [-8, 0, 0], E: [0, 0, 0]}),
        "sleeve_right": _k({0: [0, 0, 0], A: [-10, 0, 0], B: [30, 0, 0], 0.7: [-8, 0, 0], E: [0, 0, 0]}),
        "skirt_front_left": _k({0: [0, 0, 0], A: [2, 0, 0], B: [-26, 0, -6], 0.75: [-10, 0, -2], E: [0, 0, 0]}),
        "skirt_front_right": _k({0: [0, 0, 0], A: [2, 0, 0], B: [-26, 0, 6], 0.75: [-10, 0, 2], E: [0, 0, 0]}),
        "skirt_back": _k({0: [0, 0, 0], A: [-2, 0, 0], B: [26, 0, 0], 0.75: [10, 0, 0], E: [0, 0, 0]}),
        "skirt_side_left": _k({0: [0, 0, 0], B: [0, 0, -24], 0.75: [0, 0, -8], E: [0, 0, 0]}),
        "skirt_side_right": _k({0: [0, 0, 0], B: [0, 0, 24], 0.75: [0, 0, 8], E: [0, 0, 0]}),
        "hat_mid": _k({0: [0, 0, 0], B: [10, 0, 0], E: [0, 0, 0]}),
        "hat_tip": _k({0: [0, 0, 0], B: [24, 0, 0], 0.75: [-8, 0, 0], E: [0, 0, 0]}),
        "hat_point": _k({0: [0, 0, 0], B: [38, 0, 0], 0.75: [-12, 0, 0], E: [0, 0, 0]}),
    }
    for name in ("hair_back_mid", "hair_back_left", "hair_back_right"):
        pulse[name] = _k({0: [0, 0, 0], B: [30, 0, 0], 0.75: [12, 0, 0], E: [0, 0, 0]})
        pulse[name + "_tip"] = _k({0: [0, 0, 0], B: [20, 0, 0], 0.75: [-6, 0, 0], E: [0, 0, 0]})
    for name, s in (("hair_left", -1), ("hair_right", 1)):
        pulse[name] = _k({0: [0, 0, 0], B: [20, 0, 18 * s], E: [0, 0, 0]})
    _from_hold(pulse, E)

    # ---------------------------------------------------------------- summon: arms up in a V, cackling
    U, H, E = 0.5, 1.1, 1.5
    cackle = {0: [0, 0, 0], U: [10, 0, 0], 0.62: [24, 0, 0], 0.72: [12, 0, 0], 0.82: [26, 0, 0], 0.92: [12, 0, 0],
              1.02: [24, 0, 0], H: [16, 0, 0], E: [0, 0, 0]}
    summon = {
        "root": _k({0: [0, 0, 0], U: [0, 1.5, 0], H: [0, 2, 0], 1.3: [0, -0.4, 0], E: [0, 0, 0]}, "position"),
        "foot_left": _k({0: [0, 0, 0], U: [22, 0, 0], H: [26, 0, 0], 1.3: [0, 0, 0], E: [0, 0, 0]}),
        "foot_right": _k({0: [0, 0, 0], U: [22, 0, 0], H: [26, 0, 0], 1.3: [0, 0, 0], E: [0, 0, 0]}),
        "leg_left": _k({0: [0, 0, 0], U: [6, 0, 0], H: [6, 0, 0], E: [0, 0, 0]}),
        "leg_right": _k({0: [0, 0, 0], U: [6, 0, 0], H: [6, 0, 0], E: [0, 0, 0]}),
        "leg_left_lower": _k({0: [0, 0, 0], U: [-12, 0, 0], H: [-12, 0, 0], E: [0, 0, 0]}),
        "leg_right_lower": _k({0: [0, 0, 0], U: [-12, 0, 0], H: [-12, 0, 0], E: [0, 0, 0]}),
        "waist": _k({0: [0, 0, 0], U: [-8, 0, 0], H: [-10, 0, 0], E: [0, 0, 0]}),
        "chest": _k({0: [0, 0, 0], U: [-14, 0, 0], H: [-16, 0, 0], E: [0, 0, 0]}),
        "head": _k({0: [0, 0, 0], U: [-14, 0, 0], H: [-20, 0, 0], E: [0, 0, 0]}),
        "jaw": _k(cackle),
        "arm_left": _k({0: [0, 0, 0], U: [-150, 0, 30], H: [-158, 0, 34], E: [0, 0, 0]}),
        "arm_right": _k({0: HOLD_ARM, U: [-150, 0, -30], H: [-158, 0, -34], E: HOLD_ARM}),
        "arm_left_lower": _k({0: [0, 0, 0], U: [-24, 0, 0], H: [-12, 0, 0], E: [0, 0, 0]}),
        "arm_right_lower": _k({0: HOLD_LOWER, U: [-24, 0, 0], H: [-12, 0, 0], E: HOLD_LOWER}),
        "wrist_left": _k({0: [0, 0, 0], U: [10, 0, 0], H: [20, 0, 0], E: [0, 0, 0]}),
        "wrist_right": _k({0: HOLD_WRIST, U: [10, 0, 0], H: [20, 0, 0], E: HOLD_WRIST}),
        "index_left": _k({0: [0, 0, 0], U: [-15, 0, 22], H: [-20, 0, 26], E: [0, 0, 0]}),
        "fingers_left": _k({0: [0, 0, 0], U: [-10, 0, 6], H: [-12, 0, 8], E: [0, 0, 0]}),
        "thumb_left": _k({0: [0, 0, 0], U: [-15, 0, -14], H: [-18, 0, -18], E: [0, 0, 0]}),
        "sleeve_left": _k({0: [0, 0, 0], U: [-20, 0, 0], H: [-14, 0, 0], E: [0, 0, 0]}),
        "sleeve_right": _k({0: [0, 0, 0], U: [-20, 0, 0], H: [-14, 0, 0], E: [0, 0, 0]}),
        "hat_tip": _k({0: [0, 0, 0], U: [10, 0, 0], H: [14, 0, 0], E: [0, 0, 0]}),
        "hat_point": _k({0: [0, 0, 0], U: [16, 0, 0], H: [22, 0, 0], 1.3: [-8, 0, 0], E: [0, 0, 0]}),
        "skirt_back": _k({0: [0, 0, 0], U: [-4, 0, 0], 1.3: [6, 0, 0], E: [0, 0, 0]}),
    }
    for name in ("hair_back_mid", "hair_back_left", "hair_back_right"):
        summon[name] = _k({0: [0, 0, 0], U: [12, 0, 0], H: [16, 0, 0], E: [0, 0, 0]})
    _from_hold(summon, E)

    # ---------------------------------------------------------------- brew: lift the potion to the mouth and drink
    brew = {
        "arm_right": _k({0: HOLD_ARM, 0.35: BREW_ARM_LIFT, 0.5: BREW_ARM, 0.9: BREW_ARM, 1.2: HOLD_ARM}),
        "arm_right_lower": _k({0: HOLD_LOWER, 0.35: BREW_LOWER_LIFT, 0.5: BREW_LOWER, 0.9: BREW_LOWER, 1.2: HOLD_LOWER}),
        "wrist_right": _k({0: HOLD_WRIST, 0.35: BREW_WRIST_LIFT, 0.5: BREW_WRIST, 0.9: BREW_WRIST, 1.2: HOLD_WRIST}),
        "head": _k({0: [0, 0, 0], 0.35: [-8, 0, 0], 0.5: [-24, 0, 0], 0.7: [-26, 0, 0], 0.9: [-27, 0, 0], 1.2: [0, 0, 0]}),
        "jaw": _k({0: [0, 0, 0], 0.35: [8, 0, 0], 0.5: [14, 0, 0], 0.9: [14, 0, 0], 1.0: [2, 0, 0], 1.2: [0, 0, 0]}),
        "chest": _k({0: [0, 0, 0], 0.35: [-4, 0, 0], 0.5: [-8, 0, 0], 0.9: [-9, 0, 0], 1.2: [0, 0, 0]}),
        "arm_left": _k({0: [0, 0, 0], 0.35: [-8, 0, -12], 0.9: [-10, 0, -14], 1.2: [0, 0, 0]}),
        "arm_left_lower": _k({0: [0, 0, 0], 0.35: [-50, 0, 0], 0.9: [-55, 0, 0], 1.2: [0, 0, 0]}),
        "hair_back_mid": _k({0: [0, 0, 0], 0.9: [10, 0, 0], 1.2: [0, 0, 0]}),
        "hair_back_left": _k({0: [0, 0, 0], 0.9: [8, 0, 0], 1.2: [0, 0, 0]}),
        "hair_back_right": _k({0: [0, 0, 0], 0.9: [8, 0, 0], 1.2: [0, 0, 0]}),
        "hat_point": _k({0: [0, 0, 0], 0.5: [14, 0, 0], 0.9: [18, 0, 0], 1.05: [-6, 0, 0], 1.2: [0, 0, 0]}),
        "sleeve_right": _k({0: [0, 0, 0], 0.35: [20, 0, 0], 0.5: [30, 0, 0], 0.9: [30, 0, 0], 1.2: [0, 0, 0]}),
    }

    # ---------------------------------------------------------------- curse: the left hand points, the fingers splay
    E = 1.0
    curse = {
        "arm_left": _k({0: [0, 0, 0], 0.2: [-70, 0, 0], 0.32: [-100, -6, 0], 0.8: [-96, -6, 0], E: [0, 0, 0]}),
        "arm_left_lower": _k({0: [0, 0, 0], 0.2: [-40, 0, 0], 0.32: [0, 0, 0], 0.8: [-4, 0, 0], E: [0, 0, 0]}),
        "wrist_left": _k({0: [0, 0, 0], 0.32: [10, 0, 0], 0.8: [6, 0, 0], E: [0, 0, 0]}),
        "index_left": _k({0: [0, 0, 0], 0.32: [-12, 0, 0], 0.8: [-10, 0, 0], E: [0, 0, 0]}),
        "fingers_left": _k({0: [0, 0, 0], 0.32: [20, 0, 28], 0.8: [24, 0, 30], E: [0, 0, 0]}),
        "thumb_left": _k({0: [0, 0, 0], 0.32: [30, 0, -30], 0.8: [34, 0, -32], E: [0, 0, 0]}),
        "sleeve_left": _k({0: [0, 0, 0], 0.32: [40, 0, 0], 0.45: [28, 0, 0], 0.8: [34, 0, 0], E: [0, 0, 0]}),
        "arm_right": _k({0: HOLD_ARM, 0.3: [6, 6, 10], 0.8: [4, 6, 10], E: HOLD_ARM}),
        "arm_right_lower": _k({0: HOLD_LOWER, 0.3: [-90, 0, 0], 0.8: [-88, 0, 0], E: HOLD_LOWER}),
        "wrist_right": _k({0: HOLD_WRIST, 0.3: [-6, 0, 0], 0.8: [-6, 0, 0], E: HOLD_WRIST}),
        "waist": _k({0: [0, 0, 0], 0.3: [2, 5, 0], E: [0, 0, 0]}),
        "chest": _k({0: [0, 0, 0], 0.3: [4, 8, 0], 0.8: [4, 7, 0], E: [0, 0, 0]}),
        "head": _k({0: [0, 0, 0], 0.3: [-2, -12, -6], 0.8: [-2, -11, -6], E: [0, 0, 0]}),
        "jaw": _k({0: [0, 0, 0], 0.3: [16, 0, 0], 0.42: [6, 0, 0], 0.52: [18, 0, 0], 0.62: [6, 0, 0],
                   0.72: [16, 0, 0], 0.85: [4, 0, 0], E: [0, 0, 0]}),
        "leg_left": _k({0: [0, 0, 0], 0.3: [-12, 0, 0], E: [0, 0, 0]}),
        "leg_left_lower": _k({0: [0, 0, 0], 0.3: [10, 0, 0], E: [0, 0, 0]}),
        "skirt_front_left": _k({0: [0, 0, 0], 0.3: [-10, 0, 0], E: [0, 0, 0]}),
        "hat_point": _k({0: [0, 0, 0], 0.3: [-14, 0, 0], 0.45: [10, 0, 0], E: [0, 0, 0]}),
    }
    _from_hold(curse, E)

    # ---------------------------------------------------------------- hurt: flinch with a squawk
    hurt = {
        "chest": _k({0: [0, 0, 0], 0.08: [-10, 10, 0], 0.18: [4, -5, 0], 0.3: [0, 0, 0]}),
        "waist": _k({0: [0, 0, 0], 0.08: [-5, 4, 0], 0.3: [0, 0, 0]}),
        "head": _k({0: [0, 0, 0], 0.08: [-14, -6, 4], 0.3: [0, 0, 0]}),
        "jaw": _k({0: [0, 0, 0], 0.08: [22, 0, 0], 0.22: [8, 0, 0], 0.3: [0, 0, 0]}),
        "arm_left": _k({0: [0, 0, 0], 0.08: [-25, 0, -18], 0.3: [0, 0, 0]}),
        "arm_left_lower": _k({0: [0, 0, 0], 0.08: [-30, 0, 0], 0.3: [0, 0, 0]}),
        "index_left": _k({0: [0, 0, 0], 0.08: [-10, 0, 20], 0.3: [0, 0, 0]}),
        "thumb_left": _k({0: [0, 0, 0], 0.08: [-10, 0, -20], 0.3: [0, 0, 0]}),
        "hat_tip": _k({0: [0, 0, 0], 0.1: [18, 0, 0], 0.3: [0, 0, 0]}),
        "hat_point": _k({0: [0, 0, 0], 0.1: [32, 0, 0], 0.22: [-8, 0, 0], 0.3: [0, 0, 0]}),
        "hair_back_mid": _k({0: [0, 0, 0], 0.12: [10, 0, 0], 0.3: [0, 0, 0]}),
        "skirt_back": _k({0: [0, 0, 0], 0.12: [6, 0, 0], 0.3: [0, 0, 0]}),
    }
    _from_hold(hurt, 0.3)

    # ---------------------------------------------------------------- death: buckle, sway, topple onto her side
    D = 1.6
    death = {
        "root": {"rotation": kf({0: [0, 0, 0], 0.45: [6, 0, -6], 0.9: [10, 0, 60], 1.05: [8, 0, 96], 1.2: [8, 0, 88], D: [8, 0, 90]}),
                 "position": kf({0: [0, 0, 0], 0.45: [0, -2, 0], 0.9: [0, 2, 0], 1.05: [0, 4.5, 0], D: [0, 4.5, 0]})},
        "leg_left": _k({0: [0, 0, 0], 0.45: [-24, 0, 0], 1.05: [-30, 0, 0], D: [-30, 0, 0]}),
        "leg_right": _k({0: [0, 0, 0], 0.45: [-20, 0, 0], 1.05: [-10, 0, 0], D: [-12, 0, 0]}),
        "leg_left_lower": _k({0: [0, 0, 0], 0.45: [40, 0, 0], 1.05: [50, 0, 0], D: [50, 0, 0]}),
        "leg_right_lower": _k({0: [0, 0, 0], 0.45: [36, 0, 0], 1.05: [20, 0, 0], D: [22, 0, 0]}),
        "waist": _k({0: [0, 0, 0], 0.45: [10, 0, 0], 1.05: [14, 0, 0], D: [12, 0, 0]}),
        "chest": _k({0: [0, 0, 0], 0.45: [14, 0, 0], 1.05: [8, 0, 0], D: [10, 0, 0]}),
        "head": _k({0: [0, 0, 0], 0.45: [-16, 0, 0], 1.05: [10, 0, 10], 1.2: [4, 0, 6], D: [6, 0, 8]}),
        "jaw": _k({0: [0, 0, 0], 0.3: [26, 0, 0], 0.9: [18, 0, 0], 1.2: [12, 0, 0], D: [14, 0, 0]}),
        "arm_left": _k({0: [0, 0, 0], 0.45: [-50, 0, -30], 1.05: [-60, 0, -40], D: [-58, 0, -38]}),
        "arm_left_lower": _k({0: [0, 0, 0], 0.45: [-30, 0, 0], D: [-10, 0, 0]}),
        "arm_right": _k({0: HOLD_ARM, 0.45: [-30, 0, 30], 1.05: [-20, 0, 50], D: [-18, 0, 48]}),
        "arm_right_lower": _k({0: HOLD_LOWER, 0.45: [-40, 0, 0], D: [-20, 0, 0]}),
        "wrist_right": _k({0: HOLD_WRIST, D: [10, 0, 0]}),
        "index_left": _k({0: [0, 0, 0], 0.45: [-30, 0, 20], D: [-40, 0, 10]}),
        "fingers_left": _k({0: [0, 0, 0], 0.45: [-30, 0, 0], D: [-50, 0, 0]}),
        "thumb_left": _k({0: [0, 0, 0], 0.45: [-30, 0, -20], D: [-40, 0, -10]}),
        "hat": {"position": kf({0: [0, 0, 0], 0.9: [0, 2, 0], 1.2: [0, 1, -5], D: [0, -1, -7]}),
                "rotation": kf({0: [0, 0, 0], 0.9: [-10, 0, 0], 1.2: [-40, 0, 10], D: [-55, 0, 18]})},
        "hat_point": _k({0: [0, 0, 0], 1.05: [30, 0, 0], 1.25: [-10, 0, 0], D: [10, 0, 0]}),
        "skirt_back": _k({0: [0, 0, 0], 1.05: [-12, 0, 0], D: [-6, 0, 0]}),
        "skirt_side_left": _k({0: [0, 0, 0], 1.05: [0, 0, -14], D: [0, 0, -10]}),
    }
    for name in ("hair_back_mid", "hair_back_left", "hair_back_right", "hair_left", "hair_right"):
        death[name] = _k({0: [0, 0, 0], 1.05: [0, 0, -40], 1.25: [0, 0, -55], D: [0, 0, -50]})

    # ---------------------------------------------------------------- timing against the Java side
    # attack: the potion leaves on the trigger tick (performRangedAttack / curseBrew), the action
    # controller blends 2 ticks in: a short wind-up (0.1) and the release at 0.18 s (tick ~6), then
    # a longer follow-through and settle.
    strike = warp_clip_bones(_from_hold(strike, T4), ((0, 0), (T1, 0.1), (T2, 0.18), (T3, 0.28), (T4, 0.6)))
    # pulse: the scream and its damage are instant, so the crouch is short (0.18) and the fling lands
    # at 0.3 s (tick 8) while the cackle is still ringing; the long recoil keeps the weight.
    pulse = warp_clip_bones(pulse, ((0, 0), (A, 0.18), (B, 0.3), (0.7, 0.5), (0.75, 0.56), (1.0, 0.9)))
    # summon: the spirits appear on the trigger tick: the arms fly up by 0.3 s, the cackle follows.
    summon = warp_clip_bones(summon, ((0, 0), (U, 0.3), (H, 0.95), (1.3, 1.12), (1.5, 1.4)))
    # death: the entity is removed 20 ticks after death (2-tick blend), only 0.9 s are ever seen:
    # the topple lands at 0.68 s and she lies still by 0.8 s.
    DW = 0.65
    death = warp_clip_bones(death, ((0, 0), (D, D * DW)))
    D = round(D * DW, 3)
    # every hand-keyed action eases in and out of its poses (GeckoLib interpolates linearly)
    # overlapping action: hat, hair, charms, sleeves, skirt panels, vials and pouch trail the body
    loose = ("hat_", "hair_", "charm_", "sleeve_", "skirt_", "vial_", "pouch")
    strike, pulse, summon, brew, curse, hurt = (
        lag_bones(c, loose, 0.05, n) for c, n in ((strike, 0.6), (pulse, 0.9), (summon, 1.4), (brew, 1.2), (curse, 1.0), (hurt, 0.3)))
    strike, pulse, summon, brew, curse, hurt, death = (
        ease_clip_bones(c) for c in (strike, pulse, summon, brew, curse, hurt, death))
    return {"idle": clip(L, idle, loop=True), "walk": clip(P, walk, loop=True), "attack": clip(0.6, strike),
            "pulse": clip(0.9, pulse), "summon": clip(1.4, summon), "brew": clip(1.2, brew), "curse": clip(1.0, curse),
            "hurt": clip(0.3, hurt), "death": clip(D, death, loop="hold_on_last_frame"), **boss_clips()}


# ============================================================================== boss fight clips (01.12.2026)
# Every telegraphed ability is three clips, chained by WitchBossEntity.umrAbilityAnimation:
#   <x>_intro  (one-shot, rest/potion hold -> the ability's charge pose; then GeckoLib loops)
#   <x>_hold   (loop around the charge pose for as long as the Java telegraph lasts: the telegraph
#               shortens with the phase, so the hold, not the clip, carries the variable wait)
#   <x>_end    (one-shot release from the charge pose back to the potion hold; the hit key is
#               documented per clip and the Java side triggers the clip that many ticks early).
# Poses are offsets from the rest posture (GeckoLib adds the geo rotation). ``.pos`` = position channel.
def _base(name: str) -> list:
    if name.endswith(".pos"):
        return [0, 0, 0]
    return list(HOLD_KEYS.get(name, [0, 0, 0]))


def _seq(points: dict) -> dict:
    """{t: pose}: every bone named in any pose gets a key at every t (unnamed -> rest / potion hold)."""
    names = set().union(*[set(p) for p in points.values()])
    out: dict = {}
    for n in sorted(names):
        bone, ch = (n[:-4], "position") if n.endswith(".pos") else (n, "rotation")
        out.setdefault(bone, {})[ch] = kf({t: list(p.get(n, _base(n))) for t, p in points.items()})
    return out


def _hold(pose: dict, period: float, mods: dict, steps: int = 12) -> dict:
    """Loop around ``pose``; mods: bone -> fn(phase) -> offset (zero at phase 0 keeps the seam on the pose)."""
    out: dict = {}
    for n in sorted(set(pose) | set(mods)):
        bone, ch = (n[:-4], "position") if n.endswith(".pos") else (n, "rotation")
        p = list(pose.get(n, _base(n)))
        fn = mods.get(n, lambda ph: [0, 0, 0])
        out.setdefault(bone, {})[ch] = cycle(period, steps, lambda ph, p=p, fn=fn: [a + b for a, b in zip(p, fn(ph))])
    return out


def _w(ax: float = 0, ay: float = 0, az: float = 0, f: int = 1, off: float = 0.0):
    return lambda ph: [ax * wave(f * ph, off), ay * wave(f * ph, off), az * wave(f * ph, off)]


LOOSE = ("hat_", "hair_", "charm_", "sleeve_", "skirt_", "vial_", "pouch")


def _finish(bones: dict, length: float) -> dict:
    return ease_clip_bones(lag_bones(bones, LOOSE, 0.05, length))


def _chain(name: str, pose: dict, intro_len: float, hold_len: float, mods: dict, release: dict, rel_len: float,
           intro_mid: dict | None = None) -> dict:
    """intro (rest -> pose), hold (loop on pose), end (pose -> release keys -> rest)."""
    intro_pts = {0: {}, intro_len: pose}
    if intro_mid:
        intro_pts = {0: {}, intro_len * 0.55: {**pose, **intro_mid}, intro_len: pose}
    # every bone of the chain is keyed in all three clips, so no bone snaps between them
    names = set(pose) | set(mods) | set().union(*[set(p) for p in release.values()])
    full = {n: list(pose.get(n, _base(n))) for n in names}
    intro_pts = {t: ({n: list(p.get(n, _base(n))) for n in names} if t else {}) for t, p in intro_pts.items()}
    intro_pts[intro_len] = full
    rel = {0: full, **{t: {**{n: _base(n) for n in names}, **p} for t, p in release.items()}, rel_len: {}}
    return {f"{name}_intro": clip(intro_len, _finish(_seq(intro_pts), intro_len)),
            f"{name}_hold": clip(hold_len, _hold(full, hold_len, mods), loop=True),
            f"{name}_end": clip(rel_len, _finish(_seq(rel), rel_len))}


def boss_clips() -> dict:
    out: dict = {}
    jaw_chant = lambda ph: [6 * max(0.0, wave(4 * ph)), 0, 0]

    # ---------------------------------------------------------------- barrage: a volley of 3-5 flasks
    # charge: leaning back, the right fist cocked over the shoulder, the left hand at the belt vials.
    # end: five alternating flings at 0.10 / 0.22 / 0.34 / 0.46 / 0.58 s (Java releases its 3-5 potions
    # spread over 3..13 ticks after the trigger), then a 0.5 s settle.
    pose = {"chest": [-6, 14, 0], "waist": [-3, 8, 0], "head": [4, -12, 0], "jaw": [10, 0, 0],
            "arm_right": [-150, -10, 16], "arm_right_lower": [-60, 0, 0], "wrist_right": [-20, 0, 0],
            "arm_left": [12, 0, -8], "arm_left_lower": [-52, 0, 0], "wrist_left": [10, 0, 0],
            "fingers_left": [-40, 0, 0], "index_left": [-35, 0, 0], "thumb_left": [-30, 0, 0],
            "leg_left": [-12, 0, 0], "leg_left_lower": [14, 0, 0], "leg_right": [8, 0, 0],
            "hat_point": [-10, 0, 0], "sleeve_right": [18, 0, 0]}
    rf, rc = {"arm_right": [-38, 14, -6], "arm_right_lower": [-8, 0, 0], "wrist_right": [15, 0, 0]}, \
        {"arm_right": [-140, -10, 14], "arm_right_lower": [-58, 0, 0], "wrist_right": [-20, 0, 0]}
    lf, lc = {"arm_left": [-104, -14, 4], "arm_left_lower": [-6, 0, 0], "fingers_left": [20, 0, 20]}, \
        {"arm_left": [-150, 10, -12], "arm_left_lower": [-40, 0, 0], "fingers_left": [-50, 0, 0]}
    twist_r = {"chest": [12, -14, 0], "waist": [6, -8, 0], "head": [2, 8, 0], "jaw": [20, 0, 0]}
    twist_l = {"chest": [12, 14, 0], "waist": [6, 8, 0], "head": [2, -8, 0], "jaw": [8, 0, 0]}
    keep = {k: v for k, v in pose.items() if k.startswith("leg")}
    out.update(_chain("barrage", pose, 0.4, 1.0, {
        "chest": _w(2, 0, 0, 2), "arm_right": _w(4, 0, 2, 2, 0.1), "fingers_left": _w(12, 0, 0, 4),
        "index_left": _w(10, 0, 0, 4, 0.2), "hat_point": _w(6, 0, 4, 1)}, {
        0.10: {**keep, **twist_r, **rf, **lc, "sleeve_right": [-25, 0, 0]},
        0.22: {**keep, **twist_l, **rc, **lf, "sleeve_left": [-25, 0, 0]},
        0.34: {**keep, **twist_r, **rf, **lc, "sleeve_right": [-25, 0, 0]},
        0.46: {**keep, **twist_l, **rc, **lf, "sleeve_left": [-25, 0, 0]},
        0.58: {**keep, **twist_r, **rf, "arm_left": [-20, 0, -10], "hat_point": [24, 0, 0]},
        0.78: {"chest": [4, -4, 0], "arm_right": [-30, 8, -4], "hat_point": [-8, 0, 0]}}, 1.1))

    # ---------------------------------------------------------------- cauldron rain: stirring the sky
    # charge: up on her toes, both arms overhead round an invisible cauldron, head back, cackling;
    # the hold stirs it in a circle. end: arms whip down and forward (pour) at 0.2 s = the potions drop.
    pose = {"root.pos": [0, 1.2, 0], "foot_left": [20, 0, 0], "foot_right": [20, 0, 0],
            "leg_left": [4, 0, 0], "leg_right": [4, 0, 0], "waist": [-8, 0, 0], "chest": [-12, 0, 0],
            "head": [-6, 0, 0], "jaw": [16, 0, 0],
            "arm_left": [-158, 0, 16], "arm_right": [-158, 0, -16], "arm_left_lower": [-22, 0, 0],
            "arm_right_lower": [-22, 0, 0], "wrist_left": [14, 0, 0], "wrist_right": [14, 0, 0],
            "index_left": [-15, 0, 20], "fingers_left": [-10, 0, 8], "thumb_left": [-15, 0, -14],
            "sleeve_left": [-24, 0, 0], "sleeve_right": [-24, 0, 0], "hat_point": [16, 0, 0], "hat_tip": [8, 0, 0]}
    stir = lambda a, off=0.0: (lambda ph: [a * wave(ph, off), a * 2.2 * wave(ph, off + 0.25), a * wave(ph, off + 0.25)])
    out.update(_chain("rain", pose, 0.5, 1.2, {
        "chest": stir(3), "waist": stir(2, -0.05), "arm_left": stir(5, 0.05), "arm_right": stir(5, 0.05),
        "head": stir(2, -0.1), "jaw": jaw_chant, "hat_point": stir(8, 0.15), "hat_tip": stir(5, 0.1)}, {
        0.10: {"root.pos": [0, 1.6, 0], "chest": [-16, 0, 0], "head": [-14, 0, 0], "jaw": [24, 0, 0],
               "arm_left": [-170, 0, 10], "arm_right": [-170, 0, -10], "foot_left": [22, 0, 0], "foot_right": [22, 0, 0]},
        0.20: {"root.pos": [0, -0.8, 0], "chest": [16, 0, 0], "waist": [8, 0, 0], "head": [4, 0, 0], "jaw": [20, 0, 0],
               "arm_left": [-74, 0, -30], "arm_right": [-74, 0, 30], "arm_left_lower": [-6, 0, 0],
               "arm_right_lower": [-6, 0, 0], "wrist_left": [-20, 0, 0], "wrist_right": [-20, 0, 0],
               "leg_left": [-10, 0, 0], "leg_right": [-10, 0, 0], "sleeve_left": [30, 0, 0], "sleeve_right": [30, 0, 0],
               "hat_point": [-20, 0, 0]},
        0.45: {"chest": [10, 0, 0], "head": [2, 0, 0], "jaw": [10, 0, 0], "arm_left": [-60, 0, -20],
               "arm_right": [-60, 0, 20], "hat_point": [14, 0, 0]}}, 1.0))

    # ---------------------------------------------------------------- hex circle: tracing the rune ring
    # charge: crouched, the left index traces a circle low over the ground, muttering.
    # end: a palm slam on the ground at 0.25 s = the circle ignites.
    pose = {"root.pos": [0, -1.8, 0], "waist": [14, 0, 0], "chest": [18, 0, 0], "head": [-24, 0, 0],
            "jaw": [6, 0, 0], "leg_left": [-30, 0, 0], "leg_left_lower": [40, 0, 0], "foot_left": [-10, 0, 0],
            "leg_right": [-22, 0, 0], "leg_right_lower": [34, 0, 0], "foot_right": [-10, 0, 0],
            "arm_left": [-62, 0, -8], "arm_left_lower": [-10, 0, 0], "wrist_left": [20, 0, 0],
            "index_left": [-10, 0, 0], "fingers_left": [-60, 0, 0], "thumb_left": [-40, 0, 0],
            "arm_right": [8, 0, 12], "arm_right_lower": [-84, 0, 0], "skirt_back": [12, 0, 0],
            "skirt_front_left": [-14, 0, 0], "skirt_front_right": [-12, 0, 0], "hat_point": [14, 0, 0]}
    out.update(_chain("hex", pose, 0.45, 1.6, {
        "arm_left": lambda ph: [10 * wave(ph), 18 * wave(ph, 0.25) - 18 * wave(0, 0.25), 6 * wave(ph)],
        "wrist_left": _w(0, 10, 0, 1, 0.1), "jaw": jaw_chant, "chest": _w(2, 3, 0, 1, 0.1),
        "head": _w(0, 4, 0, 1, 0.2), "hat_point": _w(6, 0, 4, 1, 0.3)}, {
        0.12: {**{k: v for k, v in pose.items() if k.startswith(("leg", "foot", "skirt"))},
               "root.pos": [0, -1.0, 0], "chest": [4, 0, 0], "head": [-10, 0, 0], "jaw": [18, 0, 0],
               "arm_left": [-128, 0, -10], "arm_left_lower": [-20, 0, 0], "wrist_left": [-10, 0, 0],
               "fingers_left": [20, 0, 26], "thumb_left": [30, 0, -30], "hat_point": [-12, 0, 0]},
        0.25: {**{k: v for k, v in pose.items() if k.startswith(("leg", "foot", "skirt"))},
               "root.pos": [0, -2.6, 0], "waist": [18, 0, 0], "chest": [26, 0, 0], "head": [-30, 0, 0], "jaw": [24, 0, 0],
               "arm_left": [-36, 0, -6], "arm_left_lower": [0, 0, 0], "wrist_left": [-30, 0, 0],
               "fingers_left": [20, 0, 26], "thumb_left": [30, 0, -30], "hat_point": [30, 0, 0], "hat_tip": [14, 0, 0]},
        0.45: {"root.pos": [0, -1.2, 0], "chest": [12, 0, 0], "head": [-12, 0, 0], "leg_left": [-14, 0, 0],
               "leg_left_lower": [18, 0, 0], "leg_right": [-10, 0, 0], "leg_right_lower": [14, 0, 0],
               "arm_left": [-40, 0, -6], "hat_point": [-10, 0, 0]}}, 0.8))

    # ---------------------------------------------------------------- polymorph: twirling the curse
    # charge: the left hand up at her chin, index twirling, a sly grin. end: a flick at 0.1 s = the bolt.
    pose = {"arm_left": [-84, -22, 0], "arm_left_lower": [-62, 0, 0], "wrist_left": [0, 0, 0],
            "index_left": [-10, 0, 0], "fingers_left": [-50, 0, 0], "thumb_left": [-30, 0, 0],
            "head": [2, -8, 10], "jaw": [8, 0, 0], "chest": [2, 6, 0], "sleeve_left": [24, 0, 0]}
    out.update(_chain("polymorph", pose, 0.35, 0.8, {
        "index_left": lambda ph: [15 * wave(ph), 0, 15 * wave(ph, 0.25) - 15],
        "wrist_left": lambda ph: [8 * wave(ph, 0.1), 0, 0], "jaw": _w(5, 0, 0, 2),
        "head": _w(0, 0, 3, 1, 0.3)}, {
        0.10: {"arm_left": [-102, -6, 0], "arm_left_lower": [0, 0, 0], "wrist_left": [18, 0, 0],
               "index_left": [-12, 0, 0], "fingers_left": [20, 0, 28], "thumb_left": [30, 0, -30],
               "chest": [6, 10, 0], "head": [-4, -12, -4], "jaw": [22, 0, 0], "sleeve_left": [44, 0, 0]},
        0.25: {"arm_left": [-92, -6, 0], "arm_left_lower": [-6, 0, 0], "wrist_left": [6, 0, 0],
               "fingers_left": [22, 0, 30], "thumb_left": [32, 0, -32], "chest": [4, 8, 0], "jaw": [10, 0, 0],
               "sleeve_left": [26, 0, 0]}}, 0.6))

    # ---------------------------------------------------------------- life drain: the clawing pull
    # charge: both hands clawed forward, mouth open, braced; the hold pulls twice a second (the Java
    # drain pulses every 10 ticks). end: she pulls the stolen life to her chest at 0.2 s.
    pose = {"arm_left": [-88, -10, -6], "arm_right": [-88, 10, 6], "arm_left_lower": [-12, 0, 0],
            "arm_right_lower": [-12, 0, 0], "wrist_left": [22, 0, 0], "wrist_right": [22, 0, 0],
            "fingers_left": [-50, 0, 0], "index_left": [-40, 0, 0], "thumb_left": [-30, 0, 0],
            "chest": [16, 0, 0], "waist": [4, 0, 0], "head": [-6, 0, 0], "jaw": [20, 0, 0],
            "leg_left": [-16, 0, 0], "leg_left_lower": [14, 0, 0], "leg_right": [10, 0, 0],
            "sleeve_left": [20, 0, 0], "sleeve_right": [20, 0, 0], "hair_back_mid": [-6, 0, 0]}
    pull = lambda a: (lambda ph: [a * max(0.0, wave(2 * ph)), 0, 0])
    out.update(_chain("drain", pose, 0.4, 1.0, {
        "arm_left": pull(14), "arm_right": pull(14), "arm_left_lower": pull(-12), "arm_right_lower": pull(-12),
        "chest": pull(-5), "head": pull(-4), "fingers_left": _w(10, 0, 0, 6), "index_left": _w(10, 0, 0, 6, 0.3),
        "jaw": _w(4, 0, 0, 4), "hair_back_mid": _w(6, 0, 0, 2, 0.15)}, {
        0.20: {"arm_left": [-42, 0, 24], "arm_right": [-42, 0, -24], "arm_left_lower": [-100, 0, 0],
               "arm_right_lower": [-100, 0, 0], "wrist_left": [0, 0, 0], "wrist_right": [0, 0, 0],
               "fingers_left": [-80, 0, 0], "index_left": [-80, 0, 0], "chest": [-10, 0, 0], "waist": [-4, 0, 0],
               "head": [-18, 0, 0], "jaw": [26, 0, 0], "hair_back_mid": [12, 0, 0]},
        0.40: {"arm_left": [-30, 0, 16], "arm_right": [-30, 0, -16], "arm_left_lower": [-80, 0, 0],
               "arm_right_lower": [-80, 0, 0], "chest": [-4, 0, 0], "head": [-6, 0, 0], "jaw": [6, 0, 0]}}, 0.7))

    # ---------------------------------------------------------------- root prison: calling the thorns up
    # charge: knees bent, both hands low with clawed palms up, glaring; the fingers flex. end: she
    # yanks both fists up at 0.12 s = the roots snap shut.
    pose = {"root.pos": [0, -1.0, 0], "leg_left": [-18, 0, -4], "leg_left_lower": [24, 0, 0],
            "leg_right": [-14, 0, 4], "leg_right_lower": [20, 0, 0], "chest": [17, 0, 0], "waist": [10, 0, 0],
            "head": [-10, 0, 0], "jaw": [4, 0, 0],
            "arm_left": [-30, 0, -22], "arm_right": [-30, 0, 22], "arm_left_lower": [-42, 0, 0],
            "arm_right_lower": [-42, 0, 0], "wrist_left": [-36, 0, 0], "wrist_right": [-36, 0, 0],
            "fingers_left": [-60, 0, 0], "index_left": [-50, 0, 0], "thumb_left": [-40, 0, 0]}
    out.update(_chain("roots", pose, 0.45, 1.2, {
        "arm_left": _w(3, 0, 2, 3), "arm_right": _w(3, 0, -2, 3, 0.15), "fingers_left": _w(14, 0, 0, 2),
        "index_left": _w(12, 0, 0, 2, 0.2), "thumb_left": _w(10, 0, 0, 2, 0.4), "chest": _w(1.5, 0, 0, 3),
        "jaw": _w(4, 0, 0, 2)}, {
        0.12: {"root.pos": [0, 1.0, 0], "leg_left": [-4, 0, 0], "leg_right": [-4, 0, 0], "chest": [-14, 0, 0],
               "waist": [-6, 0, 0], "head": [-4, 0, 0], "jaw": [26, 0, 0],
               "arm_left": [-132, 0, -18], "arm_right": [-132, 0, 18], "arm_left_lower": [-14, 0, 0],
               "arm_right_lower": [-14, 0, 0], "wrist_left": [10, 0, 0], "wrist_right": [10, 0, 0],
               "fingers_left": [-90, 0, 0], "index_left": [-90, 0, 0], "thumb_left": [-50, 0, 0],
               "hat_point": [-18, 0, 0], "skirt_back": [-8, 0, 0]},
        0.32: {"root.pos": [0, 0.2, 0], "chest": [-6, 0, 0], "head": [-8, 0, 0], "jaw": [12, 0, 0],
               "arm_left": [-110, 0, -14], "arm_right": [-110, 0, 14], "fingers_left": [-90, 0, 0],
               "index_left": [-90, 0, 0], "hat_point": [22, 0, 0], "skirt_back": [8, 0, 0]}}, 0.7))

    # ---------------------------------------------------------------- desperation ritual (levitating)
    # charge (0.8 s): the arms rise wide, palms up, head thrown back; the hold chants for as long as the
    # ritual runs. end = the life nova: arms crossed at 0.25, flung wide at 0.45 s (Java nova tick 9).
    # ritual_break_end: the ritual is broken: she clutches her chest and slumps, back to rest by 1.4 s.
    pose = {"arm_left": [-24, 0, -118], "arm_right": [-24, 0, 118], "arm_left_lower": [-10, 0, 0],
            "arm_right_lower": [-10, 0, 0], "wrist_left": [0, 0, -20], "wrist_right": [0, 0, 20],
            "index_left": [-10, 0, 24], "fingers_left": [0, 0, 10], "thumb_left": [10, 0, 0],
            "chest": [-14, 0, 0], "waist": [-8, 0, 0], "head": [-8, 0, 0], "jaw": [14, 0, 0],
            "hair_back_mid": [-22, 0, 0], "hair_back_left": [-20, 0, -6], "hair_back_right": [-20, 0, 6],
            "hair_left": [-10, 0, -14], "hair_right": [-10, 0, 14], "sleeve_left": [-30, 0, 0],
            "sleeve_right": [-30, 0, 0], "hat_point": [-16, 0, 0], "hat_tip": [-8, 0, 0]}
    out.update(_chain("ritual", pose, 0.8, 2.0, {
        "arm_left": _w(0, 0, -6, 1), "arm_right": _w(0, 0, 6, 1), "chest": _w(-3, 0, 0, 1, 0.1),
        "head": _w(-3, 0, 2, 1, 0.15), "jaw": jaw_chant, "hair_back_mid": _w(6, 0, 0, 2),
        "hair_back_left": _w(6, 0, 3, 2, 0.1), "hair_back_right": _w(6, 0, -3, 2, 0.2),
        "hair_left": _w(4, 0, -4, 2, 0.3), "hair_right": _w(4, 0, 4, 2, 0.4), "hat_point": _w(8, 0, 6, 1, 0.3),
        "sleeve_left": _w(8, 0, 0, 2, 0.25), "sleeve_right": _w(8, 0, 0, 2, 0.35)}, {
        0.25: {"arm_left": [-62, 0, 34], "arm_right": [-62, 0, -34], "arm_left_lower": [-70, 0, 0],
               "arm_right_lower": [-70, 0, 0], "chest": [20, 0, 0], "waist": [10, 0, 0], "head": [10, 0, 0],
               "jaw": [0, 0, 0], "hair_back_mid": [10, 0, 0], "hat_point": [20, 0, 0]},
        0.45: {"arm_left": [-8, 0, -140], "arm_right": [-8, 0, 140], "arm_left_lower": [0, 0, 0],
               "arm_right_lower": [0, 0, 0], "wrist_left": [0, 0, -30], "wrist_right": [0, 0, 30],
               "index_left": [-10, 0, 30], "fingers_left": [20, 0, 28], "thumb_left": [30, 0, -30],
               "chest": [-18, 0, 0], "waist": [-10, 0, 0], "head": [-22, 0, 0], "jaw": [30, 0, 0],
               "hair_back_mid": [-34, 0, 0], "hair_back_left": [-30, 0, -10], "hair_back_right": [-30, 0, 10],
               "sleeve_left": [-40, 0, 0], "sleeve_right": [-40, 0, 0], "hat_point": [-30, 0, 0]},
        0.75: {"arm_left": [-10, 0, -70], "arm_right": [-10, 0, 70], "chest": [-6, 0, 0], "head": [-10, 0, 0],
               "jaw": [8, 0, 0], "hat_point": [12, 0, 0]}}, 1.2))
    names = set(pose) | {"wrist_left", "wrist_right"}
    full = {n: list(pose.get(n, _base(n))) for n in names}
    brk = {0: full,
           0.10: {**{n: _base(n) for n in names}, "chest": [-20, 6, 0], "head": [-24, 0, 6], "jaw": [30, 0, 0],
                  "arm_left": [-30, 0, -90], "arm_right": [-30, 0, 90], "hair_back_mid": [-30, 0, 0]},
           0.40: {**{n: _base(n) for n in names}, "chest": [18, 0, 0], "waist": [8, 0, 0], "head": [4, 0, 8],
                  "jaw": [24, 0, 0], "arm_left": [-56, 0, 38], "arm_right": [-56, 0, -38],
                  "arm_left_lower": [-80, 0, 0], "arm_right_lower": [-80, 0, 0], "fingers_left": [-80, 0, 0],
                  "hair_back_mid": [16, 0, 0], "hair_left": [10, 0, 0], "hair_right": [10, 0, 0], "hat_point": [30, 0, 0]},
           0.90: {**{n: _base(n) for n in names}, "chest": [15, 0, 0], "waist": [7, 0, 0], "head": [2, 0, 6],
                  "jaw": [14, 0, 0], "arm_left": [-50, 0, 34], "arm_right": [-50, 0, -34],
                  "arm_left_lower": [-76, 0, 0], "arm_right_lower": [-76, 0, 0], "hair_back_mid": [10, 0, 0],
                  "hat_point": [18, 0, 0]},
           1.4: {}}
    out["ritual_break_end"] = clip(1.4, _finish(_seq(brk), 1.4))

    # ---------------------------------------------------------------- phase change: the big cackle
    # gather (crouch, arms in) to 0.3, burst at 0.55 s (Java shockwave tick 11): arms flung up in a V,
    # head back, the jaw chatters through the cackle while her shoulders shake; settle by 2.0 s.
    burst = {"root.pos": [0, 1.6, 0], "foot_left": [18, 0, 0], "foot_right": [18, 0, 0], "chest": [-18, 0, 0],
             "waist": [-8, 0, 0], "head": [-18, 0, 0], "arm_left": [-160, 0, 40], "arm_right": [-160, 0, -40],
             "arm_left_lower": [-10, 0, 0], "arm_right_lower": [-10, 0, 0], "wrist_left": [16, 0, 0],
             "wrist_right": [16, 0, 0], "index_left": [-15, 0, 24], "fingers_left": [-10, 0, 10],
             "thumb_left": [-15, 0, -18], "hair_back_mid": [-24, 0, 0], "hair_back_left": [-20, 0, 0],
             "hair_back_right": [-20, 0, 0], "skirt_back": [16, 0, 0], "skirt_front_left": [-16, 0, -4],
             "skirt_front_right": [-16, 0, 4], "hat_point": [-26, 0, 0], "hat_tip": [-12, 0, 0]}
    gather = {"root.pos": [0, -1.6, 0], "leg_left": [-20, 0, 0], "leg_right": [-20, 0, 0], "leg_left_lower": [34, 0, 0],
              "leg_right_lower": [34, 0, 0], "foot_left": [-12, 0, 0], "foot_right": [-12, 0, 0],
              "chest": [20, 0, 0], "waist": [10, 0, 0], "head": [10, 0, 0], "jaw": [4, 0, 0],
              "arm_left": [-40, 0, 30], "arm_right": [-40, 0, -30], "arm_left_lower": [-90, 0, 0],
              "arm_right_lower": [-90, 0, 0], "fingers_left": [-60, 0, 0], "hat_point": [20, 0, 0]}
    pts = {0: {}, 0.3: gather, 0.55: {**burst, "jaw": [28, 0, 0]}}
    for i, t in enumerate((0.65, 0.75, 0.85, 0.95, 1.05, 1.15, 1.25, 1.35)):
        shake = 4 if i % 2 else -4
        pts[t] = {**burst, "jaw": [26 if i % 2 == 0 else 10, 0, 0], "chest": [-18, 0, shake],
                  "head": [-18, 0, -shake], "arm_left": [-160, 0, 40 + shake], "arm_right": [-160, 0, -40 + shake]}
    pts[1.6] = {"root.pos": [0, 0.3, 0], "chest": [-4, 0, 0], "head": [-6, 0, 0], "jaw": [8, 0, 0],
                "arm_left": [-60, 0, 20], "arm_right": [-60, 0, -20], "hat_point": [14, 0, 0]}
    pts[2.0] = {}
    out["phase"] = clip(2.0, _finish(_seq(pts), 2.0))

    # ---------------------------------------------------------------- blink arrival: out of the smoke
    crouch = {"root.pos": [0, -2.4, 0], "leg_left": [-30, 0, 0], "leg_right": [-30, 0, 0], "leg_left_lower": [46, 0, 0],
              "leg_right_lower": [46, 0, 0], "foot_left": [-14, 0, 0], "foot_right": [-14, 0, 0],
              "chest": [26, 0, 0], "waist": [12, 0, 0], "head": [-18, 0, 0], "jaw": [12, 0, 0],
              "arm_left": [-30, 0, 30], "arm_right": [-30, 0, -30], "arm_left_lower": [-80, 0, 0],
              "arm_right_lower": [-80, 0, 0], "skirt_back": [-10, 0, 0], "hat_point": [24, 0, 0]}
    rise = {"root.pos": [0, 0.5, 0], "chest": [-6, 0, 0], "head": [-8, 0, 0], "jaw": [18, 0, 0],
            "arm_left": [-20, 0, -30], "arm_right": [-20, 0, 30], "skirt_back": [14, 0, 0], "hat_point": [-18, 0, 0]}
    out["blink"] = clip(0.5, _finish(_seq({0: {}, 0.06: crouch, 0.24: rise, 0.38: {"hat_point": [8, 0, 0]}, 0.5: {}}), 0.5))

    # ---------------------------------------------------------------- mirror images: the cloak twirl
    # arms wrap round her, a half twirl of the hips and the cape; at 0.5 s (Java tick 10) the arms fling
    # out and the illusions burst from the smoke.
    wrap = {"root": [0, 0, 0], "chest": [10, 0, 0], "arm_left": [-50, 0, 40], "arm_right": [-50, 0, -40],
            "arm_left_lower": [-90, 0, 0], "arm_right_lower": [-90, 0, 0], "head": [6, 0, 0],
            "skirt_side_left": [0, 0, -10], "skirt_side_right": [0, 0, 10]}
    fling = {"chest": [-12, 0, 0], "head": [-16, 0, 0], "jaw": [24, 0, 0], "arm_left": [-20, 0, -110],
             "arm_right": [-20, 0, 110], "wrist_left": [0, 0, -20], "wrist_right": [0, 0, 20],
             "fingers_left": [20, 0, 28], "thumb_left": [30, 0, -30], "skirt_side_left": [0, 0, -28],
             "skirt_side_right": [0, 0, 28], "skirt_back": [24, 0, 0], "skirt_front_left": [-20, 0, 0],
             "skirt_front_right": [-20, 0, 0], "hat_point": [-24, 0, 0]}
    out["mirror"] = clip(1.0, _finish(_seq({0: {}, 0.2: {**wrap, "root": [0, 70, 0]}, 0.38: {**wrap, "root": [0, 140, 0]},
                                             0.5: {**fling, "root": [0, 40, 0]}, 0.7: {**fling, "root": [0, 0, 0], "jaw": [10, 0, 0]},
                                             1.0: {}}), 1.0))

    # ---------------------------------------------------------------- hover: levitating (phase 3, ritual)
    # legs hang with the toes pointing down and sway out of phase, the skirt streams back and down, the
    # hair lifts as if in water, the arms float a little out; the body bobs (visual only, Java holds
    # the altitude).
    H = 3.0
    hover = {
        "root": {"position": cycle(H, 12, lambda ph: [0, 0.6 * wave(ph), 0])},
        "leg_left": {"rotation": cycle(H, 12, lambda ph: [8 + 4 * wave(ph, 0.1), 0, -3])},
        "leg_right": {"rotation": cycle(H, 12, lambda ph: [6 + 4 * wave(ph, 0.6), 0, 3])},
        "leg_left_lower": {"rotation": cycle(H, 12, lambda ph: [16 + 5 * wave(ph, 0.2), 0, 0])},
        "leg_right_lower": {"rotation": cycle(H, 12, lambda ph: [17 + 4 * wave(ph, 0.7), 0, 0])},
        "foot_left": {"rotation": cycle(H, 12, lambda ph: [32 + 4 * wave(ph, 0.3), 0, 0])},
        "foot_right": {"rotation": cycle(H, 12, lambda ph: [30 + 4 * wave(ph, 0.8), 0, 0])},
        "skirt_back": {"rotation": cycle(H, 12, lambda ph: [14 + 3 * wave(ph, 0.2), 0, 0])},
        "skirt_front_left": {"rotation": cycle(H, 12, lambda ph: [-4 + 3 * wave(ph, 0.25), 0, -2])},
        "skirt_front_right": {"rotation": cycle(H, 12, lambda ph: [-4 + 3 * wave(ph, 0.75), 0, 2])},
        "skirt_side_left": {"rotation": cycle(H, 12, lambda ph: [4, 0, -6 + 2 * wave(ph, 0.3)])},
        "skirt_side_right": {"rotation": cycle(H, 12, lambda ph: [4, 0, 6 - 2 * wave(ph, 0.8)])},
        "skirt_under": {"rotation": cycle(H, 12, lambda ph: [4 + 2 * wave(ph, 0.3), 0, 0])},
        "waist": {"rotation": cycle(H, 12, lambda ph: [-2 + 1 * wave(ph, 0.1), 0, 1 * wave(ph)])},
        "chest": {"rotation": cycle(H, 12, lambda ph: [-4 + 1.6 * wave(2 * ph), 0, -0.8 * wave(ph, 0.1)])},
        "head": {"rotation": cycle(H, 12, lambda ph: [-2 + 1.5 * wave(ph, 0.2), 4 * wave(ph, 0.4), 0])},
        "jaw": {"rotation": cycle(H, 12, lambda ph: [3 + 3 * max(0.0, wave(2 * ph, 0.3)), 0, 0])},
        "arm_left": {"rotation": cycle(H, 12, lambda ph: [-10 + 3 * wave(ph, 0.2), 0, -14 + 3 * wave(ph, 0.3)])},
        "arm_left_lower": {"rotation": cycle(H, 12, lambda ph: [-20 + 4 * wave(ph, 0.35), 0, 0])},
        "wrist_left": {"rotation": cycle(H, 12, lambda ph: [10 + 4 * wave(ph, 0.45), 0, -6])},
        "index_left": {"rotation": cycle(H, 12, lambda ph: [-8 + 6 * wave(ph, 0.5), 0, 10])},
        "fingers_left": {"rotation": cycle(H, 12, lambda ph: [-6 + 6 * wave(ph, 0.55), 0, 6])},
        "sleeve_left": {"rotation": cycle(H, 12, lambda ph: [6 + 4 * wave(ph, 0.4), 0, 0])},
        "sleeve_right": {"rotation": cycle(H, 12, lambda ph: [6 + 4 * wave(ph, 0.6), 0, 0])},
        "hat_mid": {"rotation": cycle(H, 12, lambda ph: [2 * wave(ph, 0.3), 0, 2 * wave(ph)])},
        "hat_tip": {"rotation": cycle(H, 12, lambda ph: [4 * wave(ph, 0.45), 0, 4 * wave(ph, 0.2)])},
        "hat_point": {"rotation": cycle(H, 12, lambda ph: [7 * wave(ph, 0.6), 0, 6 * wave(ph, 0.3)])},
        "vial_green": {"rotation": cycle(H, 12, lambda ph: [6 * wave(ph, 0.2), 0, 4 * wave(ph, 0.1)])},
        "vial_red": {"rotation": cycle(H, 12, lambda ph: [6 * wave(ph, 0.4), 0, 4 * wave(ph, 0.3)])},
        "vial_violet": {"rotation": cycle(H, 12, lambda ph: [0, 0, 5 * wave(ph, 0.15)])},
        "pouch": {"rotation": cycle(H, 12, lambda ph: [4 * wave(ph, 0.3), 0, -3 * wave(ph, 0.25)])},
    }
    for name, off in (("hair_back_mid", 0.1), ("hair_back_left", 0.25), ("hair_back_right", 0.0),
                      ("hair_left", 0.35), ("hair_right", 0.6)):
        hover[name] = {"rotation": cycle(H, 12, lambda ph, off=off: [-10 + 4 * wave(ph, off), 0, 3 * wave(ph, off + 0.25)])}
        hover[f"{name}_tip"] = {"rotation": cycle(H, 12, lambda ph, off=off: [-8 + 5 * wave(ph, off - 0.12), 0, 3 * wave(ph, off + 0.1)])}
    for name, off in (("charm_left", 0.1), ("charm_right", 0.6), ("charm_back", 0.35)):
        hover[name] = {"rotation": cycle(H, 12, lambda ph, off=off: [6 * wave(ph, off), 0, 5 * wave(ph, off + 0.3)])}
    hover.update(_hold_cycle(H, 12, lambda ph: -4 + 1.6 * wave(2 * ph) - 2 + 1 * wave(ph, 0.1)))
    out["hover"] = clip(H, hover, loop=True)
    return out


# ============================================================================== palette


# ============================================================================== texture
# dark -> light
SKIN = ["#3f5a1e", "#567826", "#6d9330", "#85ac3f", "#a3c65a"]
MOUTH = "#24121c"
HAIR = ["#6d6f7c", "#8b8d9a", "#aaacb8", "#c8cad3", "#e6e7ec"]
ROBE = ["#231331", "#351d49", "#472862", "#5b367b", "#764b99"]
UNDER = ["#4a1c40", "#642855", "#7e386c", "#985085"]
GOLD = ["#7d5418", "#b78428", "#e4b94a", "#ffe693"]
HAT = ["#1a1226", "#281c39", "#37284e", "#493767", "#604b84"]
BAND = ["#6a1834", "#8f2747", "#b43d5e"]
LEATHER = ["#2f1d11", "#4a2f1b", "#674427", "#855c37"]
STOCK = ["#241b30", "#8f78ab"]
SHOE = ["#17110f", "#2c211e", "#443531"]
NAIL, WART, CORK, FANG, STRING = "#2c2b18", "#7a5230", "#a87c4c", ["#a1916c", "#e6dab8"], "#77728a"
GLASS = ["#b9cfe0", "#f4faff"]
IRIS = ["#9a3cff", "#d6a4ff"]
LIQUID = {"vial_green": ["#1f7a24", "#43c247", "#a2f58e"], "vial_red": ["#8c1830", "#d0344e", "#ff8b98"],
          "vial_violet": ["#4c2490", "#8450dc", "#c9a4ff"]}
# Boss phases (WitchBossEntity.umrTextureVariant): her eyes, the brooch, the charm crystal and the
# brews on her belt change colour with the phase - toxic green in phase 2, blood red in phase 3.
PHASES = {"_p2": (["#3cc81e", "#b4ff8a"], ["#1e6a12", "#46c22a", "#a8ff7a"]),
          "_p3": (["#d0142c", "#ff8a80"], ["#7a0a18", "#d42438", "#ff8690"])}

# The face, two texels per pixel, from the outer edge to the middle (mirrored), y 33 down to 23: parted hair,
# deep-set glowing eyes, high cheekbones, laugh lines beside the nose
FACE = (
    "hhHhhHhh",
    "hHhhHhhh",
    "hhhHhhhs",
    "hhHhhsll",
    "hHhhslll",
    "hhsslllL",
    "hssllllL",
    "hsdddddl",
    "hsdWVvdl",
    "hsdWVVdl",
    "hssdddsl",
    "ssllllsl",
    "sslLLllb",
    "sslLLlbs",
    "dssllbsl",
    "dsssbsll",
    "dssbslll",
    "ddssslll",
    "ddsssllL",
    "dddsslll",
)
FACE_TONE = {"d": SKIN[0], "b": SKIN[1], "s": SKIN[1], "l": SKIN[2], "L": SKIN[3], "h": HAIR[2], "H": HAIR[1], "W": "#efeaf6"}

MOON = ("..##", ".##.", "##..", "##..", ".##.", "..##")
STARS = ((-0.6, 39.6), (3.2, 37.6), (-4.0, 38.0), (7.4, 38.4), (-8.4, 37.4), (1.6, 42.6))


def _cloth(pal, a: float, y: float, salt: int, top: float | None = None, width: float = 3.0, base: int = 2):
    return _c(pal[base + folds(a, y, salt, width, top)])


def _moon(u: float, v: float) -> bool:
    """A crescent, 2 x 3 px, with its lower corner at (0, 0)."""
    i, j = _m.floor(u * 2), 5 - _m.floor(v * 2)
    return 0 <= i < 4 and 0 <= j < 6 and MOON[j][i] == "#"


def _robe(p):
    """The skirt: folds that run round the body, a worn hem with a gold band, moons above it."""
    x, y, z = p
    a = around(p, 0, 0, 5.6)
    end = 1 + rag(a, 3, 0.8, 1.4)
    if y < end:
        return None
    if 2.5 < y < 3 or 3.5 < y < 4:
        return _c(GOLD[2] if y > 3 else GOLD[1])
    if y < 2.5:
        return _c(ROBE[1])
    if abs(x) < 1.6 and z < -2:
        return _c(GOLD[1])                                       # the slit is trimmed as well
    u = (a + 1.25) % 5.02
    if 4.5 < y < 7.5 and _moon(u - 1.5, y - 4.5):
        return _c(GOLD[2])
    return _cloth(ROBE, a, y, 1, 12, 3.2)


def _paint(phase: str | None = None):
    iris, brew = PHASES.get(phase, (IRIS, None))

    def paint(kind, bone, p, n):
        x, y, z = p
        side = 1 if x > 0 else -1
        if kind in ("skull", "jaw"):
            if n[2] < -0.5 and (z < -3.6 or kind == "jaw"):
                ch = pixels(FACE, p, 33, 4)
                return (_c(iris[ch == "v"]), True) if ch in "Vv" else _c(FACE_TONE[ch])
            if n[1] > 0.5 and y > 24.8 and kind == "jaw" or n[1] < -0.5 and y < 25.2 and kind == "skull":
                return _c(MOUTH)
            return _c(SKIN[1] if y < 23.5 or n[0] and z > -1 else SKIN[2])
        if kind == "nose":
            return _c(SKIN[4] if n[1] > 0.5 and z < -5 or abs(x) < 0.5 and 25 < y < 26.5 and n[2] < -0.5 else SKIN[1] if y < 24.5 else SKIN[3])
        if kind == "wart":
            return _c(WART)
        if kind == "skin":
            if bone == "head":
                return _c(SKIN[1] if n[2] < -0.5 and 4.5 < abs(x) < 5.8 else SKIN[2])
            return _c(SKIN[3] if hash01(_m.floor(x * 2), _m.floor(y), 5) > 0.86 else SKIN[2])
        if kind == "finger":
            tip = 6 if bone.startswith("index") else 6.5 if not bone.startswith("thumb") else 7.5
            return _c(NAIL if y < tip else SKIN[2] if y < 7.6 else SKIN[3])
        if kind == "brow":
            return _c(HAIR[4 if n[1] > 0.5 else 3])
        if kind == "hair":
            a = around(p, 0, 0, 5) if bone == "head" else (x + z)
            return _cloth(HAIR, a, y + (3 if bone.endswith("tip") else 0), 7 + len(bone), None, 1.6)
        if kind == "robe":
            return _robe(p)
        if kind == "under":
            if y < 2.6:
                return _c(UNDER[0] if _m.floor(x) % 2 else UNDER[3])
            return _cloth(UNDER, x, y, 4, None, 2.0, 1)
        if kind == "bodice":
            if z < -1.5 and abs(x) < 1.5:                        # laced front
                k = (y * 2) % 4
                if abs(abs(x) - k * 0.375) < 0.3:
                    return _c(GOLD[2])
                return _c(UNDER[1])
            if z < -1.5 and abs(x) < 2:
                return _c(ROBE[4])
            return _cloth(ROBE, around(p, 0, 0, 4), y, 2, None, 2.6)
        if kind == "shawl":
            low = 17.4 + 0.75 * abs(x) if z < -3.4 else 16.9 + 0.75 * abs(x) if z > 3.7 else 19.5
            d = y - (low if abs(z) > 3.4 else 19.5)
            if d < 1.1:
                return _c(GOLD[2] if d > 0.5 else GOLD[1])
            return _c(ROBE[4] if d < 1.7 else ROBE[3 + min(0, folds(around(p, 0, 0, 5), y, 9, 2.6))])
        if kind == "brooch":
            d = _m.hypot(x, y - 21.2)
            return (_c(iris[d < 0.45]), True) if d < 0.8 and n[2] < -0.5 else _c(GOLD[2 if y > 21 else 1])
        if kind == "sleeve":
            return _cloth(ROBE, around(p, 5.5 * side, 0, 2.2), y, 5, 22.5, 2.3, 3 if y > 21.5 else 2)
        if kind == "bell":
            if n[1] < -0.5 and y < 10:
                return _c(ROBE[0])
            if y < 11:
                return _c(GOLD[2] if y > 10.5 else GOLD[1] if y > 10 else ROBE[1])
            return _cloth(ROBE, around(p, 5.5 * side, 0, 2.6), y, 6, 15, 2.3)
        if kind == "drape":
            return _c(GOLD[1]) if y < 6.8 else _cloth(ROBE, x, y, 8, None, 2, 1)
        if kind == "belt":
            stud = 12.8 < y < 13.5 and _m.floor(around(p, 0, 0, 4.6) * 2) % 5 == 0
            return _c(GOLD[1] if stud else LEATHER[3 if y > 13.5 else 1 if y < 12.5 else 2])
        if kind == "buckle":
            cy = 35.25 if bone == "hat" else 13
            if n[2] < -0.5 and abs(x) < 1 and abs(y - cy) < 1:
                return _c(BAND[0] if bone == "hat" else LEATHER[0]) if abs(x) > 0.5 or abs(y - cy) > 0.1 else _c(GOLD[1])
            return _c(GOLD[3 if y - cy > 0.5 and x > -0.5 else 2 if y - cy > -0.5 else 1])
        if kind == "gold":
            return _c(GOLD[3 if n[1] > 0.5 else 1 if bone == "charm_back" and _m.hypot(x, y - 29.4) < 0.6 else 2])
        if kind in LIQUID:
            tones = brew or LIQUID[kind]
            top = {"vial_green": 10.3, "vial_red": 10.3, "vial_violet": 10.3}[kind]
            left = x - {"vial_green": 2.9, "vial_red": -3.2, "vial_violet": 6.2}[kind]
            if y > top - 0.4:
                return _c(GLASS[0])
            if left < -0.4 and y > top - 1.4 and n[2] < -0.5:
                return _c(GLASS[1])
            return _c(tones[2 if y > top - 0.9 else 1 if y > top - 2.2 else 0]), True
        if kind == "glass":
            return _c(GLASS[1 if n[2] < -0.5 and y > 10.6 else 0])
        if kind == "cork":
            return _c(CORK)
        if kind == "pouch":
            return _c(LEATHER[1 if folds(z + x, y, 3, 1.8) < 0 else 2])
        if kind == "flap":
            return _c(LEATHER[1 if y < 10.5 else 3])
        if kind == "brim":
            r = _m.hypot(x, z)
            if r > 6.9 and abs(n[1]) > 0.5 or abs(n[1]) < 0.5 and r > 6:
                return _c(HAT[4])
            return _c(HAT[0] if n[1] < -0.5 else HAT[3 if r > 5.6 and hash01(_m.floor(around(p, 0, 0, 6) / 2), 4) > 0.4 else 2])
        if kind == "band":
            return _c(BAND[2 if y > 35.5 else 0 if y < 34.5 else 1])
        if kind == "hat":
            a = around(p, 0, 0, 3.6 if y < 41 else 2.4)
            if n[1] < 0.5:
                for sa, sy in STARS:
                    d = abs(a - sa) + abs(y - sy)
                    if d < 0.8:
                        return _c(GOLD[3 if d < 0.45 else 1])
            if bone == "hat_mid" and z > 0 and 0.4 < x < 2.4 and 38 < y < 40.2:       # a sewn patch
                rim = x < 0.9 or x > 1.9 or y < 38.5 or y > 39.7
                return _c(GOLD[1] if rim and (_m.floor(x * 2) + _m.floor(y * 2)) % 2 else BAND[1])
            return _cloth(HAT, a, y, 11, None, 2.4)
        if kind == "string":
            return _c(STRING) if x > {"charm_left": 5.5, "charm_right": -5.5}.get(bone, 0) else None
        if kind == "crystal":
            return _c(iris[1] if y > 30.2 or n[1] > 0.5 else iris[0]), True
        if kind == "fang":
            return _c(FANG[y > 29.5])
        if kind == "thigh":
            return _c(STOCK[0])
        if kind == "stocking":
            return _c(STOCK[_m.floor(y) % 2])
        if kind == "shoe":
            return _c(SHOE[0 if y < 0.5 else 2 if n[1] > 0.5 or y > 2.5 else 1])
        return _c(ROBE[2])
    return paint


SPEC = {
    "name": "Witch Boss", "name_de": "Hexe des Lebens", "faction": "Living", "boss": True,
    "summary": ("Uralte, gebeugte Hexe mit fahlgrüner Haut, violett glühenden Augen, Hakennase mit Warze, langem grauem "
                "Haar und krummem Hut; am Gürtel baumeln Phiolen. UMR-Repath-Boss (240 LP) in drei Phasen: "
                "Kräuterhexe (über 66 %), Wurzelzorn (66–33 %, Augen und Tränke werden giftgrün, Bossleiste grün) und "
                "Hexensabbat (unter 33 %, blutrot, sie schwebt). Jeder Phasenwechsel ist ein kreischendes Lachen mit "
                "Schockwelle (2 s unverwundbar). Sie hält 7–14 Blöcke Abstand, umkreist ihr Ziel, weicht zum Trinken "
                "zurück und blinzelt in einer Rauchwolke weg, wenn man sie in die Ecke drängt oder sie feststeckt. "
                "Bei 15 % beginnt das Lebensritual: 6 s schwebend, zieht allen Spielern in Sicht Leben ab; wer genug "
                "Schaden macht, bricht es (sie stürzt ab und ist 3 s betäubt), sonst heilt sie 15 % und entlädt eine "
                "Lebenswelle (Deckung schützt)."),
    "abilities": ["Trank-Salve: 3–5 Wurftränke im Fächer (Gift, Langsamkeit, Schwäche, ab Phase 2 ein Schadenstrank)",
                  "Kesselregen (ab Phase 2): markierter Kreis, dann fallen 6–9 Tränke vom Himmel; in Phase 3 auf mehrere Spieler",
                  "Hexenkreis: Runenring am Boden, 6 s Langsamkeit II, Schwäche und Magieschaden im Kreis",
                  "Verwandlungsfluch: langsamer, lenkender Fluchblitz; Treffer = 3–5 s Hasenform (Deckung blockt)",
                  "Lebensentzug (ab Phase 2): 2,5 s Strahl, 5 × 2 Schaden, heilt sie; Sichtlinie brechen oder 10 Schaden unterbricht",
                  "Dornenkerker (ab Phase 2): Wurzelring schliesst sich, wer drinsteht, ist 2,5–3 s gefesselt",
                  "Spiegelbilder (ab Phase 2): 2–4 durchscheinende Trugbilder ohne Aura, sie tauscht den Platz mit einem",
                  "Schreckpuls, Fluchtrank, Faulgebräu, Lebensgebräu, Wurzelgeister, Hasenfluch-Jagd mit Hexenhunden",
                  "Lebensritual bei 15 % (brechbar) und Lebenswelle"],
    "sounds": ["witch_boss/phase", "witch_boss/barrage", "witch_boss/cauldron", "witch_boss/hex", "witch_boss/polymorph",
               "witch_boss/drain", "witch_boss/roots", "witch_boss/roots_snap", "witch_boss/mirror", "witch_boss/ritual",
               "witch_boss/nova", "witch_boss/shriek"],
    "triggers": ["pulse", "summon", "brew", "curse", "phase", "blink", "mirror", "barrage_end", "rain_end", "hex_end",
                 "polymorph_end", "drain_end", "roots_end", "ritual_end", "ritual_break_end"],
    "density": 2, "post_geo": finish, "details": light(folds=True), "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 3.5),
    "materials": [("*", KINDS.material(_paint()))],
    "texture_variants": {suffix: [("*", KINDS.material(_paint(suffix)))] for suffix in PHASES},
}
