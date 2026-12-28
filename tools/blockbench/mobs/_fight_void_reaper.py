"""Clips of the Void Reaper in the manner of the Wither (merged into its clips by build_mob.py; absolute poses).

It hovers on a plain sine, holds one clear pose before every attack and strikes; the cloth hangs still.

The controller blends for 5 ticks, so clip second s is tick 20 * s + 5 of VoidReaperEntity:
scythe_throw leaves the hand on 22, hangs from 34 to 40 and is caught on 52; rift spits its skulls on 12, 18 and 24;
eclipse casts on 20 to 130 every 22; awaken bursts open on 38.
"""
from __future__ import annotations

import math

from umr_mob import clip, kf

from mobs._ease import ease_clip_bones
from mobs._fk_gait import Rig, Sampler
from mobs._vanilla import DEATH_SECONDS, poses, sine, without
from mobs.void_reaper import HOLD, ORB_N, ORB_R, REST, bones as model

ZERO = [0, 0, 0]
AR, AL, FL, SC = (list(REST[b]) for b in ("arm_right", "arm_left", "forearm_left", "scythe"))
RAISED_ARM, RAISED = [-150, 0, -30], [91.1, -64.3, 55.1]        # snath upright beside the hood (siphon)
REACH = 208                                                     # 13 blocks, VoidReaperEntity.THROW_LENGTH
LEAVE, FAR, BACK, CATCH = 0.85, 1.45, 1.75, 2.35                # ticks 22, 34, 40, 52
LOOSE = ("robe", "void_wisp", "tatter_", "panel_", "hood_peak")   # cloth: at rest in every action
ORBS = tuple(f"soul_orb_{k}" for k in range(ORB_N))


def _rot(points: dict) -> dict:
    return {"rotation": kf(points)}


def _pos(points: dict) -> dict:
    return {"position": kf(points)}


def _orbs(length: float, turns: int, radius) -> dict:
    steps = round(length * 16)
    out = {}
    for k in range(ORB_N):
        keys = {}
        for i in range(steps + 1):
            ph = i / steps
            a, r = 2 * math.pi * (turns * ph + k / ORB_N), radius(ph * length)
            keys[round(ph * length, 4)] = [round(r * math.cos(a), 3), round(1.2 * math.sin(2 * math.pi * (2 * ph + k / ORB_N)), 3),
                                           round(r * math.sin(a), 3)]
        out[f"soul_orb_{k}"] = _pos(keys)
    return out


# ---------------------------------------------------------------- the thrown scythe
def _multiply(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _transpose(m):
    return [[m[j][i] for j in range(3)] for i in range(3)]


def _euler(m, near):
    """Bone rotation (degrees) whose matrix is m = Rz * Ry * Rx, on the turn closest to ``near``."""
    y = math.asin(max(-1.0, min(1.0, -m[2][0])))
    x, z = math.atan2(m[2][1], m[2][2]), math.atan2(m[1][0], m[0][0])
    best = None
    for cx, cy, cz in ((x, y, z), (x + math.pi, math.pi - y, z + math.pi)):
        angles = [-math.degrees(cx), -math.degrees(cy), math.degrees(cz)]
        angles = [v - 360 * round((v - n) / 360) for v, n in zip(angles, near)]
        cost = sum(abs(v - n) for v, n in zip(angles, near))
        if best is None or cost < best[0]:
            best = (cost, angles)
    return best[1]


def _reach(t: float) -> float:
    if t < FAR:
        return REACH * math.sin(math.pi / 2 * (t - LEAVE) / (FAR - LEAVE))
    return REACH if t <= BACK else REACH * math.cos(math.pi / 2 * (t - BACK) / (CATCH - BACK))


def _flight(rig: Rig, bones: dict, held: list, caught: list) -> dict:
    """Scythe keys for the flight: level, spinning about the vertical, straight ahead of the reaper.

    The scythe hangs on the right hand, so each key undoes the pose of the arm at that moment.
    ``held`` and ``caught`` are its rotations in the hand at both ends; it tips over from the one,
    and back into the other, within the first and last few frames of the flight. The angles are
    unwound from both ends, so clip start and end agree; the two halves meet at the far point in a
    1 ms step between two spellings of the same pose.
    """
    rest = {b: rig.bones[b].rotation for b in rig.bones}
    pose_at = Sampler({"bones": bones})
    parent = rig.bones["scythe"].parent
    pivot = rig.bones["scythe"].pivot

    def matrices(t):
        pose = {b: {c: ([v - r for v, r in zip(value, rest[b])] if c == "rotation" else value) for c, value in ch.items()}
                for b, ch in pose_at(t).items()}
        return rig.matrices(pose)

    def in_hand(t, rotation):
        m = matrices(t)[parent]
        local = rig.local("scythe", {"rotation": [v - r for v, r in zip(rotation, rest["scythe"])]})
        return _multiply([row[:3] for row in m], [row[:3] for row in local])

    def spin(angle):
        c, s = math.cos(angle), math.sin(angle)
        return [[c, 0, s], [0, 1, 0], [-s, 0, c]]

    start, end = in_hand(LEAVE, held), in_hand(CATCH, caught)
    begin, finish = (_apply(matrices(t)[parent], pivot) for t in (LEAVE, CATCH))
    # the snath is the model's Y axis: tip it over to the front so that the scythe lies flat
    level = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
    rotation, position = {}, {}

    def key(t, near):
        u = (t - LEAVE) / (CATCH - LEAVE)
        turn = spin(-2 * math.pi * 6 * u)
        flat = _multiply(turn, level)
        if u < 0.1:
            world = _blend(start, flat, u / 0.1)
        elif u > 0.9:
            world = _blend(flat, end, (u - 0.9) / 0.1)
        else:
            world = flat
        far = _reach(t)
        lift = min(1.0, far / 40)
        x0, y0, z0 = (a + (b - a) * u for a, b in zip(begin, finish))
        spot = (x0 * (1 - lift), y0 * (1 - lift) + 15 * lift, z0 - far)
        m = matrices(t)[parent]
        hand = [row[:3] for row in m]
        angles = _euler(_multiply(_transpose(hand), world), near)
        offset = [spot[k] - m[k][3] for k in range(3)]
        local = [sum(hand[k][j] * offset[k] for k in range(3)) for j in range(3)]
        base = (-pivot[0], pivot[1], pivot[2])
        moved = [local[k] - base[k] for k in range(3)]
        rotation[round(t, 4)] = [round(v, 2) for v in angles]
        position[round(t, 4)] = [round(-moved[0], 2), round(moved[1], 2), round(moved[2], 2)]
        return angles

    middle = (LEAVE + CATCH) / 2
    steps = round((middle - LEAVE) / 0.025)
    near = held
    for i in range(steps + 1):
        near = key(LEAVE + (middle - LEAVE) * i / steps, near)
    near = caught
    for i in range(steps + 1):
        near = key(CATCH - (CATCH - middle - 0.001) * i / steps, near)
    return {"rotation": rotation, "position": position}


def _apply(m, pivot):
    p = (-pivot[0], pivot[1], pivot[2])
    return [m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3)]


def _blend(a, b, u: float):
    """Shortest turn from rotation a to rotation b, the share u of it."""
    d = _multiply(_transpose(a), b)
    angle = math.acos(max(-1.0, min(1.0, (d[0][0] + d[1][1] + d[2][2] - 1) / 2)))
    if angle < 1e-6:
        return b
    s = 2 * math.sin(angle)
    axis = ((d[2][1] - d[1][2]) / s, (d[0][2] - d[2][0]) / s, (d[1][0] - d[0][1]) / s) if abs(s) > 1e-6 else (0, 1, 0)
    c, n = math.cos(angle * u), math.sin(angle * u)
    x, y, z = axis
    k = 1 - c
    return _multiply(a, [[c + x * x * k, x * y * k - z * n, x * z * k + y * n],
                         [y * x * k + z * n, c + y * y * k, y * z * k - x * n],
                         [z * x * k - y * n, z * y * k + x * n, c + z * z * k]])


def _scythe_throw() -> dict:
    # wound up over the shoulder, hurled down the lane with the whole body; the empty hand stays
    # stretched out after the blade, closes and hauls, and the weight of the catch throws it back
    length = 2.85
    bones = {
        "arm_right": _rot({0: AR, 0.45: [-150, 0, 34], 0.7: [-164, 0, 40], LEAVE: [-86, 0, 2], 1.0: [-64, 0, -10], 1.2: [-78, 0, 0],
                           FAR: [-88, 0, 2], BACK: [-90, 0, 2], 1.95: [-70, 0, 6], 2.2: [-84, 0, 2], CATCH: [-90, 0, 4], 2.5: [-62, 0, 16], length: AR}),
        "arm_left": _rot({0: AL, 0.45: [-62, 0, -26], 0.7: [-70, 0, -30], LEAVE: [18, 0, -34], 1.0: [26, 0, -36], FAR: [6, 0, -40],
                          BACK: [4, 0, -42], CATCH: [-20, 0, -48], 2.5: [-14, 0, -30], length: AL}),
        "forearm_left": _rot({0: FL, 0.7: [-34, 0, 0], LEAVE: [-20, 0, 0], FAR: [-30, 0, 0], CATCH: [-40, 0, 0], length: FL}),
        "body": _rot({0: ZERO, 0.45: [-10, 24, 0], 0.7: [-14, 30, 0], LEAVE: [16, -14, 0], 1.0: [22, -24, 0], FAR: [12, -14, 0],
                      BACK: [11, -13, 0], 2.0: [6, -4, 0], CATCH: [-6, 6, 0], 2.48: [-12, 12, 0], length: ZERO}),
        "head": _rot({0: ZERO, 0.7: [6, -22, 0], LEAVE: [-8, 10, 0], 1.0: [-14, 18, 0], FAR: [-10, 11, 0], BACK: [-9, 10, 0],
                      CATCH: [4, -4, 0], 2.48: [6, -8, 0], length: ZERO}),
        "jaw": _rot({0: ZERO, 0.7: [8, 0, 0], LEAVE: [32, 0, 0], 1.1: [18, 0, 0], BACK: [8, 0, 0], CATCH: [20, 0, 0], length: ZERO}),
        "root": _pos({0: ZERO, 0.7: [0, 2, 3], LEAVE: [0, 0, -3], 1.0: [0, -0.6, -4], BACK: [0, 0.6, -2.5], CATCH: [0, 0.4, 0], 2.5: [0, 0.8, 3], length: ZERO}),
        **_orbs(length, 1, lambda t: ORB_R)}
    bones = ease_clip_bones(bones, skip=ORBS)
    wound, caught = [70, 10, 0], [62, 10, 10]
    flight = _flight(Rig(model()), bones, wound, caught)
    grip = ease_clip_bones({"scythe": _rot({0: SC, 0.45: [72, 20, 0], 0.7: [84, 14, 0], LEAVE: wound})})["scythe"]["rotation"]
    settle = ease_clip_bones({"scythe": _rot({0: caught, 0.15: [70, 10, 10], length - CATCH: SC})})["scythe"]["rotation"]
    rotation = {**grip, **kf(flight["rotation"]), **{f"{CATCH + float(t):.4g}": v for t, v in settle.items() if float(t) > 0}}
    bones["scythe"] = {"rotation": rotation, "position": {**kf({0: ZERO, LEAVE - 0.02: ZERO}), **kf(flight["position"]), **kf({CATCH + 0.02: ZERO, length: ZERO})}}
    return clip(length, bones)


def _eclipse() -> dict:
    # it rises, raises scythe and hand and drives them apart six times; every blow sends skulls all round
    length = 8.0
    up = {"arm_right": RAISED_ARM, "scythe": RAISED, "arm_left": [-150, 0, 30], "forearm_left": ZERO, "body": [-10, 0, 0],
          "head": [-22, 0, 0], "jaw": [14, 0, 0], "root@position": [0, 5, 0]}
    out = {"arm_right": [-62, 0, 4], "scythe": [16, -30, 20], "arm_left": [-60, 0, -60], "forearm_left": ZERO, "body": [18, 0, 0],
           "head": [10, 0, 0], "jaw": [32, 0, 0], "root@position": [0, 2, 0]}
    keys = {0: {}, length: {}}
    for i in range(6):
        hit = 0.75 + 1.1 * i
        keys.update({round(hit - 0.4 if i else 0.4, 3): up, round(hit - 0.12, 3): up, round(hit, 3): out, round(hit + 0.25, 3): out})
    bones = poses(keys, REST)
    hits = [0.75 + 1.1 * i for i in range(6)]

    def ring(t):       # the souls are flung out by every blow and drift back in
        swell = max((math.exp(-3.5 * (t - hit)) for hit in hits if t >= hit), default=0.0)
        return ORB_R + min(1.0, t / 0.6, (length - t) / 0.3) * (9 * swell - 2)

    return clip(length, {**bones, **_orbs(length, 6, ring)})


def _rift() -> dict:
    # like a Wither head: the hand points at the victim and jerks back with every skull (0.35, 0.65, 0.95 s)
    length = 1.45
    aim = {"arm_left": [-92, 0, 0], "forearm_left": ZERO, "body": [6, -12, 0], "head": [-4, 12, 0], "jaw": [8, 0, 0], "arm_right": AR, "scythe": SC}
    kick = {**aim, "arm_left": [-122, 0, 0], "body": [-8, -12, 0], "head": [-10, 12, 0], "jaw": [34, 0, 0]}
    keys = {0: {}, 0.2: aim}
    for shot in (0.35, 0.65, 0.95):
        keys.update({round(shot - 0.03, 3): aim, round(shot + 0.05, 3): kick, round(shot + 0.2, 3): aim})
    keys[length] = {}
    return clip(length, {**poses(keys, REST), **_orbs(length, 1, lambda t: ORB_R)})


def _burst(length: float, curl: float, burst: float) -> dict:
    """Hunched and trembling like a Wither that has just been summoned; at ``burst`` it throws itself open."""
    wrapped = {"body": [18, 0, 0], "head": [32, 0, 0], "arm_left": [-68, 40, 0], "forearm_left": [-76, 0, 0], "arm_right": [-46, 0, 4],
               "scythe": SC, "root@position": [0, -2, 0]}
    wide = {"body": [-16, 0, 0], "head": [-28, 0, 0], "jaw": [36, 0, 0], "arm_left": [-30, 0, -115], "forearm_left": ZERO,
            "arm_right": RAISED_ARM, "scythe": RAISED, "root@position": [0, 5, 0]}
    keys, t, sign = {0: {}, curl: wrapped}, curl + 0.1, 1
    while t < burst - 0.12:
        force = 5 * (t - curl) / (burst - curl)
        keys[round(t, 3)] = {**wrapped, "body": [18, 0, sign * force]}
        t, sign = t + 0.1, -sign
    keys.update({burst: wide, round(burst + 0.35, 3): wide, length: {}})
    return clip(length, {**poses(keys, REST), **_orbs(length, 2, lambda t: ORB_R - 5 * min(1, t / curl) if t < burst - 0.1 else
                                                      ORB_R + 7 * max(0.0, 1 - (t - burst + 0.1) / (length - burst)))})


def _loops() -> dict:
    still, glide = 4.0, 2.0
    hold = {bone: {"rotation": kf({0: list(pose)})} for bone, pose in HOLD.items()}
    skirt = ("robe_skirt", "void_wisp")
    idle = {**hold, "root": {"position": sine(still, 2, ZERO, [0, 2, 0])}, **{b: {"rotation": sine(still, 1, ZERO, [3, 0, 0])} for b in skirt},
            **_orbs(still, 1, lambda t: ORB_R)}
    walk = {**hold, "root": {"position": sine(glide, 1, ZERO, [0, 2, 0])}, "body": {"rotation": kf({0: [10, 0, 0]})},
            "head": {"rotation": kf({0: [-10, 0, 0]})}, **{b: {"rotation": sine(glide, 1, [8, 0, 0], [3, 0, 0])} for b in skirt},
            **_orbs(glide, 1, lambda t: ORB_R)}
    return {"idle": clip(still, idle, loop=True), "float_walk": clip(glide, walk, loop=True)}


def _death() -> dict:
    # it throws itself open and the souls fly off, then it spins ever faster and is drawn out thin and swallowed by a point
    # in its own chest
    length, first = DEATH_SECONDS, 1.3
    wide = {"body": [-16, 0, 0], "head": [-30, 0, 0], "jaw": [36, 0, 0], "arm_left": [-10, 0, -80], "forearm_left": ZERO, "arm_right": [-10, 0, 80], "scythe": SC}
    caught = {"body": ZERO, "head": [24, 0, 0], "jaw": [36, 0, 0], "arm_left": [-150, 0, 8], "forearm_left": ZERO, "arm_right": [-150, 0, -8], "scythe": SC}
    keys, t, sign = {0: {}, 0.3: wide}, 0.4, 1
    while t < first - 0.05:
        keys[round(t, 2)] = {**wide, "head": [-30, 8 * sign, 0], "body": [-16, 0, 3 * sign]}
        t, sign = t + 0.1, -sign
    bones = poses({**keys, first: wide, 1.9: caught, length: caught}, REST)
    # turns and size are given step by step: both speed up until the end
    turn = {float(k): v for k, v in bones["body"]["rotation"].items() if float(k) <= first}
    size, steps = {0: [1, 1, 1], first: [1, 1, 1]}, 54
    for i in range(1, steps + 1):
        u = i / steps
        at = round(first + (length - 0.1 - first) * u, 4)
        turn[at] = [round(-16 * max(0.0, 1 - 4 * u), 3), round(1440 * u * u, 2), 0]
        thin = 1 - u ** 1.6
        size[at] = [round(max(0.01, thin), 4), round(max(0.01, thin * (1 + 0.9 * math.sin(math.pi * min(1.0, u * 1.3)))), 4), round(max(0.01, thin), 4)]
    bones["body"] = {"rotation": kf(turn), "scale": kf(size)}
    for k in range(ORB_N):
        way, still = {}, {}
        for i in range(25):
            u = i / 24
            a, r = 2 * math.pi * (1.5 * u + k / ORB_N), ORB_R + 26 * u
            way[round(1.9 * u, 4)] = [round(r * math.cos(a), 3), round(46 * u * u, 3), round(r * math.sin(a), 3)]
        for at, scale in ((0, 1), (1.3, 1), (1.9, 0.01), (length, 0.01)):
            still[at] = [scale] * 3
        bones[f"soul_orb_{k}"] = {"position": kf(way), "scale": kf(still)}
    return {**clip(length, bones), "loop": False}


def clips(base: dict) -> dict:
    kept = {name: without(base[name], LOOSE) for name in ("cleave", "reap", "death_mark", "snare", "siphon", "shadow_step", "hurt", "harvest", "stagger")}
    return {**kept, **_loops(), "rift_cast": _rift(), "scythe_throw": _scythe_throw(), "eclipse": _eclipse(),
            "phase": _burst(1.75, 0.35, 1.05), "awaken": _burst(2.5, 0.45, 1.65), "death": _death()}
