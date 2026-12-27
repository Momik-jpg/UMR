"""Reef fish species: Yellow Tang (vanilla "Yellow Tang": flopper, yellow / yellow).

Real fish: Zebrasoma flavescens. A tall, flat disc with a small pointed snout and high sails above and below.
Lemon yellow, golden on the back and the fin rims, with a white scalpel spine at the tail root.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

YELLOW, LIGHT, GOLD, DEEP, SPINE = "#ffdc26", "#fff07a", "#f5bf18", "#e09c10", "#ffffff"


def paint(p, n, u, v):
    x, y, z = p
    if 4.0 <= z < 5.5 and 3.0 <= y < 4.0:
        return SPINE
    if n[0] != 0 and 0.46 < v < 0.56 and -2.5 < z < 3.8:
        return LIGHT  # the pale line along the flank
    return GOLD if v > 0.82 else YELLOW if v > 0.25 else LIGHT


def fin_paint(part, p, t, u):
    if part in ("fin_dorsal", "fin_anal"):
        return YELLOW if t < 0.45 else GOLD if t < 0.8 else DEEP
    return YELLOW if t < 0.65 else GOLD


S = _reef.Species(
    "reef_yellow_tang", plans.TANG,
    name="Yellow Tang", name_de="Gelber Segelflossendoktor",
    summary="Zitronengelbe, hohe Scheibe mit spitzer Schnauze, goldenen Segelflossen und weissem Skalpelldorn am Schwanz.",
    paint=paint, fin_paint=fin_paint, ring="#fff4b0", swim=(1.4, 0.5, 18), belly=0.0)
SPEC = S.spec()
