"""Reef fish species: Cotton Candy Betta (vanilla "Cotton Candy Betta": spotty, pink / light blue).

Real fish: a halfmoon betta (Betta splendens) in pastel "candy" colours. A small slim body with an
upturned mouth and huge flowing fins: a tall dorsal, an anal fin that runs along the whole belly and a
fan tail as big as the body. Pink body, the fins fade from pink to light blue with blue spots.
Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

PINK, LIGHT, BLUE, SPOT = "#f08cb4", "#f8b8d0", "#6cc8ec", "#3a9ad8"


def paint(part, p, n, u, v):
    x, y, z = p
    if n[0] != 0 and _reef.tx(y) % 3 == 0 and (_reef.tx(z) + _reef.tx(y)) % 5 == 0:
        return BLUE
    return LIGHT if v < 0.3 else PINK


def fin_paint(part, p, n, t, u):
    x, y, z = p
    if part in ("tail", "fin_dorsal", "fin_anal"):
        if t > 0.45 and (_reef.tx(z) * 3 + _reef.tx(y)) % 7 == 0:
            return SPOT
        return PINK if t < 0.3 else LIGHT if t < 0.55 else BLUE
    return LIGHT


TOP, BOTTOM = _reef.oval(-7.5, 4.5, 3, 2.0, snout_drop=-0.3)

S = _reef.Species(
    "reef_cotton_candy_betta", name="Cotton Candy Betta", name_de="Zuckerwatte-Kampffisch",
    summary="Schlanker rosa Kampffisch mit riesigen, wehenden Flossen, die von Rosa zu Hellblau verlaufen, mit blauen Tupfen.",
    snout=-7.5, tail_root=4.5, head_end=-4, body_end=1, back_end=3,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7.5, 1.4), (-4, 2.0), (2, 2.0), (4.5, 1.2)]),
    dorsal=lambda z: 3.5 * min(1.0, (z + 0.5) / 2.0), dorsal_span=(-0.5, 5.5),
    anal=lambda z: 3.6 * min(1.0, (z + 4) / 3.0), anal_span=(-4, 5),
    tail_kind="fan", tail_len=6, tail_height=11, tail_root_half=1.0,
    eye=(3.8, -5.5), pectoral=(2.0, 2), pelvic=(3.5, 2.5),
    paint=paint, fin_paint=fin_paint, swim=(1.6, 0.6, 16))

SPEC = S.spec()
