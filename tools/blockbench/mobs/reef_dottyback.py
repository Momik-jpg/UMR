"""Reef fish species: Dottyback (vanilla "Dottyback": blockfish, purple / yellow).

Real fish: the royal dottyback (Pictichromis paccagnellae). A small, slender body with a long low dorsal fin
and a round tail. The front half is vivid purple-magenta, the rear half and the tail bright yellow, with a few
mixed scales where they meet.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

PURPLE, VIOLET, DEEP, YELLOW, GOLD = "#a83cdc", "#c263ec", "#8427b4", "#ffd829", "#f4b81a"


def front(z, y) -> bool:
    return z - (y - 3) * 0.45 < 0.4 + (0.5 if _reef.tx(y) % 4 < 2 else 0)  # the slanting, scale-toothed split


def paint(p, n, u, v):
    x, y, z = p
    if front(z, y):
        return DEEP if v > 0.8 else PURPLE if v > 0.36 else VIOLET
    return GOLD if v > 0.8 else YELLOW


def fin_paint(part, p, t, u):
    if front(p[2], p[1]):
        return PURPLE if t < 0.6 else VIOLET
    return YELLOW if t < 0.65 else "#ffe978"


S = _reef.Species(
    "reef_dottyback", plans.SLENDER,
    name="Dottyback", name_de="Zwergbarsch",
    summary="Kleiner Barsch: vorne leuchtend violett, hinten knallgelb, mit schräger, geschuppter Trennlinie.",
    paint=paint, fin_paint=fin_paint, ring="#f7c8ff", swim=(1.1, 0.42, 26), belly=0.12)
SPEC = S.spec()
