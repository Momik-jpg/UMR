"""Reef fish species: Ornate Butterflyfish (vanilla "Ornate Butterflyfish": clayfish, white / orange).

Real fish: Chaetodon ornatissimus. A white disc with slanting orange lines across the flank, an orange
face, a black eye bar and black lines on the rear fins and tail. Built with _reef_butterfly.
"""
from __future__ import annotations

from mobs import _reef, _reef_butterfly as bf

WHITE, ORANGE, FACE = "#f6f2ea", "#ec8a2a", "#f3b24a"


def paint(part, p, n, u, v):
    x, y, z = p
    if bf.eye_bar(p):
        return bf.EYE_BAR
    if z < -5.5:
        return FACE
    if n[0] != 0 and -4 < z < 4.5 and (_reef.tx(z) - _reef.tx(y)) % 4 == 0:
        return ORANGE  # slanting stripes, rising to the back
    return WHITE


def fin_paint(part, p, n, t, u):
    if part in ("tail", "fin_dorsal", "fin_anal"):
        return bf.EYE_BAR if 0.55 < t < 0.75 else FACE if t >= 0.75 else WHITE
    return WHITE


S = bf.species("reef_ornate_butterflyfish", name="Ornate Butterflyfish", name_de="Prachtfalterfisch",
               summary="Weisse Scheibe mit schrägen orangen Streifen, orangem Gesicht, schwarzem Augenbalken und dunkel gesäumten Flossen.",
               paint=paint, fin_paint=fin_paint)
SPEC = S.spec()
