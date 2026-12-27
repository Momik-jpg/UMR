"""Living Tropical Fish, shape A (Riff-Fisch, the small vanilla shape: kob, sunstreak, snooper, dasher,
brinely, spotty).

Natural reference: small reef fish such as wrasses, damselfish and clownfish: a short, round body,
a blunt head, one long dorsal fin, a small anal fin, paddling pectoral fins and a round tail.
Built with _reef.Plan like the named species; tinted in game (see _reef_tinted.py). Rendered at 0.45.
"""
from __future__ import annotations

from mobs import _reef_plans as plans, _reef_tinted as tinted

S = tinted.Tinted(
    "living_tropical_fish", plans.CLOWN.but(
        dorsal=[[(-3.8, 5), (-3.6, 7.6), (-2, 9.0), (1, 9.2), (3.6, 8.9), (5.6, 7.8), (5.2, 4.4), (1, 5)]], tail=("round", 4, 7)),
    tinted.small_patterns, name="Living Tropical Fish", name_de="Riff-Fisch",
    summary="Kleiner Rifffisch (Vanilla-Form A): runder, geschlossener Körper, stumpfer Kopf mit grossen runden Augen, lange Rückenflosse, Fächerschwanz. Alle 16 × 16 Vanilla-Farben und die sechs Muster bleiben erhalten. Führt als Riff-Lotse zu vergrabenen Schätzen und putzt Taucher.",
    swim=(1.2, 0.45, 24))
SPEC = S.spec()
