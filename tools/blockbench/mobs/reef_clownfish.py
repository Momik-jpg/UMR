"""Reef fish species: Clownfish (vanilla "Clownfish": kob, orange / white).

Real fish: Amphiprion ocellaris. A short oval body, a blunt rounded head with a big eye (orange iris), a notched dorsal fin and a round
tail. Bright orange with three white bands (behind the eye, mid body, tail root), each edged in black;
all fins orange with black rims. Built with _reef.Species.
"""
from __future__ import annotations

import math

from mobs import _reef

ORANGE, WHITE, EDGE = "#f07a1c", "#fbf7ef", "#1e1a18"


def band(z: float) -> str | None:
    return _reef.bands(z, [(-3.5, -2.5, WHITE), (0.5, 2.5, WHITE), (5.5, 6.5, WHITE)], EDGE)


def paint(part, p, n, u, v):
    return band(p[2]) or ORANGE


def fin_paint(part, p, n, t, u):
    if t > 0.78 and part != "fin_pectoral":
        return EDGE
    if part == "tail" and t > 0.62:
        return WHITE
    return ORANGE


def _blunt(z: float, half: float, sign: float) -> float:
    """A blunt, rounded clownfish head (no snout block): the front rises fast, the rear tapers as an oval."""
    u = min(1.0, max(0.0, (z + 7.5) / 14.5))
    s = math.sin(math.pi * u) ** (0.45 if u < 0.5 else 0.85)
    return 3 + sign * max(1.0, half * s, 1.8 if u < 0.2 else 0)


def TOP(z):
    return _blunt(z, 3.0, 1)


def BOTTOM(z):
    return _blunt(z, 2.7, -1)

S = _reef.Species(
    "reef_clownfish", name="Clownfish", name_de="Clownfisch",
    summary="Orange mit stumpfem rundem Kopf, grossem Auge mit orangem Ring, drei weissen, schwarz gesäumten Bändern; runder Kopf, gekerbte Rückenflosse, runder Schwanz.",
    snout=-7.5, tail_root=7, head_end=-3, body_end=3, back_end=5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7.5, 2.2), (-5.5, 3), (2, 3), (6, 1.4)]),
    dorsal=lambda z: 2.2 if z < -0.5 else 0.9 if z < 0.5 else 2.4 * (1 - max(0, z - 3) / 3),
    dorsal_span=(-3, 6), anal=lambda z: 2.0 * (1 - abs(z - 3.5) / 2.2), anal_span=(2, 6),
    tail_kind="round", tail_len=3.5, tail_height=6,
    eye=(4.0, -5.0), eye_size=2.0, ring="#f6a23c", pectoral=(2.6, 2), pelvic=(3, 1.6),
    paint=paint, fin_paint=fin_paint, swim=(1.2, 0.45, 24))

SPEC = S.spec()
