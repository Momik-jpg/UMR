"""Reef fish species: Moorish Idol (vanilla "Moorish Idol": glitter, white / gray).

Real fish: Zanclus cornutus. A tall disc with a long snout and a dorsal fin that ends in a long white streamer
sweeping back over the tail. Broad black bands on white and yellow, an orange saddle on the snout, a black
tail with a white edge.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

BLACK, WHITE, YELLOW, ORANGE = "#1c1b20", "#fdfaf0", "#ffdc48", "#f49a2c"


def paint(p, n, u, v):
    x, y, z = p
    b = _reef.bow(p, 0.03, 3.5)
    if z < -6.6:
        return ORANGE if v > 0.5 and z > -8.4 else BLACK if v < 0.35 else WHITE
    if -5.4 <= b < -2.6 or 1.6 <= b < 3.6:
        return BLACK
    if b >= 3.6:
        return YELLOW
    if b >= -0.4:
        return YELLOW if v > 0.3 else WHITE
    return WHITE


def fin_paint(part, p, t, u):
    x, y, z = p
    if part == "tail":
        return WHITE if t > 0.78 else BLACK
    if part == "fin_dorsal":
        return WHITE if y > 9.0 or z > 3 else BLACK if z < -2.5 or z > 1.6 else YELLOW
    if part == "fin_anal":
        return WHITE if t > 0.8 else BLACK if z > 1.4 else WHITE
    return BLACK if part == "fin_pelvic" else WHITE


S = _reef.Species(
    "reef_moorish_idol", plans.BUTTERFLY.but(
        top=[(-9.5, 3.4), (-8, 3.9), (-6.5, 4.8), (-5, 6.6), (-3, 8.3), (-0.5, 8.9), (2.5, 7.7), (4.5, 5.2), (6, 4.3)],
        bottom=[(-9.5, 2.2), (-8, 1.8), (-6.5, 1.0), (-5, -0.2), (-3, -1.2), (0, -1.7), (2.5, -0.9), (4.5, 1.5), (6, 2.3)],
        dorsal=[[(-3.6, 6), (-3.4, 9), (-1.8, 12.2), (0.8, 14.8), (4.6, 16.0), (9.4, 15.2), (12.8, 13.2), (12.6, 12.6), (9, 13.6),
                 (5.4, 13.4), (3.6, 11.6), (4.6, 9.4), (5.6, 8.0), (5.0, 5), (1, 5)]],
        anal=[[(-0.8, 1), (-0.8, -2.6), (1.0, -4.2), (4.0, -4.8), (5.4, -3.8), (5.2, 1.6), (2, 2)]],
        eye=(4.8, -4.0), tail=("lunate", 3, 6.5)),
    name="Moorish Idol", name_de="Halfterfisch",
    summary="Hohe Scheibe mit langer Schnauze, schwarz-weiss-gelben Bändern, orangem Schnauzensattel und langem weissem Flossenband.",
    paint=paint, fin_paint=fin_paint, ring="#c98a3a", swim=(1.6, 0.52, 16), belly=0.0, scales=0.0)
SPEC = S.spec()
