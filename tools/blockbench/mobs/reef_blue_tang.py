"""Reef fish species: Blue Tang (vanilla "Blue Tang": flopper, gray / blue).

Real fish: Paracanthurus hepatus (palette surgeonfish). An oval, flat tang with a small pointed snout.
Royal blue with the black "palette" mark (a band from the eye along the back that loops back over the
flank), black-rimmed dorsal and anal fins, a yellow triangle on the tail and a yellow pectoral fin.
Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

BLUE, LIGHT, BLACK, YELLOW = "#2a5cd6", "#4a7ee8", "#151a2c", "#f4d02a"


def paint(part, p, n, u, v):
    x, y, z = p
    if z >= 4.5:
        return YELLOW  # the yellow wedge starts on the tail root
    # palette: an upper band from the eye to the tail root and a loop that dips over the flank
    if -4.5 <= z < 4.5 and v > 0.72:
        return BLACK
    if -1.0 <= z < 3.0 and 0.45 < v <= 0.72 and not (0.0 <= z < 2.0 and 0.5 < v < 0.68):
        return BLACK
    return LIGHT if v < 0.28 else BLUE


def fin_paint(part, p, n, t, u):
    if part == "tail":
        return YELLOW if t < 0.75 else BLACK
    if part == "fin_pectoral":
        return YELLOW
    if part in ("fin_dorsal", "fin_anal"):
        return BLACK if t > 0.55 else BLUE
    return BLUE


TOP, BOTTOM = _reef.disc(-7.5, 6, 3, 3.6, snout=1.5)

S = _reef.Species(
    "reef_blue_tang", name="Blue Tang", name_de="Paletten-Doktorfisch",
    summary="Königsblauer Doktorfisch mit schwarzer Palettenzeichnung, gelbem Schwanzdreieck und gelber Brustflosse.",
    snout=-7.5, tail_root=6, head_end=-3, body_end=2.5, back_end=4.5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7.5, 1.2), (-4, 2.4), (2, 2.4), (6, 1.2)]),
    dorsal=lambda z: 1.8, dorsal_span=(-4, 5.5), anal=lambda z: 1.6, anal_span=(-0.5, 5.5),
    tail_kind="lunate", tail_len=3.5, tail_height=6.5, tail_root_half=1.0,
    eye=(4.5, -5.0), pectoral=(2.6, 2), pelvic=(2.4, 1.4),
    paint=paint, fin_paint=fin_paint, swim=(1.3, 0.48, 20))

SPEC = S.spec()
