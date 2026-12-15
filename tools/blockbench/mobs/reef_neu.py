"""Reef species built again in three styles (2026-12-15): each style is a new body plan and a new
paint over the species' own colour rules, so the fish stays recognisable (bands, stripes, masks)
while outline, fins, eye and shading change.

A naturgetreu: a body a tenth deeper with a real taper, fins a fifth taller with clear rays,
  countershading (darker back, pale belly), a fine staggered scale row and a ringed eye.
B Minecraft-Stil: the vanilla tropical-fish idea: one box body of constant height, square tail,
  small square eye, flat colour fields without grain.
C Charakter: short and round (body 0.8 long, head 1.2 high), a big glossy eye, a fan tail and
  saturated colours.
"""
from __future__ import annotations

import colorsys
import copy
import importlib

from mobs import _reef
from surface import hexc


def _tone(c, k=1.0, sat=1.0):
    glow = None
    if isinstance(c, tuple) and len(c) == 2 and isinstance(c[1], bool):
        c, glow = c
    if isinstance(c, str):
        c = hexc(c)
    r, g, b = [v / 255 for v in c[:3]]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l, s = max(0, min(0.97, l * k)), max(0, min(1, s * sat))
    out = "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb(h, l, s))
    return (out, glow) if glow is not None else out


def variant(mod_name: str, style: str) -> _reef.Species:
    src = importlib.import_module(f"mobs.{mod_name}").S
    S = copy.copy(src)
    mid = src.mid
    top0, bot0, wid0 = src._top, src._bottom, src._width
    paint0, fin0 = src.paint_fn, src.fin_paint_fn or src.paint_fn
    zk = 0.8 if style == "c" else 1.0

    def back(p):                                   # new coordinates -> the species' own paint coordinates
        x, y, z = p
        if style == "c":
            z = z / zk
            y = mid + (y - mid) / 1.15
        elif style == "a":
            y = mid + (y - mid) / 1.1
        return (x, y, z)

    if style == "a":
        S._top = lambda z: mid + (top0(z) - mid) * 1.1
        S._bottom = lambda z: mid + (bot0(z) - mid) * 1.1
        if src.dorsal:
            S.dorsal = lambda z, f=src.dorsal: (lambda h: (h[0], h[1] * 1.2) if isinstance(h, tuple) else h * 1.2)(f(z))
        if src.anal:
            S.anal = lambda z, f=src.anal: f(z) * 1.2
        S.tail_len = src.tail_len * 1.15
        S.tail_height = src.tail_height * 1.1

        def paint(part, p, n, u, v):
            c = paint0(part, back(p), n, u, v)
            k = 0.86 if v > 0.8 else 0.93 if v > 0.62 else 1.08 if v < 0.22 else 1.0     # countershading
            if int((p[2] - src.snout) * 2) % 3 == 0 and int(p[1] * 2) % 2 == 0 and 0.25 < v < 0.75:
                k *= 0.95                                                                    # scale rows
            return _tone(c, k)

        def fin(part, p, n, t, u):
            return _tone(fin0(part, back(p), n, t, u), 1.0 if t < 0.7 else 0.9)
    elif style == "b":
        zs = [src.snout + 0.5 + i for i in range(int(src.tail_root - src.snout))]
        tmax = max(top0(z) for z in zs)
        bmin = min(bot0(z) for z in zs)
        hz = src.head_end

        def top_b(z):
            return tmax if z > hz - 2 else tmax - 1 if z > src.snout + 1 else tmax - 2

        def bot_b(z):
            return bmin if z < src.back_end else bmin + 1

        S._top, S._bottom = top_b, bot_b
        wmax = max(wid0(z) for z in zs)
        S._width = lambda z: max(1.0, round(min(wmax, 2 if z > src.back_end else wmax)))
        S.tail_kind = "square"
        S.eye_size = 1.0

        def paint(part, p, n, u, v):
            return _tone(paint0(part, back(p), n, u, v), 1.0)

        def fin(part, p, n, t, u):
            return _tone(fin0(part, back(p), n, t, u), 1.0)
    else:
        S.snout, S.tail_root = src.snout * zk, src.tail_root * zk
        S.head_end, S.body_end, S.back_end = src.head_end * zk, src.body_end * zk, src.back_end * zk
        S._top = lambda z: mid + (top0(z / zk) - mid) * 1.15
        S._bottom = lambda z: mid + (bot0(z / zk) - mid) * 1.15
        S._width = lambda z: wid0(z / zk) * 1.1
        if src.dorsal:
            S.dorsal = lambda z, f=src.dorsal: f(z / zk)
            S.dorsal_span = (src.dorsal_span[0] * zk, src.dorsal_span[1] * zk)
        if src.anal:
            S.anal = lambda z, f=src.anal: f(z / zk)
            S.anal_span = (src.anal_span[0] * zk, src.anal_span[1] * zk)
        S.tail_kind = "fan"
        S.tail_len = src.tail_len * 1.1
        S.eye = (src.eye[0], src.eye[1] * zk)
        S.eye_size = 2.5

        def paint(part, p, n, u, v):
            return _tone(paint0(part, back(p), n, u, v), 1.04, 1.2)

        def fin(part, p, n, t, u):
            return _tone(fin0(part, back(p), n, t, u), 1.04, 1.2)
    S.paint_fn, S.fin_paint_fn = paint, fin
    S.min_contrast = min(src.min_contrast, 25)
    return S


def make_spec(mod_name: str, style: str) -> dict:
    S = variant(mod_name, style)
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    spec = S.spec()
    spec["name_de"] = f"{S.name_de} {style.upper()} ({label})"
    spec["summary"] = f"Vergleichsmodell: {S.name_de} neu gebaut, Fassung {style.upper()} ({label})."
    return spec
