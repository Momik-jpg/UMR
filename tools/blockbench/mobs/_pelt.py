"""Coats for the animals (density 2): calm fields with toothed borders instead of scattered squares.

* ``band``    which of several stacked fields a height lies in; the borders step like tufts of hair, two texels wide,
* ``strand``  a few hanging hairs, one texel wide and two or three high, never two side by side,
* ``hair``    a coat tone with such hairs, ``disc`` a round patch,
* ``Face``    a face drawn as text, one letter per texel, on the front of the head.
"""
from __future__ import annotations

from mobs._farm import t
from surface import hash01

STEP = (0.0, 0.5, 1.0, 0.5, 0.0, 1.0, 1.5, 0.5, 0.0, 1.0, 0.5, 1.5)


def tooth(a: float, seed: int = 0, size: int = 2) -> float:
    """Length of the tuft at ``a``; neighbours differ, so a border never runs flat for long."""
    return STEP[(t(a) // size * 5 + seed * 7) % len(STEP)]


def band(y: float, a: float, edges, seed: int = 0, deep: float = 1.0) -> int:
    """0 above the first edge, 1 below it and so on; ``deep`` scales the tufts that hang over each edge."""
    return sum(y < e - deep * tooth(a, seed + 3 * i) for i, e in enumerate(edges))


def strand(a: float, y: float, seed: int = 0, share: float = 0.3) -> bool:
    """Hanging hairs in every third column."""
    c, r = t(a), t(y)
    if (c + seed) % 3:
        return False
    r += int(6 * hash01(c, seed, 1))
    return hash01(c, r // 6, seed + 2) < share and r % 6 < 2 + (hash01(c, r // 6, seed + 5) > 0.5)


def hair(coat, k: float, a: float, y: float, seed: int = 0, share: float = 0.3):
    """Tone ``k`` of a :class:`mobs._farm.Coat` with a few hanging hairs one tone darker."""
    return coat(k + strand(a, y, seed, share), soft=False)


def disc(u: float, v: float, r: float) -> bool:
    """A round patch in blocks: a square of half width ``r`` without its corners."""
    u, v = abs(u), abs(v)
    return u < r and v < r and u + v < 2 * r - 0.5


class Face:
    """``rows`` from the top row down, one letter per texel from the middle of the face outwards (both halves are the
    same); ``top`` is the height of the upper edge. A space leaves the coat as it is."""

    def __init__(self, top: float, *rows: str) -> None:
        self.top, self.rows = top, rows

    def __call__(self, x: float, y: float) -> str | None:
        r, c = t(self.top - y), t(abs(x))
        if 0 <= r < len(self.rows) and c < len(self.rows[r]) and self.rows[r][c] != " ":
            return self.rows[r][c]
        return None
