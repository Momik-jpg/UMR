"""Reef fish species: Goatfish (vanilla "Goatfish": spotty, white / yellow).

Real fish: the yellowfin goatfish (Mulloidichthys vanicolensis). A long body with a flat belly (it roots in
the sand), a sloping head, two separate dorsal fins and a deeply forked tail. Pearl white with one yellow
stripe from the eye to the tail, yellow fins and two short barbels laid along the chin.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

WHITE, PEARL, PINK, YELLOW, GOLD = "#fbf8f0", "#d9dbe0", "#f3d9d2", "#fbd02c", "#eab21c"


def paint(p, n, u, v):
    x, y, z = p
    if n[0] != 0 and 0.5 < v < 0.68 and z > -4.5:
        return YELLOW
    if v >= 0.68:
        return PEARL if v < 0.86 else "#c4c8d2"
    return PINK if v < 0.3 and z < 0 else WHITE


def fin_paint(part, p, t, u):
    if part == "fin_pectoral":
        return "#fdf0c0" if t < 0.6 else YELLOW
    return YELLOW if t < 0.65 else GOLD


S = _reef.Species(
    "reef_goatfish", plans.SLENDER.but(
        top=[(-9, 3.0), (-8, 4.0), (-6, 5.4), (-3, 6.3), (1, 6.0), (5, 4.8), (8, 4.1)],
        bottom=[(-9, 1.4), (-8, 0.8), (-6, 0.4), (-3, 0.1), (1, 0.2), (5, 1.1), (8, 1.9)],
        width=[(-9, 2.0), (-7.5, 3.0), (-4.5, 4.0), (0, 4.0), (4, 2.8), (8, 1.4)],
        seams=(-4, 1.5, 5), eye=(4.2, -5.8), tail=("fork", 4.6, 7.5),
        dorsal=[[(-3.6, 4.5), (-3.2, 8.2), (-2.2, 9.2), (-0.8, 7.6), (0.2, 5.6), (0, 4.5)],
                [(1.8, 4.5), (2.0, 7.4), (3.4, 7.9), (5.2, 6.4), (5.4, 4), (3, 4)]],
        anal=[[(1.8, 1), (2.0, -0.8), (3.4, -1.4), (5.2, -0.4), (5.4, 2), (3, 2)]],
        pectoral=(3.6, 2.4), pelvic=(3.2, 2)),
    name="Goatfish", name_de="Meerbarbe",
    summary="Lange, perlweisse Meerbarbe mit flachem Bauch, gelbem Längsstreifen, zwei Rückenflossen, Kinnbarteln und gegabeltem gelbem Schwanz.",
    paint=paint, fin_paint=fin_paint, swim=(1.1, 0.4, 24), belly=0.0, extras=_reef.barbels("#f8d85a"))
SPEC = S.spec()
