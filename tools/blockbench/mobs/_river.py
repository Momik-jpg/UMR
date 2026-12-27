"""Cod and salmon: the closed round fish body of _reef.Species with their own fins, hinges and jaw.

``fins`` = {bone: (polygon, parent)}; a fin belongs to one body segment. ``pivots`` keeps the hinges the
swim clips were written for. The lower jaw is a round part of its own under the snout.
"""
from __future__ import annotations

import math

from mobs import _form, _reef
from umr_mob import Bone, to_geo_hd


class RiverFish(_reef.Species):
    def __init__(self, sid, plan, fins: dict, pivots: dict, jaw: tuple, clips, **k):
        self._own_fins, self._pivots, self._jaw, self._clips = fins, pivots, jaw, clips
        self.abilities = k.pop("abilities")
        self.bounds = k.pop("bounds", (2, 1))
        super().__init__(sid, plan, **k)

    def _build_fins(self):
        super()._build_fins()
        for name in [n for n in self.fins if n.startswith(("fin_dorsal", "fin_anal"))]:
            del self.fins[name]
        for name, (poly, parent) in self._own_fins.items():
            self.fins[name] = (_reef.Fin([_reef.chaikin(list(poly))], self.body_at), parent)

    def bones(self) -> list[Bone]:
        out = super().bones()
        cy, cz, rx, ry, rz = self._jaw
        out.append(Bone("jaw", "head", (0, cy, cz + rz - 0.5), cubes=_form.blob(0, cy, cz, rx, ry, rz, 2.6)))
        for b in out:
            if b.name in self._pivots:
                b.pivot = self._pivots[b.name]
            elif b.name.startswith("fin_") and "pectoral" not in b.name and "pelvic" not in b.name:
                fin = self.fins[b.name][0].box
                b.pivot = (0, b.pivot[1], fin[1] + 0.5)
        return out

    def post_geo(self, geo: dict) -> None:
        desc = geo["minecraft:geometry"][0]["description"]
        geo.clear()
        geo.update(to_geo_hd(self.bones(), desc["identifier"], density=2, bounds=self.bounds,
                             sizes=(128, 256, 512), face_density=self.eye_density()))
        _form.finish(geo)

    def spec(self) -> dict:
        s = self.base_spec()
        del s["animation_prefix"], s["triggers"]
        return s | {"clips": lambda: _reef._own_bones(self._clips(), self.bones()), "bounds": self.bounds,
                    "min_contrast": (75, "soft round light: the darkest and lightest tones only cover a few texels"),
                    "abilities": self.abilities, "materials": [("*", self.material())]}


def leopard(p, cell: float, r: float, salt: int, keep: float = 0.85, mid: float = 4.0) -> float:
    """0 outside, else depth 0..1 inside of an irregular rounded spot (jittered cells in y and z)."""
    x, y, z = p
    y = math.atan2(y - mid, abs(x)) * 3.6 + mid         # measured round the body, so the spots wrap over the back
    best = 0.0
    a, b = math.floor(z / cell), math.floor(y / cell)
    for i in (a - 1, a, a + 1):
        for j in (b - 1, b, b + 1):
            if _reef.hash01(i + 90, j + 90, salt) > keep:
                continue
            cz = (i + 0.5 + 0.55 * (_reef.hash01(i + 9, j + 40, salt + 1) - 0.5)) * cell
            cy = (j + 0.5 + 0.55 * (_reef.hash01(i + 40, j + 9, salt + 2) - 0.5)) * cell
            rr = r * (0.75 + 0.5 * _reef.hash01(i + 70, j + 3, salt + 3))
            best = max(best, 1 - math.hypot(z - cz, y - cy) / rr)
    return best
