"""Seelen-Endermite von null (2026-12-15), drei neue Modelle mit neuer Textur auf dem jetzigen Skelett.

A naturgetreu: Assel-artiger Körper aus überlappenden Rückenplatten mit Kiel, schmaler Kopf mit
  Kopfschild, gegliederte Fühler, Kieferzangen, sechs dünne Beine mit Gelenkknoten; schiefergrauer
  Panzer, zwischen den Platten glimmen Seelenflammen (türkis), Augen als zwei Leuchtpunkte.
B Minecraft-Stil: Endermite-Bauweise aus vier Kisten in einer Reihe, 1er-Beine, flaches Dunkelblau
  mit türkisen Fugen.
C Charakter: runder, praller Käfer mit grossem Kopf und grossen leuchtenden Augen, kurzen Stummel-
  beinen und einem glühenden Schwanzlicht.
"""
from __future__ import annotations

from mobs._hand import Cubes, box, build, hash01, rig, shade, spec, t

MOB = "soul_endermite"


def _mir(c):
    (x, y, z), s = c[0], c[1]
    return ((-(x + s[0]), y, z), s) + tuple(c[2:])


def bones(style: str = "a"):
    r = rig(MOB)
    c = {}
    if style == "a":
        c["body"] = [box(-2.5, 0.5, -2.5, 5, 3, 5), box(-3, 1, -2, 6, 2, 4)]
        c["head"] = [box(-1.5, 0.5, -4.5, 3, 2.5, 2), box(-1, 0.5, -5, 2, 1.5, 1)]
        c["head_shield"] = [box(-2, 2.5, -4.5, 4, 1, 2)]
        c["abdomen"] = [box(-2, 0.5, 2.5, 4, 2.5, 1.5), box(-1.5, 0.5, 4, 3, 2, 1)]
        c["tail"] = [box(-1, 0.5, 4.5, 2, 1.5, 1.5), box(-0.5, 0.5, 6, 1, 1, 1)]
        for i, zc in enumerate((-1.75, 0.25, 2.25)):
            c[f"plate_{i}"] = [box(-3, 3.5, zc - 1, 6, 1, 2.5), box(-1, 4.5, zc - 0.5, 2, 1, 1.5)]
        c["antenna_left"] = [box(0.75, 3, -7.5, 1, 1, 3)]
        c["antenna_left_tip"] = [box(0.75, 3, -10, 1, 1, 2.5)]
        c["mandible_left"] = [box(0.25, 0.5, -6.5, 1, 1, 2)]
    elif style == "b":
        c["body"] = [box(-3, 0, -2, 6, 3, 4)]
        c["head"] = [box(-2, 0, -4, 4, 3, 2)]
        c["head_shield"] = []
        c["abdomen"] = [box(-2, 0, 2, 4, 2, 2)]
        c["tail"] = [box(-1, 0, 4, 2, 1, 1)]
        for i in range(3):
            c[f"plate_{i}"] = []
        c["antenna_left"] = []
        c["antenna_left_tip"] = []
        c["mandible_left"] = [box(0, 0, -5, 1, 1, 1)]
    else:
        c["body"] = [box(-3, 0.5, -2.5, 6, 4, 5), box(-2.5, 4.5, -2, 5, 1, 4)]
        c["head"] = [box(-2.5, 0.5, -6, 5, 4, 3.5)]
        c["head_shield"] = [box(-2, 4.5, -5.5, 4, 1, 2.5)]
        c["abdomen"] = [box(-2, 0.5, 2.5, 4, 3, 1.5)]
        c["tail"] = [box(-1.5, 0.5, 3.5, 3, 2.5, 2.5)]
        for i in range(3):
            c[f"plate_{i}"] = []
        c["antenna_left"] = [box(0.75, 3, -7.5, 1, 1, 2)]
        c["antenna_left_tip"] = [box(0.5, 3, -9.5, 1.5, 1.5, 1.5)]
        c["mandible_left"] = []
    for k in range(4):
        up, lo = f"leg_{k}_left", f"leg_{k}_left_lower"
        if up not in r:
            continue
        px, py, pz = r[up][1]
        lx = r[lo][1][0]
        if style == "a":
            c[up] = [box(px, py - 0.5, pz - 0.5, lx - px, 1, 1), box(lx - 1, py - 0.75, pz - 0.75, 1, 1.5, 1.5)]
            c[lo] = [box(lx, py - 0.5, pz - 0.5, 3.5, 1, 1)]
        elif style == "b":
            c[up] = [box(px, py - 0.5, pz - 0.5, lx - px, 1, 1)]
            c[lo] = [box(lx, py - 0.5, pz - 0.5, 3, 1, 1)]
        else:
            c[up] = [box(px, py - 0.75, pz - 0.75, lx - px, 1.5, 1.5)]
            c[lo] = [box(lx, py - 0.75, pz - 0.75, 1.5, 1.5, 1.5)]
    for n in list(c):
        if "_left" in n:
            c[n.replace("_left", "_right")] = [_mir(q) for q in c[n]]
    return build(MOB, c)


_CB = Cubes(bones)
PAL = {
    "a": dict(shell=["#6a5470", "#4f3e57", "#3a2d41", "#271e2d"], soul="#ff4a5a", soul_d="#b3202f", eye="#ffd6da",
              leg=["#4a3a50", "#3a2d40", "#2d2232", "#1f1823"], jaw="#1a1218"),
    "b": dict(shell=["#3e2a48", "#33233c", "#281b30", "#1c1322"], soul="#e8283c", soul_d="#e8283c", eye="#ff6070",
              leg=["#281b30", "#281b30", "#1c1322", "#140d18"], jaw="#140d18"),
    "c": dict(shell=["#8a5a9e", "#724a84", "#5a3a6a", "#432b50"], soul="#ff7a8a", soul_d="#e0445a", eye="#1a0c18",
              leg=["#5a3a6a", "#5a3a6a", "#432b50", "#311f3a"], jaw="#311f3a"),
}


def _r(lst, n, yr):
    return lst[0] if n[1] > 0 else lst[3] if n[1] < 0 else lst[1] if yr > 0.5 else lst[2]


def paint(style, bone, p, n):
    P = PAL[style]
    lo, hi, j = _CB(style, bone, p)
    x, y, z = p
    sz = [hi[i] - lo[i] for i in range(3)]
    yr = (y - lo[1]) / max(1e-6, sz[1])
    if bone.startswith("leg"):
        return _r(P["leg"], n, yr)
    if bone.startswith("mandible"):
        return P["jaw"]
    if bone.startswith("antenna"):
        if style == "c" and bone.endswith("tip"):
            return (P["soul"], True)
        return P["leg"][1]
    if bone == "head" and n[2] < 0 and z <= lo[2] + 1e-3 and j == 0:
        ax = abs(x)
        if style == "c":
            if 0.5 <= ax < 2.0 and 2.0 <= y < 4.0:
                if 1.0 <= ax < 1.5 and 3.0 <= y < 3.5:
                    return "#ffffff"
                return (P["soul"], True) if 1.0 <= ax < 2.0 and y < 3.0 else P["eye"]
        elif 0.5 <= ax < 1.5 and 1.5 <= y < 2.5:
            return (P["eye"], True)
    if bone == "tail" and style == "c":
        return (P["soul"], True) if n[2] > 0 or yr > 0.3 else P["soul_d"]
    c = _r(P["shell"], n, yr)
    if style == "a":
        if bone.startswith("plate") and n[1] == 0 and n[2] != 0:
            return (P["soul"], True) if hash01(t(x), 3) < 0.5 else P["soul_d"]      # glow between the plates
        if bone == "body" and n[0] != 0 and t(z) % 4 == 0:
            return (P["soul_d"], True)
        if bone.startswith("plate") and n[1] > 0 and hash01(t(x), t(z), 5) < 0.15:
            return shade(c, 1.15)
    elif style == "b":
        if bone in ("body", "abdomen") and n[1] >= 0 and t(z) % 4 == 0:
            return (P["soul"], True)
    else:
        if n[1] > 0 and hash01(t(x) // 2, t(z) // 2, 8) < 0.15:
            return (P["soul"], True)
    return c


SPEC = spec(MOB, "a", "Seelen-Endermite", bones, paint, min_contrast=(35, "dunkler Panzer mit Leuchtfugen"))
