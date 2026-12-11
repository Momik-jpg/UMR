"""Reef fish species: Black Tang (vanilla "Black Tang": flopper, gray / gray).

Real fish: Zebrasoma rostratum. The same tall disc as the yellow tang, with a long pointed snout, but
velvet black-brown all over; only the scalpel spine at the tail root is white, and fine bluish lines run
along the flank. Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

BLACK, LINE, SPINE = "#24262c", "#3a404c", "#ecebe4"


def paint(part, p, n, u, v):
    x, y, z = p
    if 3.5 <= z < 4.5 and 2.5 <= y < 3.5:
        return SPINE
    if n[0] != 0 and _reef.tx(y) % 3 == 0 and -3 < z < 3.5:
        return LINE
    return BLACK


def fin_paint(part, p, n, t, u):
    return "#30343c" if t < 0.75 else "#454b58"


TOP, BOTTOM = _reef.disc(-7, 5, 3, 4.3, snout=1.5)

S = _reef.Species(
    "reef_black_tang", name="Black Tang", name_de="Schwarzer Segelflossendoktor",
    summary="Samtschwarze, hohe Scheibe mit langer Schnauze, feinen bläulichen Linien und weissem Skalpelldorn.",
    snout=-7, tail_root=5, head_end=-3, body_end=1.5, back_end=3.5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7, 1.2), (-4, 2.2), (2, 2.2), (5, 1.2)]),
    dorsal=lambda z: 2.6 * (1 - abs(z - 0.0) / 5.0), dorsal_span=(-3.5, 4.5),
    anal=lambda z: 2.2 * (1 - abs(z - 1.5) / 4.0), anal_span=(-1.5, 4.5),
    tail_kind="lunate", tail_len=3, tail_height=6.5,
    eye=(5.0, -4.5), ring="#c9a24a", pectoral=(2.2, 2), pelvic=(2.5, 1.5),
    paint=paint, fin_paint=fin_paint, swim=(1.4, 0.5, 18), min_contrast=30)

SPEC = S.spec()
