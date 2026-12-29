"""Silverfish and endermites of UMR Core: short boxes in a row that wriggle like the vanilla ones."""
from __future__ import annotations

import math

from core_mobs._vanilla import Z, clip, kf, rot
from umr_mob import Bone, box, cycle


def segments(sizes, z0: float = -3.5) -> list[Bone]:
    """One bone per (width, height, length), from the head back; the boxes stand on the ground."""
    out, z = [Bone("root", None, (0, 0, 0)), Bone("body", "root", (0, 0, 0))], z0
    for i, (w, h, d) in enumerate(sizes):
        out.append(Bone("head" if i == 0 else f"segment_{i}", "body", (0, 0, z + d / 2), cubes=[("skin", box(-w / 2, 0, z, w, h, d))]))
        z += d
    return out


def wriggle(names: list[str], period: float, turn: float, side: float, centre: int = 2) -> dict:
    """Every segment turns and slides a little later than the one before it; the thick middle hardly moves."""
    out = {}
    for i, name in enumerate(names):
        far = abs(i - centre)
        out[name] = {"rotation": cycle(period, 12, lambda ph, i=i, f=far: [0, turn * (1 + f) * math.cos(2 * math.pi * (ph + 0.075 * i)), 0]),
                     "position": cycle(period, 12, lambda ph, i=i, f=far: [side * f * math.sin(2 * math.pi * (ph + 0.075 * i)), 0, 0])}
    return out


def clips(names: list[str], move: str, turn: float, side: float, height: float, hurt: float, death: float) -> dict:
    roll = {i * 0.1: [0, 0, 180 * math.sqrt(i / 6)] for i in range(7)}
    return {
        "idle": clip(1.4, wriggle(names, 1.4, turn * 0.6, side * 0.6), loop=True),
        move: clip(0.35, wriggle(names, 0.35, turn, side), loop=True),
        "attack": clip(0.3, {"body": {"position": kf({0: Z, 0.05: [0, 0, 1], 0.12: [0, 1, -3], 0.3: Z}), "rotation": kf({0: Z, 0.05: [6, 0, 0], 0.12: [-10, 0, 0], 0.3: Z})}}),
        "hurt": clip(hurt, {"body": rot({0: Z, 0.08: [0, 10, 0], 0.16: [0, -8, 0], hurt: Z})}),
        "death": clip(death, {"root": {"rotation": kf({**roll, death: [0, 0, 180]}), "position": kf({t: [0, height * v[2] / 180, 0] for t, v in roll.items()} | {death: [0, height, 0]})}},
                      loop="hold_on_last_frame"),
    }
