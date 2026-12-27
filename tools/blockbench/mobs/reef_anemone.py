"""Reef fish species: Anemone (vanilla "Anemone": stripey, orange / gray).

Real fish: the skunk anemonefish (Amphiprion akallopisos). A slim clownfish body with a rounded head and
round tail, warm orange-peach with one white stripe that runs along the whole back, from the snout to the
tail. Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

ORANGE, PEACH, WHITE = "#ec8a3c", "#f4a868", "#fbf4ea"


def paint(part, p, n, u, v):
    x, y, z = p
    if n[1] > 0 and abs(x) < 1.0 and z > -6.5:
        return WHITE  # the skunk stripe on the ridge of the back
    if v > 0.8 and z > -6.5:
        return WHITE
    return PEACH if v < 0.3 else ORANGE


def fin_paint(part, p, n, t, u):
    if part == "fin_dorsal":
        return WHITE if t < 0.3 else "#f6c9a0"
    return "#f4b078" if t < 0.75 else "#f8cfa6"


TOP, BOTTOM = _reef.oval(-7.5, 7, 3, 2.8, snout_drop=0.5)

S = _reef.Species(
    "reef_anemone", name="Anemone", name_de="Anemonenfisch",
    summary="Schlanker Anemonenfisch in Pfirsich-Orange mit einem weissen Streifen über den ganzen Rücken.",
    snout=-7.5, tail_root=7, head_end=-3, body_end=3, back_end=5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7.5, 1.4), (-4, 2.6), (2, 2.6), (6, 1.4)]),
    dorsal=lambda z: 1.8 if z < -0.5 else 0.8 if z < 0.5 else 2.0 * (1 - max(0, z - 3) / 3),
    dorsal_span=(-3, 6), anal=lambda z: 1.8 * (1 - abs(z - 3.5) / 2.2), anal_span=(2, 6),
    tail_kind="round", tail_len=3.5, tail_height=5.5,
    eye=(3.8, -5.0), pectoral=(2.4, 2), pelvic=(2.8, 1.5),
    paint=paint, fin_paint=fin_paint, swim=(1.2, 0.45, 24))

SPEC = S.spec()
