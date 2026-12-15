"""Small toolkit for the hand-built clean-sheet mobs (2026-12-15): rig (bone names, pivots, rest
rotations) of the current mob, cube lookup for painters, colour ramps and the spec wrapper that
reuses the current mob's clips."""
from __future__ import annotations

import colorsys
import importlib
import json
import math
from pathlib import Path

from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror  # noqa: F401  (re-exported for the mob modules)

ROOT = Path(__file__).resolve().parents[3]
D = 2


def rig(mob: str) -> dict:
    """name -> (parent, pivot, rotation) of the current mob's built geo."""
    g = json.loads((ROOT / "Modelle" / "Blockbench" / mob / f"{mob}.geo.json").read_text())["minecraft:geometry"][0]
    return {b["name"]: (b.get("parent"), tuple(b.get("pivot", [0, 0, 0])), tuple(b.get("rotation", [0, 0, 0])))
            for b in g["bones"]}


def build(mob: str, cubes: dict) -> list[Bone]:
    """Bones of the current rig with new cubes (missing names get none)."""
    r = rig(mob)
    return fix_zfight([Bone(n, p, piv, rotation=rot, cubes=cubes.get(n, [])) for n, (p, piv, rot) in r.items()])


def t(v: float) -> int:
    return math.floor(v * D + 1e-6)


def shade(c: str, k: float = 1.0, sat: float = 1.0, hue: float = 0.0) -> tuple:
    r, g, b = [v / 255 for v in hexc(c)[:3]]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = max(0.0, min(0.97, l * k))
    s = max(0.0, min(1.0, s * sat))
    return hexc("#%02x%02x%02x" % tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb((h + hue) % 1, l, s)))


class Cubes:
    """Finds the (smallest) cube of a bone that contains a surface point."""

    def __init__(self, bones_fn):
        self.fn, self.cache = bones_fn, {}

    def __call__(self, key, bone, p):
        if key not in self.cache:
            self.cache[key] = {b.name: [(c[0], tuple(c[0][i] + c[1][i] for i in range(3)), j)
                                        for j, c in enumerate(b.cubes)] for b in self.fn(key)}
        best = None
        for lo, hi, j in self.cache[key].get(bone, []):
            if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
                v = (hi[0] - lo[0] + .01) * (hi[1] - lo[1] + .01) * (hi[2] - lo[2] + .01)
                if best is None or v < best[3]:
                    best = (lo, hi, j, v)
        if best is None:
            lo, hi, j = self.cache[key][bone][0]
            return lo, hi, j
        return best[:3]


def spec(old_mob: str, style: str, name_de: str, bones_fn, paint_fn, **extra) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    old = importlib.import_module(f"mobs.{old_mob}").SPEC
    s = {"name": f"{old_mob} ({style.upper()})", "name_de": f"{name_de} {style.upper()} ({label})",
         "faction": old.get("faction", "Living"),
         "summary": f"Vergleichsmodell: {name_de} von null, Fassung {style.upper()} ({label}).", "abilities": [],
         "sounds": [], "bones": lambda: bones_fn(style), "clips": old["clips"], "scale": old.get("scale", 1.0),
         "bounds": old.get("bounds", (2, 2)), "density": D, "animation_prefix": old_mob,
         "materials": [("*", surface_material(lambda b, p, n: _fix(paint_fn(style, b, p, n))))],
         "contact_shadow": {"radius": 3.0} if style != "b" else None}
    for k in ("triggers", "clips_absolute"):
        if old.get(k):
            s[k] = old[k]
    s.update(extra)
    return s


def _fix(c):
    if isinstance(c, str):
        return hexc(c)
    if isinstance(c, tuple) and len(c) == 2 and isinstance(c[0], str):
        return (hexc(c[0]), c[1])
    return c


__all__ = ["Bone", "box", "mirror", "rig", "build", "t", "shade", "Cubes", "spec", "hash01", "hexc", "D"]
