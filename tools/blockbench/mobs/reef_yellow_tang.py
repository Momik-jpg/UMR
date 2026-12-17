"""Reef fish species: Yellow Tang (vanilla "Yellow Tang": flopper, yellow / yellow).

Real fish: Zebrasoma flavescens. A tall, flat disc with a pointed, slightly down-turned snout, a high
dorsal and anal fin that follow the round outline, and a short square tail. Bright lemon yellow all
over, with a white scalpel spine at the tail root. Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

YELLOW, DEEP, SPINE = "#f6d21c", "#e2b410", "#f4f1e6"


def paint(part, p, n, u, v):
    x, y, z = p
    if 4.0 <= z < 5.0 and 2.5 <= y < 3.5:
        return SPINE
    return YELLOW


def fin_paint(part, p, n, t, u):
    return DEEP if t > 0.7 else YELLOW


TOP, BOTTOM = _reef.disc(-7, 5.5, 3, 4.4, snout=2)

S = _reef.Species(
    "reef_yellow_tang", name="Yellow Tang", name_de="Gelber Segelflossendoktor",
    summary="Zitronengelbe, hohe Scheibe mit spitzer Schnauze, hohen Rücken- und Afterflossen und weissem Skalpelldorn am Schwanz.",
    snout=-7, tail_root=5.5, head_end=-3, body_end=2, back_end=4,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7, 1.2), (-4, 2.2), (2, 2.2), (5.5, 1.2)]),
    dorsal=lambda z: 2.6 * (1 - abs(z - 0.5) / 5.0), dorsal_span=(-3.5, 5),
    anal=lambda z: 2.2 * (1 - abs(z - 2.0) / 4.0), anal_span=(-1, 5),
    tail_kind="square", tail_len=3, tail_height=6, tail_root_half=1.0,
    eye=(5.0, -4.5), pectoral=(2.2, 2), pelvic=(2.5, 1.5),
    paint=paint, fin_paint=fin_paint, swim=(1.4, 0.5, 18))

SPEC = S.spec()
