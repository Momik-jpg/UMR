"""Reef fish species: Parrotfish (vanilla "Parrotfish": dasher, cyan / pink).

Real fish: a terminal-phase parrotfish (Scarus). A heavy turquoise body whose big scales have pink edges, a
pale beak, pink bands on the cheek, pink-rimmed fins and a crescent tail.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

TEAL, LIGHT, DEEP, PINK, BEAK = "#22b7a6", "#5fd6bd", "#178f8c", "#f58fb6", "#f0f7e6"


def paint(p, n, u, v):
    x, y, z = p
    if z < -7.8 and v < 0.85:
        return BEAK
    if n[0] != 0 and z < -4 and (abs(y - 2.9 - (z + 6) * 0.12) < 0.3 or abs(y - 1.6 - (z + 6) * 0.12) < 0.3):
        return PINK  # the lines across the cheek
    if n[0] != 0 and z > -3 and 0.12 < v < 0.9:
        a, b = _reef.tx(z), _reef.tx(y)
        k = (a + (b // 3) * 2) % 4
        if (b % 3 == 0 and k in (1, 2)) or (b % 3 == 1 and k == 3):
            return PINK  # big scales with pink edges
    return DEEP if v > 0.84 else TEAL if v > 0.34 else LIGHT


def fin_paint(part, p, t, u):
    if part == "tail":
        return PINK if abs(p[1] - 3.2) > 2.2 or t > 0.85 else TEAL if t < 0.55 else LIGHT
    return PINK if t > 0.66 else TEAL if t < 0.4 else LIGHT


S = _reef.Species(
    "reef_parrotfish", plans.PARROT,
    name="Parrotfish", name_de="Papageifisch",
    summary="Grosser türkiser Papageifisch mit rosa gesäumten Schuppen, hellem Schnabel, rosa Wangenlinien und Sichelschwanz.",
    paint=paint, fin_paint=fin_paint, ring="#ffb0cc", swim=(1.2, 0.42, 22), belly=0.1, scales=0.0)
SPEC = S.spec()
