"""Four-legged animals of UMR Core: the stiff vanilla legs and a vanilla gait, everything else from the Complete clips."""
from __future__ import annotations

import json
import math

from core_mobs._vanilla import MAIN_ANIMATIONS, Z, clip, fall_clip, kf, rot
from umr_mob import Bone, box, cycle, wave

SIDES = (("left", 1), ("right", -1))
LEGS = tuple((f"leg_{part}_{side}", s * d) for part, d in (("front", 1), ("back", -1)) for side, s in SIDES)


def ramp(coat) -> tuple[str, ...]:
    """The tones of a Complete coat from dark to light, the way ``tone`` wants them."""
    return tuple(reversed(getattr(coat, "ramp", coat)))


def legs(x: float, z_front: float, z_back: float, height: int, size: int = 4, kind: str = "leg", parent: str = "body") -> list[Bone]:
    """Four square legs, ``x`` the middle of a left leg."""
    return [Bone(f"leg_{part}_{side}", parent, (s * x, height, z), cubes=[(kind, box(s * x - size / 2, 0, z - size / 2, size, height, size))])
            for part, z in (("front", z_front), ("back", z_back)) for side, s in SIDES]


def swing(speed: float, period: float, hip: float) -> float:
    """Degrees a leg swings to each side so that its foot keeps up with ``speed`` blocks/s (the value in the entity class)."""
    return min(58.0, math.degrees(speed * 16 * period / (4 * hip)))


def gait(period: float, angle: float, extra: dict, hop: float = 0.0) -> dict:
    out = {"head": rot({0: Z, period: Z}), **extra, **{leg: {"rotation": cycle(period, 16, lambda ph, k=k: [k * angle * wave(ph, 0.25), 0, 0])} for leg, k in LEGS}}
    if hop:
        out["body"] = {"position": cycle(period, 16, lambda ph: [0, hop * abs(wave(ph)), 0])}
    return clip(period, out, loop=True)


def carried(mob: str, bones: list[Bone], skip: tuple[str, ...] = ()) -> dict:
    """Every clip of the Complete model, cut down to the bones this body has."""
    have, out = {b.name for b in bones}, {}
    source = json.loads((MAIN_ANIMATIONS / f"{mob}.animation.json").read_text(encoding="utf-8"))["animations"]
    for full, c in source.items():
        name = full.rsplit(".", 1)[1]
        if name not in skip:
            kept = {b: ch for b, ch in c["bones"].items() if b in have}
            kept.setdefault("head", rot({0: Z}))
            out[name] = {**c, "bones": kept}
    return out


def quad(mob: str, bones: list[Bone], hip: float, walk: tuple[float, float], run: tuple[float, float], graze: tuple[float, float, float] | None = None,
         lift: float = 5.0, tail: str | None = "tail") -> dict:
    """``walk`` / ``run`` = (period, blocks/s), ``graze`` = (how far the head sinks, how far it comes forward, its angle)."""
    out = carried(mob, bones, ("walk", "run", "death") + (("graze",) if graze else ()))
    wag = lambda p, up, side: {tail: {"rotation": cycle(p, 16, lambda ph: [up, 0, side * wave(ph)])}} if tail else {}  # noqa: E731
    out["walk"] = gait(walk[0], swing(walk[1], walk[0], hip), wag(walk[0], 3, 6))
    out["run"] = gait(run[0], swing(run[1], run[0], hip), wag(run[0], 24, 5), 0.6)
    out["death"] = fall_clip(1.0, lift)
    if graze:
        down, ahead, angle = graze
        bite = {0.5: 1, 0.8: 0.8, 1.1: 1, 1.4: 0.8, 1.7: 1, 2.0: 0.8, 2.4: 1}
        neck = "neck" if any(b.name == "neck" for b in bones) else "head"
        out["graze"] = clip(3.0, {"head": rot({0: Z, 3.0: Z}), neck: {"position": kf({0: Z, 0.5: [0, -down, -ahead], 2.4: [0, -down, -ahead], 3.0: Z}),
                                           "rotation": kf({0: Z, **{k: [angle * v, 0, 0] for k, v in bite.items()}, 3.0: Z})}})
    return out
