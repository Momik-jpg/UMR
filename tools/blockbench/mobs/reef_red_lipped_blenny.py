"""Reef fish species: Red Lipped Blenny (vanilla "Red Lipped Blenny": snooper, gray / red).

Real fish: Ophioblennius macclurei. A long, blunt-headed blenny that perches on rocks: a steep round forehead,
big eyes high on the head with a little tentacle above each, one long dorsal fin from the neck to the tail.
Warm grey-brown with pale saddles and red-orange rims on the fins. Its red lips are left out on purpose: a
coloured mark on the snout reads as a painted mouth (Momik 2026-12-11).
"""
from __future__ import annotations

import math

from mobs import _reef, _reef_plans as plans

DARK, BROWN, WARM, PALE, RED = "#4a4148", "#6d5a56", "#8a6f64", "#cdbfae", "#f0553c"


def paint(p, n, u, v):
    x, y, z = p
    if v < 0.24:
        return PALE
    if n[0] != 0 and z < -3.5 and v < 0.5:
        return WARM  # warm cheeks
    if z > -2.5 and (z + 2.5 + 0.5 * math.sin(y * 1.5)) % 2.5 < 1.0 and v > 0.4:
        return PALE if v > 0.62 else WARM
    return DARK if v > 0.72 or z < -3 else BROWN


def fin_paint(part, p, t, u):
    if part == "fin_pelvic":
        return RED
    return RED if t > 0.66 else "#a65246" if t > 0.45 else BROWN


S = _reef.Species(
    "reef_red_lipped_blenny", plans.SLENDER.but(
        top=[(-8, 4.4), (-7.4, 5.6), (-6, 6.6), (-3.5, 6.5), (0, 5.8), (4, 5.0), (7.5, 4.4)],
        bottom=[(-8, 2.0), (-7.4, 1.4), (-6, 0.8), (-3.5, 0.6), (0, 0.9), (4, 1.5), (7.5, 2.0)],
        width=[(-8, 3.0), (-6.5, 4.4), (-4, 4.4), (0, 3.6), (4, 2.6), (7.5, 1.4)],
        seams=(-3.5, 1, 4.5), eye=(5.0, -5.8), tail=("round", 3.6, 5.2),
        dorsal=[[(-4, 5), (-3.8, 7.4), (-2, 8.4), (0.6, 7.6), (2, 7.8), (5, 7.8), (6.8, 6.8), (6.4, 4.2), (1, 4.5)]],
        anal=[[(-0.5, 1.6), (-0.4, 0), (3, -0.4), (6.2, 0.2), (6.6, 1.4), (6, 2.6), (3, 2.4)]],
        pectoral=(3.8, 4), pelvic=(2.6, 1.6)),
    name="Red Lipped Blenny", name_de="Rotlippen-Schleimfisch",
    summary="Langer, stumpfköpfiger Schleimfisch in warmem Graubraun mit hellen Flecken, kleinen Augenfühlern und roten Flossensäumen.",
    paint=paint, fin_paint=fin_paint, ring="#f7a24a", swim=(1.0, 0.38, 28), min_contrast=35, extras=_reef.cirri("#f0553c"), belly=0.0)
SPEC = S.spec()
