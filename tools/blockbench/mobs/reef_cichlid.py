"""Reef fish species: Cichlid (vanilla "Cichlid": sunstreak, blue / gray).

Real fish: a Lake Malawi mbuna cichlid (Pseudotropheus demasoni). A perch body with a long dorsal fin that
ends in a point and a round tail. Bright blue with soft-edged dark bars that narrow to the belly, a pale blue
face and egg spots on the anal fin.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

BLUE, LIGHT, BAR, FACE, FIN = "#3f7bf0", "#6fa4fa", "#26357e", "#8dbcff", "#2f58c4"


def paint(p, n, u, v):
    x, y, z = p
    b = _reef.bow(p, 0.05, 3.5)
    if z < -5.6 or (z < -4 and v < 0.35):
        return FACE
    if -4.0 <= b < -3.2 and v > 0.55:
        return BAR
    if b > -2.6 and v > 0.16 and (b + 2.4) % 2.5 < 1.0 + 0.4 * v:
        return BAR
    return BLUE if v > 0.35 else LIGHT


def fin_paint(part, p, t, u):
    if part == "fin_anal" and t > 0.45 and _reef.tx(p[2]) % 4 < 2:
        return "#ffd866"  # egg spots
    if part in ("fin_dorsal", "fin_anal"):
        return "#c4dcff" if t > 0.75 else BAR if t < 0.3 else FIN
    return FIN if t < 0.5 else BLUE if t < 0.8 else FACE


S = _reef.Species(
    "reef_cichlid", plans.CICHLID,
    name="Cichlid", name_de="Buntbarsch",
    summary="Leuchtend blauer Barsch mit dunklen Querbinden, hellem Gesicht, langer spitzer Rückenflosse und gelben Eiflecken.",
    paint=paint, fin_paint=fin_paint, ring="#ffd866", swim=(1.2, 0.45, 24), belly=0.15)
SPEC = S.spec()
