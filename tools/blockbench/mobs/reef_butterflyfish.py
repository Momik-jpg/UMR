"""Reef fish species: Butterflyfish (vanilla "Butterflyfish": clayfish, white / gray).

Real fish: the chevron butterflyfish look (Chaetodon trifascialis / C. xanthurus): a white disc with soft grey
chevron lines, a black bar through the eye and an orange rear with a dark tail edge.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

WHITE, SHADE, GREY, ORANGE, DEEP, BAR = "#f8f5ec", "#e4e2dc", "#9aa3b0", "#f8ab2c", "#ea8c1c", "#1d1b22"


def paint(p, n, u, v):
    x, y, z = p
    if -5.5 <= _reef.bow(p, 0.05, 4.5) < -3.5 and v > 0.12:
        return BAR
    if z - 0.12 * abs(y - 3.5) >= 2.2:
        return ORANGE if v < 0.8 else DEEP
    if n[0] != 0 and z > -3 and (_reef.tx(z) - abs(_reef.tx(y) - 7) + 40) % 5 == 0:
        return GREY  # chevrons that point to the head
    return SHADE if v > 0.85 else WHITE


def fin_paint(part, p, t, u):
    x, y, z = p
    if part == "tail":
        return ORANGE if z < 7.6 else BAR if z < 8.2 else WHITE
    if part in ("fin_dorsal", "fin_anal") and z > 1.6:
        return ORANGE if t < 0.7 else DEEP
    return WHITE if t < 0.6 else "#d5dae2"


S = _reef.Species(
    "reef_butterflyfish", plans.BUTTERFLY,
    name="Butterflyfish", name_de="Falterfisch",
    summary="Weisse, hohe Scheibe mit grauen Winkellinien, schwarzem Augenbalken und orangem Hinterende.",
    paint=paint, fin_paint=fin_paint, swim=(1.5, 0.5, 18), belly=0.1)
SPEC = S.spec()
