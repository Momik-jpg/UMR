"""Reef fish species: Tomato Clownfish (vanilla "Tomato Clownfish": kob, red / white).

Real fish: Amphiprion frenatus. A stout, round clownfish. Tomato red with a dark, soft-edged saddle on the
flank and one white band behind the eye, edged in black; glowing orange-red fins.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

RED, LIGHT, DARK, DEEP, WHITE, EDGE = "#ec4124", "#fb6b3a", "#a92a1c", "#cc3420", "#fffaf0", "#26181a"


def paint(p, n, u, v):
    x, y, z = p
    b = _reef.bands(z - 0.06 * (y - 3) ** 2, [(-3.5, -2.0, WHITE)], EDGE)
    if b:
        return b
    d = ((z - 1.6) / 3.2) ** 2 + ((y - 4.4) / 2.6) ** 2
    if d < 1:
        return DARK if d < 0.6 else DEEP  # the darker saddle of adult fish
    return DEEP if v > 0.85 else RED if v > 0.32 else LIGHT


def fin_paint(part, p, t, u):
    return RED if t < 0.4 else LIGHT if t < 0.75 else "#ffa05c"


S = _reef.Species(
    "reef_tomato_clownfish", plans.CLOWN,
    name="Tomato Clownfish", name_de="Tomaten-Clownfisch",
    summary="Runder tomatenroter Clownfisch mit dunklem Sattel und einem weissen, schwarz gesäumten Band hinter dem Auge.",
    paint=paint, fin_paint=fin_paint, ring="#ffb04a", swim=(1.2, 0.45, 24), belly=0.0)
SPEC = S.spec()
