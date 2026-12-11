"""Reef fish species: Yellowtail Parrotfish (vanilla "Yellowtail Parrotfish": dasher, cyan / yellow).

Real fish: the redtail/yellowtail parrotfish (Sparisoma rubripinne / S. chrysopterum). Blue-green body
with darker scale edges and a pale beak, a yellow peduncle and a bright yellow lunate tail; yellow-tipped
fins. Built with _reef_parrot.
"""
from __future__ import annotations

from mobs import _reef_parrot as parrot

TEAL, EDGE, YELLOW, BEAK = "#2a9cb0", "#1a7488", "#f6d22c", "#d4eef0"


def paint(part, p, n, u, v):
    x, y, z = p
    if z < -7.5 and v < 0.7:
        return BEAK  # the beak: the lower front of the snout
    if z >= 5.5:
        return YELLOW
    if n[0] != 0 and z > -3.5 and parrot.scale_edge(p):
        return EDGE
    return TEAL


def fin_paint(part, p, n, t, u):
    if part == "tail":
        return YELLOW
    return YELLOW if t > 0.7 else TEAL


S = parrot.species("reef_yellowtail_parrotfish", name="Yellowtail Parrotfish", name_de="Gelbschwanz-Papageifisch",
                   summary="Blaugrüner Papageifisch mit dunkel gesäumten Schuppen, hellem Schnabel und leuchtend gelbem Sichelschwanz.",
                   paint=paint, fin_paint=fin_paint)
SPEC = S.spec()
