"""Living Warden (living_boss): a giant forest-guardian stag of living wood, moss and leafy antlers.

A majestic elk (hitbox 3.70 x 2.95, rendered at 2x). Every part is a round form on a half-pixel grid
(mobs/_form.py), so the stag reads as one grown body:
- a deep chest, a tucked-up waist and a round rump under one back line, legs with a muscular top, a
  hock and a cloven hoof under a moss tuft;
- a neck that grows out of the shoulders with a moss mane, a deer face whose muzzle narrows to a small
  dark nose, glowing green eyes that lie flat on the sides, a moss beard;
- the hero feature: two sweeping antlers whose beam curves out and up with five tapered tines, dressed
  with leaves and flowering azalea;
- one moss blanket from the withers to the rump with a ragged fringe and small flowers, and a glowing
  sap heart in a crack of the breast.
The bark grain follows the trunk and the limbs; the light is baked (BakedLightRenderer). Faces -Z,
model left = +X.
"""
from __future__ import annotations

import math

from mobs._fk_gait import Rig, close_ends, eased, lift_clear, lift_root, plant_rigid, smooth
from mobs._form import blob, curve, finish, light, loft, tube
from surface import cell_spots, hash01, hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

# ---------------------------------------------------------------- palette (dark -> light)
BARK = ["#3b2714", "#6b4d2c", "#8a6840", "#9c7a4e", "#b08d5e"]        # living oak bark
PALE = ["#c4a274", "#dcbf90", "#efd9ad"]                              # bare wood round the mouth
MOSS = ["#3f6a1f", "#5b8c2d", "#6fa53a", "#8cc24e"]
LEAF = ["#3c7324", "#4f9130", "#68ac40", "#86c656"]
BLOOM = ["#e07fcb", "#f7b4e6", "#fff0a8"]                             # flowering azalea
DAISY = ["#fff8e6", "#f2c94a"]                                        # small flowers in the moss
ANTLER = ["#8e7450", "#b89c70", "#d8c096", "#f3e6c4"]                 # weathered pale wood
HOOF = ["#1d1611", "#3a2e25", "#554538"]
NOSE, NOSE_HI, MOUTH = "#1e1713", "#6a584c", "#4a3420"
EAR_IN = "#e0b488"
EYE = {"g": "#2fbf3a", "G": "#8dff6a", "W": "#f2ffe0"}                # full-bright (glowmask)
SAP = ["#3a9a2c", "#8ff05a", "#e2ffb4"]                               # full-bright (glowmask)
SPORE = "#b8ff7a"                                                     # full-bright (glowmask)

# rest pose of the neck chain (the clips are offsets from it)
NECK_REST, HEAD_REST, ANTLER_REST = 30, -20, -18

# ---------------------------------------------------------------- form
BACK = [(-16.5, 26), (-14, 28.4), (-9, 29.5), (-3, 28.4), (3, 28), (9, 28.8), (13, 27.4), (15, 25)]
BELLY = [(-16.5, 18), (-14, 15.8), (-9, 14.5), (-3, 15.6), (3, 17), (9, 16.4), (13, 18), (15, 20.5)]
WIDTH = [(-16.5, 3.4), (-14, 5.8), (-9, 7), (-3, 6.4), (3, 5.9), (9, 6.7), (13, 5.4), (15, 3)]
TRUNK = tube(BACK, BELLY, WIDTH, 2.7)


def _moss_edge(z: float) -> float:
    """Where the moss blanket ends on the flank: long over the shoulders and the rump, short between."""
    lane = math.floor(z / 1.5)
    lock = 3.4 * hash01(lane, 7, 9) + (1.3 if hash01(lane, 3, 4) > 0.7 else 0)
    ends = 5.5 * max(0.0, (-11 - z) / 3, (z - 11) / 3) ** 2
    return 23.2 - 1.6 * math.exp(-((z + 8.5) / 3.5) ** 2) - 1.0 * math.exp(-((z - 8.5) / 3) ** 2) + ends - lock * 0.8 + 1.4


def _blanket(trunk: list) -> list:
    """The trunk above the flank, grown by half a pixel on every side."""
    out = []
    for (x, y, z), (w, h, d), *_ in trunk:
        y0, y1 = max(y, 21.0), y + h + 0.5
        z0, z1 = max(z - 0.5, -14.5), min(z + d + 0.5, 14)
        if y1 - y0 >= 1.5 and z1 - z0 >= 1.5:
            out.append(box(x - 0.5, y0, z0, w + 1, y1 - y0, z1 - z0))
    return out


def _limb(centre, radii, depth: float = 1.15, p: float = 2.5):
    """An upright leg whose centre line may bend along z (hock, knee)."""
    c, r = curve(centre), curve(radii)

    def f(y, z):
        q = 1 - abs((z - c(y)) / (r(y) * depth)) ** p
        return r(y) * q ** (1 / p) if q > 0 else 0.0
    return f


def _rod(points, radii) -> list:
    """A tapered branch through ``points``: boxes on the half-pixel grid, one per run of equal cross
    sections along the main axis, each overlapping its neighbour by half a pixel."""
    cubes = []
    n = len(points)
    for i in range(n - 1):
        a, b = points[i], points[i + 1]
        ra, rb = (radii[0] + (radii[1] - radii[0]) * j / (n - 1) for j in (i, i + 1))
        ax = max(range(3), key=lambda k: abs(b[k] - a[k]))
        o1, o2 = (k for k in range(3) if k != ax)
        lo, hi = sorted((round(a[ax] * 2), round(b[ax] * 2)))
        runs = []
        for c in range(lo, max(hi, lo + 2)):
            t = min(1, max(0, ((c + 0.5) / 2 - a[ax]) / (b[ax] - a[ax])))
            w = max(2, round(4 * (ra + (rb - ra) * t)))
            key = (w, *(round((a[k] + (b[k] - a[k]) * t) * 2 - w / 2) for k in (o1, o2)))
            if runs and runs[-1][0] == key:
                runs[-1][2] = c + 1
            else:
                runs.append([key, c, c + 1])
        for (w, u, v), c0, c1 in runs:
            o, s = [0.0] * 3, [w / 2] * 3
            o[o1], o[o2], o[ax], s[ax] = u / 2, v / 2, (c0 - 1) / 2, (c1 - c0 + 1) / 2
            cubes.append(box(*o, *s))
    return cubes


SKULL = tube([(-29, 37.6), (-27, 38.4), (-23, 39.2), (-19.5, 40.2), (-17, 41.7), (-14, 42), (-11, 40.6), (-9.5, 38.5)],
             [(-29, 34.6), (-27, 34), (-20, 34), (-14, 34), (-11, 35), (-9.5, 36.5)],
             [(-29, 1.5), (-28, 2.2), (-24, 2.6), (-20, 3.3), (-17, 4.2), (-13, 4.2), (-11, 3.4), (-9.5, 2)], 3.0)


# ---------------------------------------------------------------- model
def bones() -> list[Bone]:
    trunk = loft(TRUNK, 14, 30, -16.5, 15, step=2)
    core = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 22, 0), cubes=trunk),
        # one moss blanket from the withers to the rump, half a pixel off the bark
        Bone("moss_mantle", "body", (0, 29, -8), cubes=_blanket(trunk)),
        Bone("tail", "body", (0, 27, 14), rotation=(25, 0, 0), cubes=blob(0, 24, 14.5, 1.9, 4, 1.8, 2.4)),
        # the neck slims from the shoulders to the head, a moss mane along its back
        Bone("neck", "body", (0, 24, -13), rotation=(NECK_REST, 0, 0), cubes=[
            *loft(_limb([(18, -13.2), (26, -14), (37, -14.6)], [(18, 4.4), (22, 5), (28, 4.1), (34, 3.5), (38, 3.3)], 1.24), 18.5, 37.5, -20, -7),
            *loft(_limb([(24, -8.6), (30, -10.2), (38, -10.6)], [(24, 1.6), (28, 2.4), (35, 2.2), (39, 1.2)], 1.0), 24.5, 38.5, -13, -6)]),
        # the sap heart sits in a crack of the breast, where the neck grows out of the chest
        Bone("heart", "neck", (0, 23, -19.5), cubes=blob(0, 23, -19.5, 2, 2, 1.5, 2.2)),
        Bone("head", "neck", (0, 35, -14), rotation=(HEAD_REST, 0, 0), cubes=loft(SKULL, 34, 42, -29, -9.5)),
        Bone("jaw", "head", (0, 34, -18), cubes=loft(tube([(-28, 34.4), (-18, 34.6)], [(-28, 33.2), (-24, 32.4), (-18, 32.8)],
                                                          [(-28, 1.3), (-24, 1.9), (-18, 2.2)], 2.6), 32.5, 34.5, -28, -18)),
        Bone("beard", "jaw", (0, 32, -22), cubes=loft(_limb([(27, -23), (33, -22.4)], [(26.5, 0.5), (29, 1.3), (33, 1.9)], 1.1), 27, 33, -25, -20)),
    ]
    left = [
        Bone("ear_left", "head", (4, 39, -12.5), rotation=(0, 15, -15), cubes=[
            box(3, 38, -13, 2, 2, 1), box(4.5, 37.5, -13, 3, 3, 1), box(7, 38, -13, 1.5, 2, 1)]),
        # one beam that sweeps out and up; brow, middle, front, side and crown tine, all tapered
        Bone("antler_left", "head", (3.5, 41, -13.5), rotation=(ANTLER_REST, 0, 0), cubes=[
            *blob(3, 41.5, -13.5, 1.8, 1.2, 1.8, 2.6),
            *_rod([(3, 41.5, -13.5), (6.5, 43.6, -12.8), (10.5, 45.4, -12.4), (13, 49, -12.8), (14, 53, -14), (13.4, 57.5, -15.5)], (1.35, 0.5)),
            *_rod([(4.5, 42.4, -13.4), (4.8, 43.4, -17), (4.4, 47, -19)], (0.9, 0.5)),
            *_rod([(8.8, 44.6, -12.6), (9, 48.5, -13.5), (8.4, 52, -15)], (0.95, 0.5)),
            *_rod([(13, 49, -13), (13.6, 50, -16.5), (13.2, 53, -18.5)], (0.85, 0.5)),
            *_rod([(11.8, 47, -12.6), (15.6, 48.2, -12.2), (17.4, 51.5, -12.2)], (0.85, 0.5)),
            *_rod([(14, 53, -13.8), (16.2, 54.4, -13.2), (17, 57, -13)], (0.75, 0.5))]),
        Bone("leaf_left", "antler_left", (12, 45, -13), cubes=[
            *blob(10.5, 45.5, -12.5, 2.4, 1.9, 2.4), *blob(6, 43.5, -12, 1.6, 1.3, 1.6),
            *blob(15.5, 48.5, -12.2, 2.1, 1.7, 2.1), *blob(14, 53, -13.8, 1.6, 1.3, 1.6)]),
        # rigid legs, grown from one form
        Bone("leg_front_left", "body", (3.5, 17, -11.5), cubes=[
            *loft(_limb([(2, -11.7), (8, -11.4), (14, -11.6), (20, -11)],
                        [(2, 1.7), (5, 1.8), (7.5, 2.3), (10, 2.3), (14, 3.1), (17, 3.2), (20, 2)]), 2, 20, -16, -6.5, 3.5),
            *loft(_limb([(0, -12), (2, -11.7)], [(0, 2.6), (2, 2.1)]), 0, 2, -15.5, -8.5, 3.5),
            *loft(_limb([(1.5, -11.5), (4, -11.6)], [(1.5, 2.7), (2.5, 2.5), (4, 1.9)]), 1.5, 4, -15, -8, 3.5)]),
        Bone("leg_back_left", "body", (3.5, 18, 10.5), cubes=[
            *loft(_limb([(2, 10.6), (6, 11.2), (9, 11), (14, 9), (21, 8.6)],
                        [(2, 1.7), (5, 1.8), (8, 2.2), (11, 2.7), (15, 3.4), (18, 3.3), (21, 2)], 1.28), 2, 21, 4, 15, 3.5),
            *loft(_limb([(0, 10.2), (2, 10.5)], [(0, 2.6), (2, 2.1)]), 0, 2, 7, 14, 3.5),
            *loft(_limb([(1.5, 10.7), (4, 10.7)], [(1.5, 2.7), (2.5, 2.5), (4, 1.9)]), 1.5, 4, 7, 14, 3.5)]),
    ]
    return core + left + mirror(left)


def _post(geo: dict) -> None:
    """The moss blanket has no underside (it is open below its fringe), and the back below it is
    never seen, so those faces need no texels."""
    for b in geo["minecraft:geometry"][0]["bones"]:
        if b["name"] == "moss_mantle":
            for c in b["cubes"]:
                c["uv"].pop("down", None)
        if b["name"] == "body":
            for c in b["cubes"]:
                (_, y, z), (_, h, d) = c["origin"], c["size"]
                if y + h >= 25.5 and z >= -13.5 and z + d <= 13:
                    c["uv"].pop("up", None)
    finish(geo)


# ---------------------------------------------------------------- painting helpers
def _bark(across: float, along: float, salt: int, base: int = 2):
    """Calm bark: long strokes of darker and lighter grain that run along the limb."""
    lane = math.floor(across / 1.5)
    along += 9 * hash01(lane, salt, 3)
    step = math.floor(along / 5.0)
    h, u = hash01(lane, step, salt), (along / 5.0) % 1
    if h < 0.42 and across - lane * 1.5 < 0.5 and u < 0.45 + 0.5 * hash01(step, lane, salt + 1):
        return hexc(BARK[base - 1])
    if h > 0.72 and 0.5 <= across - lane * 1.5 < 1.0 and u < 0.6:
        return hexc(BARK[base + 1])
    return hexc(BARK[base])


def _around(p, cx: float, cy: float, r: float, axis: str) -> float:
    """Length round a trunk (axis z) or an upright limb (axis y)."""
    x, y, z = p
    return r * (math.atan2(y - cy, abs(x) - cx) if axis == "z" else math.atan2(z - cy, x - cx)) + 40


def _moss(p, salt: int, flowers: bool = False):
    """Soft moss cushions; ``flowers``: a few daisies and glowing spores on top."""
    x, y, z = p
    if flowers and y > 26:
        cx, cz = math.floor(x / 4), math.floor(z / 4)
        if hash01(cx, cz, salt) > 0.62:
            tx, tz = math.floor((x - cx * 4) * 2) - 3, math.floor((z - cz * 4) * 2) - 3
            if (tx, tz) == (0, 0):
                return hexc(DAISY[1])
            if abs(tx) + abs(tz) == 1:
                return hexc(DAISY[0])
        elif hash01(cz, cx, salt + 5) > 0.8 and math.floor(x * 2) % 8 == 3 and math.floor(z * 2) % 8 == 5:
            return hexc(SPORE), True
    d, _ = cell_spots((x, y, z), 2.6, salt=salt)
    return hexc(MOSS[3] if d < 0.22 else MOSS[2] if d < 0.62 else MOSS[1])


def _leaf(p, bloom: bool):
    """Overlapping leaves in greens; pink blossoms with a yellow heart on the azalea clumps."""
    if bloom:
        d, cid = cell_spots(p, 2.2, salt=9)
        if cid % 5 < 3 and d < 0.62:
            return hexc(BLOOM[2] if d < 0.2 else BLOOM[1] if d < 0.45 else BLOOM[0])
    d, cid = cell_spots(p, 1.5, salt=5)
    return hexc(LEAF[1 + cid % 3] if d < 0.55 else LEAF[0 if d > 0.8 else 1])


def _antler(p):
    """Weathered pale wood, darker at the burr and lighter towards the tips."""
    x, y, z = p
    i = 1 + (y > 44) + (y > 52 or (z < -17.5 and y > 45))
    if hash01(math.floor(y / 2.5), math.floor((x + z) / 1.0), 4) < 0.18:
        i -= 1
    return hexc(ANTLER[i])


EYE_GRID = [".gGG.", "gGWWG", "gGGWG", ".ggG."]    # rows top -> bottom, columns front -> back


def _head(p, n):
    x, y, z = p
    r, c = math.floor((39.5 - y) * 2), math.floor((z + 18.5) * 2)
    if abs(x) > 2.4 and abs(n[1]) < 0.5:                    # glowing eye, flat on the side of the skull
        if 0 <= r < 4 and 0 <= c < 5 and EYE_GRID[r][c] != ".":
            return hexc(EYE[EYE_GRID[r][c]]), True
        if -1 <= r < 5 and -1 <= c < 6 and not (r in (-1, 4) and c in (-1, 5)):
            return hexc(BARK[0])                            # dark socket round the glow
    if z < -27.4 and y > 36.1 and abs(x) < 1.6:             # nose
        return hexc(NOSE_HI if y > 37.4 and 0 < x < 1 and z < -28 else NOSE)
    if z < -28.4 and abs(x) < 0.26:
        return hexc(PALE[0])
    muzzle = -24.6 + 0.9 * (37 - y) * 0.5 + 0.8 * (hash01(math.floor(y), 3, 1) - 0.5)
    if z < muzzle:                                          # bare pale wood round the mouth
        return hexc(PALE[2] if z < muzzle - 1.4 else PALE[1])
    if y > 38 and abs(x) < 1 and z < -17.5:
        return hexc(BARK[4] if z > -24 else PALE[0])        # light blaze down the bridge of the nose
    if z > -16.5 and y > 40.4 + 0.5 * hash01(math.floor(x), math.floor(z), 2):
        return _moss(p, 23)                                 # moss cap between the antlers
    return _bark(_around(p, 0, 37.5, 4, "z"), z, 51, 3)


# glowing crack up the breast: height above the heart -> texel column from the centre
CRACK = {30.0: 2, 29.5: 2, 29.0: 1, 28.5: 1, 28.0: 0, 27.5: 0, 27.0: 0, 26.5: -1, 26.0: -1, 25.5: -1, 25.0: 0, 21.0: 0, 20.5: 1, 20.0: 1, 19.5: 0}


def _paint(bone: str, p, n):
    x, y, z = p
    if bone == "moss_mantle":
        if n[1] < -0.5 or (abs(n[2]) > 0.5 and y < 24):
            return None
        edge = _moss_edge(z)
        if y < edge:
            return None
        return hexc(MOSS[0]) if y < edge + 0.7 else _moss(p, 71, n[1] > 0.5)
    if bone in ("beard", "tail"):
        return _moss(p, 81)
    if bone == "heart":
        return hexc(SAP[2] if abs(x) < 1 and 22.5 < y < 24 else SAP[1] if abs(x) < 1.5 and 21.5 < y < 24.5 else SAP[0]), True
    if bone.startswith("leaf_"):
        return _leaf((abs(x), y, z), abs(x) > 13)
    if bone.startswith("antler_"):
        return _antler((abs(x), y, z))
    if bone == "body":
        return _bark(_around(p, 0, 22, 6.5, "z"), z, 11)
    if bone == "neck":
        if z < -17.2 and abs(x) < 2.5:
            c = CRACK.get(math.floor(y * 2) / 2)
            if c is not None and math.floor(x * 2) == c:
                return hexc(SAP[1]), True
            if (c is not None and abs(math.floor(x * 2) - c) == 1) or (abs(x) / 2.3) ** 2 + ((y - 23) / 2.8) ** 2 < 1:
                return hexc(BARK[0])
        if z > -9.4 + 0.5 * hash01(math.floor(y), 5, 5) and y > 24:      # mane
            return _moss(p, 83)
        return _bark(_around(p, 0, -14, 4.5, "y"), y, 31)
    if bone == "head":
        return _head(p, n)
    if bone == "jaw":
        if n[1] > 0.5:
            return hexc(MOUTH)
        return hexc(PALE[1]) if z < -23.5 else _bark(x + 20, z, 53, 3)
    if bone.startswith("ear_"):
        return hexc(EAR_IN) if n[2] < -0.5 and 38 < y < 40 and 4.5 < abs(x) < 8 else hexc(BARK[2])
    # legs: bark, a moss tuft over the cloven hoof
    cz = -11.7 if "front" in bone else 10.3
    if y < 2 and n[1] < 0.5 and y < 1.5 + 0.5 * (hash01(math.floor(x * 1.0), math.floor(z), 8) > 0.5):
        if z < cz and abs(abs(x) - 3.5) < 0.26:
            return hexc(HOOF[0])
        return hexc(HOOF[2] if y > 1 else HOOF[1])
    if y < 3.2 + 1.2 * hash01(math.floor(_around((abs(x), y, z), 3.5, cz, 2, "y")), 6, 6):
        return _moss(p, 91)
    if y > 4:
        a = _around((abs(x), y, z), 3.5, cz, 2.8, "y")
        return _bark(a, y, 41 if "front" in bone else 45)
    return hexc(BARK[1])


# ---------------------------------------------------------------- animation
# Animation polish 29.11.2026: every hoof that carries weight is solved with forward kinematics
# (mobs/_fk_gait.py, GeckoLib maths) so it stays planted: the rigid one-cube legs rotate about the
# shoulder/hip and slide a little along their socket (the top hides inside the body) to keep the
# hoof on the ground. Clip timings follow LivingBossEntity: attack at the hit (doHurtTarget),
# root_wave stomp at 32 ticks, rupture slam at 38 ticks, root_cage stomp at 26 ticks, the roar /
# pulse sounds at the trigger, death 20 ticks (vanilla removal).
HOOVES = {"leg_front_left": (3.5, 0, -11.5), "leg_back_left": (3.5, 0, 10.5),
        "leg_front_right": (-3.5, 0, -11.5), "leg_back_right": (-3.5, 0, 10.5)}
FORE = ("leg_front_left", "leg_front_right")
HIND = ("leg_back_left", "leg_back_right")
_RIG = None


def _rig():
    global _RIG
    if _RIG is None:
        _RIG = Rig(bones())
    return _RIG


def _hold_hip(pitch: float, lift: float = 0.0, dz: float = 0.0) -> list[float]:
    """Body position that keeps the hip sockets in place while the body pitches (rearing pivots
    over the hind legs, not over the middle of the trunk)."""
    a = math.radians(pitch)
    y, z = 18 - 22, 10.5        # hip socket relative to the body pivot (0, 22, 0)
    # GeckoLib: positive X tips the -Z end down, so the +Z end (the hip) rises by z*sin(a)
    ry, rz = y * math.cos(a) + z * math.sin(a), -y * math.sin(a) + z * math.cos(a)
    return [0, round(y - ry + lift, 3), round(z - rz + dz, 3)]


def _sway(out: dict, period: float, steps: int, amp: float = 1.0) -> None:
    """The antler leaves and the ears stir, the tail flicks (secondary motion, phase-delayed)."""
    for s, sg in (("left", 1), ("right", -1)):
        out[f"leaf_{s}"] = {"rotation": cycle(period, steps, lambda ph, sg=sg: [3 * amp * wave(ph, 0.3), 0, sg * 3 * amp * wave(ph, 0.1)])}
        out[f"ear_{s}"] = {"rotation": cycle(period, steps, lambda ph, sg=sg: [0, sg * 6 * amp * wave(ph, 0.2), sg * -4 * amp * wave(ph, 0.45)])}
    out["tail"] = {"rotation": cycle(period, steps, lambda ph: [4 * amp * wave(ph, 0.1), 8 * amp * wave(ph, 0.25), 0])}


def _whip(out: dict, t_hit: float, amp: float, length: float) -> None:
    """Leaves, ears and tail whip after an impact at t_hit and settle in a damped wobble."""
    for s, sg in (("left", 1), ("right", -1)):
        pts = {0: [0, 0, 0], t_hit: [0, 0, 0]}
        ear = {0: [0, 0, 0], t_hit: [0, 0, 0]}
        for k in range(1, 5):
            t = t_hit + 0.08 * k + 0.03
            if t < length - 0.05:
                d = amp * (0.55 ** (k - 1)) * (-1) ** k
                pts[t] = [-d * 10, 0, sg * d * 6]
                ear[t] = [0, sg * d * 14, -sg * d * 10]
        pts[length] = [0, 0, 0]
        ear[length] = [0, 0, 0]
        out[f"leaf_{s}"] = {"rotation": eased(pts, 1)}
        out[f"ear_{s}"] = {"rotation": eased(ear, 1)}
    tl = {0: [0, 0, 0], t_hit: [0, 0, 0], t_hit + 0.1: [-14 * amp, 0, 0], t_hit + 0.26: [6 * amp, 6, 0],
          t_hit + 0.42: [-2 * amp, -3, 0], length: [0, 0, 0]}
    out["tail"] = {"rotation": eased({t: v for t, v in tl.items() if t <= length}, 1)}


def _walk_targets(period, duty, stride, lift, phases):
    def target(leg, t):
        ph = (t / period - phases[leg]) % 1.0
        if ph < duty:                                   # stance: the hoof sweeps back on the ground
            return -stride / 2 + stride * ph / duty, 0.0
        u = (ph - duty) / (1 - duty)                   # swing: lift, reach forward, set down
        return stride / 2 - stride * smooth(u), lift[leg] * math.sin(math.pi * u) ** 0.8
    return target


def clips() -> dict:
    rig = _rig()

    # ---- idle (8 s): breathing, a slow weight shift from side to side (hooves planted), the head
    # looks around, ears flick, the tail swishes, the heart glows
    ip = 8.0
    idle = {"body": {"scale": cycle(4.0, 8, lambda ph: [1 + 0.012 * wave(ph), 1, 1 + 0.004 * wave(ph)]),
                     "rotation": cycle(ip, 8, lambda ph: [0.6 * wave(2 * ph, 0.25), 0, 1.4 * wave(ph)]),
                     "position": cycle(ip, 8, lambda ph: [0.5 * wave(ph), 0.15 * wave(2 * ph), 0])},
            "moss_mantle": {"scale": cycle(4.0, 8, lambda ph: [1, 1 + 0.03 * wave(ph, 0.05), 1])},
            "neck": {"rotation": cycle(ip, 12, lambda ph: [2 * wave(ph, 0.1), 6 * wave(ph), 0])},
            "head": {"rotation": cycle(ip, 12, lambda ph: [3 * wave(2 * ph), 5 * wave(ph, 0.2), 2 * wave(ph, 0.4)])},
            "jaw": {"rotation": cycle(4.0, 8, lambda ph: [1.5 + 1.5 * wave(2 * ph, 0.1), 0, 0])},
            "heart": {"scale": cycle(2.0, 8, lambda ph: [1 + 0.15 * max(0.0, wave(ph)), 1 + 0.1 * max(0.0, wave(ph)), 1])}}
    _sway(idle, 4.0, 8)
    for s, sg, t0 in (("left", 1, 2.6), ("right", -1, 6.1)):        # quick ear flicks
        idle[f"ear_{s}"] = {"rotation": kf({0: [0, 0, 0], t0: [0, 0, 0], t0 + 0.08: [0, sg * 4, sg * -26],
                                           t0 + 0.2: [0, sg * -3, sg * 8], t0 + 0.34: [0, 0, 0], ip: [0, 0, 0]})}
    idle["tail"] = {"rotation": kf({0: [0, 0, 0], 3.9: [0, 0, 0], 4.05: [-6, 14, 0], 4.25: [-4, -12, 0],
                                    4.45: [-2, 8, 0], 4.7: [0, -3, 0], 5.0: [0, 0, 0], ip: [0, 0, 0]})}
    plant_rigid(rig, idle, HOOVES, times=[i * ip / 16 for i in range(17)])

    # ---- walk: the four-beat walk of a horse or elk (left hind, left fore, right hind, right fore),
    # 65 % stance, hooves planted (stride matches 18 model px/s, the reference ground speed of
    # umrLocomotionSpeed at render scale 2), fore hooves lifted higher than the hind ones; the
    # trunk rolls onto the supporting side, the neck nods as each fore hoof lands
    wp, duty, stride = 1.2, 0.65, 14.0
    phases = {"leg_back_left": 0.0, "leg_front_left": 0.25, "leg_back_right": 0.5, "leg_front_right": 0.75}
    lift = {"leg_front_left": 3.6, "leg_front_right": 3.6, "leg_back_left": 2.6, "leg_back_right": 2.6}
    walk = {"body": {"position": cycle(wp, 24, lambda ph: [0.25 * wave(ph, 0.125), -0.6 + 0.35 * wave(2 * ph, 0.05), 0]),
                     "rotation": cycle(wp, 24, lambda ph: [0.8 * wave(2 * ph, 0.3), 1.2 * wave(ph, 0.1), 1.3 * wave(ph, 0.125)])},
            "neck": {"rotation": cycle(wp, 24, lambda ph: [3.5 * wave(2 * ph, 0.12), 2.5 * wave(ph, 0.2), 0])},
            "head": {"rotation": cycle(wp, 24, lambda ph: [-2.5 * wave(2 * ph, 0.2), -1.2 * wave(ph, 0.3), 0])},
            "jaw": {"rotation": cycle(wp, 12, lambda ph: [1.5 + 1.0 * wave(2 * ph, 0.35), 0, 0])},
            "moss_mantle": {"rotation": cycle(wp, 12, lambda ph: [0.6 * wave(2 * ph, 0.4), 0, -0.8 * wave(ph, 0.3)])}}
    _sway(walk, wp, 12, amp=1.2)
    walk["tail"] = {"rotation": cycle(wp, 12, lambda ph: [3 * wave(2 * ph, 0.35), 9 * wave(ph, 0.35), 0])}
    plant_rigid(rig, walk, HOOVES, times=[i * wp / 24 for i in range(25)],
                targets=_walk_targets(wp, duty, stride, lift, phases))

    # ---- attack (0.8 s, triggered as the hit lands): antlers already lowered by 0.06 s, the thrust
    # connects at 0.13 s with a short lunge (hooves stay planted), then the stag tosses its antlers
    # up and back (follow-through), the leaves and ears whip after it, settle
    attack = {"neck": {"rotation": eased({0: [0, 0, 0], 0.06: [18, -3, 0], 0.13: [34, -4, 0], 0.3: [-14, 6, 0],
                                          0.46: [-6, 2, 0], 0.8: [0, 0, 0]})},
              "head": {"rotation": eased({0: [0, 0, 0], 0.06: [16, 0, 3], 0.13: [30, 0, 4], 0.3: [-20, 0, -6],
                                          0.5: [-5, 0, -1], 0.8: [0, 0, 0]})},
              "jaw": {"rotation": eased({0: [0, 0, 0], 0.13: [4, 0, 0], 0.3: [16, 0, 0], 0.5: [4, 0, 0], 0.8: [0, 0, 0]})},
              "body": {"position": eased({0: [0, 0, 0], 0.06: [0, -0.6, -1.0], 0.13: [0, -0.9, -3.0], 0.3: [0, 0.3, -1.5],
                                          0.5: [0, 0, -0.3], 0.8: [0, 0, 0]}),
                       "rotation": eased({0: [0, 0, 0], 0.06: [3, 0, 0], 0.13: [5, 0, 0], 0.3: [-3, 0, 0], 0.5: [-0.5, 0, 0], 0.8: [0, 0, 0]})}}
    _whip(attack, 0.13, 1.2, 0.8)
    plant_rigid(rig, attack, HOOVES)

    # ---- root_wave (2.2 s; LivingBossEntity: bellow at the start, roots erupt 32 ticks later):
    # weight back (anticipation), rears up on the hind legs bellowing, forelegs paw the air in
    # turn, then crashes both fore hooves down at 1.6 s (the stomp), head whips down, settle
    rw = 2.2
    pitch = {0: 0, 0.25: 3, 0.85: -24, 1.15: -26, 1.36: -25, 1.5: -10, 1.6: 4, 1.72: 1.5, 1.9: -0.5, rw: 0}
    stomp = {"body": {"rotation": eased({t: [p, 0, 0] for t, p in pitch.items()}),
                      "position": eased({t: _hold_hip(p, lift=(-0.8 if t == 1.6 else -0.5 if t == 0.25 else 0.0))
                                         for t, p in pitch.items()})},
             "neck": {"rotation": eased({0: [0, 0, 0], 0.25: [10, 0, 0], 0.85: [-12, 0, 0], 1.15: [-14, 3, 0], 1.36: [-12, -3, 0],
                                         1.5: [-4, 0, 0], 1.62: [16, 0, 0], 1.8: [6, 0, 0], rw: [0, 0, 0]})},
             "head": {"rotation": eased({0: [0, 0, 0], 0.25: [6, 0, 0], 0.85: [-10, 0, 0], 1.36: [-8, 0, 0],
                                         1.5: [0, 0, 0], 1.64: [12, 0, 0], 1.84: [3, 0, 0], rw: [0, 0, 0]})},
             "jaw": {"rotation": eased({0: [0, 0, 0], 0.25: [3, 0, 0], 0.85: [20, 0, 0], 1.36: [22, 0, 0], 1.55: [8, 0, 0],
                                        1.64: [14, 0, 0], 1.9: [2, 0, 0], rw: [0, 0, 0]})}}
    for s, lead in (("left", 0.0), ("right", 0.1)):
        stomp[f"leg_front_{s}"] = {"rotation": eased({0: [0, 0, 0], 0.25: [0, 0, 0], 0.55: [-24, 0, 0],
                                                      0.85: [-46, 0, 0], 1.0 + lead: [-60, 0, 0], 1.2 + lead: [-38, 0, 0],
                                                      1.36: [-52, 0, 0], 1.5: [-14, 0, 0]}),
                                   "position": eased({0: [0, 0, 0], 0.25: [0, 0, 0], 0.85: [0, 2.5, 0], 1.36: [0, 2.5, 0], 1.5: [0, 0.5, 0]})}
    _whip(stomp, 1.6, 1.6, rw)
    plant_rigid(rig, stomp, {k: HOOVES[k] for k in HIND})
    plant_rigid(rig, stomp, {k: HOOVES[k] for k in FORE}, times=[0, 0.12, 0.25] + [1.6, 1.66, 1.72, 1.8, 1.9, 2.05, rw])
    lift_clear(rig, stomp, FORE, rw)

    # ---- rupture (2.4 s; the crack at the target sounds at the trigger, the slam lands at 38 ticks):
    # the weight drops onto the forelegs as the ground cracks, then the stag rears up higher and
    # longer than in the root wave, paws, and slams down at 1.9 s
    ru = 2.4
    pitch = {0: 0, 0.08: 4, 0.3: 2, 1.05: -34, 1.35: -37, 1.62: -35, 1.8: -12, 1.9: 5, 2.02: 2, 2.18: -0.5, ru: 0}
    rupture = {"body": {"rotation": eased({t: [p, 0, 0] for t, p in pitch.items()}),
                        "position": eased({t: _hold_hip(p, lift=(-1.2 if t in (0.08, 1.9) else 0.0)) for t, p in pitch.items()})},
               "neck": {"rotation": eased({0: [0, 0, 0], 0.08: [14, 0, 0], 0.3: [8, 0, 0], 1.05: [12, 0, 0], 1.35: [6, 4, 0],
                                           1.62: [8, -4, 0], 1.8: [0, 0, 0], 1.92: [18, 0, 0], 2.1: [6, 0, 0], ru: [0, 0, 0]})},
               "head": {"rotation": eased({0: [0, 0, 0], 0.08: [8, 0, 0], 1.05: [4, 0, 0], 1.35: [-12, 0, 0], 1.62: [-10, 0, 0],
                                           1.8: [-2, 0, 0], 1.94: [10, 0, 0], 2.15: [2, 0, 0], ru: [0, 0, 0]})},
               "jaw": {"rotation": eased({0: [0, 0, 0], 0.08: [8, 0, 0], 0.3: [2, 0, 0], 1.05: [14, 0, 0], 1.35: [24, 0, 0],
                                          1.7: [10, 0, 0], 1.94: [16, 0, 0], 2.2: [2, 0, 0], ru: [0, 0, 0]})}}
    for s, lead in (("left", 0.0), ("right", 0.1)):
        rupture[f"leg_front_{s}"] = {"rotation": eased({0: [0, 0, 0], 0.3: [0, 0, 0], 0.7: [-30, 0, 0], 1.05: [-50, 0, 0],
                                                        1.2 + lead: [-66, 0, 0], 1.42 + lead: [-44, 0, 0], 1.62: [-58, 0, 0], 1.8: [-16, 0, 0]}),
                                     "position": eased({0: [0, 0, 0], 0.3: [0, 0, 0], 1.05: [0, 2.8, 0], 1.62: [0, 2.8, 0], 1.8: [0, 0.6, 0]})}
    _whip(rupture, 1.9, 1.8, ru)
    plant_rigid(rig, rupture, {k: HOOVES[k] for k in HIND})
    plant_rigid(rig, rupture, {k: HOOVES[k] for k in FORE}, times=[0, 0.08, 0.18, 0.3] + [1.9, 1.96, 2.02, 2.1, 2.18, 2.3, ru])
    lift_clear(rig, rupture, FORE, ru)

    # ---- root_cage (1.8 s; stomp at the trigger and again when the cage closes at 26 ticks): the
    # weight drops with the first crack, the antlers sweep low over the ground towards the target
    # and rise (pulling the roots up), the left fore hoof lifts and stamps at 1.3 s with a head toss
    rc = 1.8
    root_cage = {"body": {"rotation": eased({0: [0, 0, 0], 0.08: [3, 0, 0], 0.5: [5, 0, -1.5], 0.95: [-4, 0, 1.5],
                                             1.18: [-6, 0, 2.5], 1.3: [3, 0, -1], 1.45: [1, 0, 0], rc: [0, 0, 0]}),
                          "position": eased({0: [0, 0, 0], 0.08: [0, -0.9, -0.4], 0.5: [0, -0.8, -1.2], 0.95: [0, 0.4, 0.4],
                                             1.18: [0, 0.8, 0.6], 1.3: [0, -0.9, -0.4], 1.45: [0, -0.2, 0], rc: [0, 0, 0]})},
                 "neck": {"rotation": eased({0: [0, 0, 0], 0.08: [12, 0, 0], 0.5: [30, -10, 0], 0.95: [-12, 8, 0],
                                             1.18: [-18, 4, 0], 1.32: [16, 0, 0], 1.5: [4, 0, 0], rc: [0, 0, 0]})},
                 "head": {"rotation": eased({0: [0, 0, 0], 0.08: [8, 0, 0], 0.5: [24, 0, -6], 0.95: [-14, 0, 5],
                                             1.18: [-20, 0, 2], 1.34: [12, 0, 0], 1.55: [2, 0, 0], rc: [0, 0, 0]})},
                 "jaw": {"rotation": eased({0: [0, 0, 0], 0.5: [4, 0, 0], 0.95: [20, 0, 0], 1.18: [26, 0, 0],
                                            1.34: [10, 0, 0], 1.6: [2, 0, 0], rc: [0, 0, 0]})},
                 "leg_front_left": {"rotation": eased({0: [0, 0, 0], 0.95: [0, 0, 0], 1.18: [-38, 0, 0], 1.3: [0, 0, 0]}),
                                    "position": eased({0: [0, 0, 0], 0.95: [0, 0, 0], 1.18: [0, 2.6, 0], 1.3: [0, 0, 0]})}}
    _whip(root_cage, 1.3, 1.4, rc)
    plant_rigid(rig, root_cage, {k: v for k, v in HOOVES.items() if k != "leg_front_left"})
    plant_rigid(rig, root_cage, {"leg_front_left": HOOVES["leg_front_left"]}, times=[0, 0.08, 0.3, 0.5, 0.7, 0.95, 1.3, 1.38, 1.45, 1.6, rc])
    lift_clear(rig, root_cage, ("leg_front_left",), rc)

    # ---- roar (2.0 s; LIVING_BOSS_ROAR / _HURT start at the trigger): a short dip, then the head is
    # thrown up and back, muzzle to the sky, jaw wide, ears back; the bellow shakes the antlers
    ro = 2.0
    roar = {"neck": {"rotation": eased({0: [0, 0, 0], 0.15: [7, 0, 0], 0.42: [-26, 0, 0], 0.7: [-28, 3, 0], 1.0: [-28, -3, 0],
                                        1.3: [-27, 2, 0], 1.55: [-20, 0, 0], ro: [0, 0, 0]})},
            "head": {"rotation": eased({0: [0, 0, 0], 0.15: [7, 0, 0], 0.45: [-30, 0, 0], 0.7: [-32, 0, 3], 1.0: [-32, 0, -3],
                                        1.3: [-31, 0, 2], 1.6: [-18, 0, 0], ro: [0, 0, 0]})},
            "jaw": {"rotation": eased({0: [0, 0, 0], 0.15: [2, 0, 0], 0.45: [30, 0, 0], 1.3: [32, 0, 0], 1.6: [10, 0, 0], ro: [0, 0, 0]})},
            "body": {"rotation": eased({0: [0, 0, 0], 0.15: [2.5, 0, 0], 0.45: [-4, 0, 0], 1.3: [-4, 0, 0], 1.7: [-0.5, 0, 0], ro: [0, 0, 0]}),
                     "position": eased({0: [0, 0, 0], 0.15: [0, -0.8, 0], 0.45: [0, 0.5, 0.4], 1.3: [0, 0.5, 0.4], 1.7: [0, 0.1, 0], ro: [0, 0, 0]})},
            "moss_mantle": {"scale": eased({0: [1, 1, 1], 0.45: [1.02, 1.06, 1.02], 1.3: [1.02, 1.06, 1.02], ro: [1, 1, 1]})},
            "tail": {"rotation": eased({0: [0, 0, 0], 0.45: [-16, 0, 0], 1.3: [-14, 0, 0], ro: [0, 0, 0]})}}
    for s, sg in (("left", 1), ("right", -1)):
        roar[f"ear_{s}"] = {"rotation": eased({0: [0, 0, 0], 0.15: [0, sg * 10, 0], 0.45: [0, sg * 35, 10 * sg], 1.3: [0, sg * 35, 10 * sg], ro: [0, 0, 0]})}
        tr = {0: [0, 0, 0], 0.45: [8, 0, 0]}
        for k, t in enumerate((0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.15, 1.25, 1.35)):
            tr[t] = [(-1) ** (k + 1) * (8 - 0.6 * k), 0, sg * (-1) ** k * 2]
        tr[ro] = [0, 0, 0]
        roar[f"leaf_{s}"] = {"rotation": kf(tr)}
    plant_rigid(rig, roar, HOOVES)

    # ---- pulse (0.9 s; LIVING_BOSS_PULSE or the root-pulse stomp at the trigger): the weight
    # drops onto the hooves, the heart flares at 0.1 s, the chest swells and the moss lifts, the head
    # rises with the wave of life, the leaves shiver
    pu = 0.9
    pulse = {"body": {"scale": eased({0: [1, 1, 1], 0.1: [1.04, 1, 1.03], 0.4: [0.995, 1, 1], pu: [1, 1, 1]}),
                      "position": eased({0: [0, 0, 0], 0.06: [0, -0.8, 0], 0.2: [0, 0.3, 0], 0.45: [0, 0, 0], pu: [0, 0, 0]})},
             "heart": {"scale": eased({0: [1, 1, 1], 0.1: [1.7, 1.5, 1.4], 0.3: [1.15, 1.1, 1.05], 0.5: [1.3, 1.2, 1.1], pu: [1, 1, 1]})},
             "moss_mantle": {"scale": eased({0: [1, 1, 1], 0.12: [1.03, 1.08, 1.03], 0.5: [1, 1.01, 1], pu: [1, 1, 1]})},
             "neck": {"rotation": eased({0: [0, 0, 0], 0.06: [4, 0, 0], 0.25: [-8, 0, 0], 0.6: [-2, 0, 0], pu: [0, 0, 0]})},
             "head": {"rotation": eased({0: [0, 0, 0], 0.06: [3, 0, 0], 0.28: [-8, 0, 0], 0.65: [-1, 0, 0], pu: [0, 0, 0]})}}
    _whip(pulse, 0.08, 0.9, pu)
    plant_rigid(rig, pulse, HOOVES)

    # ---- charge_intro (1.2 s; the charge lane is marked meanwhile): the stag lowers its antlers, leans
    # back over the hind legs and scrapes the ground twice with the left fore hoof
    ci = 1.2
    low_neck, low_head = [30, 0, 0], [26, 0, 0]
    charge_intro = {
        "neck": {"rotation": eased({0: [0, 0, 0], 0.3: [-8, 0, 0], 0.6: low_neck, 0.95: [34, 0, 0], ci: low_neck})},
        "head": {"rotation": eased({0: [0, 0, 0], 0.3: [-6, 0, 0], 0.6: low_head, ci: low_head})},
        "jaw": {"rotation": eased({0: [0, 0, 0], 0.3: [16, 0, 0], 0.6: [6, 0, 0], ci: [6, 0, 0]})},
        "body": {"rotation": eased({0: [0, 0, 0], 0.6: [3, 0, 0], 0.95: [4, 0, 0], ci: [4, 0, 0]}),
                 "position": eased({0: [0, 0, 0], 0.6: [0, -0.8, 1.6], 0.95: [0, -1.0, 2.2], ci: [0, -0.6, 0]})},
        "tail": {"rotation": eased({0: [0, 0, 0], 0.5: [-12, 8, 0], 0.8: [-12, -8, 0], ci: [-10, 0, 0]})},
        "leg_front_left": {"rotation": eased({0: [0, 0, 0], 0.3: [0, 0, 0], 0.42: [-26, 0, 0], 0.56: [22, 0, 0], 0.7: [-26, 0, 0],
                                              0.84: [22, 0, 0], 0.98: [0, 0, 0], ci: [0, 0, 0]}),
                           "position": eased({0: [0, 0, 0], 0.3: [0, 0, 0], 0.42: [0, 1.8, 0], 0.56: [0, 0.4, 0], 0.7: [0, 1.8, 0],
                                              0.84: [0, 0.4, 0], 0.98: [0, 0, 0], ci: [0, 0, 0]})}}
    for s, sg in (("left", 1), ("right", -1)):
        charge_intro[f"ear_{s}"] = {"rotation": eased({0: [0, 0, 0], 0.4: [0, sg * 35, sg * 10], ci: [0, sg * 35, sg * 10]})}
    plant_rigid(rig, charge_intro, {k: v for k, v in HOOVES.items() if k != "leg_front_left"})
    lift_clear(rig, charge_intro, ("leg_front_left",), ci)

    # ---- charge (0.4 s loop): a heavy gallop with the antlers down; the fore and hind legs work in
    # pairs, the trunk rocks between them
    cg = 0.4
    charge = {
        "neck": {"rotation": cycle(cg, 8, lambda ph: [low_neck[0] + 4 * wave(ph, 0.1), 0, 0])},
        "head": {"rotation": cycle(cg, 8, lambda ph: [low_head[0] - 4 * wave(ph, 0.2), 0, 0])},
        "jaw": {"rotation": cycle(cg, 8, lambda ph: [6, 0, 0])},
        "body": {"rotation": cycle(cg, 8, lambda ph: [4 + 5 * wave(ph), 0, 0]),
                 "position": cycle(cg, 8, lambda ph: [0, 0.9 * wave(ph, 0.2), 0])},
        "tail": {"rotation": cycle(cg, 8, lambda ph: [-20 + 8 * wave(ph, 0.3), 0, 0])}}
    for name, lag in (("leg_front_left", 0.0), ("leg_front_right", 0.1), ("leg_back_left", 0.5), ("leg_back_right", 0.6)):
        charge[name] = {"rotation": cycle(cg, 8, lambda ph, lag=lag: [38 * wave(ph, lag), 0, 0]),
                        "position": cycle(cg, 8, lambda ph, lag=lag: [0, 1.4 + 1.4 * wave(ph, lag + 0.25), 0])}
    for s, sg in (("left", 1), ("right", -1)):
        charge[f"ear_{s}"] = {"rotation": cycle(cg, 8, lambda ph, sg=sg: [0, sg * 35, sg * (10 + 5 * wave(ph))])}
        charge[f"leaf_{s}"] = {"rotation": cycle(cg, 8, lambda ph, sg=sg: [10 + 8 * wave(ph, 0.15), 0, sg * 5 * wave(ph)])}
    lift_clear(rig, charge, FORE + HIND, cg)

    # ---- stagger (2.4 s; the charge hit a wall): the head is thrown back by the blow, the forelegs
    # give way and it stands dazed with the antlers hanging, swaying, before it shakes itself awake
    sg_ = 2.4
    stagger = {
        "neck": {"rotation": eased({0: [0, 0, 0], 0.12: [-24, 8, 0], 0.4: [30, 0, 0], 0.9: [34, 8, 0], 1.4: [34, -8, 0],
                                    1.8: [28, 0, 0], 2.0: [6, 14, 0], 2.12: [4, -12, 0], 2.24: [2, 6, 0], sg_: [0, 0, 0]})},
        "head": {"rotation": eased({0: [0, 0, 0], 0.12: [-20, 0, 8], 0.4: [14, 0, 0], 0.9: [18, 0, 8], 1.4: [18, 0, -8],
                                    1.8: [12, 0, 0], sg_: [0, 0, 0]})},
        "jaw": {"rotation": eased({0: [0, 0, 0], 0.12: [28, 0, 0], 0.4: [12, 0, 0], 1.4: [16, 0, 0], 1.9: [6, 0, 0], sg_: [0, 0, 0]})},
        "body": {"rotation": eased({0: [0, 0, 0], 0.12: [-6, 3, 0], 0.4: [7, 0, 0], 0.9: [6, 0, 2.5], 1.4: [6, 0, -2.5],
                                    1.9: [3, 0, 0], sg_: [0, 0, 0]}),
                 "position": eased({0: [0, 0, 0], 0.12: [0, 0.4, 2.2], 0.4: [0, -2.2, 0.8], 0.9: [0.4, -2.0, 0.6], 1.4: [-0.4, -2.0, 0.6],
                                    1.9: [0, -0.8, 0.2], sg_: [0, 0, 0]})},
        "tail": {"rotation": eased({0: [0, 0, 0], 0.12: [-18, 0, 0], 0.5: [10, 0, 0], 1.8: [8, 0, 0], sg_: [0, 0, 0]})}}
    _whip(stagger, 0.05, 1.8, sg_)
    stagger["tail"] = {"rotation": eased({0: [0, 0, 0], 0.12: [-18, 0, 0], 0.5: [10, 0, 0], 1.8: [8, 0, 0], sg_: [0, 0, 0]})}
    plant_rigid(rig, stagger, HOOVES)

    # ---- hurt (0.4 s): recoil away from the blow, jaw opens with the hurt bellow, back by 0.4 s
    hurt = {"body": {"rotation": eased({0: [0, 0, 0], 0.07: [-3, 4, -1.5], 0.2: [1.5, -2, 0.8], 0.4: [0, 0, 0]}),
                     "position": eased({0: [0, 0, 0], 0.07: [0, 0.4, 1.2], 0.2: [0, -0.2, -0.3], 0.4: [0, 0, 0]})},
            "neck": {"rotation": eased({0: [0, 0, 0], 0.07: [-10, -6, 0], 0.2: [3, 3, 0], 0.4: [0, 0, 0]})},
            "head": {"rotation": eased({0: [0, 0, 0], 0.09: [-6, 0, -4], 0.22: [3, 0, 2], 0.4: [0, 0, 0]})},
            "jaw": {"rotation": eased({0: [0, 0, 0], 0.07: [18, 0, 0], 0.25: [6, 0, 0], 0.4: [0, 0, 0]})}}
    _whip(hurt, 0.07, 0.8, 0.4)
    plant_rigid(rig, hurt, HOOVES)

    # ---- death (1.0 s, entity removed at 20 ticks; hold): a last bellow with the head up, the
    # forelegs buckle and the trunk drops forward, it rolls onto its side, hits the ground at 0.68 s,
    # bounces once and lies still with the head down and the legs limp
    d = {0: 0, 0.18: -6, 0.42: 40, 0.68: 92, 0.78: 86, 0.88: 90, 1.0: 90}
    death = {"root": {"rotation": eased({t: [0, 0, r] for t, r in d.items()}, 1),
                      "position": kf({0: [0, 0, 0], 1.0: [0, 0, 0]})},   # fitted to the ground by lift_root
             "body": {"rotation": eased({0: [0, 0, 0], 0.18: [8, 0, 0], 0.42: [6, 0, 0], 0.68: [2, 0, 0], 1.0: [2, 0, 0]})},
             # the neck turns the head and antlers up off the ground so the trunk lies on its flank
             "neck": {"rotation": eased({0: [0, 0, 0], 0.15: [-16, 0, 0], 0.42: [6, 12, -10], 0.7: [24, 26, -28], 0.8: [18, 24, -24], 1.0: [20, 25, -25]})},
             "head": {"rotation": eased({0: [0, 0, 0], 0.15: [-10, 0, 0], 0.7: [16, 0, 0], 1.0: [14, 0, 0]})},
             "jaw": {"rotation": eased({0: [0, 0, 0], 0.15: [26, 0, 0], 0.6: [14, 0, 0], 1.0: [10, 0, 0]})},
             "tail": {"rotation": eased({0: [0, 0, 0], 0.3: [-10, 0, 0], 0.75: [12, 0, 0], 1.0: [8, 0, 0]})}}
    for s, sg in (("left", 1), ("right", -1)):
        death[f"leg_front_{s}"] = {"rotation": eased({0: [0, 0, 0], 0.18: [22, 0, 0], 0.42: [8, 0, sg * 4], 0.75: [-14, 0, sg * 6], 1.0: [-16, 0, sg * 5]})}
        death[f"leg_back_{s}"] = {"rotation": eased({0: [0, 0, 0], 0.18: [-6, 0, 0], 0.42: [6, 0, sg * 3], 0.75: [16, 0, sg * 6], 1.0: [15, 0, sg * 5]})}
        death[f"ear_{s}"] = {"rotation": eased({0: [0, 0, 0], 0.15: [0, sg * 30, sg * 10], 1.0: [0, sg * 10, sg * 20]})}
    lift_root(rig, death, 1.0)
    death = {**clip(1.0, death), "loop": "hold_on_last_frame"}

    return close_ends({"idle": clip(ip, idle, loop=True), "walk": clip(wp, walk, loop=True), "attack": clip(0.8, attack),
            "root_wave": clip(rw, stomp), "rupture": clip(ru, rupture), "root_cage": clip(rc, root_cage),
            "roar": clip(ro, roar), "pulse": clip(pu, pulse),
            "charge_intro": clip(ci, charge_intro), "charge": clip(cg, charge, loop=True), "stagger": clip(sg_, stagger),
            "hurt": clip(0.4, hurt), "death": death})


SPEC = {
    "min_contrast": (85, "calm wood and moss with baked light; eyes, heart and spores glow"),
    "name": "Living Warden", "name_de": "Lebendiger Wächter", "faction": "Living", "boss": True,
    "summary": "Uralter Waldwächter in Gestalt eines riesigen Hirsches aus lebendem Eichenholz: Moos auf Schultern und Kruppe, ein gewaltiges verzweigtes Holzgeweih mit Laub und Azaleenblüten, leuchtende Augen und ein Saftherz im Riss der Brust. Wurzelwelle, Erdbruch, Wurzelkäfig und Herzpuls.",
    "abilities": ["Wurzelwelle (Aufbäumen und Stampfen)", "Erdbruch (Aufbäumen und Aufschlag)", "Wurzelkäfig (Röhren)",
                  "Herzpuls mit Wurzelring", "Geweihsturm (prallt er gegen eine Wand, taumelt er)", "Ruft Wurzelgeister und lebende Schwärme"],
    "sounds": [], "triggers": ["root_wave", "rupture", "root_cage", "roar", "pulse", "charge_intro", "charge", "stagger"],
    "density": 2, "post_geo": _post, "details": light(1.5, 1.0, skip=("heart",), folds=True, warm=0.2), "bones": bones, "clips": clips, "scale": 2.0, "bounds": (5, 4),
    "materials": [("*", surface_material(_paint))],
}
