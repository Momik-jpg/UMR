"""Helfer-Allay von null (2026-12-15), drei neue Modelle mit neuer Textur auf dem jetzigen Skelett.

A naturgetreu: weicher, gerundeter Kopf (Kern + innere Kuppel), schmaler Oberkörper, der in ein
  Gewand und drei sich verjüngende Schweifglieder übergeht, Arme mit Händen, Flügel als Membran mit
  Adern und hellem Rand; innen leuchtender Kern auf der Brust, helle Augen in dunklerer Maske.
B Minecraft-Stil: Kopf 5er-Kiste, Körper 3x4x2, flache Flügel, zwei helle 1x2-Augen, flaches Blau.
C Charakter: grosser Kopf, kleiner Körper, grosse Augen mit Glanzpunkt, runder Schweif, Flieder-
  Flügel mit Sternpunkten.
"""
from __future__ import annotations

from mobs._hand import Cubes, box, build, hash01, shade, spec, t

MOB = "helping_allay"


def _mir(c):
    (x, y, z), s = c[0], c[1]
    return ((-(x + s[0]), y, z), s) + tuple(c[2:])


def bones(style: str = "a"):
    c = {}
    if style == "a":
        c["head"] = [box(-2.5, 10, -2.5, 5, 4, 5), box(-2, 14, -2, 4, 1, 4), box(-2, 9.5, -2, 4, 1, 4)]
        c["circlet"] = [box(-2.5, 13.5, -2.5, 5, 1, 5, inflate=0.15)]
        c["circlet_gem"] = [box(-0.5, 13.5, -3, 1, 1, 1)]
        c["body"] = [box(-1.5, 7, -1, 3, 3, 2), box(-2, 5.5, -1.5, 4, 2, 3)]
        c["pendant"] = [box(-0.5, 7.5, -1.5, 1, 1, 1)]
        c["tail"] = [box(-1.5, 4, -1, 3, 2, 2)]
        c["tail_mid"] = [box(-1, 2, -0.5, 2, 2, 1)]
        c["tail_tip"] = [box(-0.5, 0, -0.5, 1, 2, 1)]
        c["arm_left"] = [box(1.5, 7.5, -0.5, 1, 2, 1)]
        c["arm_left_lower"] = [box(1.5, 5.5, -0.5, 1, 2, 1)]
        c["wing_left"] = [box(0.5, 6.5, 1, 0, 8, 12)]
        c["wing_left_low"] = [box(0.5, 4, 1, 0, 5, 9)]
    elif style == "b":
        c["head"] = [box(-2.5, 10, -2.5, 5, 5, 5)]
        c["circlet"] = [box(-2.5, 14, -2.5, 5, 1, 5)]
        c["circlet_gem"] = [box(-0.5, 14, -3, 1, 1, 1)]
        c["body"] = [box(-1.5, 6, -1, 3, 4, 2)]
        c["pendant"] = []
        c["tail"] = [box(-1, 4, -0.5, 2, 2, 1)]
        c["tail_mid"] = []
        c["tail_tip"] = []
        c["arm_left"] = [box(1.5, 6, -0.5, 1, 4, 1)]
        c["arm_left_lower"] = []
        c["wing_left"] = [box(0.5, 6, 1, 0, 8, 10)]
        c["wing_left_low"] = []
    else:
        c["head"] = [box(-3.5, 10, -3.5, 7, 6, 7), box(-3, 16, -3, 6, 1, 6), box(-3, 9.5, -3, 6, 1, 6)]
        c["circlet"] = [box(-3.5, 15.5, -3.5, 7, 1, 7, inflate=0.15)]
        c["circlet_gem"] = [box(-0.5, 15.5, -4, 1, 1, 1)]
        c["body"] = [box(-1.5, 7, -1, 3, 3, 2)]
        c["pendant"] = [box(-0.5, 8, -1.5, 1, 1, 1)]
        c["tail"] = [box(-2, 4, -1.5, 4, 3, 3)]
        c["tail_mid"] = [box(-1.5, 2, -1, 3, 2, 2)]
        c["tail_tip"] = [box(-1, 0.5, -0.5, 2, 1.5, 1)]
        c["arm_left"] = [box(1.5, 7.5, -0.5, 1, 2, 1)]
        c["arm_left_lower"] = [box(1.5, 5.5, -1, 1.5, 2, 2)]
        c["wing_left"] = [box(0.5, 7, 1, 0, 9, 11)]
        c["wing_left_low"] = [box(0.5, 4.5, 1, 0, 5, 8)]
    for n in list(c):
        if "_left" in n:
            c[n.replace("_left", "_right")] = [_mir(q) for q in c[n]]
    return build(MOB, c)


_CB = Cubes(bones)
PAL = {
    "a": dict(skin=["#bff3ff", "#8fdcf6", "#6cc3e6", "#4e9fc8"], mask="#3f86b8", eye="#f4ffff", pupil="#2a6f9e",
              robe=["#7ccdef", "#5fb4dd", "#4796c4", "#3479a8"], core="#e9ffff", gold="#f2c94c", gold_d="#b8862a",
              gem="#b07cf0", wing="#d9f6ff", vein="#86c7e8", rim="#ffffff"),
    "b": dict(skin=["#9ee6fb", "#7ed4f2", "#6bc4e8", "#55aed6"], mask="#55aed6", eye="#ffffff", pupil="#ffffff",
              robe=["#6bc4e8", "#6bc4e8", "#55aed6", "#4596c0"], core="#cff6ff", gold="#e8c040", gold_d="#e8c040",
              gem="#a66ee8", wing="#dff6ff", vein="#dff6ff", rim="#dff6ff"),
    "c": dict(skin=["#a8f5f0", "#74e2e0", "#4fcad0", "#36a8b6"], mask="#36a8b6", eye="#10243a", pupil="#3fd0ff",
              robe=["#8ae8e4", "#5ed4d4", "#45b8c0", "#3496a6"], core="#ffffff", gold="#ffd35a", gold_d="#d09a2c",
              gem="#ff7ac8", wing="#e6d8ff", vein="#b49cf0", rim="#ffffff"),
}


def _r(lst, n, yr):
    return lst[0] if n[1] > 0 else lst[3] if n[1] < 0 else lst[1] if yr > 0.45 else lst[2]


def paint(style, bone, p, n):
    P = PAL[style]
    lo, hi, j = _CB(style, bone, p)
    x, y, z = p
    sz = [hi[i] - lo[i] for i in range(3)]
    yr = (y - lo[1]) / max(1e-6, sz[1])
    if bone.startswith("wing"):
        u = (z - lo[2]) / max(1e-6, sz[2])
        v = (y - lo[1]) / max(1e-6, sz[1])
        e = ((u - 0.5) / 0.5) ** 2 + ((v - 0.55) / 0.45) ** 2
        if e > 1.0 or (u > 0.6 and e > 0.8 and v < 0.35):
            return None
        if style == "b":
            return P["wing"]
        import math
        ang = math.atan2(v - 0.75, u + 0.05)
        if abs((ang * 9) % 1.0 - 0.5) < 0.09 and u > 0.15:      # veins fan out from the root
            return P["vein"]
        if e > 0.72:
            return P["rim"]
        if style == "c" and hash01(t(y), t(z), 4) < 0.04:
            return (P["rim"], True)
        return P["wing"]
    if bone.startswith("circlet"):
        if bone == "circlet_gem":
            return (P["gem"], True) if style != "b" else P["gem"]
        return P["gold"] if n[1] != 0 or yr > 0.5 else P["gold_d"]
    if bone == "pendant":
        return (P["core"], True)
    if bone == "head":
        if n[2] < 0 and z <= lo[2] + 1e-3 and j == 0:
            e = _face(style, abs(x), y, lo, hi)
            if e:
                return P[e]
        c = _r(P["skin"], n, yr)
        if style == "a" and n[1] > 0 and hash01(t(x), t(z), 2) < 0.2:
            return shade(c, 1.05)
        return c
    if bone in ("body", "tail", "tail_mid", "tail_tip"):
        c = _r(P["robe"], n, yr)
        if style == "a" and bone == "body" and n[2] < 0 and abs(x) < 1 and 7.5 <= y < 9:
            return (P["core"], True)
        if style != "b" and bone.startswith("tail") and t(y) % 2 == 0 and n[1] == 0:
            return shade(c, 1.08)
        return c
    return _r(P["skin"], n, yr)


def _face(style, ax, y, lo, hi):
    if style == "a":                                  # soft eyes: light with a dark lower lid pixel
        if 1.0 <= ax < 2.0 and 11.0 <= y < 12.5:
            return "pupil" if y < 11.5 else "eye"
        return None
    if style == "b":
        return "eye" if 1 <= ax < 2 and 11 <= y < 13 else None
    if 0.5 <= ax < 2.5 and 11 <= y < 13.5:
        if 1.5 <= ax < 2.0 and 12.5 <= y < 13.0:
            return "core"
        return "pupil" if 1.0 <= ax < 2.0 and 11.5 <= y < 12.5 else "eye"
    return None


SPEC = spec(MOB, "a", "Helfer-Allay", bones, paint, min_contrast=(35, "heller Geist"))
