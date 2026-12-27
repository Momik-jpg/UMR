"""Reef fish species: Blue Tang (vanilla "Blue Tang": flopper, gray / blue).

Real fish: Paracanthurus hepatus (palette surgeonfish). An oval, flat tang with a small snout. Royal blue with
the black "palette" mark (a band from the eye along the back that loops back over the flank), black-rimmed
fins, a yellow triangle on the tail and yellow pectoral tips.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

BLUE, LIGHT, DEEP, BLACK, YELLOW = "#2f6be6", "#5b95f6", "#2350c4", "#161a30", "#ffd52e"


def palette(z, y) -> bool:
    """The black palette: a band along the back from the eye to the tail and a loop over the flank."""
    if -4.0 <= z < 5.0 and y > 5.6 - 0.02 * z * z and y > 5.0:
        return True
    ring = ((z - 1.2) / 3.4) ** 2 + ((y - 4.4) / 1.9) ** 2
    return ring < 1.0 and not ((z - 0.9) / 1.7) ** 2 + ((y - 4.2) / 0.8) ** 2 < 1.0


def paint(p, n, u, v):
    x, y, z = p
    if z >= 4.5 and abs(y - 3.3) < 0.9 + (z - 4.5) * 0.8:
        return YELLOW  # the wedge starts on the tail root
    if v < 0.93 and palette(z, y):
        return BLACK
    return DEEP if v > 0.85 else BLUE if v > 0.32 else LIGHT


def fin_paint(part, p, t, u):
    if part == "tail":
        return BLACK if abs(p[1] - 3.3) > 0.9 + (p[2] - 4.5) * 0.62 else YELLOW
    if part == "fin_pectoral":
        return YELLOW if t > 0.45 else BLUE
    if part in ("fin_dorsal", "fin_anal"):
        return BLACK if t > 0.62 else BLUE
    return LIGHT


S = _reef.Species(
    "reef_blue_tang", plans.TANG.but(
        top=[(-8, 3.8), (-7, 4.7), (-5.5, 5.9), (-3, 7.2), (0, 7.6), (3, 6.7), (5, 5.0), (6.5, 4.3)],
        bottom=[(-8, 2.4), (-7, 1.7), (-5.5, 0.7), (-3, -0.4), (0, -0.8), (3, 0.1), (5, 1.7), (6.5, 2.3)],
        dorsal=[[(-4.2, 5), (-4, 7.6), (-2, 9.2), (2, 9.6), (5, 8.8), (6.2, 7.2), (5.2, 4.6), (1, 5)]],
        anal=[[(-0.8, 1), (-0.8, -1.6), (1.5, -2.8), (4.6, -2.4), (6, -0.8), (5.2, 2.0), (2, 2)]],
        eye=(4.6, -5.0), tail=("lunate", 3.6, 7)),
    name="Blue Tang", name_de="Paletten-Doktorfisch",
    summary="Königsblauer Doktorfisch mit schwarzer Palettenzeichnung, gelbem Schwanzdreieck und gelben Brustflossen.",
    paint=paint, fin_paint=fin_paint, ring="#8fc0ff", swim=(1.3, 0.48, 20), belly=0.15)
SPEC = S.spec()
