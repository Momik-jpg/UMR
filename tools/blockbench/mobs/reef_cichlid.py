"""Reef fish species: Cichlid (vanilla "Cichlid": sunstreak, blue / gray).

Real fish: a Lake Malawi mbuna cichlid (Pseudotropheus demasoni / Maylandia). A perch body with a
long spiny dorsal fin from the neck to the tail, a rounded snout and a round tail. Bright blue with
dark grey-blue vertical bars and a pale blue face. Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

BLUE, BAR, FACE, FIN = "#3a6ee0", "#283a7a", "#7aa6f0", "#2c4ea8"


def paint(part, p, n, u, v):
    x, y, z = p
    if z < -4.5:
        return FACE
    if n[0] != 0 and _reef.tx(z) % 4 in (0, 1) and -4 < z < 5.5:
        return BAR
    return BLUE


def fin_paint(part, p, n, t, u):
    if part in ("fin_dorsal", "fin_anal"):
        return "#9ab8f6" if t > 0.8 else FIN
    return FIN if t > 0.6 else BLUE


TOP, BOTTOM = _reef.oval(-8, 7, 3, 3.0, snout_drop=0.5)

S = _reef.Species(
    "reef_cichlid", name="Cichlid", name_de="Buntbarsch",
    summary="Blauer Barsch mit dunklen Querbinden, hellem Gesicht, langer stacheliger Rückenflosse und rundem Schwanz.",
    snout=-8, tail_root=7, head_end=-3.5, body_end=2.5, back_end=5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-8, 1.4), (-4, 2.6), (2, 2.6), (7, 1.2)]),
    dorsal=lambda z: 1.6 + (0.6 if z > 3 else 0), dorsal_span=(-4, 6.5),
    anal=lambda z: 1.8 * (1 - abs(z - 4.0) / 2.6), anal_span=(2, 6.5),
    tail_kind="round", tail_len=3.5, tail_height=5.5,
    eye=(3.8, -5.5), pectoral=(2.4, 2), pelvic=(3, 1.8),
    paint=paint, fin_paint=fin_paint, swim=(1.2, 0.45, 24))

SPEC = S.spec()
