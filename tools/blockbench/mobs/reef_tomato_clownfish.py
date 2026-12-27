"""Reef fish species: Tomato Clownfish (vanilla "Tomato Clownfish": kob, red / white).

Real fish: Amphiprion frenatus. A stout oval clownfish body with a rounded head and round tail. Tomato
red, darker on the flank behind the head, with one white band just behind the eye, edged in black.
Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

RED, DARK, WHITE, EDGE = "#d8341c", "#9c2414", "#fbf7ef", "#221816"


def paint(part, p, n, u, v):
    x, y, z = p
    b = _reef.bands(z, [(-3.5, -2.5, WHITE)], EDGE)
    if b:
        return b
    if -1.0 <= z < 4.5 and 0.25 < v < 0.9:
        return DARK  # the darker saddle of adult tomato clownfish
    return RED


def fin_paint(part, p, n, t, u):
    return "#e8502a" if t < 0.75 else "#f0763c"


TOP, BOTTOM = _reef.oval(-7.5, 7, 3, 3.2, snout_drop=0.6)

S = _reef.Species(
    "reef_tomato_clownfish", name="Tomato Clownfish", name_de="Tomaten-Clownfisch",
    summary="Tomatenrot mit dunklem Sattel und einem weissen, schwarz gesäumten Band hinter dem Auge.",
    snout=-7.5, tail_root=7, head_end=-3, body_end=3, back_end=5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7.5, 1.4), (-4, 3), (2, 3), (6, 1.4)]),
    dorsal=lambda z: 2.0 if z < -0.5 else 0.9 if z < 0.5 else 2.3 * (1 - max(0, z - 3) / 3),
    dorsal_span=(-3, 6), anal=lambda z: 2.0 * (1 - abs(z - 3.5) / 2.2), anal_span=(2, 6),
    tail_kind="round", tail_len=3.5, tail_height=6,
    eye=(4.0, -5.0), pectoral=(2.6, 2), pelvic=(3, 1.6),
    paint=paint, fin_paint=fin_paint, swim=(1.2, 0.45, 24))

SPEC = S.spec()
