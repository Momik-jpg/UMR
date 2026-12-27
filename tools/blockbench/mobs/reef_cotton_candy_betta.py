"""Reef fish species: Cotton Candy Betta (vanilla "Cotton Candy Betta": spotty, pink / light blue).

Real fish: a halfmoon betta (Betta splendens) in pastel "candy" colours. A slim body with huge flowing veils:
a tall dorsal, an anal fin that runs along the whole belly and a fan tail bigger than the body. The fins fade
from pink over lilac to light blue.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

PINK, LIGHT, DEEP, SHEEN = "#f590bd", "#fcc0d9", "#e46fa5", "#8fd4f4"
VEIL = ("#f78fbe", "#eda6dc", "#c9b4f0", "#9ccaf6", "#74d6f4", "#c6f1fb")


def paint(p, n, u, v):
    x, y, z = p
    if n[0] != 0 and z > -2.5 and 0.35 < v < 0.75 and _reef.dots(p, 1.5, 0.45, 3, 0.6):
        return SHEEN  # iridescent scales
    return DEEP if v > 0.8 else PINK if v > 0.35 else LIGHT


def fin_paint(part, p, t, u):
    if part in ("fin_pectoral", "fin_pelvic"):
        return LIGHT if t < 0.6 else SHEEN
    return VEIL[min(5, int(t * 6.4))]


S = _reef.Species(
    "reef_cotton_candy_betta", plans.SLENDER.but(
        top=[(-8, 3.9), (-7, 4.6), (-5, 5.4), (-2, 5.8), (1.5, 5.4), (4.5, 4.6)],
        bottom=[(-8, 2.4), (-7, 1.6), (-5, 0.9), (-2, 0.5), (1.5, 1.0), (4.5, 1.8)],
        width=[(-8, 2.0), (-6.5, 3.0), (-4, 3.6), (0, 3.4), (4.5, 1.6)], seams=(-3.5, 0, 2.5), eye=(4.2, -5.2),
        tail=("veil", 7.5, 13),
        dorsal=[[(-1.5, 4), (-1.2, 6.6), (0.5, 10.2), (3.4, 11.6), (5.6, 10.6), (5.4, 8.6), (3.6, 6.4), (3.4, 4), (1, 4)]],
        anal=[[(-3.5, 2), (-3.4, -0.8), (-1, -3.6), (2.4, -5.0), (5.2, -4.6), (4.8, -2.4), (3.6, 0), (3.4, 2.6), (0, 2)]],
        pectoral=(2.8, 2.8), pelvic=(3.5, 4)),
    name="Cotton Candy Betta", name_de="Zuckerwatte-Kampffisch",
    summary="Schlanker rosa Kampffisch mit riesigen, wehenden Schleierflossen, die von Rosa über Flieder zu Hellblau verlaufen.",
    paint=paint, fin_paint=fin_paint, ring="#7fd0f4", swim=(1.6, 0.6, 16), belly=0.15)
SPEC = S.spec()
