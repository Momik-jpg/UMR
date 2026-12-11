"""Shared rig pieces and motion for the UMR fish (living_cod, living_salmon, living_pufferfish).

Fish face -Z like every UMR model. A fish swims with a travelling wave: the front body barely
yaws, the rear body follows a quarter beat later and the tail fin another quarter later with the
largest swing (carangiform swimming, as in cod and salmon). Pectoral fins paddle while hovering
and fold against the flank when the fish swims fast. Out of water the fish lies on its side and
flops (vanilla rule: fish on land jump about), dead fish float belly up.

Clips: idle, walk (swimming), flop, attack, hurt, death; the pufferfish adds half and puff.
"""
from __future__ import annotations

import math

from umr_mob import clip, kf
from mobs._marine_motion import env, loop_track, track


def _w(ph: float, off: float = 0.0) -> float:
    return math.sin(2 * math.pi * (ph + off))


def swim(period: float, yaw: float, *, body: str = "body", rear: str | None = "body_back", tail: str = "tail",
         fins: tuple[str, ...] = ("fin_pectoral_left", "fin_pectoral_right"), fin_beat: float = 25.0,
         fin_fold: float = 0.0, extra: dict | None = None, bob: float = 0.0) -> dict:
    """Travelling wave along the body. ``yaw`` = tail swing in degrees; ``fin_fold`` folds the
    pectorals back (fast swimming), ``fin_beat`` is their paddle amplitude."""
    out: dict = {
        body: {"rotation": loop_track(period, lambda t: [0, yaw * 0.12 * _w(t / period), 0]),
               "position": loop_track(period, lambda t: [0, bob * _w(t / period, 0.25), 0])},
    }
    if rear:
        out[rear] = {"rotation": loop_track(period, lambda t: [0, yaw * 0.45 * _w(t / period, -0.2), 0])}
    out[tail] = {"rotation": loop_track(period, lambda t: [0, yaw * _w(t / period, -0.42), 0])}
    for name in fins:
        s = 1 if "_left" in name else -1
        out[name] = {"rotation": loop_track(period, lambda t, s=s: [0, -s * fin_fold, s * fin_beat * _w(t / period, 0.5 if s < 0 else 0)])}
    if extra:
        out.update(extra)
    return out


def flop(root: str = "root", tail: str = "tail", rear: str | None = "body_back", drop: float = 1.0,
         period: float = 0.6, height: float = 3.0) -> dict:
    """On land: lying on the left side, the fish arches and kicks itself up again and again."""
    up = env([(0, 0), (period * 0.18, height, "out"), (period * 0.45, 0, "in"), (period, 0)], period)
    out = {root: {"rotation": loop_track(period, lambda t: [0, 0, 90 + 8 * _w(t / period)]),
                  "position": loop_track(period, lambda t: [0, -drop + up(t), 0])},
           tail: {"rotation": loop_track(period, lambda t: [0, 38 * _w(t / period, 0.1), 0])}}
    if rear:
        out[rear] = {"rotation": loop_track(period, lambda t: [0, 22 * _w(t / period, 0.05), 0])}
    return clip(period, out, loop=True)


def hurt(body: str = "body", tail: str = "tail") -> dict:
    """A jolt: the body kinks away, the tail snaps the other way."""
    return clip(0.3, {
        body: {"rotation": kf({0: [0, 0, 0], 0.06: [-6, 18, 0], 0.16: [3, -8, 0], 0.3: [0, 0, 0]})},
        tail: {"rotation": kf({0: [0, 0, 0], 0.05: [0, -40, 0], 0.14: [0, 25, 0], 0.3: [0, 0, 0]})},
    })


def dart(body: str = "body", tail: str = "tail", rear: str | None = "body_back") -> dict:
    """'attack': a quick sideways dart (the school scatters, the pufferfish snaps)."""
    out = {body: {"rotation": kf({0: [0, 0, 0], 0.08: [0, -14, 0], 0.2: [0, 10, 0], 0.4: [0, 0, 0]}),
                  "position": kf({0: [0, 0, 0], 0.1: [0, 0, -1.5], 0.4: [0, 0, 0]})},
           tail: {"rotation": kf({0: [0, 0, 0], 0.08: [0, 45, 0], 0.18: [0, -40, 0], 0.28: [0, 20, 0], 0.4: [0, 0, 0]})}}
    if rear:
        out[rear] = {"rotation": kf({0: [0, 0, 0], 0.08: [0, 20, 0], 0.2: [0, -18, 0], 0.4: [0, 0, 0]})}
    return clip(0.4, out)


def death(root: str = "root", tail: str = "tail", lift: float = 2.0) -> dict:
    """Twitches, then rolls belly up and drifts a little upwards (dead fish float)."""
    roll = env([(0, 0), (0.15, -20, "out"), (0.8, 180, "io"), (1.2, 175, "io"), (1.5, 180, "io")])
    rise = env([(0, 0), (0.3, 0), (1.5, lift, "io")])
    return clip(1.5, {
        root: {"rotation": track(1.5, lambda t: [0, 0, roll(t)]),
               "position": track(1.5, lambda t: [0, rise(t), 0])},
        tail: {"rotation": track(1.5, lambda t: [0, 30 * math.sin(t * 22) * max(0.0, 1 - t / 0.7), 0])},
    }, loop="hold_on_last_frame")


EYE_DENSITY = 6  # texels per model pixel on the eye cubes: 12 x 12 on a 2 x 2 eye


def eye_density(extra: dict | None = None) -> dict:
    """Face densities for both eye cubes (sharp round eyes) plus any extra faces."""
    fd = {f"eye_{s}:{f}": EYE_DENSITY for s in ("left", "right") for f in ("west", "east", "north", "south", "up", "down")}
    fd.update(extra or {})
    return fd


def eye_pixel(u: float, v: float, *, skin: str, lid: str, ring: str, iris: tuple[str, str, str],
              pupil: str = "#0a0908", glint: str = "#fbf8ee") -> str:
    """One texel of a round fish eye on the outer face of a square eye cube.

    u runs from the front edge (0) to the back edge (1), v from the top (0) to the bottom (1).
    The corners take the head colour so the eye reads round; a dark ring and a heavier upper lid
    frame it; the iris (dark, mid, light) is shaded from the lid down; a round pupil sits slightly
    forward (the fish looks ahead) with a big glint up front and a small one behind."""
    du, dv = u - 0.5, v - 0.5
    d = math.hypot(du, dv) * 2
    if d > 1.0:
        return skin
    if d > 0.8 or (d > 0.62 and v < 0.3):
        return lid if v < 0.42 else ring
    if math.hypot(u - 0.3, v - 0.32) < 0.11:
        return glint
    if math.hypot(du + 0.04, dv) * 2 < 0.46:
        return "#3a3a40" if math.hypot(u - 0.62, v - 0.62) < 0.07 else pupil
    if v < 0.36:
        return iris[0]
    return iris[2] if v > 0.66 or (u > 0.62 and v > 0.5) else iris[1]
