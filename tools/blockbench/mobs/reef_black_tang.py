"""Reef fish species: Black Tang (vanilla "Black Tang": flopper, gray / gray).

Real fish: Zebrasoma rostratum. The tall disc of the yellow tang with a longer snout, velvet blue-black all
over with fine bluish lines that follow the round body; only the scalpel spine at the tail root is white.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

BLACK, BACK, LINE, FACE, SPINE = "#2b2f3b", "#20232d", "#4a5f82", "#39425a", "#f4f2ea"


def paint(p, n, u, v):
    x, y, z = p
    if 4.0 <= z < 5.5 and 3.0 <= y < 4.0:
        return SPINE
    if z < -5.5:
        return FACE
    if n[0] != 0 and z > -2.5 and z < 4 and _reef.tx(y - 0.035 * (z - 0.5) ** 2 * (1 if y > 3.5 else -1)) % 4 == 0:
        return LINE  # fine lines that bend with the outline
    return BACK if v > 0.8 else BLACK


def fin_paint(part, p, t, u):
    return "#343b4d" if t < 0.55 else "#4b5a78" if t < 0.8 else "#6d86ad"


S = _reef.Species(
    "reef_black_tang", plans.TANG.but(tail=("lunate", 3, 7)),
    name="Black Tang", name_de="Schwarzer Segelflossendoktor",
    summary="Samtschwarze, hohe Scheibe mit spitzer Schnauze, feinen blauen Linien, blau auslaufenden Segelflossen und weissem Skalpelldorn.",
    paint=paint, fin_paint=fin_paint, ring="#e0b04a", swim=(1.4, 0.5, 18), min_contrast=30, belly=0.12)
SPEC = S.spec()
