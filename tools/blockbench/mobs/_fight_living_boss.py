"""Boss fight clips of the Living Warden (merged into its clips by build_mob.py).

Every impact lies on the tick at which LivingBossEntity deals the damage (20 ticks = 1 s):
sweep 22 and 36, trample 24, 40 and 56, wrath 48 to 160 every 28, pulse 20, awaken bellows on 34.
"""
from __future__ import annotations

from umr_mob import clip

from mobs._fk_gait import eased, lift_clear, plant_rigid
from mobs.living_boss import FORE, HIND, HOOVES, _hold_hip, _rig, _whip

ZERO = [0, 0, 0]


def _rot(points: dict) -> dict:
    return {"rotation": eased(points)}


def _wobble(out: dict, hits, length: float, amp: float) -> None:
    """Leaves, ears and tail whip after every impact, each wobble cut off by the next one."""
    merged: dict = {}
    for hit, following in zip(hits, [*hits[1:], None]):
        end = length if following is None else following - 0.1
        part: dict = {}
        _whip(part, 0.02, amp, end - hit + 0.02)
        for bone, channels in part.items():
            keys = merged.setdefault(bone, {0.0: ZERO})
            for t, value in channels["rotation"].items():
                keys[round(hit - 0.02 + float(t), 3)] = value
    for bone, keys in merged.items():
        out[bone] = {"rotation": {f"{t:.4g}": v for t, v in sorted(keys.items())}}


def _stomps(length: float, hits, rears, crash: float, tail: dict, whip: float) -> dict:
    """Rears up before every hit and crashes both fore hooves down on it.

    ``rears``: seconds from the start of each rise to its impact. ``crash``: how high it rears
    (degrees). ``tail``: neck, head and jaw keys after the last impact.
    """
    pitch, neck, head, jaw = {0: 0}, {0: ZERO}, {0: ZERO}, {0: ZERO}
    paws = {side: ({0: ZERO}, {0: ZERO}) for side in ("left", "right")}
    planted = [0]
    for i, (hit, rise) in enumerate(zip(hits, rears)):
        side = 1 if i % 2 else -1
        up, top = hit - rise * 0.42, hit - rise * 0.24
        height = crash * (1.15 if i == len(hits) - 1 else 1)
        pitch.update({hit - rise: 3, up: -height, top: -height * 0.97, hit - 0.08: -height * 0.38, hit: 5, hit + 0.12: 1.5})
        neck.update({hit - rise: [12, 0, 0], up: [-10, side * 8, 0], top: [-12, side * 4, 0], hit - 0.08: [-2, 0, 0],
                     hit + 0.02: [18, 0, 0], hit + 0.16: [9, 0, 0]})
        head.update({hit - rise: [6, 0, 0], up: [-10, 0, side * 5], top: [-9, 0, side * 3], hit - 0.08: [0, 0, 0],
                     hit + 0.04: [13, 0, 0], hit + 0.18: [5, 0, 0]})
        jaw.update({hit - rise: [4, 0, 0], up: [20, 0, 0], top: [24, 0, 0], hit - 0.08: [10, 0, 0],
                    hit + 0.04: [16, 0, 0], hit + 0.2: [5, 0, 0]})
        for name, (rotation, position) in paws.items():
            lead = 0.05 if (name == "left") == (side > 0) else 0.0
            rotation.update({hit - rise: ZERO, up - lead: [-52 - 200 * lead, 0, 0], top: [-46, 0, 0], hit - 0.08: [-15, 0, 0]})
            position.update({hit - rise: ZERO, up - lead: [0, 2.6, 0], top: [0, 2.6, 0], hit - 0.08: [0, 0.6, 0]})
        planted += [hit - rise - 0.02 if i else hit - rise, hit - rise, hit, hit + 0.06, hit + 0.12, hit + 0.2]
    pitch.update({hits[-1] + 0.4: 0, length: 0})
    for keys, extra in ((neck, tail["neck"]), (head, tail["head"]), (jaw, tail["jaw"])):
        keys.update(extra)
        keys[length] = ZERO
    bones = {"body": {"rotation": eased({t: [p, 0, 0] for t, p in pitch.items()}),
                      "position": eased({t: _hold_hip(p, lift=-1.2 if t in hits else -0.5 if p == 3 else 0.0)
                                         for t, p in pitch.items()})},
             "neck": _rot(neck), "head": _rot(head), "jaw": _rot(jaw)}
    for name, (rotation, position) in paws.items():
        bones[f"leg_front_{name}"] = {"rotation": eased(rotation), "position": eased(position)}
    _wobble(bones, hits, length, whip)
    rig = _rig()
    plant_rigid(rig, bones, {k: HOOVES[k] for k in HIND})
    last = hits[-1]
    planted += [last + 0.4, (last + 0.4 + length) / 2, length]
    plant_rigid(rig, bones, {k: HOOVES[k] for k in FORE}, times=sorted(set(planted)))
    lift_clear(rig, bones, FORE, length)
    return clip(length, bones)


def _sweep() -> dict:
    # the antlers are drawn far back to one side, reap across the front (1.1 s), carry through, hang
    # there for a moment and come back the same way (1.8 s); the trunk leans into both strokes
    length = 2.4
    bones = {
        "neck": _rot({0: ZERO, 0.3: [6, 26, 0], 0.72: [12, 50, -6], 0.94: [15, 54, -7], 1.03: [24, 26, -3], 1.1: [26, -4, 0],
                      1.2: [22, -40, 5], 1.36: [15, -54, 7], 1.62: [14, -56, 7], 1.73: [24, -26, 3], 1.8: [26, 4, 0],
                      1.9: [20, 38, -5], 2.04: [10, 42, -4], length: ZERO}),
        "head": _rot({0: ZERO, 0.3: [6, 8, 6], 0.72: [16, 14, 14], 0.94: [18, 16, 16], 1.1: [22, 0, 0], 1.2: [18, -12, -12],
                      1.36: [16, -16, -15], 1.62: [17, -16, -16], 1.8: [22, 0, 0], 1.9: [16, 10, 12], 2.04: [8, 10, 8], length: ZERO}),
        "jaw": _rot({0: ZERO, 0.94: [6, 0, 0], 1.1: [22, 0, 0], 1.4: [8, 0, 0], 1.62: [8, 0, 0], 1.8: [24, 0, 0], 2.1: [4, 0, 0], length: ZERO}),
        "body": {"rotation": eased({0: ZERO, 0.72: [-2, 7, 4], 0.94: [-3, 8, 5], 1.1: [5, 0, 0], 1.25: [3, -7, -4], 1.62: [-2, -8, -5],
                                    1.8: [5, 0, 0], 1.95: [3, 6, 4], length: ZERO}),
                 "position": eased({0: ZERO, 0.72: [0, -0.6, 1.6], 0.94: [0, -0.8, 2.0], 1.1: [0, -1.4, -2.2], 1.3: [0, -0.8, -0.6],
                                    1.62: [0, -0.8, 1.2], 1.8: [0, -1.4, -2.4], 2.0: [0, -0.6, -0.8], length: ZERO})}}
    _wobble(bones, [1.1, 1.8], length, 1.5)
    plant_rigid(_rig(), bones, HOOVES)
    return clip(length, bones)


def _pulse() -> dict:
    # it curls in over its glowing heart and sinks into its legs; on the hit (1.0 s) it throws the chest
    # out and the head up, and the heart flares. Replaces a small nod that was over before the hit
    length = 1.6
    bones = {
        "body": {"rotation": eased({0: ZERO, 0.35: [5, 0, 0], 0.8: [8, 0, 0], 0.92: [8.5, 0, 0], 1.0: [-8, 0, 0], 1.2: [-6, 0, 0], length: ZERO}),
                 "position": eased({0: ZERO, 0.35: [0, -2.6, 0.6], 0.8: [0, -4.4, 1.2], 0.92: [0, -4.6, 1.3], 1.0: [0, 0.6, -0.6],
                                    1.2: [0, 0.2, -0.2], length: ZERO})},
        "neck": _rot({0: ZERO, 0.35: [20, 0, 0], 0.8: [36, 0, 0], 0.92: [38, 0, 0], 1.0: [-18, 0, 0], 1.2: [-14, 0, 0], length: ZERO}),
        "head": _rot({0: ZERO, 0.35: [14, 0, 0], 0.8: [26, 0, 0], 0.92: [27, 0, 0], 1.02: [-20, 0, 0], 1.22: [-14, 0, 0], length: ZERO}),
        "jaw": _rot({0: ZERO, 0.9: [4, 0, 0], 1.0: [28, 0, 0], 1.25: [18, 0, 0], length: ZERO}),
        "heart": {"scale": eased({0: [1, 1, 1], 0.3: [1.5, 1.5, 1], 0.5: [1.2, 1.2, 1], 0.7: [1.8, 1.8, 1], 0.92: [1.4, 1.4, 1],
                                  1.0: [2.4, 2.4, 1], 1.25: [1.7, 1.7, 1], length: [1, 1, 1]})},
        "moss_mantle": {"scale": eased({0: [1, 1, 1], 0.9: [1, 0.85, 1], 1.02: [1.04, 1.3, 1.04], length: [1, 1, 1]})}}
    _wobble(bones, [1.0], length, 1.6)
    plant_rigid(_rig(), bones, HOOVES)
    return clip(length, bones)


def _awaken() -> dict:
    # it sinks into itself with its head on its chest, shakes the sleep off, draws itself up to
    # full height and bellows at the challenger (1.7 s)
    length = 3.0
    bones = {
        "neck": _rot({0: ZERO, 0.3: [34, 0, 0], 0.45: [36, 0, 0], 0.62: [26, 20, 0], 0.76: [22, -18, 0], 0.9: [18, 10, 0], 1.15: [24, 0, 0],
                      1.5: [-4, 0, 0], 1.7: [-20, 0, 0], 1.95: [-22, 7, 0], 2.2: [-21, -7, 0], 2.42: [-16, 0, 0], 2.7: [4, 0, 0], length: ZERO}),
        "head": _rot({0: ZERO, 0.3: [20, 0, 0], 0.45: [22, 0, 0], 0.62: [14, 0, 16], 0.76: [12, 0, -14], 0.9: [10, 0, 8], 1.15: [14, 0, 0],
                      1.7: [-18, 0, 0], 2.2: [-19, 0, 0], 2.42: [-12, 0, 0], 2.7: [4, 0, 0], length: ZERO}),
        "jaw": _rot({0: ZERO, 1.15: ZERO, 1.5: [8, 0, 0], 1.7: [30, 0, 0], 1.95: [26, 0, 0], 2.2: [30, 0, 0], 2.5: [8, 0, 0], length: ZERO}),
        "body": {"rotation": eased({0: ZERO, 0.3: [5, 0, 0], 0.45: [5.5, 0, 0], 0.62: [4, 0, 3], 0.76: [3.5, 0, -3], 0.9: [3, 0, 1], 1.15: [4, 0, 0],
                                    1.7: [-7, 0, 0], 2.2: [-7, 0, 0], 2.7: [1, 0, 0], length: ZERO}),
                 "position": eased({0: ZERO, 0.3: [0, -4.5, 0], 0.45: [0, -4.8, 0], 0.9: [0, -3.6, 0], 1.15: [0, -4.0, 0], 1.7: [0, 0.4, 0.8],
                                    2.2: [0, 0.2, 0.8], 2.7: [0, -0.4, 0], length: ZERO})},
        "heart": {"scale": eased({0: [1, 1, 1], 0.3: [0.6, 0.6, 1], 1.15: [0.6, 0.6, 1], 1.7: [1.7, 1.7, 1], 2.2: [1.5, 1.5, 1], length: [1, 1, 1]})}}
    _wobble(bones, [0.6, 1.7], length, 1.4)
    plant_rigid(_rig(), bones, HOOVES)
    return clip(length, bones)


def clips(base: dict) -> dict:
    # trample: three stomps, the last one highest; then it stands blown with its head low, the opening
    trample = _stomps(4.2, [1.2, 2.0, 2.8], [0.95, 0.62, 0.62], 23, {
        "neck": {3.2: [22, 0, 0], 3.45: [26, 0, 0], 3.7: [21, 0, 0], 3.95: [14, 0, 0]},
        "head": {3.2: [10, 0, 0], 3.7: [12, 0, 0], 3.95: [6, 0, 0]},
        "jaw": {3.2: [14, 0, 0], 3.45: [7, 0, 0], 3.7: [13, 0, 0], 3.95: [5, 0, 0]}}, 1.6)
    # wrath: five eruptions, 28 ticks apart, each called up by a full rear and a crash
    wrath = _stomps(8.6, [2.4, 3.8, 5.2, 6.6, 8.0], [1.7, 1.05, 1.05, 1.05, 1.05], 30, {
        "neck": {8.4: [8, 0, 0]}, "head": {8.4: [4, 0, 0]}, "jaw": {8.4: [4, 0, 0]}}, 1.8)
    wrath["bones"]["heart"] = {"scale": eased({0: [1, 1, 1], 0.7: [1.4, 1.4, 1], **{
        t: v for hit in (2.4, 3.8, 5.2, 6.6, 8.0) for t, v in ((hit - 0.3, [1.3, 1.3, 1]), (hit, [2, 2, 1]))}, 8.6: [1, 1, 1]}, 1)}
    return {"sweep": _sweep(), "trample": trample, "wrath": wrath, "pulse": _pulse(), "awaken": _awaken()}
