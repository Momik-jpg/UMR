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


PECTORALS = ("fin_pectoral_left", "fin_pectoral_right")


def hurt(body: str = "body", tail: str = "tail", rear: str | None = "body_back", peduncle: str | None = "peduncle",
         fins: tuple[str, ...] = PECTORALS, gill: str | None = "gill_cover", jaw: str | None = None) -> dict:
    """A jolt that runs down the fish: the body kinks away, the rear body and the tail snap the
    other way a beat later (a whiplash, not one stiff bend), the pectorals flare out, the gill
    cover lifts and the mouth gapes."""
    out = {body: {"rotation": kf({0: [0, 0, 0], 0.06: [-6, 18, 0], 0.16: [3, -8, 0], 0.3: [0, 0, 0]})},
           tail: {"rotation": kf({0: [0, 0, 0], 0.05: [0, -40, 0], 0.14: [0, 25, 0], 0.22: [0, -8, 0], 0.3: [0, 0, 0]})}}
    if rear:
        out[rear] = {"rotation": kf({0: [0, 0, 0], 0.06: [0, -16, 0], 0.15: [0, 12, 0], 0.3: [0, 0, 0]})}
    if peduncle:
        out[peduncle] = {"rotation": kf({0: [0, 0, 0], 0.07: [0, -14, 0], 0.17: [0, 14, 0], 0.3: [0, 0, 0]})}
    for name in fins:
        s = 1 if "_left" in name else -1
        out[name] = {"rotation": kf({0: [0, 0, 0], 0.05: [0, s * 20, s * 30], 0.2: [0, s * 4, s * 6], 0.3: [0, 0, 0]})}
    if gill:
        out[gill] = {"scale": kf({0: [1, 1, 1], 0.06: [1.15, 1.05, 1], 0.2: [1.02, 1, 1], 0.3: [1, 1, 1]})}
    if jaw:
        out[jaw] = {"rotation": kf({0: [0, 0, 0], 0.05: [18, 0, 0], 0.2: [4, 0, 0], 0.3: [0, 0, 0]})}
    return clip(0.3, out)


def dart(body: str = "body", tail: str = "tail", rear: str | None = "body_back",
         fins: tuple[str, ...] = PECTORALS) -> dict:
    """'attack' (0.55 s, triggered as the bite lands): the fish coils back into an S, shoots forward
    with one tail stroke and folded fins, shakes the prey twice and brakes with spread fins."""
    z = [0, 0, 0]
    out = {body: {"rotation": kf({0: z, 0.05: [-4, 16, 0], 0.12: [9, -6, 0], 0.18: [6, 14, 6], 0.25: [5, -13, -6],
                                  0.32: [2, 7, 3], 0.42: [-3, -2, 0], 0.55: z}),
                  "position": kf({0: z, 0.05: [0, 0.2, 1.5], 0.12: [0, -0.2, -5], 0.25: [0, -0.1, -4], 0.4: [0, 0.2, -1], 0.55: z})},
           tail: {"rotation": kf({0: z, 0.05: [0, 42, 0], 0.12: [0, -48, 0], 0.19: [0, 34, 0], 0.27: [0, -28, 0], 0.36: [0, 16, 0], 0.55: z})}}
    if rear:
        out[rear] = {"rotation": kf({0: z, 0.05: [0, 24, 0], 0.12: [0, -26, 0], 0.19: [0, 16, 0], 0.27: [0, -14, 0], 0.36: [0, 8, 0], 0.55: z})}
    for name in fins:
        s = 1 if "_left" in name else -1
        out[name] = {"rotation": kf({0: z, 0.05: [0, s * 15, s * 20], 0.12: [0, s * -45, s * -10], 0.25: [0, s * -35, 0],
                                     0.36: [0, s * 30, s * 25], 0.55: z})}
    return clip(0.55, out)


def death(root: str = "root", tail: str = "tail", lift: float = 2.0, rear: str | None = "body_back",
          fins: tuple[str, ...] = PECTORALS, jaw: str | None = None) -> dict:
    """Twitches, then rolls belly up and drifts a little upwards (dead fish float). The whole rear
    body thrashes with the tail and slows down, the pectorals stop paddling and stand out stiffly,
    the mouth stays a little open."""
    roll = env([(0, 0), (0.15, -20, "out"), (0.8, 180, "io"), (1.2, 175, "io"), (1.5, 180, "io")])
    rise = env([(0, 0), (0.3, 0), (1.5, lift, "io")])
    fade = lambda t: max(0.0, 1 - t / 0.7)  # noqa: E731
    out = {root: {"rotation": track(1.5, lambda t: [0, 0, roll(t)]),
                  "position": track(1.5, lambda t: [0, rise(t), 0])},
           tail: {"rotation": track(1.5, lambda t: [0, 30 * math.sin(t * 22) * fade(t) + 6 * min(1.0, t / 0.8), 0])}}
    if rear:
        out[rear] = {"rotation": track(1.5, lambda t: [0, 14 * math.sin(t * 22 - 0.6) * fade(t) + 4 * min(1.0, t / 0.8), 0])}
    for name in fins:
        s = 1 if "_left" in name else -1
        out[name] = {"rotation": track(1.5, lambda t, s=s: [0, s * 10 * min(1.0, t / 0.6), s * (22 * min(1.0, t / 0.6)
                                                            + 10 * math.sin(t * 30) * fade(t))])}
    if jaw:
        out[jaw] = {"rotation": track(1.5, lambda t: [10 * min(1.0, t / 0.5), 0, 0])}
    return clip(1.5, out, loop="hold_on_last_frame")


EYE_DENSITY = 3  # texels per model pixel on the eye cubes: a 6 x 6 fish eye on a 2 x 2 eye


def eye_density(extra: dict | None = None) -> dict:
    """Face densities for both eye cubes plus any extra faces."""
    fd = {f"eye_{s}:{f}": EYE_DENSITY for s in ("left", "right") for f in ("west", "east", "north", "south", "up", "down")}
    fd.update(extra or {})
    return fd


def eye_pixel(u: float, v: float, *, skin: str, ring: str, pupil: str = "#0c0a08", glint: str = "#e8e4d8") -> str:
    """One texel of a plain fish eye, the shared UMR fish style (6 x 6 texels on the outer face).

    u runs from the front edge (0) to the back edge (1), v from the top (0) to the bottom (1).
    Skin-coloured corners round it off, a thin coloured ring (gold on most fish) frames a big
    4 x 4 black pupil with one glint texel up front: a mob's fish eye, no white sclera, no iris."""
    iu, iv = min(5, int(u * 6)), min(5, int(v * 6))
    edge_u, edge_v = iu in (0, 5), iv in (0, 5)
    if edge_u and edge_v:
        return skin
    if edge_u or edge_v:
        return ring
    if iu == 1 and iv == 1:
        return glint
    return pupil


# ---------------------------------------------------------------- shared fish colouring
def texel(v: float) -> int:
    """Index of the 0.5 px texel that contains v."""
    return math.floor(v * 2 + 1e-4)


def colour(rgba, *, light: float = 1.0, saturation: float = 1.0, cool: float = 0.0):
    """Brightness, saturation and a cool tint (0..1, toward deep-water blue) of one colour."""
    r, g, b, a = rgba
    grey = 0.3 * r + 0.59 * g + 0.11 * b
    out = []
    for c, water in ((r, 22), (g, 44), (b, 92)):
        c = grey + (c - grey) * saturation
        out.append(max(0, min(255, round((c + (water - c) * cool) * light))))
    return (*out, a)


def scale_row(z: float, y: float) -> float:
    """Staggered scales, four texels long and two high: a lit front edge and a shaded rear edge."""
    row = texel(y) // 2
    k = (texel(z) + 2 * (row % 2)) % 4
    if k == 3:
        return 0.91
    return 1.05 if k == 0 and texel(y) % 2 else 1.0
