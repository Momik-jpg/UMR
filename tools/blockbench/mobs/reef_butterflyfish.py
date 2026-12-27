"""Reef fish species: Butterflyfish (vanilla "Butterflyfish": clayfish, white / gray).

Real fish: the threadfin-free "chevron" butterflyfish look (Chaetodon trifascialis / C. xanthurus): a
white disc covered in grey chevron lines, a black eye bar, a yellow-orange rear (soft dorsal, anal fin
and tail). Built with _reef_butterfly.
"""
from __future__ import annotations

from mobs import _reef, _reef_butterfly as bf

WHITE, GREY, YELLOW = "#f2f0ea", "#7e848c", "#f2b134"


def paint(part, p, n, u, v):
    x, y, z = p
    if bf.eye_bar(p):
        return bf.EYE_BAR
    if z >= 3.0:
        return YELLOW
    if n[0] != 0 and -3.5 < z < 3.0 and (_reef.tx(z) + abs(_reef.tx(y) - 6)) % 4 == 0:
        return GREY  # chevrons pointing to the head
    return WHITE


def fin_paint(part, p, n, t, u):
    x, y, z = p
    if part in ("tail", "fin_anal") or (part == "fin_dorsal" and z > 1.5):
        return YELLOW if t < 0.8 else bf.EYE_BAR
    return WHITE if t < 0.8 else "#c8ccd0"


S = bf.species("reef_butterflyfish", name="Butterflyfish", name_de="Falterfisch",
               summary="Weisse, hohe Scheibe mit grauen Winkellinien, schwarzem Augenbalken und gelb-orangem Hinterende.",
               paint=paint, fin_paint=fin_paint)
SPEC = S.spec()
