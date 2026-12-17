"""Reef fish species: Threadfin (vanilla "Threadfin": flopper, white / yellow).

Real fish: the threadfin butterflyfish (Chaetodon auriga). A white disc with crossing grey lines, a black
eye bar, a yellow rear half with a black dot on the soft dorsal fin, which ends in a long thread.
Built with _reef_butterfly.
"""
from __future__ import annotations

from mobs import _reef, _reef_butterfly as bf

WHITE, GREY, YELLOW = "#f4f2ec", "#9aa0a8", "#f4cf2c"


def dorsal(z):
    if z > 4.0:
        return 3.6  # the thread
    return 2.4 * (1 - abs(z - 1.0) / 5.0)


def paint(part, p, n, u, v):
    x, y, z = p
    if bf.eye_bar(p):
        return bf.EYE_BAR
    if z >= 1.5 and v > 0.45:
        return YELLOW
    if n[0] != 0 and -3.0 < z < 1.5:
        # thin chevron lines (Momik: the cross-hatch read as a strange texture): up-back lines on the
        # front, down-back lines on the middle, meeting in one shallow V, 3 px apart
        k = _reef.tx(z) - _reef.tx(y) if z < -0.5 else _reef.tx(z) + _reef.tx(y) - 2 * _reef.tx(-0.5)
        if k % 6 == 0:
            return GREY
    return WHITE


def fin_paint(part, p, n, t, u):
    x, y, z = p
    if part == "fin_dorsal" and 2.0 <= z < 3.5 and 0.2 < t < 0.6:
        return bf.EYE_BAR  # the false eye on the soft dorsal fin
    if part in ("tail", "fin_anal", "fin_dorsal"):
        return YELLOW
    return WHITE


S = bf.species("reef_threadfin", name="Threadfin", name_de="Fähnchen-Falterfisch",
               summary="Weisse Scheibe mit gekreuzten Linien, gelbem Hinterteil, falschem Auge auf der Rückenflosse und langem Flossenfaden.",
               paint=paint, fin_paint=fin_paint, dorsal=dorsal)
SPEC = S.spec()
