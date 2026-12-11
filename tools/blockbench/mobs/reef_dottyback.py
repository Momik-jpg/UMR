"""Reef fish species: Dottyback (vanilla "Dottyback": blockfish, purple / yellow).

Real fish: the royal dottyback (Pictichromis paccagnellae). A small, slender, torpedo body with a
long low dorsal fin and a round tail. The front half is vivid purple-magenta, the rear half and the
tail bright yellow, split by a clean diagonal line. Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

PURPLE, YELLOW, DEEP = "#9a34c8", "#f6cf22", "#7a249e"


def split(z, y) -> bool:
    return z - (y - 3) * 0.5 < 0.5  # front of the slanting split


def paint(part, p, n, u, v):
    x, y, z = p
    if split(z, y):
        return DEEP if v > 0.85 else PURPLE
    return YELLOW


def fin_paint(part, p, n, t, u):
    x, y, z = p
    return PURPLE if split(z, y) else YELLOW


TOP, BOTTOM = _reef.oval(-8, 7, 3, 2.2, snout_drop=0.3)

S = _reef.Species(
    "reef_dottyback", name="Dottyback", name_de="Zwergbarsch",
    summary="Schlanker kleiner Barsch: vorne leuchtend violett, hinten knallgelb, mit schräger, sauberer Trennlinie.",
    snout=-8, tail_root=7, head_end=-4, body_end=2, back_end=5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-8, 1.4), (-4, 2.2), (2, 2.2), (7, 1.2)]),
    dorsal=lambda z: 1.3, dorsal_span=(-3.5, 6.5), anal=lambda z: 1.3, anal_span=(2, 6.5),
    tail_kind="round", tail_len=3.0, tail_height=4.5,
    eye=(3.8, -6.0), pectoral=(2.0, 2), pelvic=(2.4, 1.2),
    paint=paint, fin_paint=fin_paint, swim=(1.1, 0.42, 26))

SPEC = S.spec()
