"""Shared body of the butterflyfish species (reef_butterflyfish, reef_ornate_butterflyfish, reef_threadfin).

Real butterflyfish (Chaetodon): a tall, very flat disc, a short tube snout, a black bar through the eye,
a dorsal and anal fin that continue the round outline to the tail root and a short square tail.
"""
from __future__ import annotations

from mobs import _reef

EYE_BAR = "#1c1a1a"
TOP, BOTTOM = _reef.disc(-7.5, 5, 3, 4.2, snout=1.0)


def eye_bar(p) -> bool:
    x, y, z = p
    return -5.5 <= z < -4.0 and y > 0.5


def species(sid: str, *, name: str, name_de: str, summary: str, paint, fin_paint, dorsal=None, ring="#d8b24a"):
    return _reef.Species(
        sid, name=name, name_de=name_de, summary=summary,
        snout=-7.5, tail_root=5, head_end=-3, body_end=1.5, back_end=3.5,
        top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-7.5, 1.2), (-4, 2.0), (2, 2.0), (5, 1.2)]),
        dorsal=dorsal or (lambda z: 2.4 * (1 - abs(z - 1.0) / 5.0)), dorsal_span=(-3, 4.5),
        anal=lambda z: 2.2 * (1 - abs(z - 2.0) / 3.8), anal_span=(-1, 4.5),
        tail_kind="square", tail_len=2.5, tail_height=5.5,
        eye=(4.5, -4.5), ring=ring, pectoral=(2.0, 2), pelvic=(2.4, 1.4),
        paint=paint, fin_paint=fin_paint, swim=(1.5, 0.5, 18))
