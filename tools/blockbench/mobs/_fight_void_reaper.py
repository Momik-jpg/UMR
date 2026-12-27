"""Boss fight clips of the Void Reaper (merged into its clips by build_mob.py; absolute poses).

The controller blends for 5 ticks, so clip second s is tick 20 * s + 5 of VoidReaperEntity:
scythe_throw leaves the hand on 22, hangs from 34 to 40 and is caught on 52; eclipse tears on 42
to 152 every 22; awaken bursts open on 38.
"""
from __future__ import annotations

import math

from umr_mob import clip, kf

from mobs._ease import ease_clip_bones
from mobs._fk_gait import Rig, Sampler
from mobs.void_reaper import ORB_N, ORB_R, PK, REST, bones as model

ZERO = [0, 0, 0]
AR, AL, FL, SC = (list(REST[b]) for b in ("arm_right", "arm_left", "forearm_left", "scythe"))
RAISED_ARM, RAISED = [-150, 0, -30], [91.1, -64.3, 55.1]        # snath upright beside the hood (siphon)
REACH = 208                                                     # 13 blocks, VoidReaperEntity.THROW_LENGTH
LEAVE, FAR, BACK, CATCH = 0.85, 1.45, 1.75, 2.35                # ticks 22, 34, 40, 52
CLOTH = (("robe_skirt", 0.5, 0.0), ("void_wisp", 1.2, 0.04), ("tatter_front", 1.6, 0.06), ("tatter_back", 1.5, 0.08),
         ("tatter_side", 1.3, 0.07), ("panel_left", 0.9, 0.03), ("panel_right", 0.9, 0.05), ("panel_back", 1.1, 0.04))
ORBS = tuple(f"soul_orb_{k}" for k in range(ORB_N))


def _rot(points: dict) -> dict:
    return {"rotation": kf(points)}


def _pos(points: dict) -> dict:
    return {"position": kf(points)}


def _cloth(points: dict) -> dict:
    """Follow-through {t: [x, z]}: smoke tail and tatters swing further and a beat later."""
    end = max(points)
    return {bone: _rot({(t if t in (0, end) else round(min(t + lag, end - 0.02), 3)): [round(x * k, 2), 0, round(z * k, 2)]
                        for t, (x, z) in points.items()}) for bone, k, lag in CLOTH}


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
        "hood_peak": _rot({0: [PK, 0, 0], 0.7: [PK + 8, 0, 0], 0.95: [PK - 16, 0, 0], FAR: [PK - 2, 0, 0], 2.45: [PK + 12, 0, 0], length: [PK, 0, 0]}),
        "root": _pos({0: ZERO, 0.7: [0, 2, 3], LEAVE: [0, 0, -3], 1.0: [0, -0.6, -4], BACK: [0, 0.6, -2.5], CATCH: [0, 0.4, 0], 2.5: [0, 0.8, 3], length: ZERO}),
        **_cloth({0: [0, 0], 0.7: [8, 3], 0.95: [-16, -3], FAR: [-4, 2], BACK: [-3, -2], 2.45: [14, 2], length: [0, 0]}),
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
    # it drifts up, raises the scythe and drives it down six times; every blow tears the cross open
    length = 8.0
    hits = [1.85 + 1.1 * i for i in range(6)]
    arm_r, arm_l, fore_l, scythe = {0: AR}, {0: AL}, {0: FL}, {0: SC}
    body, head, jaw, peak, root, cloth = {0: ZERO}, {0: ZERO}, {0: ZERO}, {0: [PK, 0, 0]}, {0: ZERO}, {0: [0, 0]}
    for i, hit in enumerate(hits):
        side = 1 if i % 2 else -1
        up = [t for t in (hit - 0.62, hit - 0.16) if t > 0]
        if i == 0:
            up.insert(0, 0.75)
        for t in up:
            k = 1.0 if t == up[-1] else 0.94
            arm_r[t] = [RAISED_ARM[0] * k, 0, RAISED_ARM[2]]
            scythe[t] = RAISED
            arm_l[t] = [-24, 0, -112 * k]
            fore_l[t] = [-34, 0, 0]
            body[t] = [-13 * k, side * 7, 0]
            head[t] = [-24 * k, side * -6, 0]
            jaw[t] = [14, 0, 0]
            peak[t] = [PK + 18, 0, 0]
            root[t] = [0, 6 * k, 0]
            cloth[t] = [-5, 3 * side]
        for t, k in ((hit, 1.0), (hit + 0.2, 0.92)):
            arm_r[t] = [-62 * k, 0, 4]
            scythe[t] = [16, -30, 20]
            arm_l[t] = [-58 * k, 0, -50]
            fore_l[t] = [-10, 0, 0]
            body[t] = [18 * k, side * -5, 0]
            head[t] = [12 * k, side * 4, 0]
            jaw[t] = [30 * k, 0, 0]
            peak[t] = [PK - 14 * k, 0, 0]
            root[t] = [0, 0.5, 0]
            cloth[t] = [14 * k, -3 * side]
    for keys, rest in ((arm_r, AR), (arm_l, AL), (fore_l, FL), (scythe, SC), (body, ZERO), (head, ZERO), (jaw, ZERO),
                       (peak, [PK, 0, 0]), (root, ZERO), (cloth, [0, 0])):
        keys[length] = rest

    def ring(t):       # the souls are drawn in before every blow and flung out by it
        swell = max((math.exp(-3.5 * (t - hit)) for hit in hits if t >= hit), default=0.0)
        edge = min(1.0, t / 0.6, (length - t) / 0.3)
        return ORB_R + edge * (9 * swell - 2)

    bones = {"arm_right": _rot(arm_r), "arm_left": _rot(arm_l), "forearm_left": _rot(fore_l), "scythe": _rot(scythe), "body": _rot(body),
             "head": _rot(head), "jaw": _rot(jaw), "hood_peak": _rot(peak), "root": _pos(root), **_cloth(cloth), **_orbs(length, 6, ring)}
    return clip(length, ease_clip_bones(bones, skip=ORBS))


def _awaken() -> dict:
    # it melts into the ground, rises wrapped into itself, hangs there and bursts open (1.65 s)
    length = 2.5
    bones = {
        "root": _pos({0: ZERO, 0.25: [0, -40, 0], 0.95: [0, 1, 0], 1.45: [0, 0, 0], 1.65: [0, 5, 0], 1.95: [0, 4.4, 0], length: ZERO}),
        "body": _rot({0: ZERO, 0.25: [26, 0, 0], 0.95: [28, 0, 0], 1.45: [33, 0, 0], 1.65: [-18, 0, 0], 1.95: [-14, 0, 0], length: ZERO}),
        "head": _rot({0: ZERO, 0.25: [28, 0, 0], 1.45: [32, 0, 0], 1.65: [-30, 0, 0], 1.95: [-25, 0, 0], length: ZERO}),
        "jaw": _rot({0: ZERO, 1.45: [3, 0, 0], 1.65: [36, 0, 0], 1.95: [30, 0, 0], length: ZERO}),
        "hood_peak": _rot({0: [PK, 0, 0], 0.25: [PK - 14, 0, 0], 1.45: [PK - 14, 0, 0], 1.68: [PK + 26, 0, 0], 1.95: [PK + 14, 0, 0], length: [PK, 0, 0]}),
        "arm_left": _rot({0: AL, 0.25: [-64, 36, 0], 1.45: [-68, 40, 0], 1.65: [-30, 0, -118], 1.95: [-26, 0, -112], length: AL}),
        "forearm_left": _rot({0: FL, 0.25: [-72, 0, 0], 1.45: [-76, 0, 0], 1.65: [-8, 0, 0], 1.95: [-12, 0, 0], length: FL}),
        "arm_right": _rot({0: AR, 0.25: [-44, 0, 4], 1.45: [-46, 0, 4], 1.65: RAISED_ARM, 1.95: [-146, 0, -28], length: AR}),
        "scythe": _rot({0: SC, 1.45: [51.6, 48.2, 27.8], 1.65: RAISED, 1.95: [88.0, -62.0, 56.0], length: SC}),
        **_cloth({0: [0, 0], 0.25: [10, 0], 0.6: [14, 3], 0.95: [4, -3], 1.45: [8, 2], 1.68: [-16, 0], 1.95: [-8, 3], length: [0, 0]}),
        **_orbs(length, 2, lambda t: ORB_R - 28 * t if t < 0.25 else 3 + 3 * min(1, t) if t < 1.45 else min(6 + 60 * (t - 1.45), 18 - 8 * max(0.0, t - 1.65) / 0.85))}
    return clip(length, ease_clip_bones(bones, skip=ORBS))


def clips(base: dict) -> dict:
    return {"scythe_throw": _scythe_throw(), "eclipse": _eclipse(), "awaken": _awaken()}
