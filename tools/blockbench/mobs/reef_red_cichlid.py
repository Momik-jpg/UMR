"""Reef fish species: Red Cichlid (vanilla "Red Cichlid": betty, red / white).

Real fish: the jewel cichlid (Hemichromis bimaculatus). A perch body, a long dorsal fin and a round tail.
Deep red with rows of small white-blue "jewel" dots along the flank, a dark spot on the gill cover and
a pale belly. Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

RED, DEEP, JEWEL, BELLY, SPOT = "#d02c24", "#a01c1a", "#e8f2ff", "#ec7a5a", "#3a1414"


def paint(part, p, n, u, v):
    x, y, z = p
    if n[0] != 0 and -3.5 <= z < -2.5 and 0.4 < v < 0.75:
        return SPOT
    if v < 0.22:
        return BELLY
    if n[0] != 0 and _reef.tx(y) % 2 == 0 and (_reef.tx(z) + _reef.tx(y)) % 4 == 0 and -2.5 < z < 6:
        return JEWEL
    return DEEP if v > 0.85 else RED


def fin_paint(part, p, n, t, u):
    if t > 0.8:
        return JEWEL if part in ("fin_dorsal", "tail", "fin_anal") else RED
    return DEEP if part != "fin_pectoral" else RED


TOP, BOTTOM = _reef.oval(-8, 7, 3, 2.7, snout_drop=0.4)

S = _reef.Species(
    "reef_red_cichlid", name="Red Cichlid", name_de="Roter Buntbarsch",
    summary="Tiefroter Juwelenbarsch mit Reihen kleiner weisser Perlpunkte, dunklem Kiemenfleck und hell gesäumten Flossen.",
    snout=-8, tail_root=7, head_end=-3.5, body_end=2.5, back_end=5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-8, 1.4), (-4, 2.6), (2, 2.6), (7, 1.2)]),
    dorsal=lambda z: 1.6 + (0.7 if z > 3 else 0), dorsal_span=(-4, 6.5),
    anal=lambda z: 1.9 * (1 - abs(z - 4.0) / 2.6), anal_span=(2, 6.5),
    tail_kind="round", tail_len=3.5, tail_height=5.5,
    eye=(3.8, -5.5), pectoral=(2.4, 2), pelvic=(3, 1.8),
    paint=paint, fin_paint=fin_paint, swim=(1.2, 0.45, 24))

SPEC = S.spec()
