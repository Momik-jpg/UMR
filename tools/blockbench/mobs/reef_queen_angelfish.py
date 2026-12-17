"""Reef fish species: Queen Angelfish (vanilla "Queen Angelfish": brinely, lime / light blue).

Real fish: Holacanthus ciliaris. A tall oval angelfish with dorsal and anal fins that end in long
trailing tips, a short snout and a square yellow tail. Blue-green body with yellow-edged scales, yellow
face, bright blue fin rims and the blue "crown" ring on the forehead. Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

GREEN, SCALE, YELLOW, BLUE, CROWN = "#5cb4a0", "#a8d050", "#f4d030", "#2aa6e8", "#1c3c9c"


def paint(part, p, n, u, v):
    x, y, z = p
    if -5.5 <= z < -4.0 and v > 0.85:
        return CROWN  # the crown on the forehead
    if z < -4.5 and v < 0.85:
        return YELLOW
    if n[0] != 0 and _reef.tx(y) % 2 == 0 and (_reef.tx(z) + _reef.tx(y)) % 4 == 0:
        return SCALE
    return GREEN


def tips(h, peak):
    return lambda z: h * (1 - abs(z - peak) / 5.0) + (2.4 if z > 3.5 else 0)


def fin_paint(part, p, n, t, u):
    if part in ("tail", "fin_pectoral", "fin_pelvic"):
        return YELLOW
    return BLUE if t > 0.72 else GREEN


TOP, BOTTOM = _reef.disc(-7.5, 5.5, 3, 4.0, snout=1.5)

S = _reef.Species(
    "reef_queen_angelfish", name="Queen Angelfish", name_de="Königin-Kaiserfisch",
    summary="Blaugrüner Kaiserfisch mit gelb gesäumten Schuppen, gelbem Gesicht und Schwanz, blauen Flossensäumen, Krone und langen Flossenspitzen.",
    snout=-7.5, tail_root=5.5, head_end=-3, body_end=2, back_end=4,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7.5, 1.2), (-4, 2.4), (2, 2.4), (5.5, 1.2)]),
    dorsal=tips(2.0, 1.5), dorsal_span=(-3.5, 5.5), anal=tips(1.8, 2.0), anal_span=(-0.5, 5.5),
    tail_kind="square", tail_len=3, tail_height=6,
    eye=(4.5, -4.5), ring="#2aa6e8", pectoral=(2.4, 2), pelvic=(3.0, 2.0),
    paint=paint, fin_paint=fin_paint, swim=(1.5, 0.5, 18))

SPEC = S.spec()
