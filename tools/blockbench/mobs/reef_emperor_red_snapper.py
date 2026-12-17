"""Reef fish species: Emperor Red Snapper (vanilla "Emperor Red Snapper": clayfish, white / red).

Real fish: a young emperor red snapper (Lutjanus sebae). A tall, high-backed snapper with a sloping
forehead, a spiny dorsal fin and a slightly forked tail. White with three broad red bands: one through
the eye, a curved one from the dorsal fin down to the belly, one from the soft dorsal to the tail.
Built with _reef.Species.
"""
from __future__ import annotations

from mobs import _reef

WHITE, RED, DARK = "#f6eeea", "#c42a24", "#901c18"


def red(z, y) -> bool:
    s = z + (y - 3) * 0.6  # the bands slant forward to the back
    return -6.5 <= s < -4.5 or -1.5 <= s < 1.0 or 3.5 <= s < 6.5


def paint(part, p, n, u, v):
    x, y, z = p
    if red(z, y):
        return DARK if v > 0.85 else RED
    return WHITE


def fin_paint(part, p, n, t, u):
    x, y, z = p
    if part == "tail":
        return RED if t < 0.8 else DARK
    return RED if red(z, y) else "#f0d6d0"


TOP, BOTTOM = _reef.oval(-7.5, 6.5, 2.6, 3.6, snout_drop=1.2)

S = _reef.Species(
    "reef_emperor_red_snapper", name="Emperor Red Snapper", name_de="Kaiserschnapper",
    summary="Hochrückiger weisser Schnapper mit drei breiten, schrägen roten Bändern und leicht gegabeltem Schwanz.",
    snout=-7.5, tail_root=6.5, head_end=-3, body_end=2.5, back_end=4.5,
    top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7.5, 1.4), (-4, 2.8), (2, 2.8), (6.5, 1.2)]),
    dorsal=lambda z: 2.0 * (1 - abs(z - 0.5) / 5.5) + 0.4, dorsal_span=(-3, 5.5),
    anal=lambda z: 1.8 * (1 - abs(z - 3.5) / 2.5), anal_span=(1.5, 5.5),
    tail_kind="fork", tail_len=3.5, tail_height=6.5,
    eye=(4.0, -5.0), pectoral=(2.8, 2), pelvic=(3, 1.8),
    paint=paint, fin_paint=fin_paint, swim=(1.3, 0.46, 22))

SPEC = S.spec()
