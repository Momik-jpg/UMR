"""Reef fish species: Yellowtail Parrotfish (vanilla "Yellowtail Parrotfish": dasher, cyan / yellow).

Real fish: Sparisoma rubripinne. A heavy blue-green body with darker scale edges and a pale beak, a yellow
tail root and a bright yellow crescent tail; yellow-tipped fins.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

TEAL, LIGHT, DEEP, EDGE, YELLOW, BEAK = "#2fa9c6", "#73d2e0", "#1f7da0", "#1f86a4", "#ffd832", "#f2f7ea"


def paint(p, n, u, v):
    x, y, z = p
    if z < -7.8 and v < 0.85:
        return BEAK
    if z - 0.12 * abs(y - 3.2) >= 4.8:
        return YELLOW
    if n[0] != 0 and z < -4 and abs(y - 2.7 - (z + 6) * 0.12) < 0.3:
        return YELLOW
    if n[0] != 0 and z > -3 and 0.12 < v < 0.9:
        a, b = _reef.tx(z), _reef.tx(y)
        k = (a + (b // 3) * 2) % 4
        if (b % 3 == 0 and k in (1, 2)) or (b % 3 == 1 and k == 3):
            return EDGE if v > 0.34 else TEAL
    return DEEP if v > 0.84 else TEAL if v > 0.34 else LIGHT


def fin_paint(part, p, t, u):
    if part == "tail":
        return YELLOW if t < 0.75 else "#fff07e"
    return YELLOW if t > 0.6 else TEAL if t < 0.35 else LIGHT


S = _reef.Species(
    "reef_yellowtail_parrotfish", plans.PARROT,
    name="Yellowtail Parrotfish", name_de="Gelbschwanz-Papageifisch",
    summary="Grosser blaugrüner Papageifisch mit dunkel gesäumten Schuppen, hellem Schnabel und leuchtend gelbem Sichelschwanz.",
    paint=paint, fin_paint=fin_paint, ring="#ffd832", swim=(1.2, 0.42, 22), belly=0.0, scales=0.0)
SPEC = S.spec()
