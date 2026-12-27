"""Living Cod (rebuilt body, fins and skin, 27.12.2026).

Natural reference (Atlantic cod, Gadus morhua): a heavy, deep-bellied fish with a big head and an overhanging
upper jaw; three rounded dorsal fins and two anal fins, a broad, almost square tail; olive-brown back with
round leopard spots that fade into a golden sand flank, the pale lateral line that arches over the pectoral
fin, a cream belly.

Build: the closed round fish body of mobs/_reef.py with its own fins (mobs/_river.py), 2 texels per pixel, a
soft light baked into the skin and the round fish eye that lies flat on the head.
Rendered at 0.62 (about 1.1 blocks long, hitbox 0.7 x 0.45).
"""
from __future__ import annotations

import math

from umr_mob import clip, kf
from mobs import _fish
from mobs._marine_motion import loop_track
from mobs._reef import Plan, mix
from mobs._river import RiverFish, leopard

BACK, OLIVE, SAND, GOLD, CREAM, BELLY = "#837043", "#a28d55", "#c9af73", "#dfc890", "#eadfc0", "#f8f2e0"
SPOT, SPOT_DARK, LINE = "#64512a", "#4d3d1f", "#fbf3da"
FIN, FIN_ROOT, FIN_EDGE = "#9c8450", "#7c693e", "#d8c591"

PLAN = Plan(
    top=[(-10, 5.2), (-9, 6.3), (-7, 7.6), (-4, 8.5), (-1, 8.6), (3, 8.0), (7, 6.6), (10, 5.5), (12.5, 5.0)],
    bottom=[(-10, 2.8), (-9, 1.9), (-7, 0.7), (-4, -0.4), (-1, -0.6), (3, 0.2), (7, 1.6), (10, 2.7), (12.5, 3.1)],
    width=[(-10, 2.6), (-8.5, 4.0), (-6, 5.2), (-3, 5.6), (0, 5.4), (4, 4.2), (8, 2.6), (12.5, 1.4)],
    seams=(-4, 4, 9), eye=(5.4, -7.0), tail=("square", 5.5, 7.5), pectoral=(4, 3.4), pelvic=(3, 2.2), eye_size=2.5)

FINS = {
    "fin_dorsal_front": ([(-4, 7), (-3.6, 9.8), (-2.2, 11.8), (0, 11.4), (2.4, 9.6), (3, 7.4), (0, 7)], "body"),
    "fin_dorsal_mid": ([(3.6, 6.5), (3.8, 9), (5, 10.4), (7, 9.6), (8.6, 8), (8.6, 5.8), (6, 6)], "body_back"),
    "fin_dorsal_back": ([(9.2, 5), (9.4, 7.2), (10.4, 8.2), (12, 7.4), (12.8, 6), (12.4, 4.4), (10.5, 4.6)], "peduncle"),
    "fin_anal_front": ([(4, 1.8), (4.2, -1), (5.4, -2), (7.2, -1), (8.6, 0.8), (8.4, 2.6), (6, 2.4)], "body_back"),
    "fin_anal_back": ([(9.2, 3.4), (9.4, 1.2), (10.4, 0.2), (12, 0.8), (12.8, 2.2), (12.4, 3.8), (10.5, 3.6)], "peduncle"),
}


def _line_y(z: float) -> float:
    """The lateral line: high over the pectoral fin, then down to mid-height towards the tail."""
    u = min(1.0, max(0.0, (z + 3.5) / 7))
    return 6.0 - 1.8 * u * u * (3 - 2 * u)


def paint(p, n, u, v):
    x, y, z = p
    if n[0] != 0 and z > -3.4 and abs(y - _line_y(z)) < 0.3:
        return LINE
    v2 = v + 0.03 * math.sin(z * 1.7)                   # a soft, waving border between back and flank
    c = BACK if v2 > 0.84 else OLIVE if v2 > 0.68 else SAND if v2 > 0.5 else GOLD if v2 > 0.34 else CREAM if v2 > 0.2 else BELLY
    if v > 0.42:
        d = leopard(p, 2.1, 0.85, 11, 0.75)
        if d > 0:
            return mix(c, SPOT_DARK if d > 0.45 and v > 0.6 else SPOT, 0.9 if v > 0.6 else 0.45)
    return c


def fin_paint(part, p, t, u):
    if t > 0.82:
        return FIN_EDGE
    c = FIN_ROOT if t < 0.35 else FIN
    return mix(c, SPOT, 0.5) if part not in ("fin_pectoral", "fin_pelvic") and leopard(p, 1.6, 0.6, 31, 0.6) > 0 else c


def _breath(period: float) -> dict:
    return {"jaw": {"rotation": loop_track(period, lambda t: [6 + 6 * math.sin(2 * math.pi * t / period), 0, 0])},
            "gill_cover": {"scale": loop_track(period, lambda t: [1 + 0.06 * math.sin(2 * math.pi * t / period - 0.6), 1, 1])}}


def clips() -> dict:
    fins = ("fin_pectoral_left", "fin_pectoral_right")
    idle = _fish.swim(1.6, 14, fin_beat=22, fins=fins, extra=_breath(1.6))
    idle["peduncle"] = {"rotation": loop_track(1.6, lambda t: [0, 9 * _fish._w(t / 1.6, -0.3), 0])}
    walk = _fish.swim(0.6, 26, fin_beat=8, fin_fold=35, bob=0.15, fins=fins, extra=_breath(0.6))
    walk["peduncle"] = {"rotation": loop_track(0.6, lambda t: [0, 16 * _fish._w(t / 0.6, -0.3), 0])}
    attack = _fish.dart()
    attack["bones"]["jaw"] = {"rotation": kf({0: [0, 0, 0], 0.1: [28, 0, 0], 0.25: [0, 0, 0]})}
    return {"idle": clip(1.6, idle, loop=True), "walk": clip(0.6, walk, loop=True),
            "flop": _fish.flop(drop=2.0), "attack": attack, "hurt": _fish.hurt(jaw="jaw"), "death": _fish.death(jaw="jaw")}


S = RiverFish(
    "living_cod", PLAN, FINS, {"root": (0, 4, 0), "body": (0, 4, 0), "body_back": (0, 4, 4), "peduncle": (0, 4, 9)},
    jaw=(2.9, -7.9, 1.6, 1.0, 1.9), clips=clips,
    name="Living Cod", name_de="Schwarm-Kabeljau",
    summary="Atlantischer Kabeljau: runder, schwerer Körper mit grossem Kopf und überstehendem Oberkiefer, drei Rücken- und zwei Afterflossen, breite Schwanzflosse; olivbrauner Rücken mit runden Leopardenflecken, helle Seitenlinie, cremefarbener Bauch. Schwimmt in Schwärmen, die sich um Angelhaken sammeln.",
    abilities=["Schwarm sammelt sich um den Angelhaken", "Schwarmfang: doppelt so schneller Biss und Bonusfisch", "Lebertran"],
    paint=paint, fin_paint=fin_paint, ring="#d9a93e", scale=0.62, scales=0.8, belly=0.0)
SPEC = S.spec()
