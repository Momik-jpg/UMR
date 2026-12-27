"""Reef fish species: Red Snapper (vanilla "Red Snapper": blockfish, red / white).

Real fish: Lutjanus campechanus. A strong, high-backed snapper with a spiny dorsal fin and a forked tail. Rose
red, deeper on the back, fading over pink scale rows to a white belly; red fins with dark rims.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

BACK, RED, PINK, BELLY = "#bf2d34", "#ee5750", "#f99a90", "#fff0ea"


def paint(p, n, u, v):
    a = v + (0.05 if _reef.tx(p[2]) % 4 < 2 else 0)  # the tones meet along scale rows, not in a ruled line
    return BACK if a > 0.82 else RED if a > 0.48 else PINK if a > 0.27 else BELLY


def fin_paint(part, p, t, u):
    if part == "fin_pelvic":
        return PINK
    return BACK if t > 0.7 else RED if t < 0.45 else "#f77468"


S = _reef.Species(
    "reef_red_snapper", plans.SNAPPER,
    name="Red Snapper", name_de="Roter Schnapper",
    summary="Kräftiger, hochrückiger Schnapper in Rosenrot mit weissem Bauch, Stachelflosse und gegabeltem Schwanz.",
    paint=paint, fin_paint=fin_paint, ring="#ffc060", swim=(1.3, 0.46, 22), belly=0.0)
SPEC = S.spec()
