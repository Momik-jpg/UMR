"""Reef fish species: Ornate Butterflyfish (vanilla "Ornate Butterflyfish": clayfish, white / orange).

Real fish: Chaetodon ornatissimus. A white disc with slanting orange lines that rise to the back, a yellow
face with black bars and black-yellow rims on the rear fins and the tail.
"""
from __future__ import annotations

from mobs import _reef, _reef_plans as plans

WHITE, SHADE, ORANGE, FACE, BAR = "#fbf7ee", "#e6e2dc", "#f28a24", "#ffd048", "#1d1b22"


def paint(p, n, u, v):
    x, y, z = p
    b = _reef.bow(p, 0.05, 4.5)
    if -5.5 <= b < -3.5 and v > 0.1:
        return BAR
    if b < -3.0:
        return FACE
    if n[0] != 0 and z < 5 and (z * 0.9 - y + 20) % 2.5 < 1.0:
        return ORANGE  # slanting stripes, rising to the back
    return SHADE if v > 0.88 else WHITE


def fin_paint(part, p, t, u):
    if part == "tail":
        return FACE if t > 0.8 else BAR if t > 0.6 else WHITE
    if part in ("fin_dorsal", "fin_anal"):
        return FACE if t > 0.78 else BAR if t > 0.5 else WHITE
    return WHITE if t < 0.6 else FACE


S = _reef.Species(
    "reef_ornate_butterflyfish", plans.BUTTERFLY,
    name="Ornate Butterflyfish", name_de="Prachtfalterfisch",
    summary="Weisse Scheibe mit schrägen orangen Streifen, gelbem Gesicht, schwarzem Augenbalken und schwarz-gelb gesäumten Flossen.",
    paint=paint, fin_paint=fin_paint, swim=(1.5, 0.5, 18), belly=0.0, scales=0.0)
SPEC = S.spec()
