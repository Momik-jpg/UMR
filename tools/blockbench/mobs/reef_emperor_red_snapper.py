"""Reef fish species: Emperor Red Snapper (vanilla "Emperor Red Snapper": clayfish, white / red).

Real fish: a young emperor red snapper (Lutjanus sebae). A high-backed snapper with a sloping forehead, a
spiny dorsal fin and a forked tail. White with three broad red bands: one through the eye, a curved one from
the dorsal fin to the belly, one from the soft dorsal to the lower tail.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

WHITE, SHADE, RED, DARK = "#fdf4ee", "#eedfd9", "#d8332c", "#a8201e"


def red(z, y) -> bool:
    s = z + (y - 3) * 0.55 - 0.03 * (y - 3) ** 2  # the bands slant and bend with the flank
    return -6.4 <= s < -4.2 or -1.4 <= s < 1.2 or 4.0 <= s < 6.4


def paint(p, n, u, v):
    x, y, z = p
    if red(z, y):
        return DARK if v > 0.84 else RED
    return SHADE if v > 0.84 else WHITE


def fin_paint(part, p, t, u):
    x, y, z = p
    if part == "tail":
        return RED if abs(y - 3.1) > 1.2 + (z - 7) * 0.2 else WHITE
    if part in ("fin_pectoral", "fin_pelvic"):
        return "#f4a49c" if t < 0.6 else RED
    return RED if red(z, y) or t > 0.75 else WHITE


S = _reef.Species(
    "reef_emperor_red_snapper", plans.SNAPPER,
    name="Emperor Red Snapper", name_de="Kaiserschnapper",
    summary="Hochrückiger weisser Schnapper mit drei breiten, geschwungenen roten Bändern und gegabeltem Schwanz.",
    paint=paint, fin_paint=fin_paint, ring="#ffd070", swim=(1.3, 0.46, 22), belly=0.0)
SPEC = S.spec()
