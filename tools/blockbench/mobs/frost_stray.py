"""Frost Stray: a lonely, ancient frost archer, a frost king of the dead: cold, patient, deadly calm.

Hitbox 1.10 x 1.95. Ranged: bow shot ("attack") and a charged ice volley ("volley").
Vanilla skeleton proportions (8 px skull, thin limb bones, 32 px tall), drawn with plain box forms on a half-pixel
grid (mobs/_form.py, mobs/_folk.py) at two texels per pixel. Faces -Z, model left = +X:
* a shaped skull with deep sockets and calm glowing eyes, the jaw hinged at the back;
* a deep cloth hood: it narrows upwards in steps and widens onto the shoulders, two flaps and a brow jut out past the
  face, which lies in their shade; the edge is rimed, a bent point with a frozen tip hangs down the back;
* the ICE CROWN of five crystals on the hood, a snow-white fur collar with ice crystals on both shoulders;
* a robe with an open breast that shows ribs and an ice gem, folds that run round the body, a torn and
  rimed hem with icicles, two cloak tails blown back in the wind;
* loose sleeves over bare bones, ice boots, a QUIVER of ice arrows across the back;
* a frost bow (see _bow_bones) in the right hand, its plane just outside the wrist so the string clears
  the arm; the stave lies along Z, so with the arm raised level (vanilla skeleton aim pose) it stands
  upright, string towards the archer.
"_raid" (Kristallbrecher) uses the same UVs: glacier-blue cloth, white eyes.
"""
from __future__ import annotations

import math as _m
from functools import cache

from surface import cell_spots, hash01, hexc as _c
from umr_mob import Bone, box, clip, cycle, kf, wave

from mobs._fk_gait import Rig, plant_walk
from mobs._folk import Kinds, around, folds, limb, pixels, plate, rag, rod, tag
from mobs._form import egg, finish, light, loft


KINDS = Kinds()


# ---------------------------------------------------------------------------------------- model
def _lean(tilt_x: float, tilt_z: float, spin: float = 45) -> tuple[float, float, float]:
    """Bone rotation of a crystal that stands edge on (``spin`` about its own axis) and then leans."""
    a, b = _mat(tilt_x, 0, tilt_z), _mat(0, spin, 0)
    m = [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    y = _m.asin(max(-1.0, min(1.0, -m[2][0])))
    return (round(-_m.degrees(_m.atan2(m[2][1], m[2][2])), 2), round(-_m.degrees(y), 2), round(_m.degrees(_m.atan2(m[1][0], m[0][0])), 2))


def _mat(rx: float, ry: float, rz: float):
    """Rotation matrix of a bone (GeckoLib / bestiary conventions: Z*Y*X Euler, X and Y negated in the mirrored frame)."""
    a, b, c = (_m.radians(v) for v in (-rx, -ry, rz))
    ca, sa, cb, sb, cc, sc = _m.cos(a), _m.sin(a), _m.cos(b), _m.sin(b), _m.cos(c), _m.sin(c)
    X = ((1, 0, 0), (0, ca, -sa), (0, sa, ca))
    Y = ((cb, 0, sb), (0, 1, 0), (-sb, 0, cb))
    Z = ((cc, -sc, 0), (sc, cc, 0), (0, 0, 1))
    mul = lambda A, B: tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))  # noqa: E731
    return mul(mul(Z, Y), X)


# Every crystal: bone -> (parent, x, base y, z, height, half width, lean X, lean Z); positive X leans forward,
# positive Z towards +X. A few large ones, each with a small one growing out beside it.
CRYSTALS = {
    "ice_crown_front": ("ice_crown", 0, 32.5, -2.6, 9.5, 1.5, 6, 0),
    "ice_crown_front_left": ("ice_crown", 3.2, 32.5, -1.8, 7, 1.25, 4, 20),
    "ice_crown_front_right": ("ice_crown", -3.2, 32.5, -1.8, 7, 1.25, 4, -20),
    "ice_crown_back_left": ("ice_crown", 3.2, 32.5, 2, 5, 1, -14, 26),
    "ice_crown_back_right": ("ice_crown", -3.2, 32.5, 2, 5, 1, -14, -26),
    "frost_shoulder_left": ("body", 6.2, 22.5, 0, 6.5, 1.5, 0, 30),
    "frost_shoulder_left_front": ("body", 5.2, 22.5, -2, 4, 1, 28, 18),
    "frost_shoulder_right": ("body", -6.2, 22.5, 0.4, 9, 1.75, -6, -26),
    "frost_shoulder_right_back": ("body", -5.4, 22.5, 2.4, 5, 1, -34, -14),
    "frost_shoulder_right_front": ("body", -5.4, 22.5, -2, 5, 1.25, 28, -24),
}


def _crystals() -> list[Bone]:
    """Ice crystals: a square shaft standing edge on that runs into a point in two steps."""
    out = []
    for name, (parent, x, y, z, h, r, tilt_x, tilt_z) in CRYSTALS.items():
        a, b = round(h * 1.2) / 2, round(h * 1.6) / 2
        mid, tip = round(r * 1.3) / 2, max(0.25, round(r * 0.6) / 2)
        out.append(Bone(name, parent, (x, y + 0.5, z), rotation=_lean(tilt_x, tilt_z), cubes=tag("crystal", [
            box(x - r, y, z - r, 2 * r, a, 2 * r), box(x - mid, y + a - 0.5, z - mid, 2 * mid, b - a + 0.5, 2 * mid),
            box(x - tip, y + b - 0.5, z - tip, 2 * tip, h - b + 0.5, 2 * tip)])))
    return out


# the quiver: a leather tube on the cloak, tilted so its top points at the left shoulder; three ice
# arrow tips of stepped length stand out of it as one bundle.
QUIVER_PIVOT = (0, 18, 3.3)
QUIVER_TILT = 30          # degrees about Z, top towards +X (model left)


def _quiver() -> list[Bone]:
    px, py, pz = QUIVER_PIVOT
    return [
        Bone("quiver", "body", QUIVER_PIVOT, rotation=(0, 0, QUIVER_TILT), cubes=[
            *tag("quiver", loft(limb(pz + 1.2, [(12, 1.0), (13.5, 1.5), (23.5, 1.9)], 0.85, 3), 12, 23.5, pz - 0.5, pz + 3, px)),
            *tag("rim", loft(limb(pz + 1.2, [(23, 2.3), (24.5, 2.1)], 0.9, 3), 23, 24, pz - 1, pz + 3.5, px))]),
        Bone("quiver_arrows", "quiver", (px, py + 5.5, pz + 1), cubes=[
            *tag("arrow", rod([(px - 1.2, 23, pz + 1), (px - 1.2, 28, pz + 1)], (0.5, 0.5))),
            *tag("arrow", rod([(px + 0.2, 23, pz + 1.8), (px + 0.2, 30, pz + 1.8)], (0.5, 0.5))),
            *tag("arrow", rod([(px + 1.2, 23, pz + 0.8), (px + 1.2, 27, pz + 0.8)], (0.5, 0.5)))]),
    ]


# cloth in the wind: (bone, parent, pivot, rest tilt X). The hood tail hangs from the back of the hood, the cloak
# tails from the hem of the back cloak; all lean back in the wind.
WIND = [
    ("hood_tail", "head", (0, 30, 5.25), 12),
    ("cloak_tail_left", "body", (2, 12, 2.75), 8),
    ("cloak_tail_right", "body", (-2, 12, 2.75), 8),
]


def _wind_cubes(name: str) -> list:
    if name == "hood_tail":                        # the point of the hood: three blocks, the last one frozen
        return [*tag("hood", [box(-2.5, 26.5, 4.5, 5, 5, 3.5), box(-1.5, 23, 5, 3, 4, 2.5)]), *tag("hood", box(-1, 20.5, 5.25, 2, 3, 2))]
    side = 1 if name.endswith("left") else -1
    lo, hi = (0, 4.5) if side > 0 else (-4.5, 0)
    return tag("tail", plate(lambda x, y: y > 2.5 + 0.55 * abs(x) and abs(x) < 3.9 + 0.05 * (12 - y), lo, hi, 2.5, 13, 2.25, 3.25))


# icicles under the front hem: (x, half width, length)
ICICLES = ((-3.6, 0.8, 3.0), (-2.0, 0.6, 1.8), (-0.4, 0.9, 4.0), (1.3, 0.6, 2.2), (2.9, 0.9, 3.4))

# frost breath: a puff hidden inside the skull behind the teeth until a clip blows it out
BREATH = (0, 25.5, -2)
JAW_PIVOT = (0, 26, 3)       # hinge at the back of the mouth

SKULL = egg(29, -0.2, 4.2, 6.2, 4.1, 5, up=4.0)


def _arm(side: int) -> list[Bone]:
    """Upper arm (loose sleeve) and forearm (bone, torn cuff), split at the elbow."""
    s = "left" if side > 0 else "right"
    x = 5 * side
    return [
        Bone(f"arm_{s}", "body", (x, 22, 0), cubes=[
            *tag("sleeve", loft(limb(0, [(16.5, 2.0), (18, 1.9), (21, 2.0), (23, 1.9), (24.2, 1.0)], 1.05), 17, 24, -2.5, 2.5, x)),
            *tag("bone", rod([(x, 18, 0), (x, 16.5, 0)], (1, 1)))]),
        Bone(f"forearm_{s}", f"arm_{s}", (x, 18, 0), cubes=[
            *tag("cuff", loft(limb(0, [(13.5, 2.1), (15.5, 1.75), (18, 1.5)], 1.0), 13.5, 18, -2.5, 2.5, x)),
            *tag("bone", loft(limb(0, [(11.5, 0.9), (12.5, 1.25), (13.5, 1.1), (14.5, 0.8)], 1.0), 12, 14.5, -1.5, 1.5, x))]),
    ]


def _leg(side: int) -> list[Bone]:
    """The straight leg of a Minecraft skeleton: a thigh in a torn trouser leg, a thin shin bone and a plain
    square ice boot, split at the knee."""
    s = "left" if side > 0 else "right"
    x = 2 * side
    return [
        Bone(f"leg_{s}", "root", (x, 12, 0), cubes=tag("legrag", box(x - 1.5, 5, -1.5, 3, 7.5, 3))),
        Bone(f"shin_{s}", f"leg_{s}", (x, 6, 0), cubes=[
            *tag("bone", box(x - 1, 2, -1, 2, 5, 2)), *tag("boot", box(x - 1.5, 0, -2, 3, 3, 3.5))]),
    ]


@cache
def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 24, 0), cubes=[
            *tag("robe", loft(limb([(11, 0), (24, 0.1)], [(10.5, 4.7), (13, 4.2), (17, 3.8), (21, 4.2), (24, 3.8)], 0.66, 3.0), 10.5, 24, -3.5, 3.5)),
            *tag("cloak", plate(lambda x, y: abs(x) < 3.9 + 0.03 * (23 - y), -4.5, 4.5, 12, 23, 2, 3.25)),
            # a collar of white fur over both shoulders
            *tag("fur", loft(egg(23, 0, 7.2, 1.9, 4.6, 2.3, up=2), 21, 25, -5, 5))]),
        # the frozen front hem: icicles that hang from it, hinged at the hips so the clips can let it ride on
        # the leading thigh
        Bone("hem_ice", "body", (0, 12, 0), cubes=tag("icicle", plate(
            lambda x, y: any(abs(x - c) < w * min(1, 0.45 + (y - 12 + h) / h) and y > 12 - h for c, w, h in ICICLES) or (abs(x) < 4.2 and y > 11), -4.5, 4.5, 8, 12, -3.75, -2.75))),
        Bone("head", "body", (0, 24, 0), cubes=[
            *tag("skull", loft(SKULL, 26, 33, -4, 3)),
            # the cap narrows upwards in steps; its sides run past the face and widen onto the shoulders
            *tag("hood", [box(-5, 24, -3.5, 10, 7, 8), box(-4.5, 30.5, -3.5, 9, 2.5, 7.5), box(-3, 32.5, -3, 6, 1.5, 6)]),
            *tag("hood", [box(-6, 22, -3.5, 12, 3.5, 7.5), box(-4, 24.5, 4, 8, 7, 1.5)]),
            # the opening: two flaps beside the face, bevelled corners and a brow that juts out over it
            *tag("hood", [box(-5, 23.5, -6, 1.5, 7.5, 3), box(3.5, 23.5, -6, 1.5, 7.5, 3), box(-4.5, 30, -6, 1.5, 2, 3), box(3, 30, -6, 1.5, 2, 3)]),
            *tag("brow", [box(-3.5, 31, -7, 7, 1.5, 4), box(-2.5, 32, -6.5, 5, 1.5, 4)])]),
        Bone("jaw", "head", JAW_PIVOT, cubes=tag("jaw", loft(egg(26, -0.5, 3.7, 2.4, 3.6, 4), 24, 26, -4, 3))),
        Bone("hood_peak", "head", (0, 32, 4), cubes=tag("hood", box(-3, 30, 2.5, 6, 4.5, 4))),
        Bone("frost_breath", "head", BREATH, cubes=tag("breath", box(-1, 24.5, -3, 2, 2, 2))),
        Bone("ice_crown", "head", (0, 34, 0)),
        *_crystals(), *_quiver(),
        *[Bone(n, par, piv, rotation=(tilt, 0, 0), cubes=_wind_cubes(n)) for n, par, piv, tilt in WIND],
        *_arm(1), *_arm(-1), *_leg(1), *_leg(-1),
    ]
    return KINDS.strip(out + _bow_bones())


# ---------------------------------------------------------------------------------------- the bow
# The frost bow, held in the right hand (the vanilla skeleton's bow hand, forearm end). A Minecraft
# bow built from chunky segments: a 3x3x4 leather grip, per side a 2x2 limb and a 2x2 ice-crusted tip
# bent back towards the string (recurve nub at the end), a glowing ice point, and a 1 px string in
# two halves hinged at the nocks (the draw pulls it into a V). The stave lies along Z through the
# hand, string side +Y (towards the elbow): with the arm raised level (vanilla aim) it stands
# upright in front of the archer, string towards him. The bow plane sits 2 px outside the forearm
# (x -7) so the string passes beside the wrist instead of through it.
BOW_X, BOW_Y = -7.0, 11.0          # bow plane, stave centre line height at the grip
BOW_Z1, BOW_Z2 = 8.0, 12.5          # where the limb and the tip end: the bow is 25 px tall, as tall as its archer's chest and head
BOW_LIMB, BOW_TIP = -8.0, -18.0    # rest bend of the limbs / the tips (upper side; lower mirrored)


def _rot_yz(dy: float, dz: float, deg: float) -> tuple[float, float]:
    """Geo X rotation of (dy, dz) (positive tips a -Z end down)."""
    a = _m.radians(deg)
    return dy * _m.cos(a) + dz * _m.sin(a), -dy * _m.sin(a) + dz * _m.cos(a)


def bow_nock() -> tuple[float, float]:
    """Upper nock (y, z) at rest: the string side of the limb tip's end (lower one mirrored in z)."""
    ty, tz = _rot_yz(0, 2 - BOW_Z1, BOW_LIMB)                  # tip pivot after the limb bend
    ny, nz = _rot_yz(1.5, BOW_Z1 - BOW_Z2, BOW_LIMB + BOW_TIP)      # nub top end, relative to the tip pivot
    return round((BOW_Y + ty + ny) * 4) / 4, round((tz - 2 + nz) * 4) / 4


def _string(x, y, z, length) -> list:
    """The string: two crossed planes, each painted half a pixel wide."""
    return tag("bow_string", [box(x, y - 0.5, z, 0, 1, length), box(x - 0.5, y, z, 1, 0, length)])


def _bow_bones() -> list[Bone]:
    x, gy = BOW_X, BOW_Y
    ny, nz = bow_nock()
    bones_ = [Bone("bow", "forearm_right", (-5, gy, 0), cubes=[*tag("bow_grip", box(x - 1, gy - 1.5, -2, 2, 3, 4)), *tag("bow_grip", box(x - 1.5, gy - 1, -2, 3, 2, 4))])]
    for name, sgn in (("upper", -1), ("lower", 1)):
        z0 = 2 * sgn                                    # grip end
        z1, z2 = BOW_Z1 * sgn, BOW_Z2 * sgn                       # limb end, tip end
        bones_ += [
            Bone(f"bow_{name}", "bow", (x, gy, z0), rotation=(BOW_LIMB * -sgn, 0, 0),
                 cubes=[*tag("bow_limb", box(x - 1, gy - 1, min(z0, z1), 2, 2, BOW_Z1 - 2)),
                        *tag("bow_shard", box(x - 0.5, gy - 2.5, z0 + 2 * sgn - 0.75, 1, 2, 1.5)),       # ice teeth on the back
                        *tag("bow_shard", box(x - 0.5, gy - 2, z0 + 4.5 * sgn - 0.5, 1, 1.5, 1))]),
            Bone(f"bow_{name}_tip", f"bow_{name}", (x, gy, z1), rotation=(BOW_TIP * -sgn, 0, 0),
                 cubes=[*tag("bow_tip", box(x - 1, gy - 1, min(z1, z2), 2, 2, BOW_Z2 - BOW_Z1)),
                        *tag("bow_tip", box(x - 0.5, gy + 0.5, z2 - (1 if sgn > 0 else 0), 1, 1.5, 1)),   # recurve nub / nock
                        *tag("bow_crystal", box(x - 0.5, gy - 1.5, z2 + (0 if sgn > 0 else -2), 1, 1.5, 2))]),
        ]
    bones_ += [
        Bone("bow_string", "bow", (x, ny, 0)),
        Bone("bow_string_upper", "bow_string", (x, ny, nz), cubes=_string(x, ny, nz, -nz)),
        Bone("bow_string_lower", "bow_string", (x, ny, -nz), cubes=_string(x, ny, 0, -nz)),
    ]
    return bones_


# ---------------------------------------------------------------------------------------- draw solver
# A small forward-kinematics model of the rig (GeckoLib / bestiary conventions: Z*Y*X Euler, geo X and Y
# angles negated in the mirrored frame), used to put the draw hand exactly on the string's V and to
# bend the two string halves so they meet in that hand at every key of the draw.
def fk(pose: dict, bone: str, point: tuple, pos: dict | None = None) -> tuple:
    """Model-space position of ``point`` (model coordinates of the rest pose, inside ``bone``) under ``pose``
    ({bone: [x, y, z] clip rotation}) and optional clip positions ``pos``."""
    rig = {b.name: b for b in bones()}
    pv = lambda b: (-rig[b].pivot[0], rig[b].pivot[1], rig[b].pivot[2])  # noqa: E731
    v = [-point[0], point[1], point[2]]
    b = bone
    while b:
        base = rig[b].rotation or (0, 0, 0)
        r = pose.get(b, (0, 0, 0))
        R = _mat(base[0] + r[0], base[1] + r[1], base[2] + r[2])
        loc = [v[k] - pv(b)[k] for k in range(3)]
        v = [sum(R[i][k] * loc[k] for k in range(3)) + pv(b)[i] for i in range(3)]
        if pos and b in pos:
            q = pos[b]
            v = [v[0] - q[0], v[1] + q[1], v[2] + q[2]]
        b = rig[b].parent
    return (-v[0], v[1], v[2])


def _solve(fn, x0: list, steps: int = 200) -> list:
    """Damped Gauss-Newton on a residual vector fn(x) (numeric Jacobian)."""
    x = list(x0)
    for _ in range(steps):
        r = fn(x)
        if sum(e * e for e in r) < 1e-6:
            break
        J = []
        for k in range(len(x)):
            d = list(x); d[k] += 0.01
            J.append([(a - b) / 0.01 for a, b in zip(fn(d), r)])     # J[k][i] = d r_i / d x_k
        n = len(x)
        A = [[sum(J[i][m] * J[j][m] for m in range(len(r))) + (0.02 if i == j else 0) for j in range(n)] for i in range(n)]
        g = [sum(J[i][m] * r[m] for m in range(len(r))) for i in range(n)]
        # solve A dx = -g (Gaussian elimination)
        M = [A[i] + [-g[i]] for i in range(n)]
        for i in range(n):
            piv = M[i][i]
            for j in range(i, n + 1):
                M[i][j] /= piv
            for k in range(n):
                if k != i:
                    f = M[k][i]
                    for j in range(i, n + 1):
                        M[k][j] -= f * M[i][j]
        x = [x[i] + M[i][n] for i in range(n)]
    return x


HAND = (5, 13, 0)              # centre of the left (draw) hand, model px at rest


def _bow_frame(pose: dict, y: float, z: float) -> tuple:
    """Model point of the bow plane point (y, z) (bow-local, rest coordinates)."""
    return fk(pose, "bow", (BOW_X, y, z))


def draw_keys(pose: dict, pull: float, limb: float, tip: float, guess: list) -> dict:
    """For a body/right-arm ``pose``, a string pulled ``pull`` px back from its rest line and the limbs
    bent by (limb, tip) degrees over rest: the left arm/forearm angles that put the draw hand on the V,
    and the rotation/scale/position of both string halves so they end exactly in that hand."""
    ny, nz = bow_nock()
    apex = (BOW_Y + (ny - BOW_Y) + pull, 0.0)            # bow-local (y, z): straight back from the grip
    target = _bow_frame(pose, *apex)

    def res(x):
        q = dict(pose); q["arm_left"] = (x[0], x[1], x[2]); q["forearm_left"] = (x[4], 0, x[3])
        h = fk(q, "forearm_left", HAND)
        return [h[k] - target[k] for k in range(3)] + [0.01 * x[2], 0.01 * x[4]]
    x = _solve(res, guess)
    out = {"arm_left": [round(x[0], 2), round(x[1], 2), round(x[2], 2)], "forearm_left": [round(x[4], 2), 0, round(x[3], 2)],
           "_x": x}
    # the nocks after the limbs bend (bow-local, rest frame of the bow bone)
    bend = {"upper": (-limb, -tip), "lower": (limb, tip)}
    for name, sgn in (("upper", -1), ("lower", 1)):
        lb, tb = bend[name]
        q = {f"bow_{name}": (lb, 0, 0), f"bow_{name}_tip": (tb, 0, 0)}
        nub = (BOW_X, BOW_Y + 1.5, BOW_Z2 * sgn)              # nub centre line at the tip end (rest coords)
        rest_n = fk({}, f"bow_{name}_tip", nub)
        bent_n = fk(q, f"bow_{name}_tip", nub)
        # string pivot at the rest nock (ny, nz*-sgn): move it with the nock, point it at the apex
        n0 = (ny, nz if sgn < 0 else -nz)
        n1 = (n0[0] + bent_n[1] - rest_n[1], n0[1] + bent_n[2] - rest_n[2])
        dy, dz = apex[0] - n1[0], apex[1] - n1[1]
        length = _m.hypot(dy, dz)
        # rest direction of the half: towards the grip (+z upper, -z lower); geo X angle that turns it onto (dy, dz)
        ang = _m.degrees(_m.atan2(dy, dz * -sgn)) * -sgn
        out[f"bow_string_{name}"] = {"rotation": [round(ang, 2), 0, 0], "scale": [1, 1, round(length / abs(nz), 3)],
                                     "position": [0, round(n1[0] - n0[0], 3), round(n1[1] - n0[1], 3)]}
    out["_target"] = target
    return out


# ---------------------------------------------------------------------------------------- clips
# Vanilla HumanoidModel BOW_AND_ARROW: rightArm.xRot = leftArm.xRot = -PI/2, rightArm.yRot = -0.1,
# leftArm.yRot = 0.5 (the left hand reaches across to the string). Geo signs checked in the bestiary.
SKY = -112                       # volley: the bow arm raised 22 deg above level, the body leaning back 7


def _gust(ph: float) -> float:
    """Irregular icy wind, about 0..1: a slow swell with a quicker gust on top (periodic in ph);
    the loop starts in a lull, so the cloth leans little more than its rest tilt at ph 0."""
    ph += 0.8
    return 0.5 + 0.32 * wave(ph, 0.1) + 0.18 * wave(3 * ph, 0.35)


def _plateau(ph: float) -> float:
    """-1..1 with long holds at both ends: a patient look to one side, a slow turn, a hold."""
    return max(-1.0, min(1.0, 1.7 * wave(ph)))


def _breath(starts, length: float, dur: float = 0.9, rise: float = 1.0, size: float = 1.5,
            reach: float = 6.0) -> dict:
    """Frost breath: the puff hidden in the skull slides out of the mouth, grows and drifts forward
    (sinking a little in the cold), then shrinks away and is put back inside in one hundredth of a
    second (so it never travels back in sight)."""
    pos, scl = {0: [0, 0, 0]}, {0: [1, 1, 1]}
    for t in starts:
        pos.update({t: [0, 0, 0], t + 0.13 * dur: [0, -0.2, -3.4], t + 0.6 * dur: [0, rise * 0.7, -reach * 0.75],
                    t + dur: [0, rise, -reach], t + dur + 0.01: [0, 0, 0]})
        scl.update({t: [0.6, 0.6, 0.6], t + 0.13 * dur: [1, 1, 1], t + 0.6 * dur: [size, size, size],
                    t + dur: [0.15, 0.15, 0.15], t + dur + 0.01: [0.6, 0.6, 0.6]})
    pos[length], scl[length] = [0, 0, 0], [1, 1, 1]
    return {"position": kf(pos), "scale": kf(scl)}


def _jaw(length: float, opens=(), chatters=()) -> dict:
    """Jaw: (start, duration, angle) breaths open it softly and close it again; chatters are quick
    cold rattles of the teeth, (start, count)."""
    pts = {0: [0, 0, 0]}
    for t, d, a in opens:
        pts.update({t: [0, 0, 0], t + 0.25 * d: [a, 0, 0], t + 0.7 * d: [a * 0.8, 0, 0], t + d: [0, 0, 0]})
    for t, n in chatters:
        for k in range(n):
            pts.update({round(t + 0.08 * k, 3): [0, 0, 0], round(t + 0.08 * k + 0.04, 3): [5, 0, 0]})
        pts[round(t + 0.08 * n, 3)] = [0, 0, 0]
    pts[length] = [0, 0, 0]
    return {"rotation": kf(pts)}


# the aim stance and the full draw
# archer stance: the feet turn 20 deg and the chest 30 deg more, the draw shoulder coming in behind the
# bow (the left hand could not reach a string in front of the right shoulder otherwise); the bow arm
# and the head turn back by the same amount, so the arrow and the gaze stay straight on the target.
AIM_ROOT, AIM_BODY = 20, 30
AIM_TURN = AIM_ROOT + AIM_BODY
AIM_R = [-90, -AIM_TURN - 3, 0]        # the bow arm level, straight ahead (vanilla's slight inward tilt)
VOL_BODY = 40                          # the volley: a fuller side-on stance under the sky
SKY_R = [SKY, -AIM_ROOT - VOL_BODY - 3, 0]
DRAW_PULL, VOLLEY_PULL = 5.0, 4.5      # px the string is drawn back from its rest line
LIMB_PER_PX, TIP_PER_PX = 1.25, 1.0    # extra limb / tip bend per px of draw (deg)


def _smooth(f: float) -> float:
    return f * f * (3 - 2 * f)


def _hem(leg_l: float, leg_r: float) -> float:
    """The frozen front hem rides on the leading thigh (2 deg ahead of it), so its icicles never cut
    into the thigh rags; a leg swinging back leaves it hanging."""
    lead = min(leg_l, leg_r)
    return round(lead - 2, 2) if lead < 0 else 0.0


def _lerp_keys(keys: dict, t: float) -> list:
    ks = sorted(keys.items())
    if t <= ks[0][0]:
        return list(ks[0][1])
    for (t0, a), (t1, b) in zip(ks, ks[1:]):
        if t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            return [x + (y - x) * u for x, y in zip(a, b)]
    return list(ks[-1][1])


def _hem_track(track: dict) -> dict:
    """hem_ice keys for a clip that turns or leans the body over still legs: the hem turns back against
    the body (it hangs from the hips, which stay with the legs) and rides on the leading thigh."""
    body = track.get("body", {}).get("rotation", {0.0: [0, 0, 0]})
    ll = track.get("leg_left", {}).get("rotation", {0.0: [0, 0, 0]})
    lr = track.get("leg_right", {}).get("rotation", {0.0: [0, 0, 0]})
    rot, pos = {}, {}
    for t in sorted(set(body) | set(ll) | set(lr)):
        b = _lerp_keys(body, t)
        rot[t] = [round(-b[0] + _hem(_lerp_keys(ll, t)[0], _lerp_keys(lr, t)[0]), 2), round(-b[1], 2), round(-b[2], 2)]
        # the body turns about its pivot 12 px above the hips: move the hem back to where the hips are
        R = _mat(*b)
        v = (0, -12, 0)
        back = [sum(R[k][i] * v[k] for k in range(3)) - v[i] for i in range(3)]     # R^T v - v (three frame)
        pos[t] = [round(-back[0], 3), round(back[1], 3), round(back[2], 3)]
    return {"rotation": rot, "position": pos}


def _add(track: dict, bone: str, keys: dict, channel: str = "rotation") -> None:
    track.setdefault(bone, {})[channel] = {float(t): list(v) for t, v in keys.items()}


def _kfs(track: dict) -> dict:
    return {b: {ch: kf(k) for ch, k in chans.items()} for b, chans in track.items()}


def _draw_track(pose: dict, t_nock: float, t_full: float, t_rel: float, pull: float = DRAW_PULL,
                back: float | None = None) -> dict:
    """The draw for a held body/bow-arm ``pose``: from t_nock (hand on the resting string) an eased pull to
    full draw at t_full, held to t_rel, then the release (string snapping past rest and shivering out, the
    hand flying back open) and the way back to rest (by ``back``, else 0.5 s after the release). The left
    arm, both string halves (rotation, length, nock position) and the limbs come from the draw solver,
    so the string's V ends exactly in the draw hand at every key."""
    end = t_rel + 0.5 if back is None else back
    keys: dict = {"arm_left": {0.0: [0, 0, 0]}, "forearm_left": {0.0: [0, 0, 0]}}
    for n in ("upper", "lower"):
        keys[f"bow_string_{n}:rotation"] = {0.0: [0, 0, 0]}
        keys[f"bow_string_{n}:position"] = {0.0: [0, 0, 0]}
        keys[f"bow_string_{n}:scale"] = {0.0: [1, 1, 1]}
        keys[f"bow_{n}"] = {0.0: [0, 0, 0]}
        keys[f"bow_{n}_tip"] = {0.0: [0, 0, 0]}
    state = {"guess": [-88 if pose["arm_right"][0] > -100 else -115, 40, 0, 20, 0]}

    def put(t, pl, arm=True):
        d = draw_keys(pose, pl, LIMB_PER_PX * pl, TIP_PER_PX * pl, state["guess"])
        if arm:
            state["guess"] = d["_x"]
            keys["arm_left"][t], keys["forearm_left"][t] = d["arm_left"], d["forearm_left"]
        for n, sg in (("upper", -1), ("lower", 1)):
            sd = d[f"bow_string_{n}"]
            for ch in ("rotation", "position", "scale"):
                keys[f"bow_string_{n}:{ch}"][t] = sd[ch]
            keys[f"bow_{n}"][t] = [sg * LIMB_PER_PX * pl, 0, 0]
            keys[f"bow_{n}_tip"][t] = [sg * TIP_PER_PX * pl, 0, 0]
    put(t_nock, 0.0)
    # the hand reaches over to the string, from below and behind it
    keys["arm_left"][round(t_nock - 0.14, 3)] = [v * 0.55 for v in keys["arm_left"][t_nock]]
    keys["forearm_left"][round(t_nock - 0.14, 3)] = [v * 0.3 for v in keys["forearm_left"][t_nock]]
    n = 6
    for k in range(1, n + 1):                              # eased pull, the hand riding the V
        put(round(t_nock + (t_full - t_nock) * k / n, 3), pull * _smooth(k / n))
    put(t_rel, pull)
    full_arm, full_fore = keys["arm_left"][t_rel], keys["forearm_left"][t_rel]
    # release: the string snaps forward past rest and shivers out; the hand flies back open
    for dt, pl in ((0.03, -1.1), (0.07, 0.55), (0.11, -0.25), (0.16, 0.0)):
        put(round(t_rel + dt, 3), pl, arm=False)
    keys["arm_left"][round(t_rel + 0.05, 3)] = [full_arm[0] - 6, full_arm[1] + 16, full_arm[2] - 4]
    keys["forearm_left"][round(t_rel + 0.05, 3)] = [full_fore[0], 0, full_fore[2] - 22]
    keys["arm_left"][round(t_rel + 0.16, 3)] = [full_arm[0] - 2, full_arm[1] + 10, full_arm[2] - 2]
    keys["forearm_left"][round(t_rel + 0.16, 3)] = [full_fore[0], 0, full_fore[2] - 14]
    keys["arm_left"][round(end - 0.18, 3)] = [-30, 8, -3]
    keys["forearm_left"][round(end - 0.18, 3)] = [-12, 0, 0]
    track: dict = {}
    for k, pts in keys.items():
        pts[round(end, 3)] = [1, 1, 1] if k.endswith(":scale") else [0, 0, 0]
        bone, _, ch = k.partition(":")
        track.setdefault(bone, {})[ch or "rotation"] = dict(sorted(pts.items()))
    return track


def clips() -> dict:
    # ---- idle: a proud, upright archer standing in the icy wind. Chin a little up, the bow held
    # low and ready, a patient look along the horizon (hold, slow turn, hold), two calm frost
    # breaths per loop (the jaw opens for each), a short cold chatter of the teeth, the hood and
    # cloak tails blown back and fluttering in gusts, the crown crystals breathing with a shimmer.
    L = 6.0
    idle = {
        "head": {"rotation": cycle(L, 24, lambda ph: [-4 + 1.2 * wave(2 * ph, 0.3), 16 * _plateau(ph), 0])},
        "body": {"rotation": cycle(L, 12, lambda ph: [-1.5 + 0.6 * wave(2 * ph), 2 * _plateau(ph), 0])},
        "arm_right": {"rotation": cycle(L / 2, 12, lambda ph: [-6 + 1.5 * wave(ph, 0.3), 4, 4 + 1.5 * wave(ph)])},
        "forearm_right": {"rotation": cycle(L / 2, 12, lambda ph: [-16 + 1.5 * wave(ph, 0.2), 0, 0])},
        "arm_left": {"rotation": cycle(L / 2, 12, lambda ph: [-1.5 * wave(ph, 0.3), 0, -3 - 1.5 * wave(ph)])},
        "forearm_left": {"rotation": cycle(L / 2, 12, lambda ph: [-6 - 1.5 * wave(ph, 0.1), 0, 0])},
        "shin_left": {"rotation": cycle(L, 6, lambda ph: [2, 0, 0])},
        "shin_right": {"rotation": cycle(L, 6, lambda ph: [3, 0, 0])},
        "ice_crown": {"scale": cycle(L / 2, 6, lambda ph: [1, 1 + 0.04 * wave(ph), 1])},
        "hood_tail": {"rotation": cycle(L, 36, lambda ph: [16 * _gust(ph - 0.04) + 3 * wave(9 * ph), 0, 4 * wave(6 * ph, 0.2)])},
        "cloak_tail_left": {"rotation": cycle(L, 36, lambda ph: [14 * _gust(ph) + 3 * wave(12 * ph), 0, -3 * wave(6 * ph)])},
        "cloak_tail_right": {"rotation": cycle(L, 36, lambda ph: [14 * _gust(ph - 0.02) + 3 * wave(12 * ph, 0.4), 0, 3 * wave(6 * ph, 0.3)])},
        "frost_breath": _breath((0.9, 3.9), L, rise=-0.3, size=1.25, reach=7),
        "jaw": _jaw(L, opens=((0.85, 0.7, 9), (3.85, 0.7, 9)), chatters=((5.1, 5),)),
    }

    # ---- walk: measured, silent hunter steps. The knee lifts the foot through each swing, the planted
    # sole stays where it touches the snow while the hips ride over it (``plant_walk``),
    # the body tall, the head steady and turning against the step, the bow held low and ready,
    # only the free arm swinging (the forearm trailing a little). The wind tails trail behind.
    P = 0.74
    walk = {
        "arm_left": {"rotation": cycle(P, 12, lambda ph: [-16 * wave(ph), 0, -3])},
        "forearm_left": {"rotation": cycle(P, 12, lambda ph: [-8 - 6 * wave(ph, -0.1), 0, 0])},
        "arm_right": {"rotation": cycle(P, 12, lambda ph: [-10 + 4 * wave(ph), 4, 4])},
        "forearm_right": {"rotation": cycle(P, 12, lambda ph: [-18 + 2 * wave(ph, 0.1), 0, 0])},
        "body": {"rotation": cycle(P, 12, lambda ph: [-1, 3 * wave(ph), 0])},
        "head": {"rotation": cycle(P, 12, lambda ph: [-3, -3 * wave(ph), 0])},
        "ice_crown": {"rotation": cycle(P, 12, lambda ph: [0, 0, 1.2 * wave(2 * ph, 0.2)])},
        "hood_tail": {"rotation": cycle(P, 12, lambda ph: [24 + 5 * wave(2 * ph, 0.1), 0, 3 * wave(ph)])},
        "cloak_tail_left": {"rotation": cycle(P, 12, lambda ph: [26 + 6 * wave(2 * ph), 0, -3 * wave(ph)])},
        "cloak_tail_right": {"rotation": cycle(P, 12, lambda ph: [26 + 6 * wave(2 * ph, 0.25), 0, 3 * wave(ph)])},
    }
    plant_walk(Rig(bones()), walk, {"leg_left": "shin_left", "leg_right": "shin_right"}, P, duty=0.54, stride=13.0,
               phases={"leg_left": 0.75, "leg_right": 0.25}, bend={"leg_left": 1, "leg_right": 1}, fold=50)
    left, right = (walk[leg]["rotation"] for leg in ("leg_left", "leg_right"))
    walk["hem_ice"] = {"rotation": {t: [_hem(left[t][0], right[t][0]), 0, 0] for t in left}}

    # ---- attack (1.5 s): triggered when the stray starts drawing (vanilla RangedBowAttackGoal: the
    # arrow flies after 20 ticks of use), so the release key sits at exactly 1.0 s, on the shot and
    # its bowstring sound. Anticipation (the bow dips, the body coils), the bow swings up level while
    # the body turns its draw shoulder in and the head stays on the target, the draw hand takes the
    # string (0.42), a slow eased draw into the full V (0.88) - the hand exactly on the V, the limbs
    # bending - a dead-still aim, then a crisp release: the string snaps past rest and shivers out,
    # the draw hand flies back open, the bow arm kicks up, a short frost breath; the cloth flicks a
    # beat later and everything settles back to rest.
    A = {"ant": 0.12, "up": 0.3, "nock": 0.42, "full": 0.88, "rel": 1.0, "end": 1.5}
    aim_pose = {"root": [0, AIM_ROOT, 0], "arm_right": AIM_R, "forearm_right": [0, 0, 0], "body": [0, AIM_BODY, 0]}
    attack = _draw_track(aim_pose, A["nock"], A["full"], A["rel"])
    _add(attack, "arm_right", {0: [0, 0, 0], A["ant"]: [8, 0, 6], A["up"] - 0.08: [-70, AIM_R[1] * 0.7, 2],
                               A["up"]: [-93, AIM_R[1], 0], A["nock"]: AIM_R, A["rel"]: AIM_R,
                               A["rel"] + 0.03: [-98, AIM_R[1], 0], A["rel"] + 0.1: [-95, AIM_R[1], 0],
                               1.26: [-58, AIM_R[1] * 0.5, 3], 1.4: [-12, AIM_R[1] * 0.1, 1], A["end"]: [0, 0, 0]})
    _add(attack, "forearm_right", {0: [0, 0, 0], A["ant"]: [-14, 0, 0], A["up"]: [2, 0, 0], A["nock"]: [0, 0, 0],
                                   A["rel"]: [0, 0, 0], 1.26: [-10, 0, 0], 1.4: [-4, 0, 0], A["end"]: [0, 0, 0]})
    _add(attack, "body", {0: [0, 0, 0], A["ant"]: [2, -5, 0], A["up"]: [0, AIM_BODY * 0.9, 0], A["nock"]: [0, AIM_BODY, 0],
                          A["rel"]: [0, AIM_BODY, 0], A["rel"] + 0.05: [-2.5, AIM_BODY + 3, 0],
                          1.26: [-0.5, AIM_BODY * 0.4, 0], A["end"]: [0, 0, 0]})
    _add(attack, "head", {0: [0, 0, 0], A["ant"]: [2, 8, 0], A["up"]: [-3, -AIM_TURN * 0.9, 5], A["nock"]: [-3, -AIM_TURN, 6],
                          A["full"]: [-4, -AIM_TURN - 1, 8], A["rel"]: [-4, -AIM_TURN - 1, 8],
                          A["rel"] + 0.06: [-7, -AIM_TURN + 3, 8], 1.26: [-2, -AIM_TURN * 0.4, 0], A["end"]: [0, 0, 0]})
    _add(attack, "root", {0: [0, 0, 0], A["ant"]: [0, -3, 0], A["up"]: [0, AIM_ROOT * 0.9, 0], A["nock"]: [0, AIM_ROOT, 0],
                          A["rel"]: [0, AIM_ROOT, 0], 1.26: [0, AIM_ROOT * 0.4, 0], A["end"]: [0, 0, 0]})
    for n, a in (("hood_tail", 1.0), ("cloak_tail_left", 0.9), ("cloak_tail_right", 0.85)):
        _add(attack, n, {0: [0, 0, 0], A["ant"] + 0.04: [6 * a, 0, 0], A["up"] + 0.06: [14 * a, 0, 2 * a],
                         A["nock"] + 0.1: [9 * a, 0, 0], A["rel"]: [8 * a, 0, 0], A["rel"] + 0.08: [24 * a, 0, 4 * a],
                         A["rel"] + 0.2: [12 * a, 0, -2 * a], 1.38: [3 * a, 0, 0], A["end"]: [0, 0, 0]})
    attack["hem_ice"] = _hem_track(attack)
    attack = _kfs(attack)
    attack["frost_breath"] = _breath((A["rel"] + 0.02,), A["end"], dur=0.3, rise=-0.2, size=1.1, reach=5)
    attack["jaw"] = _jaw(A["end"], opens=((A["rel"], 0.3, 10),))

    # ---- volley (1.7 s; the ice arrows fly at 0.9 s = the 18-tick warmup): a short gathering crouch
    # (knees bending), then the bow is raised to the sky, drawn slowly with the crown flaring - the
    # draw hand on the V again - released at 0.9 with a kick that rocks the body, the gaze held on the
    # sky while the arrows fall, a long frost breath, then the archer lowers the bow.
    vt = (0, 0.22, 0.48, 0.86, 0.9, 1.02, 1.32, 1.7)   # rest, gather, raised, full draw, release, recoil, hold, rest
    sky_pose = {"root": [0, AIM_ROOT, 0], "arm_right": SKY_R, "forearm_right": [0, 0, 0], "body": [-7, VOL_BODY, 0]}
    volley = _draw_track(sky_pose, vt[2], vt[3], vt[4], pull=VOLLEY_PULL, back=vt[7])
    _add(volley, "arm_right", {0: [0, 0, 0], vt[1]: [-20, -6, 8], vt[2] - 0.08: [SKY_R[0] + 22, SKY_R[1] * 0.8, 2],
                               vt[2]: SKY_R, vt[4]: SKY_R, vt[4] + 0.04: [SKY_R[0] - 7, SKY_R[1], 0],
                               vt[5]: [SKY_R[0] - 4, SKY_R[1], 0], vt[6]: [SKY_R[0] + 4, SKY_R[1], 0],
                               1.5: [-60, SKY_R[1] * 0.4, 3], vt[7]: [0, 0, 0]})
    _add(volley, "forearm_right", {0: [0, 0, 0], vt[1]: [-20, 0, 0], vt[2]: [0, 0, 0], vt[6]: [0, 0, 0],
                                   1.5: [-8, 0, 0], vt[7]: [0, 0, 0]})
    _add(volley, "body", {0: [0, 0, 0], vt[1]: [5, -4, 0], vt[2]: [-7, VOL_BODY, 0], vt[4]: [-7, VOL_BODY, 0],
                          vt[4] + 0.04: [-10, VOL_BODY + 3, 0], vt[5]: [-8, VOL_BODY + 1, 0], vt[6]: [-6, VOL_BODY * 0.8, 0],
                          1.5: [-2, VOL_BODY * 0.3, 0], vt[7]: [0, 0, 0]})
    vturn = AIM_ROOT + VOL_BODY
    # the head thrown back to the sky and rolled off the bow (it would cut into the hood otherwise)
    _add(volley, "head", {0: [0, 0, 0], vt[1]: [8, 3, 0], vt[2]: [-32, -vturn * 0.6, -16], vt[3]: [-35, -vturn * 0.6, -20],
                          vt[4]: [-35, -vturn * 0.6, -20], vt[4] + 0.05: [-38, -vturn * 0.55, -16], vt[6]: [-28, -vturn * 0.5, -10],
                          1.5: [-8, -vturn * 0.3, 0], vt[7]: [0, 0, 0]})

    def v(*poses):
        return dict(zip(vt, [[0, 0, 0], *poses, [0, 0, 0]]))
    legs = ((-6, -12), (6, -8), (6, -8), (7, -9), (6, -8), (5, -6))
    _add(volley, "leg_left", v(*[[a, 0, 0] for a, _ in legs]))
    _add(volley, "leg_right", v(*[[b, 0, 0] for _, b in legs]))
    _add(volley, "shin_left", v([14, 0, 0], [2, 0, 0], [2, 0, 0], [4, 0, 0], [2, 0, 0], [2, 0, 0]))
    _add(volley, "shin_right", v([20, 0, 0], [6, 0, 0], [6, 0, 0], [8, 0, 0], [6, 0, 0], [4, 0, 0]))
    _add(volley, "hood_tail", v([6, 0, 0], [16, 0, 0], [20, 0, 0], [34, 0, 6], [24, 0, -3], [18, 0, 0]))
    _add(volley, "cloak_tail_left", v([4, 0, 0], [12, 0, 0], [18, 0, 0], [30, 0, -6], [22, 0, 3], [14, 0, 0]))
    _add(volley, "cloak_tail_right", v([4, 0, 0], [12, 0, 0], [18, 0, 0], [28, 0, 6], [20, 0, -3], [14, 0, 0]))
    _add(volley, "root", {0: [0, 0, 0], vt[1]: [0, -3, 0], vt[2]: [0, AIM_ROOT, 0], vt[6]: [0, AIM_ROOT, 0],
                          1.5: [0, AIM_ROOT * 0.4, 0], vt[7]: [0, 0, 0]})
    volley["hem_ice"] = _hem_track(volley)
    volley = _kfs(volley)
    volley["ice_crown"] = {"scale": kf({0: [1, 1, 1], 0.22: [0.94, 0.9, 0.94], 0.48: [1.12, 1.3, 1.12],
                                        0.86: [1.2, 1.5, 1.2], 0.9: [0.9, 0.82, 0.9], 1.02: [1.06, 1.12, 1.06],
                                        1.32: [1, 1, 1], 1.7: [1, 1, 1]})}
    volley["root"]["position"] = kf({0: [0, 0, 0], 0.22: [0, -0.8, 0], 0.48: [0, 0.2, 0], 0.86: [0, 0.3, 0],
                                      0.9: [0, -0.5, 0], 1.02: [0, -0.2, 0], 1.7: [0, 0, 0]})
    volley["frost_breath"] = _breath((0.94,), 1.7, dur=0.7, rise=0.6, size=1.5, reach=6)
    volley["jaw"] = _jaw(1.7, opens=((0.92, 0.75, 12),))

    # ---- hurt (0.45 s, the vanilla 10-tick hurt flash): a sharp knock back of the body, the head, arms
    # and forearms a beat behind it (overlapping action), a damped rattle back through rest, the jaw
    # clattering, the cloth whipped last.
    H = 0.45

    def rattle(a, d=0.0):
        return {"rotation": kf({0: [0, 0, 0], 0.06 + d: a, 0.15 + d: [-x * 0.45 for x in a],
                                0.25 + d: [x * 0.18 for x in a], 0.35 + d: [-x * 0.05 for x in a], H: [0, 0, 0]})}
    hurt = {"body": rattle([-8, 6, 0]), "head": rattle([-10, -6, 4], 0.03),
            "arm_left": rattle([-10, 0, -8], 0.02), "arm_right": rattle([-8, 0, 8], 0.02),
            "forearm_left": rattle([-12, 0, 0], 0.04), "forearm_right": rattle([-10, 0, 0], 0.04),
            "jaw": {"rotation": kf({0: [0, 0, 0], 0.05: [12, 0, 0], 0.1: [2, 0, 0], 0.15: [8, 0, 0], 0.2: [1, 0, 0],
                                    0.26: [4, 0, 0], 0.33: [0, 0, 0], H: [0, 0, 0]})},
            "hood_tail": rattle([24, 0, 6], 0.05), "cloak_tail_left": rattle([20, 0, -6], 0.05),
            "cloak_tail_right": rattle([22, 0, 6], 0.06)}
    hurt["hem_ice"] = {ch: kf(k) for ch, k in _hem_track(
        {"body": {"rotation": {float(t): v for t, v in hurt["body"]["rotation"].items()}}}).items()}

    # ---- death (1.0 s = 20 ticks): the vanilla fall onto the side (LivingEntityRenderer: zRot 90 deg
    # with a sqrt ease), the knees giving way first, the body hitting the ground at 0.62 with a small
    # bounce, the limbs flopping on, the jaw dropping and clacking, and the crown hopping off and
    # landing with a click at 0.86 - on the second, rattling hit of the death sound.
    D = 1.0
    fall = {0: [0, 0, 0]}
    for i in range(1, 7):
        t = round(0.625 * i / 6, 3)
        fall[t] = [0, 0, round(90 * _m.sqrt(t / 0.625), 2)]
    fall.update({0.7: [0, 0, 87], 0.78: [0, 0, 90], D: [0, 0, 90]})
    death = {
        "root": {"rotation": kf(fall)},
        "arm_left": {"rotation": kf({0: [0, 0, 0], 0.4: [-10, 0, -10], 0.62: [-18, 0, -8], 0.7: [-24, 0, -4], D: [-20, 0, -6]})},
        "forearm_left": {"rotation": kf({0: [0, 0, 0], 0.4: [-14, 0, 0], 0.62: [-20, 0, 0], 0.72: [-28, 0, 0], D: [-22, 0, 0]})},
        "arm_right": {"rotation": kf({0: [0, 0, 0], 0.4: [-8, 0, 8], 0.62: [-20, 0, 10], 0.7: [-27, 0, 14], D: [-22, 0, 12]})},
        "forearm_right": {"rotation": kf({0: [0, 0, 0], 0.4: [-10, 0, 0], 0.62: [-16, 0, 0], 0.72: [-24, 0, 0], D: [-18, 0, 0]})},
        "leg_left": {"rotation": kf({0: [0, 0, 0], 0.25: [-10, 0, 0], 0.62: [-15, 0, 0], 0.7: [-18, 0, 0], D: [-14, 0, 0]})},
        "leg_right": {"rotation": kf({0: [0, 0, 0], 0.25: [-6, 0, 0], 0.62: [-20, 0, 0], 0.7: [-24, 0, 0], D: [-20, 0, 0]})},
        "shin_left": {"rotation": kf({0: [0, 0, 0], 0.25: [20, 0, 0], 0.62: [25, 0, 0], 0.7: [28, 0, 0], D: [24, 0, 0]})},
        "shin_right": {"rotation": kf({0: [0, 0, 0], 0.25: [14, 0, 0], 0.62: [32, 0, 0], 0.7: [36, 0, 0], D: [32, 0, 0]})},
        "head": {"rotation": kf({0: [0, 0, 0], 0.3: [-14, 0, 0], 0.62: [2, 0, 0], 0.7: [8, 0, 0], D: [4, 0, 0]})},
        "jaw": {"rotation": kf({0: [0, 0, 0], 0.3: [16, 0, 0], 0.62: [10, 0, 0], 0.7: [19, 0, 0], 0.86: [12, 0, 0],
                                0.92: [17, 0, 0], D: [16, 0, 0]})},
        "ice_crown": {"position": kf({0: [0, 0, 0], 0.62: [0, 0, 0], 0.76: [0, 0.8, -0.4], 0.86: [0, -0.3, -0.6], D: [0, -0.3, -0.6]}),
                      "rotation": kf({0: [0, 0, 0], 0.62: [0, 0, 0], 0.76: [10, 0, 6], 0.86: [16, 0, 10], 0.92: [13, 0, 9], D: [14, 0, 10]})},
        "hood_tail": {"rotation": kf({0: [0, 0, 0], 0.3: [18, 0, 0], 0.66: [-2, 0, 0], 0.76: [-12, 0, 0], D: [-10, 0, 0]})},
        "cloak_tail_left": {"rotation": kf({0: [0, 0, 0], 0.3: [16, 0, 0], 0.66: [0, 0, 0], 0.78: [-8, 0, 0], D: [-6, 0, 0]})},
        "cloak_tail_right": {"rotation": kf({0: [0, 0, 0], 0.3: [14, 0, 0], 0.68: [0, 0, 0], 0.8: [-8, 0, 0], D: [-6, 0, 0]})},
    }
    death["hem_ice"] = {"rotation": kf({t: [_hem(_lerp_keys({float(k): v for k, v in death["leg_left"]["rotation"].items()}, t)[0],
                                              _lerp_keys({float(k): v for k, v in death["leg_right"]["rotation"].items()}, t)[0]), 0, 0]
                                        for t in (0, 0.25, 0.62, 0.7, D)})}
    return {"idle": clip(L, idle, loop=True), "walk": clip(P, walk, loop=True), "attack": clip(A["end"], attack),
            "volley": clip(1.7, volley), "hurt": clip(H, hurt), "death": clip(D, death, loop="hold_on_last_frame")}


# ---------------------------------------------------------------------------------------- texture
# dark -> light
BONE = ["#7f9593", "#a9bbb9", "#c9d8d6", "#e2edec", "#f6fbfb"]
HOLLOW, SOCKET = "#27343a", "#3b4b52"
RIME = ["#bfe2ee", "#ecf9fc"]                                     # frost: crust, lit edge
RAG = ["#33464e", "#43585f", "#546b72", "#67808a", "#7d98a1"]     # teal-grey cloth
RAID_CLOTH = ["#183552", "#21476c", "#2d5b85", "#3d73a0", "#5590bd"]
FUR = ["#b4c7d1", "#d3e1e8", "#eef6f9", "#ffffff"]
CRYSTAL = ["#1c3f86", "#2560b4", "#2f86d6", "#46aeea", "#76d2f6", "#a8ecfb", "#d8fafd", "#ffffff"]   # root -> point
ICE = ["#2f74ac", "#4f9fd2", "#7cccee", "#b4e9fa", "#f2fdff"]     # deep, shade, core, light, top
WOOD = ["#3b4660", "#56657f", "#75869c"]                          # frost-darkened bow wood
LEATHER = ["#2e2934", "#4a4152", "#665a6e"]
QUIVER = ["#33394f", "#495168", "#626d88", "#8894ac"]             # frost-dulled leather
GOLD = "#d9b45c"
EYES = {False: ["#d2eefa", "#f2fbff"], True: ["#bfe9ff", "#ffffff"]}   # glow: outer | inner

# The face, one letter per vanilla pixel, from the outer edge to the middle (mirrored): the vanilla stray, dark
# sockets whose lower half glows, a small nose hole, the plain dark row of the mouth
FACE = (
    "mmsm",
    "mlls",
    "llWm",
    "mHHm",
    "mEem",
    "ssmN",
    "dHHH",
    "mmll",
)
FACE_TONE = {"d": "#839594", "s": "#9caeac", "m": "#acbabd", "l": "#c5d6d5", "W": "#e6f2f6", "H": "#2a3537", "N": "#4a5d60"}   # vanilla stray


def _facet(bone: str, p, n):
    """One crystal: deep blue at the root, clear in the middle, white at the point. Each of the four facets has its
    own tone, every edge catches the light on one side, and a slanting glint runs over the lit facets."""
    _, cx, y0, cz, h, r, *_ = CRYSTALS[bone]
    x, y, z = p[0] - cx, p[1] - y0, p[2] - cz
    if n[1] > 0.5:
        return _c(CRYSTAL[7]), True
    across = x * -n[2] + z * n[0]                                  # along the facet, growing to the right
    lit = n[2] < -0.5 or n[0] < -0.5
    k = 0.6 + 6.2 * y / h + (0.9 if lit else -0.7)
    if lit and 0.18 * h < y < 0.75 * h and abs((y - 0.45 * h) - 1.6 * across) < 0.55:
        k += 2.2                                                   # the glint
    elif across > r - 0.5:
        k += 1.2
    elif across < 0.5 - r:
        k -= 0.8
    k = max(0, min(7, _m.floor(k)))
    return _c(CRYSTAL[k]), k >= 4 and bone.startswith("ice_crown")


def _cloth(pal, a: float, y: float, salt: int, top: float | None = None, width: float = 3.0, base: int = 2):
    return _c(pal[base + folds(a, y, salt, width, top)])


def _torn(pal, a, y, bottom, salt, rime: float, depth: float = 1.5, width: float = 1.5):
    """Torn hem with frost climbing up from it; None below the tear, False above the frost."""
    end = bottom + rag(a, salt, depth, width)
    if y < end:
        return None
    if y < end + rime * (0.5 + hash01(_m.floor(a), salt, 11)):
        return _c(RIME[1] if y < end + 0.5 else RIME[0])
    return False


def _paint(raid: bool):
    pal = RAID_CLOTH if raid else RAG
    eye = EYES[raid]

    def paint(kind, bone, p, n):
        x, y, z = p
        side = 1 if x > 0 else -1
        if kind == "skull" or kind == "jaw":
            if n[2] < -0.5 and z < -3.4:
                ch = pixels(FACE, p, 32, 4, 1)
                if ch in "Ee":
                    return _c(eye[ch == "e"]), True
                tone = _c(FACE_TONE[ch])
                shade = 0.62 if y > 31 else 0.78 if y > 30 or abs(x) > 3 else 1.0       # the hood's shadow on the skull
                return tuple(int(v * shade) for v in tone[:3]) + (255,)
            if kind == "jaw" and n[1] > 0.5 or kind == "skull" and n[1] < -0.5:
                return _c(HOLLOW)
            return _c(BONE[2])
        if kind in ("hood", "brow"):
            if n[1] < -0.5 or n[0] * x < 0 and z < -2:
                return _c(pal[0])                                   # the lining, in shade
            if bone == "hood_tail" and y < 23:
                return _c(RIME[1] if y < 21.5 else RIME[0]) if y < 22 + rag(x, 4, 1, 1) else _c(pal[1])
            if n[2] < -0.5 and z < -5.5:                             # the edge round the face: a lit seam, rimed below
                inner = kind == "hood" and abs(x) < 4 or kind == "brow" and y < 31.5
                return _c(RIME[1 if y < 25 else 0] if inner and y < 27 + 2 * hash01(_m.floor(y), 9) else pal[4] if inner else pal[3])
            if kind == "hood" and y < 23 + rag(x + z, 6, 1.0, 1.0) and y < 23.5 and bone == "head":
                return _c(RIME[1] if y < 22.5 else RIME[0])          # frozen hem on the shoulders
            return _cloth(pal, around(p, 0, 1, 5), y, 3, None, 5.0)
        if kind == "fur":
            d, _ = cell_spots((x, y * 0.7, z), 1.5, salt=5)
            return _c(FUR[3] if d < 0.3 else FUR[2] if d < 0.62 else FUR[1] if d < 0.85 else FUR[0])
        if kind == "robe":
            a = around(p, 0, 0, 4)
            hem = _torn(pal, a, y, 10.5, 3, 1.4, 1.0)
            if hem is not False:
                return hem
            if z < -1.6 and y > 14.5:                              # open breast with ribs, ice gem
                half = (y - 17.2) * 0.55
                if abs(x) < half:
                    return _c(BONE[3] if abs(x) < 0.5 else HOLLOW if (_m.floor(y * 2) % 3) == 0 else BONE[2])
                if abs(x) < half + 0.7 and y > 16.5:
                    return _c(pal[4])
                d = abs(x) + abs(y - 16.4)
                if d < 1.3:
                    return _c(ICE[4] if d < 0.6 else ICE[3]), True
                if d < 1.9:
                    return _c(GOLD)
            if 13.5 < y < 15:                                       # belt
                if z < 0 and abs(x) < 1:
                    return _c(GOLD if not (abs(x) < 0.5 and 14 < y < 14.5) else LEATHER[0])
                return _c(LEATHER[2 if y > 14.5 else 1])
            return _cloth(pal, a, y, 1, 22)
        if kind == "cloak":
            return _cloth(pal, x, y, 2, 22, 2.6, 1)
        if kind == "tail":
            if y < 4.2 + 0.55 * abs(x) + 1.2 * hash01(_m.floor(x), 3, 2):
                return _c(RIME[1] if y < 3.4 + 0.55 * abs(x) else RIME[0])
            return _cloth(pal, x, y, 2, 13, 2.6, 1)
        if kind == "sleeve":
            return _cloth(pal, around(p, 5 * side, 0, 2), y, 4, 23, 2.4)
        if kind == "cuff":
            a = around(p, 5 * side, 0, 2)
            hem = _torn(pal, a, y, 13.5, 5, 0.9, 1.0, 1.0)
            return _cloth(pal, a, y, 4, None, 2.4) if hem is False else hem
        if kind == "legrag":
            a = around(p, 2 * side, 0, 2)
            hem = _torn(pal, a, y, 5, 6, 0.8, 1.6, 1.0)
            return _cloth(pal, a, y, 6, None, 1.5, 1) if hem is False else hem
        if kind == "bone":
            return _c(BONE[3] if (y < 13.4 or 5 < y < 6.3) and not 6.3 < y < 11 else BONE[2])
        if kind == "boot":
            if y > 2.5:
                return _c(FUR[2 if hash01(_m.floor(x * 2), _m.floor(z * 2), 4) < 0.6 else 1])          # a rim of snow
            return _c(ICE[1 if y < 0.5 else 3 if n[2] < -0.5 and y > 1.5 else 2])
        if kind == "crystal":
            return _facet(bone, p, n)
        if kind == "icicle":
            return _c(ICE[4] if y > 11 else ICE[3] if y > 9.6 else ICE[2])
        if kind == "quiver":
            if 21 < y < 22 or 14 < y < 14.6:
                return _c(GOLD)
            if abs(x) < 0.3 and int(y * 2) % 3:
                return _c(QUIVER[3])
            return _c(QUIVER[1 if hash01(_m.floor(x * 2), _m.floor(y / 3), 2) < 0.25 else 2])
        if kind == "rim":
            return _c(FUR[2] if hash01(_m.floor(x), _m.floor(z), 4) < 0.6 else FUR[1])
        if kind == "arrow":
            top = 28 if x < -0.6 else 27 if x > 0.7 else 30
            return (_c(ICE[4 if y > top - 1 else 3]), True) if y > top - 2 else _c(FUR[2] if y > top - 3 else WOOD[2])
        if kind == "breath":
            return _c(ICE[4] if y > 25.4 else RIME[0])
        if kind == "bow_string":
            return _c("#cfe6f0") if (n[0] and y > bow_nock()[0]) or (n[1] and x < BOW_X) else None
        if kind == "bow_crystal":
            return _c(ICE[4]), True
        if kind == "bow_shard":
            return _c(CRYSTAL[7 if y < 9 else 5 if y < 9.6 else 4]), True
        if kind == "bow_tip":
            u = (abs(z) - BOW_Z1) / (BOW_Z2 - BOW_Z1)
            return _c(CRYSTAL[max(1, min(7, _m.floor(2 + 4 * u + (1 if y > 11 else 0))))]), u > 0.6
        if kind == "bow_grip":
            if x < -8 and abs(z) < 1 and abs(y - 11) < 0.6:
                return _c(ICE[4 if abs(z) < 0.5 else 3]), True
            return _c(LEATHER[2 if _m.floor(z * 2) % 3 else 0])
        # the limb: frost-darkened wood with silver bands, ice creeping in from the tip along its back
        u = (abs(z) - 2) / (BOW_Z1 - 2)
        if y < 10.4 + 1.2 * u * hash01(_m.floor(z * 2), 5) and u > 0.15:
            return _c(CRYSTAL[5 if y < 10.4 else 3])
        if 0.28 < u < 0.38 or 0.72 < u < 0.82:
            return _c(ICE[4] if y > 11 else RIME[0])
        return _c(WOOD[2] if y > 11.4 else WOOD[1] if y > 10.6 else WOOD[0])
    return paint


SPEC = {
    "name": "Frost Stray", "name_de": "Frost-Eiswanderer", "faction": "Living",
    "summary": "Ein uralter, einsamer Frostbogenschütze der Eiswüste: das bekannte Streuner-Skelett im zerlumpten Kapuzenmantel, kalt, geduldig und tödlich ruhig. Die Krone aus fünf Eiskristallen zeichnet ihn als Frostkönig der Toten, auf dem Rücken trägt er einen Köcher voller Eispfeile, Kapuzenzipfel und Mantelfetzen flattern im eisigen Wind, sein Atem gefriert zu Frostwölkchen, der Kiefer klappert in der Kälte und Reif kriecht ihm von den Füssen hoch. Er zieht den Bogen langsam und präzise, hält das Ziel eisern und reisst ihn zur Eissalve in den Himmel.",
    "abilities": ["Eisbogen-Schuss mit Verlangsamung", "Aufgeladene Eissalve", "Leuchtende Eiskrone"],
    "sounds": ["frost_stray/ambient", "frost_stray/hurt", "frost_stray/death", "frost_stray/volley"],
    "triggers": ["volley"],
    "density": 2, "post_geo": finish, "details": light(folds=True), "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 3),
    "materials": [("*", KINDS.material(_paint(False)))],
    "texture_variants": {"_raid": [("*", KINDS.material(_paint(True)))]},
}
