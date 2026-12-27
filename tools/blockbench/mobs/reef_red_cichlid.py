"""Reef fish species: Red Cichlid (vanilla "Red Cichlid": betty, red / white).

Real fish: the jewel cichlid (Hemichromis bimaculatus). A perch body, a long dorsal fin and a round tail. Deep
red with rows of small pale-blue jewels along the flank, two dark spots and a glowing orange belly.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

RED, DEEP, WARM, JEWEL, SPOT = "#e03a2c", "#b3241f", "#f77a48", "#d8f2ff", "#3a1418"


def paint(p, n, u, v):
    x, y, z = p
    if n[0] != 0 and ((z + 1.8) ** 2 + (y - 4) ** 2 < 0.75 or (z - 3) ** 2 + (y - 4) ** 2 < 0.6):
        return SPOT
    if n[0] != 0 and 0.15 < v < 0.88 and -5.8 < z < 6.5 and _reef.tx(y) % 3 == 0 and (_reef.tx(z) + _reef.tx(y) // 3 % 2 * 2) % 4 == 0:
        return JEWEL
    return DEEP if v > 0.8 else RED if v > 0.32 else WARM


def fin_paint(part, p, t, u):
    if part in ("fin_dorsal", "tail", "fin_anal"):
        return JEWEL if t > 0.8 else "#f4684a" if t > 0.6 else DEEP if t < 0.35 else RED
    return WARM if t < 0.6 else RED


S = _reef.Species(
    "reef_red_cichlid", plans.CICHLID,
    name="Red Cichlid", name_de="Roter Buntbarsch",
    summary="Tiefroter Juwelenbarsch mit Reihen kleiner hellblauer Perlpunkte, zwei dunklen Flecken und leuchtendem Bauch.",
    paint=paint, fin_paint=fin_paint, ring="#ffc05a", swim=(1.2, 0.45, 24), belly=0.0)
SPEC = S.spec()
