"""Reef fish species: Threadfin (vanilla "Threadfin": flopper, white / yellow).

Real fish: the threadfin butterflyfish (Chaetodon auriga). A white disc with two fields of fine grey lines
that meet at right angles, a black eye bar, a yellow rear with a black false eye on the soft dorsal fin, which
ends in a trailing thread.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

WHITE, GREY, YELLOW, GOLD, BAR = "#fbf8f0", "#a7aeb9", "#ffd630", "#f3b41c", "#1d1b22"


def paint(p, n, u, v):
    x, y, z = p
    if -5.5 <= _reef.bow(p, 0.05, 4.5) < -3.5 and v > 0.12:
        return BAR
    if z + (y - 3) * 0.35 >= 2.6:
        return YELLOW if v < 0.82 else GOLD
    if n[0] != 0 and -3 < z and 0.1 < v < 0.9:
        k = z - y if y > 3.2 - (z + 3) * 0.2 else z + y - 6.4
        if _reef.tx(k + 30) % 5 == 0:
            return GREY
    return WHITE


def fin_paint(part, p, t, u):
    x, y, z = p
    if part == "fin_dorsal" and (z - 3.6) ** 2 + (y - 9.0) ** 2 < 0.8:
        return BAR  # the false eye
    if part in ("tail", "fin_anal", "fin_dorsal"):
        return WHITE if part == "fin_dorsal" and z < 0 else YELLOW if t < 0.7 else GOLD
    return WHITE


S = _reef.Species(
    "reef_threadfin", plans.BUTTERFLY.but(
        dorsal=[[(-3.5, 6), (-3.6, 8.6), (-1, 10.2), (2, 11.0), (5.4, 11.2), (9.6, 10.4), (9.6, 9.5), (6.6, 9.0), (5.2, 5), (2, 5)]]),
    name="Threadfin", name_de="Fähnchen-Falterfisch",
    summary="Weisse Scheibe mit feinen Linienfeldern, gelbem Hinterteil, falschem Auge auf der Rückenflosse und langem Flossenfähnchen.",
    paint=paint, fin_paint=fin_paint, swim=(1.5, 0.5, 18), belly=0.0, scales=0.0)
SPEC = S.spec()
