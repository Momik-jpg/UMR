"""Shared parts of the farm animals (pig, cow, sheep): legs, coat tones and gaits, density 2, faces -Z, left = +X.

* ``legs``      four jointed legs, thigh and shin with a hoof, planted by the gait solver,
* ``Coat``      a colour ramp from light to dark with tufted borders between two tones,
* ``quad_clips``  idle, walk, run, graze, hurt and death for an animal on hooves; the numbers per animal come from
                  its own module, so a cow plods and a pig trots.
"""
from __future__ import annotations

import math

from mobs._fk_gait import Rig, eased, lift_root, plant_walk
from mobs._folk import tag
from surface import hash01, hexc
from umr_mob import Bone, box, clip, cycle, kf, wave

LEGS = ("leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right")
Z = [0, 0, 0]


def t(v: float) -> int:
    """Texel index of a model coordinate."""
    return math.floor(v * 2 + 1e-6)


def legs(x: float, front: dict, back: dict, kind: str = "coat", shin: str = "shin") -> list[Bone]:
    """``front`` / ``back``: z (middle), hip, knee (heights), thigh and foot (width, depth)."""
    out = []
    for side, s in (("left", 1), ("right", -1)):
        for label, d in (("front", front), ("back", back)):
            (tw, td), (fw, fd), zc = d["thigh"], d["foot"], d["z"]
            up = f"leg_{label}_{side}"
            out += [Bone(up, "body", (s * x, d["hip"], zc), cubes=tag(kind, box(s * x - tw / 2, d["knee"] - 0.5, zc - td / 2, tw, d["hip"] - d["knee"] + 1.5, td))),
                    Bone(f"{up}_lower", up, (s * x, d["knee"], zc), cubes=tag(shin, box(s * x - fw / 2, 0, zc - fd / 2, fw, d["knee"] + 0.5, fd)))]
    return out


class Coat:
    """``ramp`` runs from the lightest to the darkest tone."""

    def __init__(self, *ramp: str) -> None:
        self.ramp = ramp

    def __call__(self, k: float, a: float = 0.0, b: float = 0.0, soft: bool = True):
        """Tone k; with ``soft`` the borders between two tones step in tufts two texels wide."""
        if soft:
            h = hash01(t(a) // 2, t(b) // 3, 7)
            k += 0.45 if h > 0.66 else -0.35 if h < 0.18 else 0
        return hexc(self.ramp[max(0, min(len(self.ramp) - 1, math.floor(k)))])


def along(p, n) -> float:
    return p[0] if abs(n[2]) > 0.5 else p[2]


def eye(p, n, *, top: float, front: float, half: float, colours, rows: int = 2):
    """Vanilla's two texel wide eye at the edge of the face: dark outside, a light spot inside; it reaches round the
    corner of the head by one texel. None beside the eye. ``colours`` = (pupil, white, lid)."""
    r = t(top - p[1])
    if not -1 <= r < rows:
        return None
    if n[2] < -0.5 and p[2] < front + 0.3:
        c = t(half - abs(p[0]))
    elif abs(n[0]) > 0.5 and p[2] < front + 0.5:
        c = 0
    else:
        return None
    if r == -1:
        return hexc(colours[2]) if 0 <= c < 3 else None
    return hexc(colours[0] if c in (0, 1) else colours[1]) if 0 <= c < 3 else None


def _ears(fn) -> dict:
    return {f"ear_{side}": {"rotation": fn(s)} for side, s in (("left", 1), ("right", -1))}


def quad_clips(bones, *, walk, run, graze, tail: float = 8.0, nod: float = 2.0, tails=("tail",), jaw: bool = True) -> dict:
    """``walk`` / ``run`` = (period, duty, stride, fold); ``graze`` = (neck angle, head angle) of the lowered head.
    An animal without a neck bone lowers its head alone."""
    rig = Rig(bones)
    neck = "neck" in rig.bones
    bend = {leg: 1 if "front" in leg else -1 for leg in LEGS}
    chain = {leg: f"{leg}_lower" for leg in LEGS}

    def head(neck_keys, head_keys):
        return {**({"neck": {"rotation": neck_keys}} if neck else {}), "head": {"rotation": head_keys}}

    def swish(period, up, beats=1):
        return {b: {"rotation": cycle(period, 16, lambda ph, k=k: [up * (1 if k == 0 else 0.3), 0, tail * (1 + 0.5 * k) * wave(beats * ph, -0.14 * k)])}
                for k, b in enumerate(tails)}

    def chew(length, start, end, step=0.36):
        keys, a = {0: Z, start: Z}, start
        while jaw and a + step < end:
            keys.update({a + step * 0.5: [7, 0, 0], a + step: [1, 0, 0]})
            a += step
        keys.update({min(end + 0.1, length - 0.05): Z, length: Z})
        return {"jaw": {"rotation": kf(keys)}} if jaw else {}

    # idle (6 s): slow breath, a look to both sides, chewing, one ear after the other flicks a fly away
    p = 6.0
    idle = {"body": {"scale": cycle(3.0, 12, lambda ph: [1 + 0.012 * wave(ph), 1 + 0.008 * wave(ph), 1])},
            **head(cycle(p, 24, lambda ph: [nod * wave(2 * ph), 4 * wave(ph), 0]),
                   eased({0: Z, 0.8: Z, 1.4: [2, 14, 3], 2.6: [2, 14, 3], 3.2: Z, 3.9: [-2, -12, -2], 5.0: [-2, -12, -2], 5.6: Z, p: Z})),
            **chew(p, 0.4, 3.0),
            "ear_left": {"rotation": kf({0: Z, 1.8: Z, 1.88: [0, 0, 22], 2.0: [0, 0, -6], 2.1: [0, 0, 18], 2.25: Z, p: Z})},
            "ear_right": {"rotation": kf({0: Z, 4.3: Z, 4.38: [0, 0, -22], 4.5: [0, 0, 6], 4.6: [0, 0, -18], 4.75: Z, p: Z})},
            **swish(p, 0, 2)}

    # walk: a four-beat walk, the head nods with every fore step
    w, duty, stride, fold = walk
    go = {"body": {"rotation": cycle(w, 16, lambda ph: [0.6 * wave(2 * ph), 0, 1.4 * wave(ph, 0.2)])},
          **head(cycle(w, 16, lambda ph: [nod * wave(2 * ph, 0.1), 0, 0]), cycle(w, 16, lambda ph: [-0.6 * nod * wave(2 * ph, 0.2), 0, -1.2 * wave(ph, 0.2)])),
          **_ears(lambda s: cycle(w, 12, lambda ph: [0, 0, s * 5 * wave(2 * ph, 0.3)])), **swish(w, 4)}
    plant_walk(rig, go, chain, w, duty=duty, stride=stride, fold=fold, bend=bend, steps=20,
               phases={"leg_back_left": 0.0, "leg_front_left": 0.25, "leg_back_right": 0.5, "leg_front_right": 0.75})

    # run: a rocking gallop, ears back, tail up
    r, duty, stride, fold = run
    flee = {"body": {"rotation": cycle(r, 20, lambda ph: [5 * wave(ph, 0.12), 0, 0.8 * wave(ph, 0.4)])},
            **head(cycle(r, 20, lambda ph: [4 - 5 * wave(ph, 0.1), 0, 0]), cycle(r, 20, lambda ph: [-4 - 3 * wave(ph, 0.05), 0, 0])),
            **_ears(lambda s: cycle(r, 12, lambda ph: [0, s * 26, s * (12 + 6 * wave(ph, 0.3))])), **swish(r, 38)}
    plant_walk(rig, flee, chain, r, duty=duty, stride=stride, fold=fold, bend=bend, steps=20, hop=0.9,
               phases={"leg_back_left": 0.75, "leg_back_right": 0.66, "leg_front_left": 0.25, "leg_front_right": 0.16})

    # graze (3 s): the muzzle goes down to the grass, tears and chews, comes up again
    g, (gn, gh) = 3.0, graze
    down = {0.55: 1, 0.9: 0.88, 1.15: 1, 1.45: 0.86, 1.7: 1, 2.0: 0.9, 2.3: 1}
    eat = {"body": {"rotation": eased({0: Z, 0.55: [2, 0, 0], 2.3: [2, 0, 0], g: Z})},
           **head(eased({0: Z, **{k: [gn * v, 0, 0] for k, v in down.items()}, g: Z}),
                  eased({0: Z, **{k: [gh * v, 6 * (-1) ** i * (v < 1), 0] for i, (k, v) in enumerate(down.items())}, g: Z})),
           **chew(g, 0.6, 2.4, 0.3), **swish(g, 0, 2)}

    # hurt (0.35 s) and death (1 s, holds): a flinch; the legs fold, the animal rolls onto its side
    hurt = {"body": {"rotation": eased({0: Z, 0.07: [-3, 4, 2], 0.2: [1.5, -2, -1], 0.35: Z})},
            **head(eased({0: Z, 0.07: [-8, -8, 0], 0.2: [3, 3, 0], 0.35: Z}), eased({0: Z, 0.07: [-10, -6, 6], 0.2: [3, 2, -1], 0.35: Z})),
            **({"jaw": {"rotation": eased({0: Z, 0.07: [20, 0, 0], 0.35: Z})}} if jaw else {}),
            **_ears(lambda s: eased({0: Z, 0.07: [0, s * 30, s * 10], 0.35: Z}))}
    fall = {"root": {"rotation": eased({0: Z, 0.25: [0, 0, -4], 0.5: [0, 0, 40], 0.72: [0, 0, 90], 0.82: [0, 0, 86], 1.0: [0, 0, 89]}, 1),
                     "position": kf({0: Z, 1.0: Z})},
            "body": {"rotation": eased({0: Z, 0.25: [6, 0, 0], 0.72: [1, 0, 0], 1.0: [1, 0, 0]})},
            **head(eased({0: Z, 0.2: [-10, 0, 0], 0.8: [14, 0, 0], 1.0: [12, 0, 0]}), eased({0: Z, 0.2: [-10, 0, 0], 0.8: [8, 0, 0], 1.0: [6, 0, 0]}))}
    for side, s in (("left", 1), ("right", -1)):
        fall[f"leg_front_{side}"] = {"rotation": eased({0: Z, 0.25: [-18, 0, 0], 0.6: [-12, 0, s * 3], 1.0: [-16, 0, s * 4]})}
        fall[f"leg_front_{side}_lower"] = {"rotation": eased({0: Z, 0.25: [50, 0, 0], 0.7: [28, 0, 0], 1.0: [30, 0, 0]})}
        fall[f"leg_back_{side}"] = {"rotation": eased({0: Z, 0.3: [-4, 0, 0], 0.7: [10, 0, s * 2], 1.0: [13, 0, s * 3]})}
        fall[f"leg_back_{side}_lower"] = {"rotation": eased({0: Z, 0.7: [-14, 0, 0], 1.0: [-16, 0, 0]})}
    lift_root(rig, fall, 1.0)
    return {"idle": clip(p, idle, loop=True), "walk": clip(w, go, loop=True), "run": clip(r, flee, loop=True),
            "graze": clip(g, eat), "hurt": clip(0.35, hurt), "death": clip(1.0, fall, loop="hold_on_last_frame")}
