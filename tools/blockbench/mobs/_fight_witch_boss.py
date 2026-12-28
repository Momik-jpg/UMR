"""Clips of the witch boss in the manner of the vanilla witch and evoker (merged into its clips by build_mob.py).

Hat, hair, sleeves, belt and fingers stay still; while she casts only her raised arms wave, on a plain sine.
"""
from __future__ import annotations

from umr_mob import clip, kf

from mobs._vanilla import DEATH_SECONDS, dying, sine, without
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
    # she is torn upwards: arms spread, head back, legs hanging, trembling until the burst
    arm = HOLD_KEYS
    pose = {"chest": (ZERO, [-14, 0, 0]), "waist": (ZERO, [-8, 0, 0]), "head": (ZERO, [-20, 0, 0]), "jaw": (ZERO, [26, 0, 0]),
            "arm_left": (ZERO, [-10, 0, -80]), "arm_right": (arm["arm_right"], [-10, 0, 80]), "leg_left": (ZERO, [10, 0, 0]),
            "leg_right": (ZERO, [10, 0, 0]), "skirt_back": (ZERO, [14, 0, 0]),
            **{bone: (rest, ZERO) for bone, rest in arm.items() if bone != "arm_right"}}
    shake = {"chest": [0, 0, 6], "head": [0, 10, 0], "arm_left": [0, 0, 12], "arm_right": [0, 0, 12], "leg_left": [14, 0, 0], "leg_right": [-14, 0, 0]}
    return clip(DEATH_SECONDS, dying(pose, shake), loop="hold_on_last_frame")


def clips(base: dict) -> dict:
    return {**{name: _calm(name, value) for name, value in base.items()}, **_loops(), "death": _death()}
