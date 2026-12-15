"""Remove z-fighting between cubes of one bone.

Two cubes of the same bone whose faces lie in the same plane and overlap flicker in game
(e.g. the two cubes of a plus-shaped fish body share their front and back faces). The smaller
cube is shrunk by INSET on every side (negative inflate), so the larger cube's face wins.
The UV layout and the texture do not change; 0.03 px is invisible at game distance.
"""
from __future__ import annotations

INSET = 0.03


def _box(c):
    inf = c.get("inflate", 0)
    lo = [c["origin"][k] - inf for k in range(3)]
    hi = [c["origin"][k] + c["size"][k] + inf for k in range(3)]
    return lo, hi


def coplanar_pairs(bone: dict) -> list[tuple[int, int]]:
    cs = bone.get("cubes", [])
    out = []
    for i in range(len(cs)):
        for j in range(i + 1, len(cs)):
            if cs[i].get("rotation") or cs[j].get("rotation"):
                continue
            (lo1, hi1), (lo2, hi2) = _box(cs[i]), _box(cs[j])
            for ax in range(3):
                o = [k for k in range(3) if k != ax]
                if all(min(hi1[k], hi2[k]) - max(lo1[k], lo2[k]) > 0.05 for k in o) and (
                        abs(lo1[ax] - lo2[ax]) < 0.01 or abs(hi1[ax] - hi2[ax]) < 0.01):
                    out.append((i, j))
                    break
    return out


def fix_zfight(geo: dict) -> int:
    """Shrink the smaller cube of every coplanar pair; returns the number of cubes changed."""
    changed = 0
    for bone in geo["minecraft:geometry"][0]["bones"]:
        for _ in range(3):  # a shrunk cube can meet a third one; repeat a few times
            pairs = coplanar_pairs(bone)
            if not pairs:
                break
            cs = bone["cubes"]
            done = set()
            for i, j in pairs:
                if i in done or j in done:
                    continue
                vol = [cs[k]["size"][0] * cs[k]["size"][1] * cs[k]["size"][2] for k in (i, j)]
                k = i if vol[0] <= vol[1] else j
                cs[k]["inflate"] = round(cs[k].get("inflate", 0) - INSET, 4)
                done.add(k)
                changed += 1
    return changed
