"""Void Reaper: a silent harvester of souls from the Void, drawn with plain box forms at two texels per pixel.

Hitbox 0.70 x 2.00. Keeps the entity's clip contract: idle, float_walk, cleave, rift_cast,
death_mark, snare, siphon, shadow_step, reap, harvest, phase, stagger, hurt, death (VoidReaperEntity,
VoidReaperRenderer).

Character: elegant, ominous, unhurried. It floats, it never runs, and the Void leaks from it.
Build (faces -Z, model left = +X), vanilla skeleton proportions:
* a skull (``skull``, hinged ``jaw``) set back in a deep, closed, square hood whose opening is
  trimmed in crimson - the skull sits in shadow, the crimson eyes glow; the hood runs into a bent peak;
* skeleton arms split at the elbow (``arm_*`` upper arm in a sleeve, ``forearm_*`` with a wide bell
  cuff, bony wrist) and bony fists (``hand_*``) that close round the snath;
* the robe in separate pieces: a shoulder mantle with pointed tongues and a glowing clasp, torso, crimson
  sash, a round flared skirt, two front panels and a back panel that swing on their own, three tatters;
  below it the robe trails off into void smoke (``void_wisp``) instead of legs;
* signature: three soul wisps circling the reaper (``soul_orb_0..2``), small flames of pale light;
* the scythe: a gnarled snath with a pommel, two raised crimson grip wraps and an iron collar; the blade is
  one smooth crescent with a thick back, a glowing edge and three runes, and a back spur.
  The two-handed cleave was solved with forward kinematics on the arm bones; the forearms and
  hands stay straight (rotation 0) during the grip, so the solved grip is unchanged.
Clips state full poses (``clips_absolute``); the build subtracts the rest rotation.
"""
from __future__ import annotations

import math as _m
from functools import cache

from surface import hash01, hexc as _c
from umr_mob import Bone, box, clip, cycle, kf, wave

from mobs._ease import ease_clip_bones
from mobs._folk import Kinds, around, folds, limb, pixels, plate, rag, rod, tag
from mobs._form import blob, egg, finish, light, loft

KINDS = Kinds()


# ---------------------------------------------------------------------------------------- rest pose
# Right arm a little forward and out; the scythe's rest rotation (solved with forward kinematics)
# stands the snath upright with the blade pointing out to the right and forward. The left forearm
# hangs with a relaxed bend; it is straightened for the two-handed grip in the cleave.
REST = {
    "arm_right": (-30, 0, 10),
    "arm_left": (-4, 0, -4),
    "forearm_left": (-14, 0, 0),
    "scythe": (47.6, 48.2, 27.8),
}
# How it carries the scythe while it hovers and glides (idle, float_walk): in both hands across the chest,
# the right fist high, the left fist low on the snath, the blade up over the right shoulder with its edge
# to the front. Solved with forward kinematics; the actions start from REST with the scythe in one hand.
HOLD = {
    "arm_right": (-26.1, 1.4, 1.1),
    "forearm_right": (-82.3, 0, 0),
    "arm_left": (-41.4, 11.8, 21.5),
    "forearm_left": (0, 0, 0),
    "scythe": (147.3, 38.3, 51.8),
}
PK = -40                # rest lean of the hood peak (leans back)
GRIP = 8                # the left fist holds the snath 8 px above the right fist in the cleave
FIST = 13               # the fist point on the arm (1 px above the arm's lower end at y 12)

# Two-handed reaping sweep (absolute poses). Solved with forward kinematics on the built geo: for
# each key the shaft direction and body twist are set, the right fist is placed 9 px from its shoulder
# so that the upper grip (8 px further up the snath) lies exactly 9 px from the left shoulder, the arm
# rotations point the arms at the fists and the scythe rotation turns the snath along the shaft with
# the blade forward of it. Keys every 0.02 s through the swing keep both fists on the snath (Euler
# interpolation between far-apart keys would let the grip slip). Grab (0.16): the left hand takes
# the upright snath in front; wind-up (0.30-0.38): torso turned to
# the left, the snath raised out to the left in front of the chest; hit (0.50): the snath level across
# the front at chest height, blade forward; follow (0.62): torso turned right, the snath points ahead
# and the blade sweeps out to the right; recover (0.76): still two-handed, the snath brought upright
# in front before the left hand lets go.
CLEAVE_PATH = {
    0.16: {"body": [-3.0, -15.0, 0.0], "arm_right": [-39.0, -6.0, 0.0], "scythe": [38.9, -6.4, 17.4], "arm_left": [-94.0, 51.2, 0.0]},
    0.23: {"body": [-4.5, -25.0, 0.0], "arm_right": [-53.0, 8.0, 0.0], "scythe": [42.1, -38.6, 15.1], "arm_left": [-95.5, 43.3, 0.0]},
    0.3: {"body": [-6.0, -35.0, 0.0], "arm_right": [-70.0, 17.0, 0.0], "scythe": [46.2, -64.0, 11.7], "arm_left": [-95.1, 39.4, 0.0]},
    0.38: {"body": [-6.0, -39.0, 0.0], "arm_right": [-73.0, 15.0, 0.0], "scythe": [53.2, -63.9, 7.3], "arm_left": [-98.0, 37.3, 0.0]},
    0.4: {"body": [-4.0, -31.2, 0.0], "arm_right": [-76.0, 14.0, 0.0], "scythe": [54.2, -67.5, 10.5], "arm_left": [-96.9, 33.5, 0.0]},
    0.42: {"body": [-2.0, -23.3, 0.0], "arm_right": [-77.0, 13.0, 0.0], "scythe": [49.2, -71.1, 19.2], "arm_left": [-93.7, 30.1, 0.0]},
    0.44: {"body": [0.0, -15.5, 0.0], "arm_right": [-76.0, 12.0, 0.0], "scythe": [35.8, -73.4, 35.8], "arm_left": [-88.4, 27.3, 0.0]},
    0.46: {"body": [2.0, -7.7, 0.0], "arm_right": [-73.0, 10.0, 0.0], "scythe": [16.9, -72.7, 58.8], "arm_left": [-81.2, 24.1, 0.0]},
    0.48: {"body": [4.0, 0.2, 0.0], "arm_right": [-69.0, 4.0, 0.0], "scythe": [6.1, -69.0, 77.6], "arm_left": [-73.1, 17.7, 0.0]},
    0.5: {"body": [6.0, 8.0, 0.0], "arm_right": [-67.0, -5.0, 0.0], "scythe": [5.0, -67.0, 90.0], "arm_left": [-67.2, 8.8, 0.0]},
    0.52: {"body": [6.7, 12.5, 0.0], "arm_right": [-64.0, -36.0, 0.0], "scythe": [45.2, -64.8, 91.7], "arm_left": [-64.2, -18.0, 0.0]},
    0.54: {"body": [7.3, 17.0, 0.0], "arm_right": [-63.0, -64.0, 0.0], "scythe": [87.8, -65.3, 90.2], "arm_left": [-61.5, -33.7, 0.0]},
    0.56: {"body": [8.0, 21.5, 0.0], "arm_right": [-62.0, -77.0, 0.0], "scythe": [119.0, -65.2, 86.3], "arm_left": [-59.0, -30.4, 0.0]},
    0.58: {"body": [8.7, 26.0, 0.0], "arm_right": [-62.0, -84.0, 0.0], "scythe": [144.2, -64.9, 82.1], "arm_left": [-57.7, -20.4, 0.0]},
    0.6: {"body": [9.3, 30.5, 0.0], "arm_right": [-64.0, -87.0, 0.0], "scythe": [163.1, -66.0, 78.6], "arm_left": [-59.1, -9.9, 0.0]},
    0.62: {"body": [10.0, 35.0, 0.0], "arm_right": [-65.0, -89.0, 0.0], "scythe": [177.0, -65.9, 76.8], "arm_left": [-59.8, -0.6, 0.0]},
    0.655: {"body": [8.5, 28.8, 0.0], "arm_right": [-57.0, -83.0, 0.0], "scythe": [143.3, -51.0, 108.0], "arm_left": [-69.2, 3.2, 0.0]},
    0.69: {"body": [7.0, 22.5, 0.0], "arm_right": [-46.0, -67.0, 0.0], "scythe": [124.1, -18.0, 118.9], "arm_left": [-80.7, 14.1, 0.0]},
    0.725: {"body": [5.5, 16.2, 0.0], "arm_right": [-40.0, -44.0, 0.0], "scythe": [108.6, 18.5, 111.5], "arm_left": [-91.0, 31.1, 0.0]},
    0.76: {"body": [4.0, 10.0, 0.0], "arm_right": [-38.0, -28.0, 0.0], "scythe": [84.0, 41.5, 82.5], "arm_left": [-95.0, 47.4, 0.0]},
}


ORB_N = 3               # soul wisps circling the reaper (signature)
ORB_Y = 17              # orbit height (model px)
ORB_R = 10              # orbit radius


# ---------------------------------------------------------------------------------------- model
def _cut(cubes, x0=-99.0, x1=99.0, z0=-99.0, z1=99.0) -> list:
    """The part of ``cubes`` inside a box; slivers under one pixel are dropped."""
    out = []
    for o, s, *_ in cubes:
        a, b = max(o[0], x0), min(o[0] + s[0], x1)
        c, d = max(o[2], z0), min(o[2] + s[2], z1)
        if b - a >= 1 and d - c >= 1:
            out.append(box(a, o[1], c, b - a, s[1], d - c))
    return out


HOOD = egg(28.6, 0.5, 5.4, 5.8, 5.7, 2.7, up=5.4)
SKIRT = limb([(5, 0.2), (12, 0)], [(5, 5.1), (9, 4.6), (12.5, 4.0)], 0.8, 2.5)
OVER_SKIRT = limb([(1.5, 0.2), (12, 0)], [(1.5, 6.0), (6, 5.4), (12.5, 4.4)], 0.82, 2.5)


def _opening(x: float, y: float) -> bool:
    """The pointed opening of the hood round the face."""
    return abs(x) < (3.5 if y < 29.5 else 3.0 if y < 30.5 else 2.0 if y < 31.5 else 1.0 if y < 32 else 0)


def _brim(w: float, y0: float, y1: float, z0: float, z1: float) -> list:
    """One layer of the brim: ``w`` px to each side, the corners cut, open round the face."""
    return plate(lambda x, y: abs(x) < w - max(0.0, y - y1 + 1.5) * 0.7 and not _opening(x, y), -6, 6, y0, y1, z0, z1)


def _tongue(a: float) -> float:
    """How far the pointed tongues of the mantle hang at ``a`` px round the body."""
    return 1.9 * abs(((a / 4.4 + 0.5) % 1) - 0.5) * 2


# the blade in the (z, y) plane: back line and edge of the crescent, both meeting in the hooked point
def _back(z: float) -> float:
    t = min(1.0, max(0.0, (-z - 0.5) / 18))
    return 36.4 - 13.6 * t ** 2.5


def _edge(z: float) -> float:
    t = min(1.0, max(0.0, (-z - 0.5) / 18))
    return _back(z) - 4.9 * (1 - t ** 2.2) - 0.2


def _arm(side: int) -> list[Bone]:
    """Upper arm (bone in a sleeve) + forearm (bony wrist in a bell cuff) + bony fist. side +1 = left."""
    s = "left" if side > 0 else "right"
    x = 5 * side
    return [
        Bone(f"arm_{s}", "body", (x, 22, 0), rotation=REST[f"arm_{s}"], cubes=tag("sleeve", loft(
            limb(0, [(16.5, 1.7), (19, 2.0), (22, 2.4), (24, 1.7), (24.6, 1.0)], 1.05), 16.5, 24.5, -2.5, 2.5, x))),
        Bone(f"forearm_{s}", f"arm_{s}", (x, 18, 0), rotation=REST.get(f"forearm_{s}", (0, 0, 0)), cubes=[
            *tag("bone", rod([(x, 13, 0), (x, 16, 0)], (0.9, 0.8))),
            *tag("cuff", loft(limb([(14, 0.4), (18, 0)], [(14, 3.0), (15.5, 2.5), (18.5, 1.8)], 1.0), 14, 18.5, -3, 3.5, x))]),
        # the right fist is carried by the scythe bone (same pivot), so it closes square round the
        # snath at any scythe angle; the hand bone stays as the joint
        Bone(f"hand_{s}", f"forearm_{s}", (x, FIST, 0), cubes=tag("fist", blob(x, 13, 0, 1.65, 1.6, 1.65, 3.2)) if side > 0 else []),
    ]


@cache
def bones() -> list[Bone]:
    over = loft(OVER_SKIRT, 1.5, 12.5, -5.5, 5.5)
    out = [
        Bone("root", None, (0, 0, 0)),
        # the body pivots at the waist and carries no cloth itself: the robe is its own bone so the
        # death can collapse it empty while head and arms fall
        Bone("body", "root", (0, 14, 0)),
        # robe (pivot at the hem, so a scale collapses it downwards onto the ground)
        Bone("robe", "body", (0, 5, 0), cubes=[
            *tag("robe", loft(limb(0, [(12, 4.1), (15, 3.6), (20, 4.2), (24, 3.6)], 0.78, 2.7), 12, 24, -4, 4)),
            *tag("mantle", loft(egg(21.6, 0.1, 6.0, 3.6, 4.5, 2.6, up=2.8), 18.5, 24.5, -4.5, 5)),
            *tag("clasp", blob(0, 21.5, -4.5, 1.2, 1.2, 0.8, 2.2)),
            *tag("sash", loft(limb(0, [(12, 4.5), (14, 4.2)], 0.82, 2.6), 12, 14, -4, 4)),
            *tag("sash_end", plate(lambda z, y: y > 6.4 + 0.9 * abs(z), -1.5, 1.5, 6, 13, 4, 5, "x"))]),
        # the flared skirt hangs from the waist and drifts
        Bone("robe_skirt", "robe", (0, 12, 0), cubes=tag("skirt", loft(SKIRT, 5, 12.5, -4.5, 4.5))),
        # front panels (parted in the middle) and a back panel that swing on their own
        Bone("panel_left", "robe_skirt", (2.25, 12, -4), cubes=tag("panel", _cut(over, x0=0.5, z1=-1.5))),
        Bone("panel_right", "robe_skirt", (-2.25, 12, -4), cubes=tag("panel", _cut(over, x1=-0.5, z1=-1.5))),
        Bone("panel_back", "robe_skirt", (0, 12, 4), cubes=tag("panel", _cut(over, -4, 4, z0=1.5))),
        # the void smoke the robe trails off into instead of legs
        Bone("void_wisp", "robe_skirt", (0, 5, 0), cubes=tag("smoke", loft(
            limb([(-3, 2.2), (0, 0.6), (3, 0), (6, 0.2)], [(-3, 0.5), (-1, 1.2), (2, 2.6), (6, 3.8)], 0.8, 2.3), -3, 6, -4, 4))),
        Bone("tatter_front", "robe_skirt", (0, 5, -3), cubes=tag("tatter", plate(lambda x, y: y > -0.4 + 1.4 * abs(x + 0.3), -1.5, 1.5, -1, 6, -3.75, -2.75))),
        Bone("tatter_back", "robe_skirt", (3, 5, 3), cubes=tag("tatter", plate(lambda x, y: y > -1 + 1.5 * abs(x - 2.7), 1.5, 4.5, -1, 6, 2.5, 3.5))),
        Bone("tatter_side", "robe_skirt", (-4, 5, 0), cubes=tag("tatter", plate(lambda z, y: y > -0.8 + 1.4 * abs(z), -1.5, 1.5, -1, 6, -4.75, -3.75, "x"))),
        # the hood: a deep cowl. The crown and the sides are one closed block; in front of it the brim steps
        # forward, furthest over the brow, and leaves a pointed opening; below it falls in folds on the shoulders
        Bone("head", "body", (0, 24, 0), cubes=[
            *tag("hood", loft(HOOD, 23, 34, -3, 6.5)),
            *tag("hood", _brim(5.5, 23, 34, -5.5, -2.5)),
            *tag("hood", _brim(5.0, 24.5, 34, -7.0, -5.0)),
            *tag("hood", _brim(4.0, 28, 34.5, -8.0, -6.5)),
            *tag("drape", [box(-6, 22, -3.5, 12, 3.5, 9), box(-5, 21, -4.5, 2.5, 3.5, 3), box(2.5, 21, -4.5, 2.5, 3.5, 3),
                           box(-4, 20, 3, 8, 4, 3.5)])]),
        # the face: nothing but darkness with two burning eyes; the dark is its own bone (it goes out in the
        # death), its lower part is the jaw
        Bone("skull", "head", (0, 24, 0), cubes=tag("skull", [box(-4, 26, -4, 8, 6, 8)])),
        Bone("jaw", "skull", (0, 26, 3), cubes=tag("jaw", [box(-4, 23.5, -4, 8, 2.5, 8)])),
        # the hood's peak rises from the back of the crown and leans back
        Bone("hood_peak", "head", (0, 32.5, -0.5), rotation=(PK, 0, 0), cubes=tag("hood", [
            box(-3.5, 29.5, -3, 7, 5, 6.5), box(-2.5, 34, -2, 5, 3.5, 5), box(-1.5, 37, -1, 3, 3, 3)])),
        *_arm(1),
        *_arm(-1),
        # the scythe, pivot in the right fist; authored along +Y (snath) with the blade along -Z
        Bone("scythe", "hand_right", (-5, FIST, 0), rotation=REST["scythe"], cubes=[
            *tag("wood", loft(limb(0, [(1, 1.0), (7, 0.9), (17, 1.1), (18, 0.9), (26, 1.05), (27, 0.85), (34, 1.0)], 1, 3), 1, 35, -1.5, 1.5, -5)),
            *tag("fist", blob(-5, 13, 0, 1.7, 1.6, 1.75, 3.2)),
            *tag("iron", loft(limb(0, [(-1.5, 0.5), (0.5, 1.3), (2, 1.5), (3, 1.2)], 1, 2.4), -1.5, 3, -2, 2, -5)),
            *tag("wrap", loft(limb(0, [(9, 1.3), (16.5, 1.3)], 1, 3), 9, 16.5, -1.5, 1.5, -5)),
            *tag("wrap", loft(limb(0, [(18.5, 1.3), (24, 1.3)], 1, 3), 18.5, 24, -1.5, 1.5, -5)),
            *tag("iron", loft(limb(0, [(30.5, 1.2), (31.5, 1.7), (36, 1.6), (37, 1.1), (39.5, 0.5)], 1, 2.4), 30.5, 39.5, -2, 2, -5)),
            *tag("gem", blob(-5, 34, 0, 2.1, 0.9, 0.9, 2.2))]),
        # crescent blade with a thicker back; a spur behind the collar
        Bone("scythe_blade", "scythe", (-5, 34, 0), cubes=[
            *tag("blade", plate(lambda z, y: _edge(z) < y < _back(z), -18.5, -1, 22, 37, -5.5, -4.5, "x")),
            *tag("back", plate(lambda z, y: _back(z) - 1.3 < y < _back(z) + 0.4 and z > -11, -12, -1, 30, 37, -6, -4, "x")),
            *tag("spur", plate(lambda z, y: abs(y - 34.2 - 0.12 * z * z) < 1.7 - 0.3 * z, 1, 5, 32, 39, -5.5, -4.5, "x"))]),
    ]
    # soul wisps: small flames of pale light; every clip moves them round the reaper with position keys
    # (periodic, so loops close without a rotation seam)
    out += [Bone(f"soul_orb_{k}", "root", (0, ORB_Y, 0), cubes=tag("soul", loft(
        limb(0, [(ORB_Y - 1.5, 0.7), (ORB_Y - 0.4, 1.4), (ORB_Y + 1, 1.0), (ORB_Y + 3, 0.5)], 1, 2.2), ORB_Y - 1.5, ORB_Y + 3, -1.5, 1.5))) for k in range(ORB_N)]
    return KINDS.strip(out)


# ---------------------------------------------------------------------------------------- clips
def clips() -> dict:
    ar, al, sc = list(REST["arm_right"]), list(REST["arm_left"]), list(REST["scythe"])
    fl = list(REST["forearm_left"])
    Z = [0, 0, 0]
    ONE = [1, 1, 1]

    def add(a, d):
        return [a[i] + d[i] for i in range(3)]

    def keyed(points: dict) -> dict:
        return {"rotation": kf(points)}

    def float_bob(length: float, amount: float, reps: int = 1) -> dict:
        return {"position": cycle(length, 8 * reps, lambda ph: [0, amount * wave((ph * reps) % 1.0), 0])}

    def orbit(ph: float, k: int, turns: float, r: float = ORB_R, lift: float = 0.0) -> list:
        """Orb k on the ring at clip phase ph: whole turns per clip keep loops and actions closed."""
        a = 2 * _m.pi * (turns * ph + k / ORB_N)
        bob = 1.2 * _m.sin(2 * _m.pi * (2 * ph + k / ORB_N))
        return [round(r * _m.cos(a), 3), round(lift + bob, 3), round(r * _m.sin(a), 3)]

    def orbs(length: float, turns: int, steps: int = 24, r: float = ORB_R) -> dict:
        return {f"soul_orb_{k}": {"position": cycle(length, steps, lambda ph, k=k: orbit(ph, k, turns, r))}
                for k in range(ORB_N)}

    def drift(length: float, reps: int, lean: float = 0.0, amp: float = 1.0) -> dict:
        """Cloth that drifts behind the motion: skirt, smoke tail and tatters, each a beat later."""
        def track(base, a, z, lag, r=reps):
            return {"rotation": cycle(length, 8 * r, lambda ph: [base + a * amp * wave((ph * r) % 1.0, -lag),
                                                                  0, z * amp * wave(ph, -lag)])}
        return {"robe_skirt": track(lean * 0.5, 2.0, 1.5, 0.12),
                "void_wisp": track(lean * 1.2, 5.0, 4.0, 0.25),
                "tatter_front": track(lean * 1.6, 7.0, 3.0, 0.3),
                "tatter_back": track(lean * 1.4, 8.0, -3.0, 0.4),
                "tatter_side": track(lean * 1.0, 6.0, 5.0, 0.35),
                "panel_left": track(lean * 0.9, 3.5, 2.0, 0.2),
                "panel_right": track(lean * 0.9, 3.5, -2.0, 0.27),
                "panel_back": track(lean * 1.3, -4.0, 2.5, 0.22)}

    def cloth_keys(points: dict) -> dict:
        """Hand-keyed follow-through: points {t: [x, z]}; tail and tatters swing further and later."""
        end = max(points)
        out = {}
        for bone, k, lag in (("robe_skirt", 0.5, 0.0), ("void_wisp", 1.2, 0.04), ("tatter_front", 1.6, 0.06),
                             ("tatter_back", 1.5, 0.08), ("tatter_side", 1.3, 0.07),
                             ("panel_left", 0.9, 0.03), ("panel_right", 0.9, 0.05), ("panel_back", 1.1, 0.04)):
            keys = {}
            for t, v in points.items():
                tt = t if t in (0, end) else round(min(t + lag, end - 0.02), 3)
                keys[tt] = [round(v[0] * k, 2), 0, round(v[1] * k, 2)]
            out[bone] = keyed(keys)
        return out

    # both fists stay closed on the snath, so the arms and the scythe move with the body as one
    hold = {bone: keyed({0: list(pose)}) for bone, pose in HOLD.items()}

    # ---- idle: an unhurried hover. The bob is slow and deep; the cloth, smoke and tatters drift a
    # beat behind it; the head turns slowly to look round under the hood; the souls circle.
    L = 4.0
    idle = {
        "root": float_bob(L, 1.3, 2),
        "body": {"rotation": cycle(L, 16, lambda ph: [1.5 * wave(2 * ph % 1.0, 0.2), 0, 0])},
        "head": {"rotation": cycle(L, 16, lambda ph: [3 + 2 * wave(ph, 0.4), 18 * wave(ph), 0])},
        "hood_peak": {"rotation": cycle(L, 16, lambda ph: [PK + 3 * wave(2 * ph % 1.0, 0.45), 0, -4 * wave(ph, 0.2)])},
        **hold,
        "jaw": {"rotation": cycle(L, 16, lambda ph: [1 + 1 * wave(2 * ph % 1.0, 0.1), 0, 0])},
        **drift(L, 2),
        **orbs(L, 1),
    }

    # ---- float_walk: it never runs. A slow glide, leaning in a little; arms barely move, the
    # head stays level (eyes on the target), the robe, smoke and tatters stream back behind it.
    W = 2.0
    walk = {
        "root": float_bob(W, 0.9),
        "body": {"rotation": cycle(W, 8, lambda ph: [7, 2 * wave(ph), 0])},
        "head": {"rotation": cycle(W, 8, lambda ph: [-6, -2 * wave(ph), 0])},
        "hood_peak": {"rotation": cycle(W, 8, lambda ph: [PK - 14 + 4 * wave(ph, 0.3), 0, 0])},
        **hold,
        **drift(W, 1, lean=12, amp=1.3),
        **orbs(W, 1),
    }

    # ---- cleave: two-handed reaping sweep (forward kinematics poses); the robe trails the arc
    # Timing (Java): the hit lands on the trigger tick and this controller blends 5 ticks in, so
    # the anticipation is kept short: the FK path (authored with the hit at 0.5 s) is time-warped
    # so the blade crosses the front at 0.36 s (game tick ~12, where the delayed cleave sound
    # peaks); the follow-through and the two-handed recovery get the time instead (weight).
    C = 0.9
    warp_pts = ((0, 0), (0.16, 0.1), (0.38, 0.28), (0.5, 0.36), (0.62, 0.48), (0.76, 0.66), (C, C))

    def warp(t):
        for (a, wa), (b, wb) in zip(warp_pts, warp_pts[1:]):
            if a <= t <= b:
                return round(wa + (wb - wa) * (t - a) / (b - a), 4)
        return t
    cleave = {}
    for name, rest in (("body", Z), ("arm_right", ar), ("arm_left", al), ("scythe", sc)):
        keys = {0: rest, C: rest}
        keys.update({warp(t): list(pose[name]) for t, pose in CLEAVE_PATH.items()})
        cleave[name] = keyed(keys)

    def wk(points):
        return {warp(t): v for t, v in points.items()}
    cleave["forearm_left"] = keyed(wk({0: fl, 0.1: [-30, 0, 0], 0.16: Z, 0.76: Z, 0.83: [-24, 0, 0], C: fl}))
    cleave["forearm_right"] = keyed(wk({0: Z, 0.3: [-10, 0, 0], 0.5: [4, 0, 0], 0.62: Z, C: Z}))
    cleave["head"] = keyed(wk({0: Z, 0.3: [-4, -24, 0], 0.46: [4, 0, 0], 0.62: [6, 20, 0], 0.76: [2, 8, 0], C: Z}))
    cleave["jaw"] = keyed(wk({0: Z, 0.3: [4, 0, 0], 0.48: [16, 0, 0], 0.62: [6, 0, 0], C: Z}))
    cleave["hood_peak"] = keyed(wk({0: [PK, 0, 0], 0.34: [PK + 4, 0, 8], 0.54: [PK - 8, 0, -12], 0.7: [PK - 2, 0, 7],
                                    0.82: [PK + 2, 0, -2], C: [PK, 0, 0]}))
    cleave["root"] = {"position": kf(wk({0: Z, 0.3: [0, 1.5, 0.6], 0.5: [0, -1, -1.5], 0.62: [0, -0.6, -1.2], C: Z}))}
    cleave.update(cloth_keys(wk({0: [0, 0], 0.3: [-4, 8], 0.5: [10, -10], 0.66: [6, -14], 0.8: [-3, 4], C: [0, 0]})))
    cleave.update(orbs(C, 1, r=ORB_R + 1))

    # ---- rift_cast: the evoker's spell pose with the left arm (raised out, weaving), the scythe
    # lifted forward in the right hand; the souls widen their ring
    # Java: the rift is telegraphed for 24 ticks and released on tick 24 (second rift sound); with
    # the 5-tick blend that is clip time 0.95 s. The hand weaves the rift open, then on the release
    # drives down and forward (the rift tears along the ground), the jaw gapes; the action lasts
    # 34 ticks, so the clip settles until 1.45 s instead of standing still at rest.
    R = 1.45
    rift = {
        "arm_left": keyed({0: al, 0.3: [-20, 0, -120], 0.55: [-10, 0, -130], 0.8: [-26, 0, -122], 0.88: [-40, 0, -128],
                           0.95: [-62, 0, -40], 1.05: [-66, 0, -34], 1.2: [-30, 0, -14], R: al}),
        "forearm_left": keyed({0: fl, 0.3: [-35, 0, 0], 0.55: [-10, 0, 0], 0.8: [-35, 0, 0], 0.88: [-45, 0, 0],
                               0.95: [-4, 0, 0], 1.05: [-6, 0, 0], 1.25: [-20, 0, 0], R: fl}),
        "jaw": keyed({0: Z, 0.3: [12, 0, 0], 0.55: [6, 0, 0], 0.8: [10, 0, 0], 0.95: [26, 0, 0], 1.1: [18, 0, 0], 1.3: [4, 0, 0], R: Z}),
        "arm_right": keyed({0: ar, 0.3: [-70, 0, 20], 0.88: [-76, 0, 22], 0.95: [-62, 0, 16], 1.25: add(ar, [-6, 0, 2]), R: ar}),
        "scythe": keyed({0: sc, 0.3: [70, 20, -10], 0.88: [75, 20, -10], 0.95: [62, 20, -6], 1.25: add(sc, [4, 0, 0]), R: sc}),
        "body": keyed({0: Z, 0.3: [-6, 0, 0], 0.88: [-9, 4, 0], 0.95: [10, -6, 0], 1.1: [8, -4, 0], R: Z}),
        "head": keyed({0: Z, 0.3: [-14, 0, 0], 0.88: [-18, 0, 0], 0.95: [6, 0, 0], 1.1: [4, 0, 0], R: Z}),
        "hood_peak": keyed({0: [PK, 0, 0], 0.3: [PK + 10, 0, 0], 0.88: [PK + 12, 0, 0], 1.0: [PK - 10, 0, 0], 1.2: [PK + 3, 0, 0], R: [PK, 0, 0]}),
        "root": {"position": kf({0: Z, 0.3: [0, 2, 0], 0.88: [0, 2.4, 0], 0.95: [0, 0.2, -1], 1.1: [0, 0.4, -0.8], R: Z})},
        **cloth_keys({0: [0, 0], 0.3: [-5, 3], 0.55: [-6, -3], 0.88: [-6, 3], 1.0: [10, -2], 1.2: [-3, 1], R: [0, 0]}),
        **orbs(R, 1, r=ORB_R + 2),
    }

    # ---- death_mark: the left arm points at the victim, the hooded head tilts, very still
    # Java: the mark is held 34 ticks (warm-up) and released with the second mark sound on tick 34
    # = clip 1.45 s; the action lasts 46 ticks. The finger points and holds (only a slow hover and a
    # creeping lean in), on the release the hand closes and yanks back - the mark is called in.
    M = 2.05
    mark = {
        "arm_left": keyed({0: al, 0.12: [-60, 4, 6], 0.3: [-92, 8, 0], 0.36: [-89, 8, 0], 1.3: [-94, 8, -2],
                           1.38: [-98, 8, -4], 1.47: [-62, 10, 8], 1.58: [-56, 10, 10], 1.8: [-24, 4, 2], M: al}),
        "forearm_left": keyed({0: fl, 0.12: [-30, 0, 0], 0.3: Z, 1.38: Z, 1.47: [-62, 0, 0], 1.58: [-58, 0, 0], 1.85: [-20, 0, 0], M: fl}),
        "body": keyed({0: Z, 0.3: [-4, -10, 0], 1.38: [-6, -12, 0], 1.47: [3, -6, 0], 1.6: [2, -5, 0], M: Z}),
        "head": keyed({0: Z, 0.3: [-6, 6, 14], 1.38: [-9, 6, 16], 1.47: [-2, 4, 8], 1.6: [-3, 4, 8], M: Z}),
        "jaw": keyed({0: Z, 0.3: [3, 0, 0], 1.38: [5, 0, 0], 1.47: [20, 0, 0], 1.6: [14, 0, 0], 1.85: [2, 0, 0], M: Z}),
        "hood_peak": keyed({0: [PK, 0, 0], 0.36: [PK + 4, 0, -8], 1.38: [PK + 5, 0, -9], 1.52: [PK - 8, 0, 4], 1.7: [PK + 2, 0, -2], M: [PK, 0, 0]}),
        "root": {"position": kf({0: Z, 0.3: [0, 0.6, 0], 0.8: [0, 1.4, 0], 1.38: [0, 0.8, -0.4], 1.47: [0, 1.6, 0.8],
                                 1.7: [0, 0.6, 0.3], M: Z})},
        **cloth_keys({0: [0, 0], 0.3: [3, -4], 1.38: [3, -5], 1.5: [-6, 3], 1.7: [2, -1], M: [0, 0]}),
        **orbs(M, 1),
    }

    # ---- snare: the free arm flings out to the side and pulls back in, the body rocks
    # Java: 26 ticks; the victim is yanked on the trigger tick, the snare sound (delayed 6 ticks)
    # peaks on tick ~13 = clip 0.42 s, the pull. Anticipation: the hand gathers in across the
    # chest (0.1), flings the soul chain out (0.22), holds the catch, then hauls it in hard (0.42)
    # with the body rocking back, and settles.
    S = 1.05
    snare = {
        "arm_left": keyed({0: al, 0.1: [-40, 0, 20], 0.22: [-52, 0, -84], 0.3: [-50, 0, -80], 0.42: [-62, 0, -6],
                           0.5: [-58, 0, -2], 0.75: [-20, 0, -4], S: al}),
        "forearm_left": keyed({0: fl, 0.1: [-70, 0, 0], 0.22: [-4, 0, 0], 0.3: [-6, 0, 0], 0.42: [-64, 0, 0], 0.55: [-56, 0, 0], 0.8: [-22, 0, 0], S: fl}),
        "jaw": keyed({0: Z, 0.22: [10, 0, 0], 0.32: [6, 0, 0], 0.42: [16, 0, 0], 0.6: [3, 0, 0], S: Z}),
        "arm_right": keyed({0: ar, 0.22: add(ar, [-10, 0, 12]), 0.42: add(ar, [-4, 0, 2]), S: ar}),
        "body": keyed({0: Z, 0.1: [2, -10, 0], 0.22: [-8, 10, 0], 0.32: [-7, 9, 0], 0.42: [10, -8, 0], 0.55: [8, -6, 0], S: Z}),
        "head": keyed({0: Z, 0.1: [2, -6, 0], 0.22: [-8, 4, 0], 0.42: [8, -2, 0], 0.6: [4, 0, 0], S: Z}),
        "hood_peak": keyed({0: [PK, 0, 0], 0.26: [PK + 8, 0, 0], 0.48: [PK - 10, 0, 0], 0.66: [PK + 3, 0, 0], S: [PK, 0, 0]}),
        "root": {"position": kf({0: Z, 0.22: [0, 0.8, -0.6], 0.42: [0, -0.4, 1.0], 0.6: [0, 0, 0.6], S: Z})},
        **cloth_keys({0: [0, 0], 0.22: [-6, 6], 0.42: [10, -4], 0.62: [-3, 1], S: [0, 0]}),
        **orbs(S, 0),
    }

    # ---- siphon: the scythe is raised high beside the hood, the head thrown back, the reaper rises;
    # the souls spiral in to its chest and vanish into it, then are let out again round the ring
    P = 1.7

    def siphon_orb(ph, k):
        t = ph * P
        if t <= 0.4:
            r, lift, s = ORB_R - 2 * t / 0.4, 2 * t / 0.4, 1.0
        elif t <= 1.1:
            u = (t - 0.4) / 0.7
            r, lift, s = (ORB_R - 2) * (1 - u) + 1.5 * u, 2 + 3 * u, 1.0 - 0.6 * u
        elif t <= 1.3:
            u = (t - 1.1) / 0.2
            r, lift, s = 1.5 * (1 - u), 5, 0.4 * (1 - u) + 0.05 * u
        else:
            u = (t - 1.3) / 0.4
            r, lift, s = ORB_R * u, 5 * (1 - u), 0.05 + 0.95 * u
        pos = orbit(ph, k, 2, r, lift)
        pos[2] = round(pos[2] - 3 * min(1.0, lift / 5), 3)     # the chest is in front of the orbit centre
        return pos, [round(s, 3)] * 3

    siphon = {
        "arm_left": keyed({0: al, 0.4: [-150, 0, 25], 1.4: [-155, 0, 28], P: al}),   # raised: +Z spreads out
        "forearm_left": keyed({0: fl, 0.4: [-25, 0, 0], 1.4: [-30, 0, 0], P: fl}),
        "jaw": keyed({0: Z, 0.4: [24, 0, 0], 0.9: [28, 0, 0], 1.4: [24, 0, 0], P: Z}),
        "arm_right": keyed({0: ar, 0.4: [-150, 0, -30], 1.4: [-155, 0, -33], P: ar}),
        "scythe": keyed({0: sc, 0.4: [91.1, -64.3, 55.1], 1.4: [96.5, -69.1, 47.5], P: sc}),  # snath upright beside the hood
        "body": keyed({0: Z, 0.4: [-12, 0, 0], 1.4: [-14, 0, 0], P: Z}),
        "head": keyed({0: Z, 0.4: [-25, 0, 0], 1.4: [-28, 0, 0], P: Z}),
        "hood_peak": keyed({0: [PK, 0, 0], 0.4: [PK + 18, 0, 0], 1.4: [PK + 20, 0, 0], P: [PK, 0, 0]}),
        "root": {"position": kf({0: Z, 0.4: [0, 3, 0], 1.4: [0, 3.5, 0], P: Z})},
        **cloth_keys({0: [0, 0], 0.4: [-6, 3], 0.9: [-8, -3], 1.4: [-6, 3], P: [0, 0]}),
    }
    for k in range(ORB_N):
        siphon[f"soul_orb_{k}"] = {
            "position": cycle(P, 34, lambda ph, k=k: siphon_orb(ph, k)[0]),
            "scale": cycle(P, 34, lambda ph, k=k: siphon_orb(ph, k)[1])}

    # ---- shadow_step: it melts down into its own void smoke, is gone, and rises out of it again
    T = 0.7
    step = {
        "root": {"scale": kf({0: ONE, 0.08: [0.95, 1.06, 0.95], 0.18: [1.15, 0.45, 1.15], 0.28: [1.5, 0.06, 1.5],
                              0.32: [0.01, 0.01, 0.01], 0.44: [0.01, 0.01, 0.01], 0.48: [1.4, 0.08, 1.4],
                              0.58: [0.8, 1.15, 0.8], 0.64: [1.04, 0.97, 1.04], T: ONE}),
                 "position": kf({0: Z, 0.08: [0, 1, 0], 0.28: [0, -1, 0], 0.48: [0, -1, 0], 0.58: [0, 1.5, 0], T: Z})},
        "void_wisp": {"scale": kf({0: ONE, 0.18: [1.8, 1.0, 1.8], 0.28: [2.6, 1.0, 2.6], 0.48: [2.6, 1.0, 2.6],
                                   0.58: [1.4, 1.0, 1.4], T: ONE})},
        "head": keyed({0: Z, 0.08: [12, 0, 0], 0.28: [20, 0, 0], 0.48: [-10, 0, 0], 0.58: [-6, 0, 0], T: Z}),
        **cloth_keys({0: [0, 0], 0.18: [-10, 0], 0.48: [12, 0], 0.58: [-6, 0], T: [0, 0]}),
        **orbs(T, 0, r=ORB_R - 2),
    }

    # ---- hurt: a short knock back, head and arms a beat behind
    def rattle(base, a):
        return keyed({0: base, 0.06: add(base, a), 0.14: add(base, [-x * 0.5 for x in a]),
                      0.22: add(base, [x * 0.2 for x in a]), 0.3: base})
    hurt = {"body": rattle(Z, [-10, 6, 0]), "head": rattle(Z, [-10, -6, 4]),
            "arm_left": rattle(al, [-10, 0, -10]), "arm_right": rattle(ar, [-6, 0, 6]),
            "hood_peak": rattle([PK, 0, 0], [12, 0, 0]),
            "forearm_left": rattle(fl, [-16, 0, 0]), "forearm_right": rattle(Z, [-6, 0, 0]),
            "jaw": rattle(Z, [18, 0, 0]),
            "panel_left": rattle(Z, [10, 0, 0]), "panel_right": rattle(Z, [10, 0, 0]),
            "panel_back": rattle(Z, [-10, 0, 0]),
            "robe_skirt": rattle(Z, [8, 0, 0]), "void_wisp": rattle(Z, [14, 0, 0]),
            "tatter_front": rattle(Z, [16, 0, 0]), "tatter_back": rattle(Z, [18, 0, 0]),
            "tatter_side": rattle(Z, [14, 0, 6]),
            **orbs(0.3, 0)}

    # ---- death (1 s, the entity is removed after 20 ticks): a jolt, the souls fly out and fade;
    # the robe collapses empty onto the ground, the hood sinks onto the pile, the skull drops out
    # of it and rolls in front; the arms fall limp and the scythe tips over.
    D = 1.0
    death = {
        "root": {"position": kf({0: Z, 0.18: [0, 1.5, 0], 0.5: [0, -4, 0], D: [0, -4.5, 0]})},
        "body": keyed({0: Z, 0.18: [-10, 0, 0], 0.5: [6, 0, 0], D: [4, 0, 0]}),
        "robe": {"scale": kf({0: ONE, 0.18: [1, 1.04, 1], 0.4: [1.08, 0.6, 1.08], 0.55: [1.2, 0.22, 1.2],
                              0.62: [1.24, 0.17, 1.24], D: [1.25, 0.16, 1.25]})},
        "void_wisp": {"scale": kf({0: ONE, 0.3: [1.6, 0.8, 1.6], 0.6: [0.8, 0.4, 0.8], 0.8: [0.01, 0.01, 0.01],
                                   D: [0.01, 0.01, 0.01]})},
        "tatter_front": keyed({0: Z, 0.2: [-20, 0, 0], 0.55: [-70, 0, 0], D: [-80, 0, 0]}),
        "tatter_back": keyed({0: Z, 0.2: [24, 0, 0], 0.55: [75, 0, 0], D: [85, 0, 0]}),
        "tatter_side": keyed({0: Z, 0.2: [0, 0, 20], 0.55: [0, 0, 70], D: [0, 0, 80]}),
        "panel_left": keyed({0: Z, 0.2: [-14, 0, -6], 0.55: [-60, 0, -14], D: [-72, 0, -16]}),
        "panel_right": keyed({0: Z, 0.2: [-14, 0, 6], 0.55: [-60, 0, 14], D: [-72, 0, 16]}),
        "panel_back": keyed({0: Z, 0.2: [16, 0, 0], 0.55: [62, 0, 0], D: [74, 0, 0]}),
        "jaw": keyed({0: Z, 0.18: [30, 0, 0], 0.5: [8, 0, 0], 0.75: [26, 0, 4], D: [22, 0, 4]}),
        "forearm_left": keyed({0: fl, 0.18: [-40, 0, 0], 0.55: [-4, 0, 0], D: [-2, 0, 0]}),
        "forearm_right": keyed({0: Z, 0.18: [-30, 0, 0], 0.55: [-6, 0, 0], D: [-4, 0, 0]}),
        "head": {"rotation": kf({0: Z, 0.18: [-24, 0, 0], 0.5: [10, 0, 6], D: [16, 0, 8]}),
                 "position": kf({0: Z, 0.18: [0, 0.5, 0], 0.5: [0, -12, 0], 0.6: [0, -13.5, 0], D: [0, -14, 0]})},
        "skull": {"scale": kf({0: ONE, 0.45: ONE, 0.75: [1, 0.05, 1], D: [1, 0.05, 1]}), "rotation": kf({0: Z, 0.5: Z, 0.7: [-30, 10, 24], 0.82: [-22, 14, 30], 0.9: [-26, 14, 28], D: [-26, 14, 28]}),
                  "position": kf({0: Z, 0.5: Z, 0.62: [0, -2, -3], 0.72: [0, -5.5, -6], 0.8: [0, -4.5, -7.5],
                                  0.88: [0, -5.5, -8.5], D: [0, -5.5, -8.5]})},
        "hood_peak": keyed({0: [PK, 0, 0], 0.18: [PK + 16, 0, 0], 0.5: [PK - 10, 0, 0], 0.75: [PK + 20, 0, 0], D: [PK + 16, 0, 0]}),
        "arm_left": {"rotation": kf({0: al, 0.18: [-30, 0, -40], 0.55: [-6, 0, -18], D: [0, 0, -24]}),
                     "position": kf({0: Z, 0.4: [0, -5, 0], 0.6: [0, -11, 0], D: [0, -12, 0]})},
        "arm_right": {"rotation": kf({0: ar, 0.18: [-40, 0, 40], 0.55: [-10, 0, 18], D: [-6, 0, 24]}),
                      "position": kf({0: Z, 0.4: [0, -5, 0], 0.6: [0, -11, 0], D: [0, -12, 0]})},
        "scythe": keyed({0: sc, 0.18: add(sc, [-6, 0, -6]), 0.5: add(sc, [20, 0, 30]), 0.7: add(sc, [44, 0, 58]),
                         0.8: add(sc, [40, 0, 54]), D: add(sc, [42, 0, 56])}),
    }
    for k in range(ORB_N):
        pts, scl = {}, {}
        for i in range(11):
            t = round(i / 10, 2)
            u = min(1.0, t / 0.7)
            pts[t] = orbit(0.1 * u, k, 1, ORB_R + 10 * u, 6 * u)
            scl[t] = [round(max(0.01, 1 - u ** 1.5), 3)] * 3
        death[f"soul_orb_{k}"] = {"position": kf(pts), "scale": kf(scl)}

    # The entity is removed 20 ticks after death and this controller blends 5 ticks in, so only
    # 0.75 s of the death clip are ever seen: the whole fall is compressed into that window.
    DF = 0.72
    death = {bone: {ch: {f"{float(t) * DF:.4g}": v for t, v in keys.items()} for ch, keys in track.items()}
             for bone, track in death.items()}
    for track in death.values():                # the clip stays 1 s long: the end pose is held
        for keys in track.values():
            keys[f"{D:.4g}"] = keys[max(keys, key=float)]

    # ---- reap: the return cut. The cleave's solved two-handed path run backwards, so the scythe comes
    # back from the right to the left; Java: warning ring for 14 ticks, the cut lands on tick 14
    # (clip 0.45 s with the 5-tick blend).
    RP = 0.95
    back_pts = ((0, 0), (0.14, 0.12), (0.28, 0.32), (0.4, 0.45), (0.52, 0.58), (0.74, 0.8), (C, RP))

    def back(t):
        t = C - t
        for (a, wa), (b, wb) in zip(back_pts, back_pts[1:]):
            if a <= t <= b:
                return round(wa + (wb - wa) * (t - a) / (b - a), 4)
        return t
    reap = {}
    for name, rest in (("body", Z), ("arm_right", ar), ("arm_left", al), ("scythe", sc)):
        keys = {0: rest, RP: rest}
        keys.update({back(t): list(pose[name]) for t, pose in CLEAVE_PATH.items()})
        reap[name] = keyed(keys)
    reap["forearm_left"] = keyed({0: fl, 0.06: [-24, 0, 0], 0.12: Z, 0.8: Z, 0.87: [-30, 0, 0], RP: fl})
    reap["head"] = keyed({0: Z, 0.3: [2, 22, 0], 0.45: [6, 0, 0], 0.6: [4, -20, 0], RP: Z})
    reap["jaw"] = keyed({0: Z, 0.3: [6, 0, 0], 0.45: [22, 0, 0], 0.65: [8, 0, 0], RP: Z})
    reap["hood_peak"] = keyed({0: [PK, 0, 0], 0.32: [PK + 4, 0, -8], 0.52: [PK - 8, 0, 12], 0.75: [PK + 2, 0, -4], RP: [PK, 0, 0]})
    reap["root"] = {"position": kf({0: Z, 0.3: [0, 1.2, 0.8], 0.45: [0, -1, -1.4], 0.62: [0, -0.5, -0.8], RP: Z})}
    reap.update(cloth_keys({0: [0, 0], 0.28: [-4, -8], 0.47: [10, 10], 0.62: [6, 14], 0.8: [-3, -4], RP: [0, 0]}))
    reap.update(orbs(RP, -1, r=ORB_R + 1))

    # ---- harvest: the reaper rises with the scythe held level and turns three times on the spot; the
    # robe and the souls are flung outwards. Java: the ring warns for 24 ticks, the cuts land on ticks
    # 28, 40 and 52 (one per turn), the pull stops with the last one; the clip settles until 3.3 s.
    H = 3.3
    level = CLEAVE_PATH[0.5]
    spin = {0: Z, 0.35: [0, 30, 0], 0.95: [0, 40, 0], 1.15: [0, -80, 0], 1.75: [0, -440, 0], 2.35: [0, -800, 0],
            2.7: [0, -1040, 0], 3.0: [0, -1085, 0], 3.2: [0, -1080, 0], H - 0.004: [0, -1080, 0],
            H: Z}       # three whole turns: back to 0 at the very end, so the blend into the loop does not unwind them
    harvest = {
        "root": {"rotation": kf(spin),
                 "position": kf({0: Z, 0.4: [0, 4, 0], 0.95: [0, 5, 0], 1.15: [0, 2, 0], 2.35: [0, 2, 0], 2.8: [0, -0.5, 0], H: Z})},
        "body": keyed({0: Z, 0.35: [-8, 0, 0], 0.95: [-10, 0, 0], 1.15: [8, 8, 0], 2.35: [8, 8, 0], 2.8: [16, 0, 0], H: Z}),
        "arm_right": keyed({0: ar, 0.4: level["arm_right"], 2.4: level["arm_right"], 2.85: add(ar, [-8, 0, 4]), H: ar}),
        "arm_left": keyed({0: al, 0.4: level["arm_left"], 2.4: level["arm_left"], 2.85: add(al, [8, 0, -10]), H: al}),
        "forearm_left": keyed({0: fl, 0.4: Z, 2.4: Z, 2.85: [-30, 0, 0], H: fl}),
        "scythe": keyed({0: sc, 0.4: level["scythe"], 2.4: level["scythe"], H: sc}),
        "head": keyed({0: Z, 0.4: [-16, 0, 0], 0.95: [-20, 0, 0], 1.15: [8, 0, 0], 2.35: [8, 0, 0], 2.8: [24, 0, 0], H: Z}),
        "jaw": keyed({0: Z, 0.5: [14, 0, 0], 1.0: [28, 0, 0], 2.3: [26, 0, 0], 2.8: [10, 0, 0], H: Z}),
        "hood_peak": keyed({0: [PK, 0, 0], 0.5: [PK + 12, 0, 0], 1.2: [PK - 24, 0, 14], 2.35: [PK - 24, 0, 14], 2.8: [PK + 8, 0, -4], H: [PK, 0, 0]}),
        **orbs(H, 3, steps=48, r=ORB_R + 3),
    }
    for bone, swing in (("robe_skirt", [0, 0, 0]), ("panel_left", [-34, 0, -10]), ("panel_right", [-34, 0, 10]),
                        ("panel_back", [34, 0, 0]), ("tatter_front", [-48, 0, 0]), ("tatter_back", [48, 0, 0]),
                        ("tatter_side", [0, 0, -46]), ("void_wisp", [0, 0, 0])):
        harvest[bone] = keyed({0: Z, 0.5: [x * 0.15 for x in swing], 0.95: [x * 0.2 for x in swing], 1.25: swing,
                               2.35: swing, 2.8: [x * -0.2 for x in swing], H: Z})
    harvest["robe_skirt"]["scale"] = kf({0: ONE, 0.95: ONE, 1.25: [1.18, 0.96, 1.18], 2.35: [1.18, 0.96, 1.18], 2.8: ONE, H: ONE})

    # ---- phase: a new phase begins. It curls in, then bursts open with the scythe raised and the souls
    # driven out (Java: shockwave on tick 26 = clip 1.05 s, the action lasts 40 ticks).
    N = 1.75
    phase = {
        "root": {"position": kf({0: Z, 0.45: [0, -3, 0], 0.9: [0, -3.4, 0], 1.05: [0, 5, 0], 1.35: [0, 4.4, 0], N: Z})},
        "body": keyed({0: Z, 0.45: [28, 0, 0], 0.9: [32, 0, 0], 1.05: [-18, 0, 0], 1.35: [-14, 0, 0], N: Z}),
        "head": keyed({0: Z, 0.45: [26, 0, 0], 0.9: [30, 0, 0], 1.05: [-30, 0, 0], 1.35: [-26, 0, 0], N: Z}),
        "jaw": keyed({0: Z, 0.45: [2, 0, 0], 0.9: [4, 0, 0], 1.05: [36, 0, 0], 1.35: [30, 0, 0], N: Z}),
        "hood_peak": keyed({0: [PK, 0, 0], 0.45: [PK - 12, 0, 0], 0.9: [PK - 14, 0, 0], 1.08: [PK + 26, 0, 0], 1.35: [PK + 16, 0, 0], N: [PK, 0, 0]}),
        "arm_left": keyed({0: al, 0.45: [-62, 34, 0], 0.9: [-66, 38, 0], 1.05: [-30, 0, -118], 1.35: [-26, 0, -112], N: al}),
        "forearm_left": keyed({0: fl, 0.45: [-70, 0, 0], 0.9: [-74, 0, 0], 1.05: [-8, 0, 0], 1.35: [-12, 0, 0], N: fl}),
        "arm_right": keyed({0: ar, 0.45: add(ar, [-10, 0, -4]), 0.9: add(ar, [-14, 0, -6]), 1.05: [-150, 0, -30], 1.35: [-146, 0, -28], N: ar}),
        "scythe": keyed({0: sc, 0.9: add(sc, [4, 0, 0]), 1.05: [91.1, -64.3, 55.1], 1.35: [88.0, -62.0, 56.0], N: sc}),
        **cloth_keys({0: [0, 0], 0.45: [6, 2], 0.9: [8, -2], 1.08: [-16, 0], 1.35: [-8, 3], N: [0, 0]}),
    }

    def burst(ph, k):
        t = ph * N
        r = (ORB_R - 6 * min(1, t / 0.9)) if t <= 0.9 else 4 + 14 * min(1, (t - 0.9) / 0.2) - max(0.0, 8 * (t - 1.1) / (N - 1.1))
        return orbit(ph, k, 2, r, 5 * _m.sin(_m.pi * ph))
    for k in range(ORB_N):
        phase[f"soul_orb_{k}"] = {"position": cycle(N, 36, lambda ph, k=k: burst(ph, k))}

    # ---- stagger: a broken channel. It sags over its own scythe, head down, robe slack: the opening.
    G = 2.0
    stagger = {
        "root": {"position": kf({0: Z, 0.15: [0, 1, 1.5], 0.4: [0, -3.5, 0], 0.9: [0, -3, 0], 1.5: [0, -3.4, 0], G: Z})},
        "body": keyed({0: Z, 0.15: [-16, 6, 0], 0.4: [24, 0, 4], 0.9: [20, 0, 3], 1.5: [24, 0, 4], G: Z}),
        "head": keyed({0: Z, 0.15: [-22, -8, 6], 0.4: [30, 0, 10], 0.9: [24, 6, 8], 1.5: [30, -4, 10], G: Z}),
        "jaw": keyed({0: Z, 0.15: [30, 0, 0], 0.4: [16, 0, 0], 1.5: [20, 0, 0], G: Z}),
        "hood_peak": keyed({0: [PK, 0, 0], 0.15: [PK + 18, 0, 0], 0.45: [PK - 16, 0, 6], 1.5: [PK - 12, 0, 5], G: [PK, 0, 0]}),
        "arm_left": keyed({0: al, 0.15: [-20, 0, -40], 0.4: [-24, 0, -4], 1.5: [-28, 0, -4], G: al}),
        "forearm_left": keyed({0: fl, 0.15: [-50, 0, 0], 0.4: [-6, 0, 0], 1.5: [-10, 0, 0], G: fl}),
        "arm_right": keyed({0: ar, 0.15: add(ar, [-18, 0, 10]), 0.4: add(ar, [-22, 0, -4]), 1.5: add(ar, [-24, 0, -4]), G: ar}),
        **cloth_keys({0: [0, 0], 0.15: [-10, 4], 0.45: [8, -4], 0.9: [5, 2], 1.5: [6, -2], G: [0, 0]}),
        **orbs(G, 0, r=ORB_R - 3),
    }
    for k in range(ORB_N):      # the ring sags inwards and recovers (closed at both ends)
        stagger[f"soul_orb_{k}"] = {"position": cycle(G, 24, lambda ph, k=k: orbit(
            ph, k, 1, ORB_R - 4 * _m.sin(_m.pi * ph), -7 * _m.sin(_m.pi * ph)))}

    # every hand-keyed action eases in and out of its poses (GeckoLib interpolates linearly);
    # the soul-orb paths are already dense
    orbs_ = tuple(f"soul_orb_{k}" for k in range(ORB_N))
    cleave, rift, mark, snare, siphon, step, hurt, death, reap, harvest, phase, stagger = (
        ease_clip_bones(c, skip=orbs_)
        for c in (cleave, rift, mark, snare, siphon, step, hurt, death, reap, harvest, phase, stagger))
    return {"idle": clip(L, idle, loop=True), "float_walk": clip(W, walk, loop=True), "cleave": clip(C, cleave),
            "rift_cast": clip(R, rift), "death_mark": clip(M, mark), "snare": clip(S, snare),
            "siphon": clip(P, siphon), "shadow_step": clip(T, step), "hurt": clip(0.3, hurt),
            "reap": clip(RP, reap), "harvest": clip(H, harvest), "phase": clip(N, phase), "stagger": clip(G, stagger),
            "death": {**clip(D, death), "loop": False}}  # entity is removed after 20 ticks


# ---------------------------------------------------------------------------------------- texture
# dark -> light
CLOTH = ["#1c1230", "#2a1c47", "#392760", "#4a357a", "#604896"]
TRIM = ["#6e0f22", "#a01c34", "#cf3148", "#f0707c"]
EYE = ["#d0162e", "#ff7a80"]
BONE = ["#847d6c", "#aaa28d", "#cbc4ae", "#e6e0cd", "#f7f3e6"]
WOOD = ["#2e1f15", "#463020", "#5f432c", "#79583a"]
WRAP = ["#4e0c1a", "#7c1a2c", "#a42b40"]
IRON = ["#3a3a4a", "#5a5a70", "#80809a", "#b4b4ca"]
BLADE = ["#3a2070", "#5232a0", "#7450cc", "#a486ec", "#e4d6ff"]
VOID = ["#0e0819", "#1a0f30", "#2c1a52", "#8a54e6"]
SPECK = ["#c9a6ff", "#6fe3d6", "#f2eaff"]                      # End-sky specks: lilac, teal, white
SOUL = ["#7c44e0", "#a676f4", "#d2b4ff", "#ffffff"]

# The face: darkness and two slanting eyes that burn. One letter per texel from the outer edge to the middle
# (mirrored); E core, R fire, r embers, d their red glow on the dark, b/a the dark itself.
FACE = ("aaaaaaaa", "aaaaaaaa", "aaaaaaaa", "aaaaaaaa", "addaaaaa", "drrddaaa", "drRRrdaa", "adREERda",
        "aadrRRda", "aaadddaa", "aaaaaaaa", "aaabbbbb", "aabbaabb", "aaabbbbb", "aaaabbbb", "aaaaaaaa", "aaaaaaaa")
EYES = {"E": "#ffd0b0", "R": "#ff2b26", "r": "#a80c18"}
DARK = {"a": "#0b0712", "b": "#140d20", "d": "#3c0a18"}


def _cloth(a: float, y: float, salt: int, top: float | None = None, width: float = 3.0, base: int = 2):
    return _c(CLOTH[base + folds(a, y, salt, width, top)])


def _speck(a: float, y: float, salt: int):
    """A sparse End-sky star, or None."""
    h = hash01(_m.floor(a * 2), _m.floor(y * 2), salt)
    return (_c(SPECK[int(h * 3000) % 3]), True) if h < 0.022 else None


def _void_hem(a: float, y: float, end: float, salt: int):
    """Cloth that dissolves into the Void: torn, a glowing line, dark with stars, then plain (None: torn away,
    False: plain cloth)."""
    if y < end:
        return None
    if y < end + 0.5:
        return _c(VOID[3]), True
    if y < end + 2.2 + hash01(_m.floor(a), salt, 11):
        return _speck(a, y, salt) or _c(VOID[2])
    return False


def _paint(kind, bone, p, n):
    x, y, z = p
    side = 1 if x > 0 else -1
    if kind in ("skull", "jaw"):
        if n[2] < -0.5 and z < -3.4:
            ch = pixels(FACE, p, 32, 4, 2)
            if ch in EYES:
                return _c(EYES[ch]), True
            return _c(DARK[ch])
        return _c(DARK["a"])
    if kind in ("hood", "drape"):
        if bone == "hood_peak":
            return _cloth(around(p, 0, 1, 3), y, 5, None, 2.6)
        front = n[2] < -0.5
        if kind == "hood" and z < -2.4 and not front and _opening(x * 0.96, y - 0.1):
            return _c(CLOTH[0 if z > -6.5 else 1])                  # the lining: dark, deeper in darker
        if kind == "hood" and front and z < -5.4 and (_opening(abs(x) - 0.55, y - 0.55) or _opening(x, y - 0.55)):
            return _c(TRIM[2 if z < -7.9 else 1])
        if kind == "drape" and y < 21.6 + 0.9 * (_m.floor(abs(x) * 0.8) % 2):
            return _c(TRIM[1])
        return _cloth(around(p, 0, 1, 5), y, 3, None, 4.2 if kind == "hood" else 2.4)
    if kind == "robe":
        if z < -2 and abs(x) < 1:
            return _c(TRIM[1 if abs(x) > 0.5 else 0])
        return _cloth(around(p, 0, 0, 4), y, 1, None, 2.8)
    if kind == "mantle":
        a = around(p, 0, 0, 5.2)
        low = 18.4 + _tongue(a)
        if y < low:
            return None
        if y < low + 1.0:
            return _c(TRIM[2 if y > low + 0.5 else 1])
        return _cloth(a, y, 9, 22.5, 2.9, 3)
    if kind == "clasp":
        d = _m.hypot(x, y - 21.5)
        return (_c(EYE[d < 0.5]), True) if d < 0.85 and n[2] < -0.5 else _c(IRON[3 if y > 21.5 else 1])
    if kind == "sash":
        return _c(TRIM[2 if y > 13.5 else 0 if y < 12.5 else 1])
    if kind == "sash_end":
        return _c(TRIM[0 if y < 7.4 + 0.9 * abs(z) else 2 if abs(z) < 0.5 else 1])
    if kind == "skirt":
        a = around(p, 0, 0, 5)
        hem = _void_hem(a, y, 5 + rag(a, 4, 1.0, 1.5), 4)
        return _cloth(a, y, 2, 12, 2.8, 1) if hem is False else hem
    if kind == "panel":
        a = around(p, 0, 0, 5.4)
        hem = _void_hem(a, y, 1.5 + rag(a, 6, 2.0, 1.5), 6)
        if hem is not False:
            return hem
        if z < -3 and 0.4 < abs(x) < 1.5 and bone != "panel_back":
            return _c(TRIM[2 if abs(x) > 1 else 1])
        return _cloth(a, y, 7, 12, 2.8)
    if kind == "tatter":
        a = z if bone.endswith("side") else x
        if y < 1:
            return _c(VOID[3]), True
        return _speck(a, y, 8) or _c(VOID[2] if y < 3.4 else CLOTH[1])
    if kind == "smoke":
        a = around(p, 0, 0, 3)
        swirl = (a * 0.45 + y * 0.5) % 2.2
        if y < 4.5 and swirl < 0.42:
            return _c(VOID[3]), True
        return _speck(a, y, 9) or _c(VOID[2] if swirl < 1.1 else VOID[1])
    if kind == "sleeve":
        return _cloth(around(p, 5 * side, 0, 2.2), y, 4, None, 2.3)
    if kind == "cuff":
        if n[1] < -0.5 and y < 14.2:
            return _c(CLOTH[0])
        if y < 15:
            return _c(TRIM[2 if y > 14.5 else 1])
        return _cloth(around(p, 5 * side, 0, 2.6), y, 5, None, 2.3)
    if kind == "bone":
        return _c(BONE[2])
    if kind == "fist":
        return _c(BONE[1] if _m.floor((y - 11.4) * 2) % 2 == 0 and z < 0.6 else BONE[3 if y > 13.6 else 2])
    if kind == "wood":
        k = folds(around(p, -5, 0, 1), y, 12, 1.5)
        return _c(WOOD[0 if k < 0 else 3 if k > 0 else 2])
    if kind == "wrap":
        return _c(WRAP[(0, 1, 2)[_m.floor((y * 1.0 + around(p, -5, 0, 1.3) * 0.4) * 2) % 3]])
    if kind == "iron":
        return _c(IRON[3 if n[1] > 0.5 or y > 38 else 1 if y < 31.5 and y > 5 or y < 0 else 2])
    if kind == "gem":
        return _c(SOUL[3 if y > 34.4 else 1]), True
    if kind == "blade":
        up, low = _back(z) - y, y - _edge(z)
        if low < 0.75 or z < -17:
            return _c(BLADE[4]), True
        for rz in (-4.5, -7.5, -10.5):                          # three runes along the middle of the blade
            v = y - (_back(rz) + _edge(rz)) / 2
            if abs(z - rz) + abs(v) * 0.7 < 0.8:
                return _c(SOUL[2]), True
        return _c(BLADE[3 if low < 1.5 else 0 if up < 0.6 else 2 if low < up else 1])
    if kind == "back":
        return _c(IRON[1 if y > _back(z) - 0.3 else 0])
    if kind == "spur":
        return _c(BLADE[4 if z > 3.6 else 2 if z > 2 else 1])
    if kind == "soul":
        h = y - ORB_Y
        return _c(SOUL[3 if h < 0.2 and abs(h) < 0.7 else 2 if h < 1 else 1 if h < 2 else 0]), True
    return _c(CLOTH[2])


SPEC = {
    "name": "Void Reaper", "name_de": "Leerensensenmann", "faction": "Void",
    "summary": "Schwebender Kapuzenschnitter der Leere: ein Skelettschädel mit karmesinrot glühenden Augen tief in einer spitzen Kapuze, eine Robe aus Mantel, Schärpe und schwingenden Bahnen, die unten in Leerenrauch zerfasert, drei kreisende Seelenlichter. Führt eine Sichelsense; spaltet mit beidhändigem Schwung, öffnet Risse, markiert Opfer, saugt Leben und verschwindet im Schatten.",
    "abilities": ["Sensenspalter (Cleave)", "Leerenriss", "Todesmal", "Fesselschlinge", "Lebensentzug (Siphon)", "Schattenschritt"],
    "sounds": [], "triggers": ["cleave", "rift_cast", "death_mark", "snare", "siphon", "shadow_step"],
    "density": 2, "post_geo": finish, "details": light(folds=True), "bones": bones, "clips": clips, "clips_absolute": True, "min_contrast": (85, "dark violet cloth all over; eyes, blade edge and wisps glow"), "scale": 1.0,
    "bounds": (2, 3), "materials": [("*", KINDS.material(_paint))],
}
