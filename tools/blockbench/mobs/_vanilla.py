"""Vanilla-style clips for the bosses: stiff whole-part poses, plain sine loops, no secondary wobble.

The Ender Dragon and the Wither move like that: one clear pose announces an attack, the strike is fast, then the
pose is let go again. Nothing whips or settles. Every boss has a death of its own, all of them DEATH_SECONDS long.
"""
from __future__ import annotations

import math

from umr_mob import kf
from mobs._fk_gait import eased

DEATH_SECONDS = 4.0      # BossDeath.TICKS


def sine(length: float, waves: int, base, swing, phase: float = 0.0, step: float = 0.1) -> dict:
    """Closed loop: ``base`` plus ``swing`` times a sine that runs ``waves`` times per loop."""
    steps = max(8 * waves, round(length / step))
    return kf({round(length * i / steps, 4): [round(b + s * math.sin(2 * math.pi * (waves * i / steps + phase)), 3)
                                              for b, s in zip(base, swing)] for i in range(steps + 1)})


def poses(keys: dict, rest: dict | None = None) -> dict:
    """{second: {bone: rotation, "bone@position": ..., "bone@scale": ...}} -> bone tracks.

    A bone that a pose does not name is at rest there (``rest``: rotations that are not zero).
    """
    rest = rest or {}
    out: dict = {}
    for name in sorted(set().union(*keys.values())):
        bone, _, channel = name.partition("@")
        still = [1, 1, 1] if channel == "scale" else list(rest.get(bone, [0, 0, 0]))
        out.setdefault(bone, {})[channel or "rotation"] = eased({t: list(pose.get(name, still)) for t, pose in keys.items()})
    return out


def without(clip_: dict, prefixes: tuple) -> dict:
    """The clip without the bones whose names start with one of ``prefixes`` (they stay at rest)."""
    return {**clip_, "bones": {bone: track for bone, track in clip_["bones"].items() if not bone.startswith(prefixes)}}
