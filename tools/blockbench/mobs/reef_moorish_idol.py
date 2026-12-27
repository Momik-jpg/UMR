"""Reef fish species: Moorish Idol (vanilla "Moorish Idol": glitter, white / gray).

Real fish: Zanclus cornutus. A tall disc that is almost a triangle, a long protruding snout, a dorsal
fin that ends in a long white trailing filament. Broad black and white-yellow bands: black over the eye
and the chest, white, yellow, a second black band at the rear; black tail with a white edge.
Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

BLACK, WHITE, YELLOW = "#1a1a1c", "#f6f4ec", "#f6d23a"


def paint(part, p, n, u, v):
    x, y, z = p
    if -5.0 <= z < -2.5 or 1.5 <= z < 3.5:
        return BLACK
    if z < -6.0 and v > 0.4:
        return YELLOW  # the saddle on the snout
    if (z >= 3.5 or -1.0 <= z < 1.5) and v > 0.55:
        return YELLOW
    return WHITE


def dorsal(z):
    if z < 1:
        return 2.0 + (z + 3) * 1.05  # the tall front, rising to the filament
    # its height is measured from the sloping back, so the slope is taken out: the band stays in one piece
    hi = 9.4 - (z - 1) * 0.42 - (S.col(min(z, 4.5))[1] - 3.2)
    # Momik: the thin 1.2 px band broke into loose grey shards ("Felsenteil"); a solid band that tapers
    # from 2 px to 1 px reads as one trailing filament
    return (hi - max(1.0, 2.0 - (z - 1) * 0.15), hi)  # the long white filament sweeping back over the tail


def fin_paint(part, p, n, t, u):
    x, y, z = p
    if part == "tail":
        return WHITE if t > 0.8 else BLACK
    if part == "fin_dorsal":
        return WHITE if z > 0.5 or t > 0.45 else BLACK if z < -2.5 else YELLOW
    if part == "fin_anal":
        return BLACK if z > 1.5 else WHITE
    return WHITE


TOP, BOTTOM = _reef.disc(-8.5, 5, 3, 4.0, snout=2.0)

S = _reef.Species(
    "reef_moorish_idol", name="Moorish Idol", name_de="Halfterfisch",
    summary="Hohe Dreiecksscheibe mit langer Schnauze, schwarz-weiss-gelben Bändern und langem weissem Rückenflossenfaden.",
    snout=-8.5, tail_root=5, head_end=-3, body_end=1.5, back_end=3.5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-8.5, 1.0), (-4, 2.0), (2, 2.0), (5, 1.2)]),
    dorsal=dorsal, dorsal_span=(-3, 9), anal=lambda z: 2.6 * (1 - abs(z - 1.5) / 3.5), anal_span=(-1.5, 4.5),
    tail_kind="lunate", tail_len=3, tail_height=6,
    eye=(4.5, -4.0), pectoral=(2.0, 2), pelvic=(2.6, 1.8),
    paint=paint, fin_paint=fin_paint, swim=(1.6, 0.52, 16))

SPEC = S.spec()
