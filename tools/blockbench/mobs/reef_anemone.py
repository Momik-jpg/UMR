"""Reef fish species: Anemone (vanilla "Anemone": stripey, orange / gray).

Real fish: the skunk anemonefish (Amphiprion akallopisos). A clownfish body, warm peach-orange with a paler
belly and one white stripe that runs along the whole back, from the lip to the tail.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

ORANGE, LIGHT, DEEP, WHITE = "#f0893a", "#f8ab62", "#dc6f28", "#fdf6ea"


def paint(p, n, u, v):
    x, y, z = p
    if abs(x) < 1.0 and v > 0.62 and (z > -6.4 or v > 0.8):
        return WHITE  # the skunk stripe over the forehead and the ridge of the back
    if v > 0.86:
        return WHITE
    return DEEP if v > 0.72 else ORANGE if v > 0.36 else LIGHT


def fin_paint(part, p, t, u):
    if part == "fin_dorsal":
        return WHITE if t < 0.4 else "#fbd9b0"
    return "#f6a860" if t < 0.6 else "#fcd0a0"


S = _reef.Species(
    "reef_anemone", plans.CLOWN.but(tail=("round", 4, 6)),
    name="Anemone", name_de="Anemonenfisch",
    summary="Rundlicher Anemonenfisch in Pfirsich-Orange mit einem weissen Streifen über den ganzen Rücken.",
    paint=paint, fin_paint=fin_paint, ring="#f6b45c", swim=(1.2, 0.45, 24), belly=0.2)
SPEC = S.spec()
