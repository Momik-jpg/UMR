"""Living Warden (living_boss): a giant forest-guardian stag of living wood, moss and leafy antlers
(rebuilt body, legs, head and bark, 26.12.2026).

A majestic elk in the vanilla cuboid style (hitbox 3.70 x 2.95, rendered at 2x). Every part is a
rounded block (mobs/_soft.py), so the stag reads as one grown body instead of stacked crates:
- a deep chest, a tucked-up waist and a round rump under one back line;
- legs with a muscular shoulder / thigh, a forearm, a cannon and a cloven hoof;
- a neck that grows out of the shoulders, leaning forward 30 degrees, with a moss mane along its back;
- a deer face: round skull, a muzzle that narrows to a small dark nose, pale wood round the mouth,
  glowing green eyes that lie flat on the sides, ears sticking out sideways, a moss beard;
- the hero feature: two big symmetrical branching antlers (brow tine forward, middle tine, tall outer
  tine with side tines, tapered tips), crowned by leaves and flowering azalea;
- a moss mantle that hangs over the shoulders and a moss blanket on the rump, both with a ragged
  fringe, and a glowing sap heart in a crack of the chest.
Texture at 2 texels per model pixel: calm bark with a few long grain lines, clustered moss and leaves,
no per-texel noise. Faces -Z, model left = +X.
"""
from __future__ import annotations

import math

from mobs._fk_gait import Rig, close_ends, eased, lift_clear, lift_root, plant_rigid, smooth
from mobs._soft import pad_rects, soft, soft_shadow, tuft, tx
from surface import cell_spots, hash01, hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

# ---------------------------------------------------------------- palette (dark -> light)
BARK = ["#22150a", "#3e2a15", "#684c2c", "#87683f", "#b39260"]        # living oak bark
PALE = ["#a88658", "#c9a876", "#e6cb9c"]                              # bare wood round the mouth
MOSS = ["#263f13", "#467022", "#649736", "#93c954"]
LEAF = ["#2f5a1e", "#417a29", "#579a36", "#74b748"]
BLOOM = ["#c65fb0", "#ef9fdc", "#ffe3f6"]                             # flowering azalea
ANTLER = ["#7a6548", "#a89068", "#d2bd92", "#f0e4c4"]                 # weathered pale wood
HOOF = ["#231b15", "#3a2e25", "#544436"]
NOSE, NOSE_HI, MOUTH = "#1e1713", "#5a4a40", "#4a3420"
EAR_IN = "#c79a6c"
EYE = {"g": "#2fbf3a", "G": "#8dff6a", "W": "#f2ffe0"}                # full-bright (glowmask)
SAP = ["#3a9a2c", "#8ff05a", "#e2ffb4"]                               # full-bright (glowmask)
SPORE = "#b8ff7a"                                                     # full-bright (glowmask)

# rest pose of the neck chain (the clips are offsets from it)
NECK_REST, HEAD_REST, ANTLER_REST = 30, -20, -18


# ---------------------------------------------------------------- model
def bones() -> list[Bone]:
    core = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 22, 0), cubes=[*soft(-7, 14.5, -16, 14, 14.5, 15, r=3),      # deep chest
                                                *soft(-6, 17, -4, 12, 11, 12, r=2),           # tucked-up waist
                                                *soft(-6.5, 16, 2.5, 13, 12.5, 12, r=3)]),    # round rump
        # moss: a mantle over the withers and a blanket over the rump, both half a pixel off the bark
        Bone("moss_mantle", "body", (0, 29, -8), cubes=[*soft(-7.5, 21, -15, 15, 9, 12.5, r=2),
                                                        *soft(-7, 22, 2, 14, 7.5, 11, r=2)]),
        Bone("tail", "body", (0, 27, 14), rotation=(25, 0, 0), cubes=[*soft(-1.5, 22, 13, 3, 5, 2.5), box(-1, 20.5, 13.5, 2, 2, 1.5)]),
        # the neck slims from the shoulders to the head, a moss mane along its back
        Bone("neck", "body", (0, 24, -13), rotation=(NECK_REST, 0, 0),
             cubes=[*soft(-4.5, 19, -19, 9, 10, 11, r=2), *soft(-3.5, 24, -19.5, 7, 13, 10, r=2),
                    *soft(-2, 25, -11, 4, 12.5, 3.5)]),
        # the sap heart sits in a crack of the breast, where the neck grows out of the chest
        Bone("heart", "neck", (0, 23, -19.5), cubes=[box(-1.5, 21.5, -19.5, 3, 3, 1)]),
        Bone("head", "neck", (0, 35, -14), rotation=(HEAD_REST, 0, 0),
             cubes=[*soft(-4, 34, -19.5, 8, 7.5, 9, r=2),                                      # skull
                    *soft(-3, 34, -24, 6, 5.5, 7, r=1), *soft(-2.5, 34, -27, 5, 4.5, 5, r=1),
                    box(-2, 34.5, -29, 4, 3.5, 3)]),  # muzzle
        Bone("jaw", "head", (0, 34, -18), cubes=soft(-1.5, 32.5, -28, 3, 2, 10)),
        Bone("beard", "jaw", (0, 32, -22), cubes=[*soft(-1.5, 29.5, -25, 3, 3, 4), box(-1, 27.5, -24, 2, 2.5, 2)]),
    ]
    left = [
        Bone("ear_left", "head", (4, 39, -12.5), rotation=(0, 15, -15),
             cubes=[box(3.5, 37.5, -13, 4, 3, 1), box(7, 38, -13, 1.5, 2, 1)]),
        # burr, beam out, brow tine forward, middle tine, a tall main tine with a forward tine, a side
        # tine and a tip that curls outwards; every tine ends in a thinner tip
        Bone("antler_left", "head", (3.5, 41, -13.5), rotation=(ANTLER_REST, 0, 0), cubes=[
            *soft(1.5, 40.5, -15, 3.5, 3.5, 3), box(4.5, 42, -14.5, 8, 2, 2),
            box(2.5, 42.5, -19, 2, 2, 4.5), box(2.5, 44, -19.5, 2, 2, 1.5), box(3, 45.5, -19.5, 1, 1.5, 1),
            box(7.5, 43.5, -14.5, 2, 7, 2), box(8, 50, -14, 1, 2.5, 1),
            box(12, 42.5, -14.5, 2, 12, 2), box(12, 49.5, -18, 2, 2, 4), box(12.5, 50.5, -19, 1, 1.5, 1.5),
            box(13.5, 46.5, -14.5, 3, 2, 2), box(15.5, 47.5, -14, 1, 2, 1),
            box(12.5, 54, -14.5, 2.5, 2, 2), box(14, 55, -14, 1, 2.5, 1)]),
        Bone("leaf_left", "antler_left", (12, 45, -13), cubes=[*soft(8.5, 43.5, -15.5, 4.5, 3.5, 4.5),
                                                               *soft(14.5, 48.5, -15.5, 4, 2.5, 4)]),
        # rigid legs in four grown sections
        Bone("leg_front_left", "body", (3.5, 17, -11.5), cubes=[
            *soft(0.75, 12, -15, 6, 7, 7, r=2), *soft(1, 6.5, -14.25, 5, 7, 5.5), *soft(1.5, 2, -13.5, 4, 5.5, 4),
            box(1, 0, -14, 5, 2, 5), box(1.5, 1.5, -13.75, 4, 1.5, 4.5)]),
        Bone("leg_back_left", "body", (3.5, 18, 10.5), cubes=[
            *soft(0.75, 11.5, 5.5, 6, 9, 8.5, r=2), *soft(1, 7, 7.5, 5, 7, 6), *soft(1.5, 2, 8.5, 4, 6.5, 4.5),
            box(1, 0, 8, 5, 2, 5), box(1.5, 1.5, 8.25, 4, 1.5, 4.5)]),
    ]
    return core + left + mirror(left)


# ---------------------------------------------------------------- painting helpers
def _grain(across: float, along: float, salt: int) -> int:
    """Long grain lines: one dark line in most 5-texel lanes, broken into strokes of 6-12 texels with
    calm gaps between them; -1 on a line, 0 elsewhere."""
    a, b = tx(across), tx(along)
    lane = a // 5
    if a - lane * 5 != 1 + int(hash01(lane, salt, 1) * 3):
        return 0
    length = 12 + int(hash01(lane, salt, 2) * 6)
    b += int(hash01(lane, salt, 3) * length)
    return -1 if b % length < 5 + int(hash01(lane, b // length, salt) * 6) else 0


def _bark(p, n, bands, salt, upright=True, base=3):
    """Bark tone by height (darker towards the belly, tufted borders) plus the grain lines."""
    x, y, z = p
    if n[1] < -0.5:
        return hexc(BARK[1])
    if n[1] > 0.5:
        return hexc(BARK[min(4, base + 1) + _grain(x + 30, z, salt)])
    a = z if abs(n[0]) > 0.5 else x
    i = base - sum(y + 0.5 * tuft(a, salt) < b for b in bands)
    across, along = (a, y) if upright or abs(n[2]) > 0.5 else (y, z)
    return hexc(BARK[max(0, min(4, i + _grain(across + 30, along, salt + 1)))])


def _moss(p, n, bottom, salt, fringe=0):
    """Clustered moss, light on top; ``fringe``: the lower edge hangs in ragged locks this many
    texels long, the rest of the skirt stays open."""
    x, y, z = p
    if n[1] > 0.5:
        d, cid = cell_spots((x, 0.0, z), 3.2, salt=salt)
        if fringe and d < 0.13 and cid % 7 == 0:
            return hexc(SPORE), True             # a few glowing spores
        return hexc(MOSS[3] if d < 0.35 else MOSS[2])
    if n[1] < -0.5:
        return None if fringe else hexc(MOSS[0])
    a = z if abs(n[0]) > 0.5 else x
    if fringe:
        lane = tx(a) // 3
        end = bottom + 0.5 * int(hash01(lane, salt, 9) * fringe)
        if y < end:
            return None
        if y < end + 1:
            return hexc(MOSS[0])
    d, _ = cell_spots((a, y * 0.8, salt * 1.0), 2.6, salt=salt)
    return hexc(MOSS[2] if d < 0.4 else MOSS[1])


def _leaf(p, n, bloom):
    """Leaf clusters: 2 x 2 texel leaves in three greens; pink blossoms on the azalea clump."""
    x, y, z = p
    a, b = (x, z) if abs(n[1]) > 0.5 else (z, y) if abs(n[0]) > 0.5 else (x, y)
    ta, tb = tx(a), tx(b)
    h = hash01(ta // 2, tb // 2, 5)
    if bloom and h > 0.45:
        return hexc(BLOOM[2] if (ta + tb) % 4 == 0 else BLOOM[1] if h > 0.6 else BLOOM[0])
    i = 1 + int(h * 2.2) + (1 if n[1] > 0.5 else -1 if n[1] < -0.5 else 0)
    return hexc(LEAF[max(0, min(3, i))])


def _antler(p, n, y0):
    """Weathered pale wood, lighter towards the tips."""
    x, y, z = p
    i = 1 + (y > 47) + (1 if n[1] > 0.5 else -1 if n[1] < -0.5 else 0)
    a = z if abs(n[0]) > 0.5 else x
    if abs(n[1]) < 0.5 and (tx(a) + tx(y) // 5) % 5 == 0:
        i -= 1
    return hexc(ANTLER[max(0, min(3, i))])


EYE_GRID = [".gGG.", "gGWWG", "gGGWG", ".ggG."]    # rows top -> bottom, columns front -> back


def _head(p, n):
    x, y, z = p
    if abs(n[0]) > 0.5 and abs(x) > 3.9:                    # glowing eye, flat on the side of the skull
        r, c = tx(39.5 - y), tx(z + 18)
        if 0 <= r < 4 and 0 <= c < 5 and EYE_GRID[r][c] != ".":
            return hexc(EYE[EYE_GRID[r][c]]), True
        if -1 <= r < 5 and -1 <= c < 6:
            return hexc(BARK[1])                            # dark socket round the glow
    if z < -28.9 and n[2] < -0.5:                           # nose tip
        if y > 36.5 and abs(x) < 1.5 and not (y < 37 and abs(x) > 1):
            return hexc(NOSE_HI if y > 37.5 and 0 < x < 0.5 else NOSE)
        if y < 36.5 and abs(x) < 0.26:
            return hexc(PALE[0])
        return hexc(PALE[2] if y > 35.5 else PALE[1])
    if n[1] > 0.5 and z < -28 and abs(x) < 1.5:
        return hexc(NOSE)
    pale = -25.5 + 0.5 * tuft(y if abs(n[0]) > 0.5 else x, 61) - (1.5 if y > 38 else 0)
    if z < pale:                                            # bare pale wood round the mouth
        return hexc(PALE[0] if n[1] < -0.5 or y < 34.5 else PALE[2] if n[1] > 0.5 else PALE[1])
    if n[1] > 0.5 and abs(x) < 1 and z < -13:
        return hexc(BARK[4])                                # light blaze down the bridge of the nose
    return _bark(p, n, (36.5, 35.0), 51, upright=False)


# glowing crack down the breast, rows above and below the heart: (texel column from the centre)
CRACK = {28.0: 1, 27.5: 1, 27.0: 0, 26.5: 0, 26.0: -1, 25.5: -1, 24.5: 0, 24.0: 0, 21.0: 0, 20.5: 1}


def _paint(bone: str, p, n):
    x, y, z = p
    if bone == "moss_mantle":
        return _moss(p, n, 21 if z < -1 else 22, 71 if z < -1 else 77, fringe=13 if z < -1 else 11)
    if bone in ("beard", "tail"):
        return _moss(p, n, 0, 81)
    if bone == "heart":
        return hexc(SAP[0] if n[2] > -0.5 else SAP[2] if 22.5 <= y < 23.5 and abs(x) < 1 else SAP[1]), True
    if bone.startswith("leaf_"):
        return _leaf(p, n, bloom=abs(x) > 14)
    if bone.startswith("antler_"):
        return _antler(p, n, 41)
    if bone == "body":
        return _bark(p, n, (23.5, 19.5, 17.0), 11, upright=False)
    if bone == "neck":
        if n[2] < -0.5 and z < -17.9 and abs(x) < 2.5:
            c = CRACK.get(math.floor(y * 2) / 2)
            if c is not None and tx(x) == c:
                return hexc(SAP[1]), True
            if (c is not None and abs(tx(x) - c) == 1) or (21 <= y < 25 and abs(x) < 2):
                return hexc(BARK[0])
        if z > -9.6 and (abs(x) < 2.01 and y > 25):         # mane
            return _moss(p, n, 0, 83)
        return _bark(p, n, (27.0,), 31)
    if bone == "head":
        return _head(p, n)
    if bone == "jaw":
        if n[1] > 0.5:
            return hexc(MOUTH)
        return hexc(PALE[0] if z < -23 and n[1] > -0.5 else BARK[2])
    if bone.startswith("ear_"):
        if n[2] < -0.5 and 38 < y < 40 and 4 < abs(x) < 7.5:
            return hexc(EAR_IN)
        return hexc(BARK[2 if abs(x) > 7 else 3])
    # legs: bark, a moss tuft over the cloven hoof
    if y < 2:
        if n[2] < -0.5 and abs(abs(x) - 3.5) < 0.26:
            return hexc(HOOF[0])
        return hexc(HOOF[0] if n[1] < -0.5 else HOOF[2] if y > 1 else HOOF[1])
    if y < 3 + 0.5 * tuft(z if abs(n[0]) > 0.5 else x, 91):
        return hexc(MOSS[2] if n[1] > 0.5 else MOSS[1])
    return _bark(p, n, (13.0, 7.0), 41 if "front" in bone else 45)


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
    "name": "Living Warden", "name_de": "Lebendiger Wächter", "faction": "Living", "boss": True,
    "summary": "Uralter Waldwächter in Gestalt eines riesigen Hirsches aus lebendem Eichenholz: Moos auf Schultern und Kruppe, ein gewaltiges verzweigtes Holzgeweih mit Laub und Azaleenblüten, leuchtende Augen und ein Saftherz im Riss der Brust. Wurzelwelle, Erdbruch, Wurzelkäfig und Herzpuls.",
    "abilities": ["Wurzelwelle (Aufbäumen und Stampfen)", "Erdbruch (Aufbäumen und Aufschlag)", "Wurzelkäfig (Röhren)",
                  "Herzpuls mit Wurzelring", "Geweihsturm (prallt er gegen eine Wand, taumelt er)", "Ruft Wurzelgeister und lebende Schwärme"],
    "sounds": [], "triggers": ["root_wave", "rupture", "root_cage", "roar", "pulse", "charge_intro", "charge", "stagger"],
    "density": 2, "post_geo": pad_rects, "details": soft_shadow, "bones": bones, "clips": clips, "scale": 2.0, "bounds": (5, 4),
    "materials": [("*", surface_material(_paint))],
}
