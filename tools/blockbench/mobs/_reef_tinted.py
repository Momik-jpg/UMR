"""Painting for the tinted UMR tropical fish (living_tropical_fish = vanilla shape A, _large = shape B).

Vanilla tints the tropical fish: a white base texture times the base colour, a white pattern texture
times the pattern colour (16 x 16 colours, 6 patterns per shape = 3072 looks). UMR keeps that system
so every vanilla fish keeps its colours and its pattern after the Core replacement:

* ``<id>.png``            greyscale body, tinted with the base colour. It is light on purpose so dark dyes
                          stay readable; scales, gill cover, fin rays and the round light are baked in.
* ``<id>_<pattern>.png``  the pattern as an alpha mask with the same shading, tinted with the pattern colour.
* ``<id>_face.png``       the eyes, never tinted.

The patterns keep the vanilla names and their idea (kob = two-tone front, sunstreak = flank stripe, ...),
painted from where a texel sits on the model so they run over the cube edges.
"""
from __future__ import annotations

from typing import Callable

from surface import hash01, surface_material
from mobs import _reef

FINS = ("fin_", "tail")
PAIRED = ("fin_pectoral", "fin_pelvic")


class Tinted(_reef.Species):
    def __init__(self, sid, plan, patterns: Callable, **k):
        super().__init__(sid, plan, paint=lambda p, n, u, v: self.grey(u, v), fin_paint=self.fin_grey, belly=0.0, **k)
        self.masks = patterns(self)

    @staticmethod
    def grey(u: float, v: float) -> str:
        return "#dcdcdc" if v > 0.82 else "#eeeeee" if v > 0.34 else "#ffffff"

    @staticmethod
    def fin_grey(part, p, t, u) -> str:
        return "#ececec" if t < 0.5 else "#dadada" if t < 0.78 else "#c2c2c2"

    def layer(self, mask: Callable | None):
        """The grey body, or only the texels of a pattern."""
        body = self.material_fn()

        def fn(bone, p, n):
            if bone.startswith("eye"):
                return None
            if mask:
                if bone.startswith(FINS):
                    hit = self.fin_at(bone, p)
                    if hit is None or not mask(self.fin_part(bone), p, hit[0], 0.0, 0.0):
                        return None
                else:
                    u, v = self.uv(p)
                    if not mask("body", p, 0.0, u, v):
                        return None
            return body(bone, p, n)
        return surface_material(fn)

    def face(self):
        body = self.material_fn()
        return surface_material(lambda bone, p, n: body(bone, p, n) if bone.startswith("eye") else None)

    def spec(self) -> dict:
        return self.base_spec() | {
            "abilities": ["Riff-Lotse: führt mit Seegras zum nächsten vergrabenen Schatz",
                          "Putzerfisch: Schwarm lindert Gift und Abbaulähmung",
                          "Bunte Schuppen: lässt Farbstoff seiner Grundfarbe fallen"],
            "min_contrast": (45, "greyscale body tinted with the vanilla base colour; light on purpose so dark dyes stay readable"),
            "materials": [("*", self.layer(None))],
            "texture_variants": {f"_{k}": [("*", self.layer(m))] for k, m in self.masks.items()} | {"_face": [("*", self.face())]},
        }


def small_patterns(sp: Tinted) -> dict[str, Callable]:
    """Shape A: kob, sunstreak, snooper, dasher, brinely, spotty. mask(part, p, t, u, v)."""
    mid = sp.mid

    def kob(part, p, t, u, v):  # two-tone: the front half, the split bulges to the tail
        x, y, z = p
        if part in PAIRED:
            return True
        return part != "tail" and _reef.bow(p, 0.1, mid) < 0.2

    def sunstreak(part, p, t, u, v):  # one bright stripe along the flank into the tail
        if part == "tail":
            return abs(p[1] - mid) < 1.1
        return part == "body" and 0.44 < v < 0.66 and p[2] > sp.eye[1] + 1

    def snooper(part, p, t, u, v):  # a mask over the eyes, two saddles and the tail
        z = p[2]
        if part == "tail":
            return t > 0.35
        if part in PAIRED or part == "fin_anal":
            return False
        if part == "fin_dorsal":
            return -1.0 <= z < 1.0 or 3.0 <= z < 4.5
        return (abs(z - sp.eye[1]) < 1.5 and v > 0.3) or (v > 0.45 and (-1.0 <= z < 1.0 or 3.0 <= z < 4.5))

    def dasher(part, p, t, u, v):  # a racing stripe over the back, the dorsal fin and the upper tail
        if part == "tail":
            return p[1] > mid + 0.5
        return part == "fin_dorsal" or (part == "body" and v > 0.68 and p[2] > sp.snout + 1.5)

    def brinely(part, p, t, u, v):  # dark underside: belly, lower fins, lower tail
        if part == "tail":
            return p[1] < mid - 0.5
        return part in ("fin_anal", "fin_pelvic") or (part == "body" and v < 0.4)

    def spotty(part, p, t, u, v):  # round dots over the back and flanks
        if part in PAIRED or part == "fin_anal":
            return False
        if part in ("tail", "fin_dorsal"):
            return _reef.dots(p, 2.0, 0.6, 5, 0.8)
        return v > 0.28 and p[2] > sp.eye[1] + 1.5 and _reef.dots(p, 2.0, 0.72, 3, 0.92)

    return {"kob": kob, "sunstreak": sunstreak, "snooper": snooper,
            "dasher": dasher, "brinely": brinely, "spotty": spotty}


def large_patterns(sp: Tinted) -> dict[str, Callable]:
    """Shape B: flopper, stripey, glitter, blockfish, betty, clayfish."""
    def flopper(part, p, t, u, v):  # coloured fins and a coloured face
        if part == "body":
            return p[2] < -5.5
        return part != "fin_pectoral"

    def stripey(part, p, t, u, v):  # three broad upright bands (clownfish idea), carried on over the fins
        if part in PAIRED or part == "tail":
            return False
        z = _reef.bow(p, 0.03, 4)
        return any(a <= z < b for a, b in ((-3.2, -1.6), (0.8, 2.4), (4.4, 5.6)))

    def glitter(part, p, t, u, v):  # little sparkles in staggered rows
        if part in PAIRED:
            return False
        a, b = _reef.tx(p[2]) + 60, _reef.tx(p[1]) + 60
        return b % 3 == 0 and (a + b // 3 % 2 * 2) % 5 < 2 and hash01(a // 5, b, 7) < 0.8

    def blockfish(part, p, t, u, v):  # the whole rear and the tail
        if part in PAIRED:
            return False
        return p[2] - 0.35 * (p[1] - 4) > 0.6

    def betty(part, p, t, u, v):  # many thin upright stripes
        if part in PAIRED or part == "tail":
            return False
        return p[2] > -3.0 and _reef.tx(_reef.bow(p, 0.03, 4)) % 4 == 0

    def clayfish(part, p, t, u, v):  # big soft blotches and fin rims
        if part != "body":
            return t > 0.62
        x, y, z = p
        return any((z - a) ** 2 / 2.2 + (y - b) ** 2 / 1.6 < 1 for a, b in ((-1.5, 6.3), (1.8, 5.2), (-1.2, 2.2), (1.6, 0.8), (4.2, 3.4), (-4.5, 1.9)))

    return {"flopper": flopper, "stripey": stripey, "glitter": glitter,
            "blockfish": blockfish, "betty": betty, "clayfish": clayfish}
