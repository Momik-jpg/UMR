"""Reef fish species: Red Lipped Blenny (vanilla "Red Lipped Blenny": snooper, gray / red).

Real fish: Ophioblennius macclurei. A long, blunt-headed blenny that perches on rocks: the forehead
drops almost straight to the snout, big eyes sit high on the head, one long dorsal fin runs from the
neck to the tail. Dark grey-brown with a pale mottled rear, red-orange rims on the dorsal fin, the tail
and the pectorals. Its red lips are left out on purpose: a coloured mark on the snout front reads as a
painted mouth or a moustache (Momik 2026-12-11). Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

DARK, BROWN, PALE, RED = "#3e3c40", "#5c5250", "#8a8280", "#e0443a"


def paint(part, p, n, u, v):
    x, y, z = p
    if v < 0.2:
        return PALE
    if n[0] != 0 and z > 0 and (_reef.tx(z) * 3 + _reef.tx(y) * 5) % 7 == 0:
        return PALE  # mottling on the rear
    return DARK if z < -1 else BROWN


def fin_paint(part, p, n, t, u):
    if part in ("fin_dorsal", "tail", "fin_pectoral"):
        return RED if t > 0.78 else BROWN
    return BROWN


def top(z):
    if z < -6:
        return 3.2 + (z + 6) * 1.2  # the blunt forehead
    return 4.6 - max(0.0, z) * 0.12


S = _reef.Species(
    "reef_red_lipped_blenny", name="Red Lipped Blenny", name_de="Rotlippen-Schleimfisch",
    summary="Langer, stumpfköpfiger Schleimfisch in Dunkelgrau-Braun mit hellem Fleckenmuster und roten Flossensäumen.",
    snout=-8, tail_root=7, head_end=-4.5, body_end=1.5, back_end=4.5,
    top=top, bottom=lambda z: 1.6 + max(0.0, z) * 0.1, width=_reef.lerp_profile([(-8, 2.2), (-4, 2.6), (2, 2.4), (7, 1.2)]),
    dorsal=lambda z: 1.4 + (0.4 if z > 2 else 0), dorsal_span=(-4.5, 6.5), anal=lambda z: 1.0, anal_span=(0.5, 6.5),
    tail_kind="round", tail_len=3, tail_height=4.5, tail_root_half=0.9,
    eye=(4.0, -6.0), pectoral=(2.8, 2.5), pelvic=(2.0, 1.2),
    paint=paint, fin_paint=fin_paint, swim=(1.0, 0.38, 28), min_contrast=35, extras=_reef.cirri("#3c2b2b"))

SPEC = S.spec()
