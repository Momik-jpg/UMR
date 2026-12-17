"""Reef fish species: Red Snapper (vanilla "Red Snapper": blockfish, red / white).

Real fish: Lutjanus campechanus. A strong, high-backed snapper with a pointed head, a spiny dorsal fin
and a forked tail. Rose red, deeper on the back, fading to a white-pink belly; red fins with darker rims.
Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

BACK, RED, PINK, BELLY = "#b02a2c", "#e0504a", "#f09088", "#fbe6e0"


def paint(part, p, n, u, v):
    if v < 0.25:
        return BELLY
    if v < 0.45:
        return PINK
    return BACK if v > 0.82 else RED


def fin_paint(part, p, n, t, u):
    return BACK if t > 0.78 else RED if part != "fin_pelvic" else PINK


TOP, BOTTOM = _reef.oval(-8, 6.5, 2.8, 3.4, snout_drop=1.4)

S = _reef.Species(
    "reef_red_snapper", name="Red Snapper", name_de="Roter Schnapper",
    summary="Kräftiger, hochrückiger Schnapper in Rosenrot mit weissem Bauch, spitzem Kopf und gegabeltem Schwanz.",
    snout=-8, tail_root=6.5, head_end=-3.5, body_end=2.5, back_end=4.5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-8, 1.2), (-4, 3.0), (2, 3.0), (6.5, 1.2)]),
    dorsal=lambda z: 1.8 * (1 - abs(z - 0.5) / 5.5) + 0.4, dorsal_span=(-3.5, 5.5),
    anal=lambda z: 1.8 * (1 - abs(z - 3.5) / 2.5), anal_span=(1.5, 5.5),
    tail_kind="fork", tail_len=4, tail_height=7,
    eye=(4.0, -5.5), pectoral=(2.8, 2), pelvic=(3, 1.8),
    paint=paint, fin_paint=fin_paint, swim=(1.3, 0.46, 22))

SPEC = S.spec()
