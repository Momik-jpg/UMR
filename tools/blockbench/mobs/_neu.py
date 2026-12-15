"""Shared helpers for the clean-sheet mobs (2026-12-15: every mob rebuilt from nothing as A, B, C).

``fix_zfight`` removes coplanar overlapping faces (z-fighting) automatically: where two opaque cubes
share a face plane facing the same way, the smaller cube is shrunk by a few hundredths of a pixel
(negative inflate), which the eye never sees but the depth buffer does. Cubes on rotated bones are
compared in their own bone's frame only when both bones have the same chain of rest rotations.
"""
from __future__ import annotations

from umr_mob import Bone


def _chain(bones: dict, name: str) -> tuple:
    out = []
    while name:
        b = bones[name]
        out.append((b.pivot, tuple(b.rotation)) if any(b.rotation) else None)
        name = b.parent
    return tuple(r for r in out if r)


def _bounds(c) -> tuple:
    (o, s), inf = c[:2], (c[2] if len(c) > 2 else 0.0)
    return [o[i] - inf for i in range(3)], [o[i] + s[i] + inf for i in range(3)], inf


def fix_zfight(bones: list[Bone], step: float = 0.03, passes: int = 6) -> list[Bone]:
    by = {b.name: b for b in bones}
    for _ in range(passes):
        cubes = []
        for b in bones:
            ch = _chain(by, b.name)
            for i, c in enumerate(b.cubes):
                lo, hi, inf = _bounds(c)
                if inf > 0:
                    continue                      # overlay shells are transparent where unpainted
                vol = (hi[0] - lo[0]) * (hi[1] - lo[1]) * (hi[2] - lo[2])
                cubes.append((b, i, ch, lo, hi, vol))
        hit = set()
        for k, (b, i, ch, lo, hi, vol) in enumerate(cubes):
            for b2, i2, ch2, lo2, hi2, vol2 in cubes[k + 1:]:
                if ch != ch2:
                    continue
                for ax in range(3):
                    o = [a for a in range(3) if a != ax]
                    if not all(min(hi[a], hi2[a]) - max(lo[a], lo2[a]) > 0.05 for a in o):
                        continue
                    if abs(lo[ax] - lo2[ax]) < 0.01 or abs(hi[ax] - hi2[ax]) < 0.01:
                        hit.add((b2.name, i2) if vol2 <= vol else (b.name, i))
                        break
        if not hit:
            return bones
        for name, i in hit:
            b = by[name]
            c = b.cubes[i]
            inf = c[2] if len(c) > 2 else 0.0
            b.cubes[i] = (c[0], c[1], round(inf - step, 3))
    return bones
