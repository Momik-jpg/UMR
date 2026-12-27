"""Find z-fighting in the worn True Path armour: painted faces that look the same way and lie in (almost) the same plane
where they overlap and nothing covers them, in player-model space with the limbs at rest. Leaves and feathers that merely
cross each other at an angle are fine: they share a line, not an area. Run from the repo root:
    python tools/armor_graphics/audit_coplanar.py [--eps 0.03]
Exit code 1 when any pair is found."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_true_path_worn as W  # noqa: E402
from worn_smith import BONE_AT, NORMAL, grid_of  # noqa: E402

GRID = np.meshgrid(np.linspace(0.04, 0.96, 9), np.linspace(0.04, 0.96, 9))


class Face:
    """One painted face in player space: sample points, normal and the size of its rectangle."""

    def __init__(self, slot, cube, name):
        R, off = cube.frame()
        self.off, self.R = off + np.array(BONE_AT[cube.bone], float), R
        self.slot, self.cube, self.name = slot, cube, name
        self.points = grid_of(cube, name, 0, 0, GRID).reshape(-1, 3) @ R.T + self.off
        self.normal = R @ np.array(NORMAL[name], float)
        self.low, self.high = self.points.min(0), self.points.max(0)

    def within(self, points, slack):
        """Which points lie in the box of this face; with ``slack`` below 0 only those well inside."""
        q = (points - self.off) @ self.R
        lo = np.array(self.cube.box[:3])
        return np.all((q > lo - slack) & (q < lo + np.array(self.cube.dims) + slack), -1)

    def covers(self, points):
        """Which points lie in front of or behind the rectangle of this face."""
        q = (points - self.off) @ self.R
        lo, across = np.array(self.cube.box[:3]), np.array(NORMAL[self.name]) == 0
        return np.all(((q > lo) & (q < lo + np.array(self.cube.dims)))[:, across], -1)


def audit(eps=0.03):
    hits = []
    for set_name, per_slot in W.build().slots.items():
        faces = [Face(slot, c, f) for slot, cubes in per_slot.items() if slot != "CROWN" for c in cubes for f in c.skin]
        normals = np.array([f.normal for f in faces])
        low, high = np.array([f.low for f in faces]), np.array([f.high for f in faces])
        solids = {id(f.cube): f for f in faces if not f.cube.hollow}.values()
        for i, a in enumerate(faces):
            near = (normals @ a.normal > 0.999) & np.all(low <= a.high + eps, 1) & np.all(high >= a.low - eps, 1)
            for j in np.flatnonzero(near):
                b = faces[j]
                if j <= i or a.cube is b.cube:
                    continue
                for one, other in ((a, b), (b, a)):
                    gap = np.abs((one.points - other.points[0]) @ other.normal)
                    over = other.covers(one.points)
                    both = one.points[over & (gap < eps)]
                    if len(both) * 4 < max(1, over.sum()):
                        continue
                    seen = np.ones(len(both), bool)
                    for s in solids:
                        if s.cube is not a.cube and s.cube is not b.cube:
                            seen &= ~s.within(both, -0.01)
                    if seen.any():
                        hits.append((set_name, a.slot, a.cube.name, b.slot, b.cube.name, a.name, round(float(gap.min()), 3)))
                        break
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eps", type=float, default=0.03)
    hits = audit(ap.parse_args().eps)
    for h in hits:
        print("%-9s %-10s %-28s %-10s %-28s face=%-5s gap=%s" % h)
    print(f"{len(hits)} coplanar overlapping face pairs")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
