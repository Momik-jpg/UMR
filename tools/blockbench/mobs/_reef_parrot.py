"""Shared body of the parrotfish species (reef_parrotfish, reef_yellowtail_parrotfish).

Real parrotfish (Scarus, Sparisoma): a long, heavy oval body, a steep rounded forehead, a beak of fused
teeth at the snout (shown by the snout's shape and a paler tone, never by a painted mouth line), big
scales with coloured edges, a long low dorsal fin and a lunate tail.
"""
from __future__ import annotations

from mobs import _reef

TOP, BOTTOM = _reef.oval(-8.5, 7.5, 3, 3.0, snout_drop=-0.4)


def scale_edge(p) -> bool:
    x, y, z = p
    ty, tz = _reef.tx(y), _reef.tx(z)
    k = (tz + (ty // 3) * 2) % 4
    return (ty % 3 == 0 and k in (1, 2)) or (ty % 3 != 0 and k == 0)  # open scale arcs, staggered rows


def species(sid, *, name, name_de, summary, paint, fin_paint):
    return _reef.Species(
        sid, name=name, name_de=name_de, summary=summary,
        snout=-8.5, tail_root=7.5, head_end=-3.5, body_end=3, back_end=5.5,
        top=TOP, bottom=BOTTOM, width=_reef.lerp_profile([(-8.5, 1.6), (-4, 3.0), (2, 3.0), (7.5, 1.4)]),
        dorsal=lambda z: 1.2, dorsal_span=(-3.5, 7), anal=lambda z: 1.2, anal_span=(2.5, 7),
        tail_kind="lunate", tail_len=4, tail_height=7.5, tail_root_half=1.2,
        eye=(4.0, -5.5), pectoral=(2.6, 2.5), pelvic=(2.4, 1.4),
        paint=paint, fin_paint=fin_paint, swim=(1.2, 0.42, 22))
