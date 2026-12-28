"""Clips of the witch boss in the manner of the vanilla witch and evoker (merged into its clips by build_mob.py).

Hat, hair, sleeves, belt and fingers stay still; while she casts only her raised arms wave, on a plain sine.
"""
from __future__ import annotations

from umr_mob import clip, kf

from mobs._vanilla import DEATH_SECONDS, poses, sine, without
from mobs.witch_boss import HOLD_KEYS

ZERO = [0, 0, 0]
LOOSE = ("hat_", "hair_", "charm_", "sleeve_", "vial_", "pouch", "fingers_", "index_", "thumb_")


def _first(track: dict) -> dict:
    """Every channel held at its first key."""
    return {channel: kf({0: list(keys[min(keys, key=float)])}) if isinstance(keys, dict) else keys for channel, keys in track.items()}


def _calm(name: str, value: dict) -> dict:
    value = without(value, LOOSE)
    if name.endswith("_hold"):
        value["bones"] = {bone: (track if bone in ("arm_left", "arm_right") else _first(track)) for bone, track in value["bones"].items()}
    return value


def _loops() -> dict:
    arm = {bone: {"rotation": kf({0: list(pose)})} for bone, pose in HOLD_KEYS.items()}
    still, pace, hover = 4.0, 1.4, 3.0
    idle = {**arm, "arm_left": {"rotation": sine(still, 1, [0, 0, -3], [2, 0, 2])}, "head": {"rotation": sine(still, 1, ZERO, [2, 0, 0])}}
    walk = {**arm, "arm_left": {"rotation": sine(pace, 1, ZERO, [24, 0, 0], 0.5, 0.05)}}
    for side, phase in (("left", 0.0), ("right", 0.5)):
        walk[f"leg_{side}"] = {"rotation": sine(pace, 1, ZERO, [28, 0, 0], phase, 0.05)}
        walk[f"skirt_front_{side}"] = {"rotation": sine(pace, 1, [-10, 0, 0], [14, 0, 0], phase, 0.05)}
    walk["skirt_back"] = {"rotation": sine(pace, 2, [12, 0, 0], [6, 0, 0], 0.25, 0.05)}
    air = {**arm, "root": {"position": sine(hover, 1, ZERO, [0, 1.6, 0])}, "arm_left": {"rotation": sine(hover, 1, [-10, 0, -16], [4, 0, 0])},
           "leg_left": {"rotation": sine(hover, 1, [8, 0, 0], [5, 0, 0])}, "leg_right": {"rotation": sine(hover, 1, [8, 0, 0], [-5, 0, 0])},
           "skirt_back": {"rotation": kf({0: [14, 0, 0]})}}
    return {"idle": clip(still, idle, loop=True), "walk": clip(pace, walk, loop=True), "hover": clip(hover, air, loop=True)}


def _death() -> dict:
    # her own curse: she struggles against it, then spins and shrinks from 1 to 3 s; only the hat keeps its size, comes down
    # with her and twitches, because something is under it
    first, last, small = 1.0, 3.0, 0.05
    arm = HOLD_KEYS
    held = {"chest": [-10, 0, 0], "head": [-16, 0, 0], "jaw": [28, 0, 0], **{bone: ZERO for bone in arm}}
    left = {**held, "arm_left": [-150, 0, -20], "arm_right": [-40, 0, 60], "chest": [-10, 0, 7]}
    right = {**held, "arm_left": [-40, 0, -60], "arm_right": [-150, 0, 20], "chest": [-10, 0, -7]}
    bones = poses({0: dict(arm), 0.25: left, 0.5: right, 0.75: left, first: right, 1.4: {**held, "arm_left": [-10, 0, -100], "arm_right": [-10, 0, 100]},
                   DEATH_SECONDS: {**held, "arm_left": [-10, 0, -100], "arm_right": [-10, 0, 100]}})
    size, back, turn = {0: [1, 1, 1]}, {0: [1, 1, 1]}, {0: ZERO, first: ZERO, last: [0, 1080, 0]}
    steps = 40
    for i in range(steps + 1):
        t = round(first + (last - first) * i / steps, 4)
        now = small ** (i / steps)
        size[t], back[t] = [round(now, 4)] * 3, [round(1 / now, 4)] * 3
    twitch = {0: ZERO, last: ZERO, 3.15: [0, 0, 9], 3.25: [0, 0, -7], 3.35: ZERO, 3.6: ZERO, 3.7: [8, 0, 8], 3.8: [-6, 0, -9], 3.9: [0, 0, 7], DEATH_SECONDS: ZERO}
    return clip(DEATH_SECONDS, {**bones, "root": {"rotation": kf(turn), "scale": kf(size)}, "hat": {"rotation": kf(twitch), "scale": kf(back)}},
                loop="hold_on_last_frame")


def _cackle() -> dict:
    # 2.1 s: doubled up in the smoke, then she throws herself back and laughs, belly and head shaking, one arm in the air
    arm = HOLD_KEYS
    bent = {**arm, "waist": [20, 0, 0], "chest": [26, 0, 0], "head": [20, 0, 0], "arm_left": [-50, 0, 30]}
    keys, t, sign = {0: {**arm}, 0.12: bent, 0.4: bent}, 0.6, 1
    while t < 1.8:
        keys[round(t, 2)] = {**arm, "waist": [-6 + 3 * sign, 0, 0], "chest": [-14 + 5 * sign, 0, 0], "head": [-18 + 7 * sign, 0, 0],
                             "jaw": [22 + 10 * sign, 0, 0], "arm_left": [-20, 0, -110 + 6 * sign]}
        t, sign = t + 0.12, -sign
    return clip(2.1, poses({**keys, 2.1: dict(arm)}))


def clips(base: dict) -> dict:
    return {**{name: _calm(name, value) for name, value in base.items()}, **_loops(), "cackle": _cackle(), "death": _death()}
