"""Reef fish species: Parrotfish (vanilla "Parrotfish": dasher, cyan / pink).

Real fish: a terminal-phase parrotfish such as Scarus quoyi. Turquoise-green body whose big scales have
pink edges, a pale beak, pink lines on the face, pink-edged fins and a lunate tail with pink rims.
Built with _reef_parrot.
"""
from __future__ import annotations

from mobs import _reef_parrot as parrot

TEAL, EDGE, PINK, BEAK = "#1ea89a", "#58c8b0", "#ec8cb0", "#cfeee4"


def paint(part, p, n, u, v):
    x, y, z = p
    if z < -7.5 and v < 0.7:
        return BEAK  # the beak: the lower front of the snout
    if z < -4 and n[0] != 0 and (abs(y - 3.0) < 0.3 or abs(y - 1.8) < 0.3):
        return PINK  # the lines across the cheek
    if n[0] != 0 and z > -3.5 and parrot.scale_edge(p):
        return EDGE if v > 0.3 else PINK
    return TEAL


def fin_paint(part, p, n, t, u):
    return PINK if t > 0.7 or part == "fin_pelvic" else TEAL


S = parrot.species("reef_parrotfish", name="Parrotfish", name_de="Papageifisch",
                   summary="Grosser türkisgrüner Papageifisch mit rosa gesäumten Schuppen, hellem Schnabel, rosa Gesichtslinien und Sichelschwanz.",
                   paint=paint, fin_paint=fin_paint)
SPEC = S.spec()
