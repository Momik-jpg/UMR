"""Clips of the Living Warden in the manner of the vanilla bosses (they replace those of living_boss.py; build_mob.py).

It rears like a vanilla horse and crashes down, its legs swing in a plain sine, nothing wobbles after a blow.
Every impact lies on the tick at which LivingBossEntity deals the damage (20 ticks = 1 s): root_wave 32, rupture from
12 on, root_cage 12 and 26, sweep 22 and 36, trample 24, 40 and 56, wrath 48 to 160 every 28, pulse 20, awaken 34.
"""
from __future__ import annotations

from umr_mob import clip

from mobs._fk_gait import eased, lift_clear, plant_rigid
from mobs._vanilla import DEATH_SECONDS, poses, sine
from mobs.living_boss import FORE, HIND, HOOVES, _hold_hip, _rig

ZERO = [0, 0, 0]
FORELEG = -48            # both forelegs reach forward together while it rears


def _stomps(length: float, hits, rises, height: float) -> dict:
    """Rears up before every hit, stands there, and crashes both fore hooves down on it.

    ``rises``: seconds from the start of each rise to its impact. ``height``: how far it rears (degrees).
    """
    pitch, neck, head, jaw = {0: 0}, {0: ZERO}, {0: ZERO}, {0: ZERO}
    leg, leg_at = {0: ZERO}, {0: ZERO}
    planted = [0]
    for i, (hit, rise) in enumerate(zip(hits, rises)):
        start, up, top = hit - rise, hit - rise * 0.55, hit - 0.16
        pitch.update({start: 0, up: -height, top: -height, hit: 4})
        for keys, rest, raised, struck in ((neck, 0, -12, 24), (head, 0, -10, 14), (jaw, 0, 24, 10)):
            keys.update({start: [rest, 0, 0], up: [raised, 0, 0], top: [raised, 0, 0], hit: [struck, 0, 0]})
        leg.update({start: ZERO, up: [FORELEG, 0, 0], top: [FORELEG, 0, 0]})
        leg_at.update({start: ZERO, up: [0, 2.6, 0], top: [0, 2.6, 0]})
        planted += [start, hit, hit + 0.1]
    last = hits[-1]
    end = min(length, last + 0.45)
    for keys in (neck, head, jaw):
        keys.update({end: ZERO, length: ZERO})
    pitch.update({end: 0, length: 0})
    bones = {"body": {"rotation": eased({t: [p, 0, 0] for t, p in pitch.items()}),
                      "position": eased({t: _hold_hip(p, lift=-1.2 if t in hits else 0.0) for t, p in pitch.items()})},
             "neck": {"rotation": eased(neck)}, "head": {"rotation": eased(head)}, "jaw": {"rotation": eased(jaw)}}
    for name in FORE:
        bones[name] = {"rotation": eased(leg), "position": eased(leg_at)}
    rig = _rig()
    plant_rigid(rig, bones, {k: HOOVES[k] for k in HIND})
    plant_rigid(rig, bones, {k: HOOVES[k] for k in FORE}, times=sorted({round(t, 4) for t in (*planted, last + 0.25, end, length)}))
    lift_clear(rig, bones, FORE, length)
    return clip(length, bones)


def _standing(length: float, keys: dict) -> dict:
    """Poses with all four hooves on the ground."""
    bones = poses(keys)
    plant_rigid(_rig(), bones, HOOVES)
    return clip(length, bones)


def _shaking(start: float, end: float, pose: dict, bone: str, amount, beat: float = 0.1) -> dict:
    """The held ``pose`` from start to end while ``bone`` shakes from side to side."""
    out, t, sign = {}, start, 1
    while t < end + 1e-6:
        out[round(t, 3)] = {**pose, bone: [p + sign * a for p, a in zip(pose[bone], amount)]}
        t, sign = t + beat, -sign
    return out


def _loops() -> dict:
    # idle: it stands like a block, only head and tail sway
    still = 4.0
    idle = {"neck": {"rotation": sine(still, 1, ZERO, [3, 0, 0])}, "head": {"rotation": sine(still, 1, ZERO, [2, 0, 0], 0.25)},
            "tail": {"rotation": sine(still, 1, ZERO, [0, 8, 0])},
            "heart": {"scale": sine(still, 2, [1.1, 1.1, 1], [0.15, 0.15, 0])}}
    # walk: the plain leg swing of every vanilla quadruped, diagonal legs together
    pace = 1.2
    walk = {name: {"rotation": sine(pace, 1, ZERO, [26, 0, 0], phase, 0.05)}
            for name, phase in (("leg_front_left", 0.0), ("leg_back_right", 0.0), ("leg_front_right", 0.5), ("leg_back_left", 0.5))}
    walk["neck"] = {"rotation": sine(pace, 2, ZERO, [3, 0, 0])}
    walk["tail"] = {"rotation": sine(pace, 1, ZERO, [0, 10, 0])}
    lift_clear(_rig(), walk, FORE + HIND, pace)
    # charge: fore and hind legs in pairs, antlers down
    dash = 0.4
    charge = {name: {"rotation": sine(dash, 1, ZERO, [44, 0, 0], phase, 0.05)}
              for name, phase in (("leg_front_left", 0.0), ("leg_front_right", 0.0), ("leg_back_left", 0.5), ("leg_back_right", 0.5))}
    charge["body"] = {"rotation": sine(dash, 1, [4, 0, 0], [4, 0, 0], 0.0, 0.05), "position": sine(dash, 1, ZERO, [0, 1, 0], 0.25, 0.05)}
    charge["neck"] = {"rotation": sine(dash, 1, [34, 0, 0], ZERO)}
    charge["head"] = {"rotation": sine(dash, 1, [26, 0, 0], ZERO)}
    lift_clear(_rig(), charge, FORE + HIND, dash)
    return {"idle": clip(still, idle, loop=True), "walk": clip(pace, walk, loop=True), "charge": clip(dash, charge, loop=True)}


def _actions() -> dict:
    # antlers rammed into the ground at 0.6 s; every root that follows (every 0.3 s) gives them a jolt
    low = {"neck": [42, 0, 0], "head": [30, 0, 0], "body": [7, 0, 0], "body@position": [0, -3.0, -1.5]}
    jolt = {"neck": [36, 0, 0], "head": [24, 0, 0], "body": [5, 0, 0], "body@position": [0, -2.0, -1.0]}
    lifted = {"neck": [-26, 0, 0], "head": [-18, 0, 0], "jaw": [24, 0, 0], "body": [-4, 0, 0]}
    rupture = {0: {}, 0.3: lifted, 0.45: lifted, 0.6: low}
    for i in range(1, 5):
        rupture.update({0.6 + 0.3 * i - 0.1: jolt, 0.6 + 0.3 * i: low})
    rupture.update({1.95: low, 2.4: {}})

    left, right = {"neck": [16, 52, 0], "head": [18, 12, 0], "body": [0, 7, 0]}, {"neck": [16, -52, 0], "head": [18, -12, 0], "body": [0, -7, 0]}
    curled = {"neck": [38, 0, 0], "head": [26, 0, 0], "body": [7, 0, 0], "body@position": [0, -4, 1], "heart@scale": [1.8, 1.8, 1]}
    thrown = {"neck": [-24, 0, 0], "head": [-20, 0, 0], "jaw": [30, 0, 0], "body": [-7, 0, 0], "body@position": [0, 0.4, 0], "heart@scale": [2.4, 2.4, 1]}
    bellow = {**thrown, "heart@scale": [1.6, 1.6, 1]}
    asleep = {"neck": [38, 0, 0], "head": [24, 0, 0], "body": [5, 0, 0], "body@position": [0, -4.6, 0], "heart@scale": [0.6, 0.6, 1]}
    ready = {"neck": [34, 0, 0], "head": [26, 0, 0], "body": [4, 0, 0], "body@position": [0, -0.8, 1.6]}
    dazed = {"neck": [36, 0, 0], "head": [16, 0, 0], "jaw": [14, 0, 0], "body": [6, 0, 0], "body@position": [0, -2.2, 0.8]}

    intro = poses({0: {}, 0.4: ready, 1.2: {**ready, "body@position": ZERO}})
    scrape = eased({0: ZERO, 0.4: ZERO, 0.55: [-34, 0, 0], 0.7: [24, 0, 0], 0.85: [-34, 0, 0], 1.0: [24, 0, 0], 1.2: ZERO})
    intro["leg_front_left"] = {"rotation": scrape}
    plant_rigid(_rig(), intro, {k: v for k, v in HOOVES.items() if k != "leg_front_left"})
    lift_clear(_rig(), intro, ("leg_front_left",), 1.2)

    return {
        "attack": _standing(0.6, {0: {}, 0.13: {"neck": [36, 0, 0], "head": [30, 0, 0], "body@position": [0, -0.8, -3]},
                                  0.25: {"neck": [36, 0, 0], "head": [30, 0, 0], "body@position": [0, -0.8, -3]}, 0.6: {}}),
        "rupture": _standing(2.4, rupture),
        "sweep": _standing(2.4, {0: {}, 0.5: left, 0.95: left, 1.1: {"neck": [26, 0, 0], "head": [20, 0, 0], "jaw": [20, 0, 0]}, 1.22: right,
                                 1.65: right, 1.8: {"neck": [26, 0, 0], "head": [20, 0, 0], "jaw": [20, 0, 0]}, 1.92: left, 2.4: {}}),
        "roar": _standing(2.0, {0: {}, 0.4: bellow, **_shaking(0.5, 1.5, bellow, "head", [0, 0, 4]), 2.0: {}}),
        "pulse": _standing(1.6, {0: {}, 0.5: curled, 0.9: curled, 1.0: thrown, 1.25: thrown, 1.6: {}}),
        "awaken": _standing(3.0, {0: {}, 0.3: asleep, **_shaking(0.5, 1.5, asleep, "neck", [0, 5, 0]), 1.7: bellow,
                                  **_shaking(1.8, 2.5, bellow, "head", [0, 0, 4]), 3.0: {}}),
        "stagger": _standing(2.4, {0: {}, 0.12: {"neck": [-26, 0, 0], "head": [-20, 0, 0], "body@position": [0, 0, 2.2]}, 0.4: dazed,
                                   0.9: {**dazed, "neck": [36, 14, 0]}, 1.4: {**dazed, "neck": [36, -14, 0]}, 1.9: dazed, 2.4: {}}),
        "hurt": _standing(0.3, {0: {}, 0.08: {"neck": [-10, 0, 0], "jaw": [18, 0, 0]}, 0.3: {}}),
        "charge_intro": clip(1.2, intro),
        "root_wave": _stomps(2.2, [1.6], [1.4], 28),
        "root_cage": _stomps(1.8, [0.6, 1.3], [0.55, 0.6], 16),
        "trample": _stomps(4.2, [1.2, 2.0, 2.8], [0.95, 0.62, 0.62], 24),
        "wrath": _stomps(8.6, [2.4, 3.8, 5.2, 6.6, 8.0], [1.7, 1.05, 1.05, 1.05, 1.05], 32)}


def _death() -> dict:
    # it bells a last time, kneels (0.8 s), lies down (1.5 s) and lays its head on the ground; from 3 s on it sinks into the forest floor
    def legs(fore: float, hind: float) -> dict:
        return {**{name: [fore, 0, 0] for name in FORE}, **{name: [hind, 0, 0] for name in HIND}}

    call = {"neck": [-20, 0, 0], "head": [-18, 0, 0], "jaw": [30, 0, 0]}
    kneel = {"body": [16, 0, 0], "body@position": [0, -7, 0], "neck": [-14, 0, 0], "head": [-4, 0, 0], "jaw": [16, 0, 0], **legs(-82, 23)}
    lying = {"body@position": [0, -14, 0], "tail": [20, 0, 0], **legs(-80, 79)}
    rest = {**lying, "neck": [58, 10, 0], "head": [-50, 0, 8]}
    return clip(DEATH_SECONDS, poses({
        0: {}, 0.25: call, 0.5: call, 0.8: kneel, 1.15: kneel, 1.5: {**lying, "neck": [-6, 0, 0], "head": [4, 0, 0], "jaw": [10, 0, 0]},
        1.8: {**lying, "neck": [-6, 0, 0], "head": [4, 0, 0], "jaw": [10, 0, 0]}, 2.5: rest, 3.0: rest,
        DEATH_SECONDS: {**rest, "body@position": [0, -54, 0]}}), loop="hold_on_last_frame")


def clips(base: dict) -> dict:
    return {**_loops(), **_actions(), "death": _death()}
