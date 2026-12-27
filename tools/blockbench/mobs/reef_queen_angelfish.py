"""Reef fish species: Queen Angelfish (vanilla "Queen Angelfish": brinely, lime / light blue).

Real fish: Holacanthus ciliaris. A tall oval angelfish whose dorsal and anal fins end in long trailing tips.
Blue-green body with yellow-edged scales, a yellow face and tail, bright blue fin rims and the blue "crown"
ring on the forehead.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

GREEN, SCALE, DEEP, YELLOW, BLUE, CROWN = "#46b8a4", "#b5dc5a", "#2f93a4", "#ffd93a", "#35b2f6", "#2348b8"


def paint(p, n, u, v):
    x, y, z = p
    crown = ((z + 3.0) / 1.3) ** 2 + ((y - 7.4) / 1.3) ** 2
    if crown < 1:
        return BLUE if crown > 0.45 else CROWN  # the crown on the forehead
    if z < -3.2 + 0.05 * (y - 3) ** 2:
        return YELLOW
    if z >= 5:
        return YELLOW
    if n[0] != 0 and 0.1 < v < 0.9 and (_reef.tx(z) + (_reef.tx(y) // 2 % 2) * 2) % 4 == 0:
        return SCALE
    return DEEP if v > 0.85 else GREEN


def fin_paint(part, p, t, u):
    if part in ("tail", "fin_pectoral", "fin_pelvic"):
        return YELLOW if t < 0.75 else "#fff08a"
    return BLUE if t > 0.6 else GREEN if t < 0.35 else DEEP


S = _reef.Species(
    "reef_queen_angelfish", plans.TANG.but(
        dorsal=[[(-4, 6), (-4, 8.2), (-1, 10.2), (2, 11.0), (5.4, 11.2), (9.4, 10.6), (9.6, 9.8), (6.6, 8.8), (5, 5.5), (2, 5)]],
        anal=[[(-1, 1), (-1, -1.8), (1.4, -3.4), (5, -4.2), (9, -4.0), (9.2, -3.2), (6.4, -1.8), (5, 1.8), (2, 2)]],
        eye=(4.6, -4.8), tail=("round", 3.4, 6), pelvic=(3.5, 2.6)),
    name="Queen Angelfish", name_de="Königin-Kaiserfisch",
    summary="Blaugrüner Kaiserfisch mit gelb gesäumten Schuppen, gelbem Gesicht und Schwanz, blauen Flossensäumen, Krone und langen Flossenspitzen.",
    paint=paint, fin_paint=fin_paint, ring="#35b2f6", swim=(1.5, 0.5, 18), belly=0.0, scales=0.0)
SPEC = S.spec()
