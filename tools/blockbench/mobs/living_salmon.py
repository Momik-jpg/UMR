"""Living Salmon (rebuilt body, fins and skin, 27.12.2026).

Natural reference (Atlantic salmon, Salmo salar, male on the spawning run): a long, muscular streamlined body, a
pointed head whose lower jaw grows into the hooked kype, black spots on a dark olive back, a copper-red
flank with darker bars, a pale belly; the small adipose fin between dorsal fin and tail, a deeply forked tail.

Build: the closed round fish body of mobs/_reef.py with its own fins (mobs/_river.py), 2 texels per pixel, a
soft light baked into the skin and the round fish eye that lies flat on the head. Rendered at 0.68 (about 1.3
blocks long, hitbox 0.7 x 0.4). Swims with a strong tail beat, leaps out of the water (clip "leap").
"""
from __future__ import annotations

import math

from umr_mob import clip, kf
from mobs import _fish
from mobs._marine_motion import loop_track
from mobs._reef import Plan, mix
from mobs._river import RiverFish, leopard

BACK, OLIVE, TEAL = "#3d5438", "#557049", "#7a8d56"
RED, COPPER, ROSE, BELLY = "#c2402f", "#dc5c40", "#ee8f6d", "#f8ebe0"
SPOT, BAR = "#18201a", "#962c28"
FIN, FIN_ROOT, FIN_EDGE = "#a3503c", "#6b3a30", "#e2a07c"

PLAN = Plan(
    top=[(-11.5, 4.8), (-10.5, 5.6), (-8.5, 6.7), (-5, 7.8), (-1, 8.1), (3, 7.6), (7, 6.4), (10, 5.4), (13.5, 5.2)],
    bottom=[(-11.5, 3.2), (-10.5, 2.6), (-8.5, 1.7), (-5, 0.5), (-1, 0.0), (3, 0.5), (7, 1.7), (10, 2.7), (13.5, 2.9)],
    width=[(-11.5, 1.8), (-10, 2.8), (-7.5, 4.0), (-4, 4.9), (0, 5.0), (4, 4.2), (8, 2.8), (13.5, 1.4)],
    seams=(-5, 4, 10), eye=(5.0, -8.2), tail=("fork", 5.5, 9.5), pectoral=(4, 3), pelvic=(3, 2.2), eye_size=2.0)

FINS = {
    "fin_dorsal": ([(-2.6, 7), (-2.2, 10), (-0.8, 12), (0.8, 11.2), (3.2, 9.2), (3.8, 7), (1, 7)], "body"),
    "fin_adipose": ([(7.4, 6), (8, 7.6), (9.4, 8.6), (10.2, 8), (9.4, 5.4)], "body_back"),
    "fin_anal": ([(5, 1.6), (5.2, -0.6), (6.6, -1.6), (8.6, -0.8), (9.8, 0.8), (9.4, 3), (7, 2.4)], "body_back"),
}


def paint(p, n, u, v):
    x, y, z = p
    v2 = v + 0.035 * math.sin(z * 1.3 + 0.6)            # a soft, waving border between back and flank
    c = BACK if v2 > 0.85 else OLIVE if v2 > 0.72 else RED if v2 > 0.52 else COPPER if v2 > 0.34 else ROSE if v2 > 0.24 else BELLY
    if z < -5.4:                                        # olive head with a warm cheek
        c = BACK if v > 0.82 else OLIVE if v > 0.6 else TEAL if v > 0.42 else "#c9b27c" if v > 0.28 else BELLY
    elif 0.3 < v < 0.7:                                 # darker spawning bars, slanted a little
        k = (z + 0.35 * (y - 4)) % 3.6
        if k < 1.0:
            c = mix(c, BAR, 0.6)
    if v > 0.56 and leopard(p, 1.8, 0.5, 5, 0.6) > 0:
        return SPOT
    return c


def fin_paint(part, p, t, u):
    if part == "fin_adipose":
        return OLIVE if t < 0.7 else COPPER
    return FIN_EDGE if t > 0.84 else FIN_ROOT if t < 0.35 else FIN


def _breath(period: float) -> dict:
    return {"jaw": {"rotation": loop_track(period, lambda t: [5 + 5 * math.sin(2 * math.pi * t / period), 0, 0])},
            "gill_cover": {"scale": loop_track(period, lambda t: [1 + 0.06 * math.sin(2 * math.pi * t / period - 0.6), 1, 1])}}


def clips() -> dict:
    fins = ("fin_pectoral_left", "fin_pectoral_right")
    idle = _fish.swim(1.4, 12, fin_beat=18, fins=fins, extra=_breath(1.4))
    idle["peduncle"] = {"rotation": loop_track(1.4, lambda t: [0, 9 * _fish._w(t / 1.4, -0.3), 0])}
    walk = _fish.swim(0.5, 28, fin_beat=6, fin_fold=40, bob=0.2, fins=fins, extra=_breath(0.5))
    walk["peduncle"] = {"rotation": loop_track(0.5, lambda t: [0, 18 * _fish._w(t / 0.5, -0.3), 0])}
    leap = {"root": {"rotation": kf({0: [0, 0, 0], 0.15: [-35, 0, 0], 0.5: [0, 0, 8], 0.85: [30, 0, 0], 1.0: [0, 0, 0]})},
            "body_back": {"rotation": kf({0: [0, 0, 0], 0.1: [0, 28, 0], 0.2: [0, -28, 0], 0.3: [0, 15, 0], 0.5: [0, -5, 0], 1.0: [0, 0, 0]})},
            "peduncle": {"rotation": kf({0: [0, 0, 0], 0.1: [0, 20, 0], 0.2: [0, -20, 0], 0.3: [0, 10, 0], 1.0: [0, 0, 0]})},
            "tail": {"rotation": kf({0: [0, 0, 0], 0.1: [0, 45, 0], 0.2: [0, -45, 0], 0.3: [0, 30, 0], 0.5: [0, -10, 0], 1.0: [0, 0, 0]})}}
    attack = _fish.dart()
    attack["bones"]["jaw"] = {"rotation": kf({0: [0, 0, 0], 0.1: [25, 0, 0], 0.25: [0, 0, 0]})}
    return {"idle": clip(1.4, idle, loop=True), "walk": clip(0.5, walk, loop=True),
            "flop": _fish.flop(drop=2.0), "leap": clip(1.0, leap), "attack": attack,
            "hurt": _fish.hurt(jaw="jaw"), "death": _fish.death(jaw="jaw")}


S = RiverFish(
    "living_salmon", PLAN, FINS, {"root": (0, 4, 0), "body": (0, 4, 0), "body_back": (0, 4, 4), "peduncle": (0, 4, 10)},
    jaw=(3.1, -9.8, 1.1, 1.1, 2.3), clips=clips,
    name="Living Salmon", name_de="Wanderlachs",
    summary="Atlantischer Lachs im Laichkleid: runder, kräftiger Körper, spitzer Kopf mit Hakenkiefer, olivgrüner Rücken mit schwarzen Flecken, kupferrote Flanken mit Streifen, Fettflosse und tief gegabelte Schwanzflosse. Klettert Wasserfälle hoch, springt aus dem Wasser und legt Rogen.",
    abilities=["Klettert Wasserfälle hoch, schwimmt gegen die Strömung", "Lachssprung aus dem Wasser", "Lachsrogen: neue Lachse ausbrüten"],
    paint=paint, fin_paint=fin_paint, ring="#e0b04a", scale=0.68, scales=0.8, belly=0.0)
SPEC = S.spec()
