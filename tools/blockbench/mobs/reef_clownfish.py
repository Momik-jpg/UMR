"""Reef fish species: Clownfish (vanilla "Clownfish": kob, orange / white).

Real fish: Amphiprion ocellaris. A short chubby body, a blunt round head with a big eye, a notched dorsal fin
and round paddles. Bright orange with three white bands that bulge to the head, each edged in black; orange
fins with black rims.
"""
from __future__ import annotations

import math

from mobs import _reef, _reef_plans as plans

ORANGE, LIGHT, DEEP, WHITE, EDGE = "#fb8220", "#ffa649", "#e76812", "#fffaf0", "#231a18"


def paint(p, n, u, v):
    y, z = p[1], p[2]
    bulge = 0.8 if 2 <= y < 4.5 else 0.0  # the middle band bulges to the head
    b = (_reef.bands(z - 0.05 * (y - 3) ** 2, [(-3.5, -2.0, WHITE)], EDGE)
         or _reef.bands(z + bulge, [(0.5, 2.5, WHITE)], EDGE) or _reef.bands(z, [(5.5, 6.5, WHITE)], EDGE))
    return b or (DEEP if v > 0.82 else ORANGE if v > 0.34 else LIGHT)


def fin_paint(part, p, t, u):
    if part == "tail":
        return EDGE if t > 0.8 else WHITE if t > 0.66 else ORANGE
    if part in ("fin_pectoral", "fin_pelvic"):
        return EDGE if t > 0.86 else ORANGE
    return EDGE if t > 0.72 else ORANGE


S = _reef.Species(
    "reef_clownfish", plans.CLOWN,
    name="Clownfish", name_de="Clownfisch",
    summary="Runder oranger Clownfisch mit grossem Auge, drei gewölbten weissen, schwarz gesäumten Bändern und runden Flossen.",
    paint=paint, fin_paint=fin_paint, ring="#ffb04a", swim=(1.2, 0.45, 24), belly=0.0)
SPEC = S.spec()
