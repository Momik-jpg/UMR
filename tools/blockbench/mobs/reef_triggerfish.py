"""Reef fish species: Triggerfish (vanilla "Triggerfish": sunstreak, gray / white).

Real fish: the Picasso triggerfish (Rhinecanthus aculeatus). A diamond-shaped body with a long sloping
face, the eye set high and far back, a short "trigger" spine on the back, soft dorsal and anal fins
opposite each other and a rounded square tail. Beige-grey back, white belly, blue and black lines from
the eye to the pectoral fin, a black wedge with slanted white-blue lines on the rear flank.
Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

BEIGE, WHITE, BLUE, BLACK, YELLOW = "#cfc4ae", "#f6f4ee", "#3a7ed4", "#1e1e22", "#e8b830"


def paint(part, p, n, u, v):
    x, y, z = p
    if n[0] != 0:
        if -4.0 <= z < -1.5 and abs((y - 3.6) + (z + 4.0) * 0.45) < 0.3:
            return BLUE  # the line from the eye down to the pectoral fin
        if 0.5 <= z < 4.0 and 0.3 < v < 0.65:
            return WHITE if (_reef.tx(z) - _reef.tx(y)) % 3 == 0 else BLACK  # the striped wedge
        if 4.0 <= z < 5.5 and 0.35 < v < 0.6:
            return BLACK
    if z < -6.5 and v < 0.5:
        return YELLOW  # the yellow chin
    return WHITE if v < 0.35 else BEIGE


def dorsal(z):
    if -2.0 <= z < -1.0:
        return 1.4  # the trigger spine
    if 1.5 <= z < 5.0:
        return 1.8 * (1 - abs(z - 3.0) / 2.5) + 0.4
    return 0.0


def fin_paint(part, p, n, t, u):
    if part == "fin_dorsal" and p[2] < 0:
        return "#8a826e"
    return "#e0d6c0" if t < 0.7 else BEIGE


TOP, BOTTOM = _reef.disc(-8, 6, 2.8, 3.8, snout=3.0)

S = _reef.Species(
    "reef_triggerfish", name="Triggerfish", name_de="Picasso-Drückerfisch",
    summary="Rautenförmiger Drückerfisch mit langem Gesicht, hohem Auge, Abzugsstachel, blauen Augenlinien und schwarz-weiss gestreiftem Keil.",
    snout=-8, tail_root=6, head_end=-3, body_end=2, back_end=4.5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-8, 1.2), (-4, 2.6), (2, 2.6), (6, 1.2)]),
    dorsal=dorsal, dorsal_span=(-2, 5), anal=lambda z: 1.8 * (1 - abs(z - 3.0) / 2.5) + 0.4, anal_span=(1, 5),
    tail_kind="square", tail_len=3, tail_height=5.5,
    eye=(4.8, -3.5), pectoral=(2.0, 2), pelvic=(1.0, 0),
    paint=paint, fin_paint=fin_paint, swim=(1.4, 0.5, 18))

SPEC = S.spec()
