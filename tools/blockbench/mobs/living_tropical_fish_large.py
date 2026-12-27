"""Living Tropical Fish, shape B (Riff-Fisch, the tall vanilla shape: flopper, stripey, glitter,
blockfish, betty, clayfish).

Natural reference: tall, flat reef fish such as angelfish, tangs and butterflyfish: a deep disc of
a body, a small pointed snout, a high dorsal sail and an anal fin that sweep back towards the tail.
Built with _reef.Plan like the named species; tinted in game (see _reef_tinted.py). Rendered at 0.45.
"""
from __future__ import annotations

from mobs import _reef_plans as plans, _reef_tinted as tinted

S = tinted.Tinted(
    "living_tropical_fish_large", plans.TANG.but(
        dorsal=[[(-4, 6), (-4, 8.4), (-1.5, 10.8), (2, 12), (5.4, 12), (7.4, 11.2), (7.2, 10.2), (5.4, 8.6), (4.6, 5.5), (2, 5)]],
        anal=[[(-1.5, 1), (-1.5, -1.8), (1, -3.6), (4.4, -4.6), (7.2, -4.0), (7.0, -3.0), (5.4, -1.2), (4.6, 1.8), (2, 2)]], pelvic=(3.5, 2.8)),
    tinted.large_patterns, name="Living Tropical Fish (tall)", name_de="Riff-Fisch (hoch)",
    summary="Hoher, flacher Rifffisch (Vanilla-Form B): runder Scheibenkörper, kleines spitzes Maul, hohe Rückenflosse und Afterflosse, die nach hinten schwingen, lange Bauchflossen. Alle Vanilla-Farben und sechs Muster bleiben erhalten.",
    swim=(1.4, 0.5, 20))
SPEC = S.spec()
