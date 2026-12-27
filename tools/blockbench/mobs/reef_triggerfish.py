"""Reef fish species: Triggerfish (vanilla "Triggerfish": sunstreak, gray / white).

Real fish: the Picasso triggerfish (Rhinecanthus aculeatus). A diamond-shaped body with a long sloping face,
the eye set high and far back, a small "trigger" spine, soft dorsal and anal fins opposite each other. Sand-
coloured back, white belly, a blue-black bar from the eye down to the pectoral fin, a yellow line along the
jaw and a black field with white-blue slanted lines on the rear flank.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

SAND, BACK, WHITE, BLUE, BLACK, YELLOW, PALE = "#dcc8a0", "#b99f74", "#fdf9ee", "#3f92ec", "#24222b", "#ffc93a", "#d6ecf8"


def paint(p, n, u, v):
    x, y, z = p
    if n[0] != 0:
        d = (z + 3.4) + (y - 4.4) * 0.12
        if y < 4.4 and y > 1.6 and -0.9 <= d < 0.6:
            return BLUE if d < -0.4 or d >= 0.1 else BLACK  # the bar from the eye to the fin
        if z < -4.4 and abs(y - 2.2 - (z + 9) * 0.02) < 0.4:
            return YELLOW  # the line along the jaw
        if -0.5 <= z < 4.6 and 0.6 < y < 4.9 - abs(z - 1.8) * 0.35:
            return PALE if (_reef.tx(z) + _reef.tx(y) + 40) % 4 < 2 and y < 3.5 else BLACK
    if v > 0.6:
        return BACK if v > 0.85 else SAND
    return WHITE


def fin_paint(part, p, t, u):
    if part == "fin_dorsal" and p[2] < 0.4:
        return BLACK  # the trigger spine
    return "#f7ecd2" if t < 0.6 else SAND


S = _reef.Species(
    "reef_triggerfish", plans.TRIGGER,
    name="Triggerfish", name_de="Picasso-Drückerfisch",
    summary="Rautenförmiger Drückerfisch mit langem Gesicht, hohem Auge, Abzugsstachel, blauem Augenband und schwarzem Feld mit hellen Schräglinien.",
    paint=paint, fin_paint=fin_paint, ring="#ffc93a", swim=(1.4, 0.5, 18), belly=0.0, scales=0.0)
SPEC = S.spec()
