"""Reef fish species: Goatfish (vanilla "Goatfish": spotty, white / yellow).

Real fish: the yellowfin goatfish (Mulloidichthys vanicolensis). A long, slim body with a flat belly
(it roots in the sand), a sloping head, two separate dorsal fins and a deeply forked tail. Silver-white
with one yellow stripe from the eye to the tail and yellow fins. The barbels are left out: hanging
strands under the chin read as a beard. Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

WHITE, SILVER, YELLOW = "#f6f4ee", "#dcdcd8", "#f4cc2a"


def paint(part, p, n, u, v):
    x, y, z = p
    if n[0] != 0 and 0.48 < v < 0.66 and z > -5.5:
        return YELLOW
    return SILVER if v > 0.78 else WHITE


def fin_paint(part, p, n, t, u):
    return YELLOW if part != "fin_pectoral" else WHITE


def bottom(z):
    return 0.5 if -6 < z < 5 else 1.0


def top(z):
    u = (z + 9) / 17
    return 1.0 + max(2.0, 4.2 * (1 - (2 * u - 0.8) ** 2)) - max(0.0, -6.5 - z) * 0.8


def dorsal(z):
    if -3.5 <= z < -0.5:
        return 2.6 * (1 - (z + 3.5) / 3.0)  # the first, spiny dorsal
    if 2.0 <= z < 4.5:
        return 1.6  # the second, soft dorsal
    return 0.0


S = _reef.Species(
    "reef_goatfish", name="Goatfish", name_de="Meerbarbe",
    summary="Lange, silberweisse Meerbarbe mit flachem Bauch, gelbem Längsstreifen, zwei Rückenflossen und tief gegabeltem gelbem Schwanz.",
    snout=-9, tail_root=8, head_end=-4.5, body_end=2.5, back_end=5.5,
    top=top, bottom=bottom, width=_reef.lerp_profile([(-9, 1.4), (-5, 2.4), (3, 2.4), (8, 1.2)]),
    dorsal=dorsal, dorsal_span=(-3.5, 4.5), anal=lambda z: 1.4, anal_span=(2, 4.5),
    tail_kind="fork", tail_len=4, tail_height=6, tail_root_half=0.8,
    eye=(3.8, -6.5), pectoral=(2.4, 2), pelvic=(2.6, 1.2),
    paint=paint, fin_paint=fin_paint, swim=(1.1, 0.4, 24), extras=_reef.barbels())

SPEC = S.spec()
