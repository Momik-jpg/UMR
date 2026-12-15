"""Netz-Höhlenspinne von null (2026-12-15), drei Fassungen mit neuen Würfeln und neuer Textur auf dem
jetzigen Skelett (Knochennamen, Gelenke, Ruhewinkel), damit die Clips unverändert laufen.

A naturgetreu: Vorderkörper mit Kopfbuckel und Augenhügel, acht Augen in zwei Reihen (zwei grosse
  Hauptaugen), eiförmiger Hinterleib mit Rückenkiel und hellem Winkelmuster, Beine mit Hüfte,
  dickem Schenkel, Kniegelenk und geringelten Gliedern, gebogene Kieferklauen, Taster in Gliedern.
  Erdbraun, Beine mit hellen Ringen, Haare als dunkle Büschel, Spinnseide über dem Hinterleib.
B Minecraft-Stil: Kopf, Körper und Hinterleib als glatte Kisten, gerade 2er-Beine, flache Höhlen-
  spinnen-Farben, rote 2x1-Augen.
C Charakter: grosser runder Kopf mit zwei grossen glänzenden Augen, kleiner Körper, flauschig
  runder Hinterleib, kurze dicke Beine mit Kugelgelenken, Pflaume und Flieder mit Türkis-Punkten.
"""
from __future__ import annotations

from mobs._hand import Cubes, box, build, hash01, rig, shade, spec, t

MOB = "web_cave_spider"
SIDES = ("front", "mid_front", "mid_back", "back")


def _mir(c):
    (x, y, z), s = c[0], c[1]
    return ((-(x + s[0]), y, z), s) + tuple(c[2:])


def bones(style: str = "a"):
    r = rig(MOB)
    cub = {}
    if style == "a":
        cub["body"] = [box(-3.5, 4, -4, 7, 3, 7), box(-2.5, 7, -3.5, 5, 1, 5.5), box(-1, 5, 3, 2, 2, 2.5)]
        cub["head"] = [box(-3, 4.5, -5.5, 6, 3.5, 2), box(-2, 8, -5, 4, 1, 2)]
        cub["abdomen"] = [box(-3.5, 4, 5.5, 7, 6, 10), box(-4.5, 5, 6.5, 9, 4, 8), box(-2.5, 10, 6.5, 5, 1, 8),
                          box(-2.5, 3, 7, 5, 1, 7), box(-2, 5, 15.5, 4, 4, 1)]
        cub["spinnerets"] = [box(-1, 5.5, 16.5, 2, 1.5, 1.5)]
        cub["fang_left"] = [box(0.5, 3, -6.5, 2, 2.5, 2), box(1, 1.5, -6.5, 1, 1.5, 1)]
        cub["palp_left"] = [box(3, 4, -7.5, 1.5, 1.5, 3.5), box(3, 2.5, -7.5, 1.5, 1.5, 1.5)]
        cub["web_strand_left"] = [box(0, 1.5, 17.5, 1, 4, 0)]
    elif style == "b":
        cub["body"] = [box(-3, 4, -3, 6, 4, 6)]
        cub["head"] = [box(-4, 3, -8, 8, 6, 5)]
        cub["abdomen"] = [box(-5, 3, 4, 10, 8, 12)]
        cub["spinnerets"] = [box(-1, 5, 16, 2, 2, 1)]
        cub["fang_left"] = [box(1, 1, -9, 1, 2, 1)]
        cub["palp_left"] = [box(4, 3, -9, 1, 1, 2)]
        cub["web_strand_left"] = [box(0, 2, 17, 1, 3, 0)]
    else:
        cub["body"] = [box(-3, 4, -3, 6, 3.5, 6)]
        cub["head"] = [box(-4.5, 3.5, -8, 9, 7, 5), box(-3.5, 10.5, -7.5, 7, 1, 4), box(-3.5, 3, -7.5, 7, 1, 4)]
        cub["abdomen"] = [box(-5, 3.5, 4.5, 10, 8, 10), box(-4, 11.5, 5.5, 8, 1, 8), box(-6, 5, 5.5, 12, 5, 8),
                          box(-4, 4.5, 14.5, 8, 6, 1)]
        cub["spinnerets"] = [box(-1, 6, 15.5, 2, 2, 1.5)]
        cub["fang_left"] = [box(0.5, 2.5, -9, 1.5, 1.5, 1.5)]
        cub["palp_left"] = [box(3.5, 3.5, -9, 1.5, 1.5, 2.5)]
        cub["web_strand_left"] = [box(0, 2, 17, 1, 3, 0)]
    for sd in SIDES:
        up, lo, tip = f"leg_{sd}_left", f"leg_{sd}_left_lower", f"leg_{sd}_left_tip"
        px, py, pz = r[up][1]
        lx = r[lo][1][0]
        tx = r[tip][1][0]
        L1, L2 = lx - px, tx - lx
        Lt = {"front": 10, "mid_front": 8, "mid_back": 7, "back": 8}[sd]
        if style == "a":
            cub[up] = [box(px, py - 1, pz - 1.25, 2, 2, 2.5), box(px + 2, py - 1, pz - 1, L1 - 2, 2, 2),
                       box(lx - 1.5, py - 1.25, pz - 1.25, 1.5, 2.5, 2.5)]
            cub[lo] = [box(lx, py - 0.75, pz - 0.75, L2, 1.5, 1.5), box(tx - 1, py - 1, pz - 1, 1, 2, 2)]
            cub[tip] = [box(tx, py - 0.5, pz - 0.5, Lt, 1, 1)]
        elif style == "b":
            cub[up] = [box(px, py - 1, pz - 1, L1, 2, 2)]
            cub[lo] = [box(lx, py - 1, pz - 1, L2, 2, 2)]
            cub[tip] = [box(tx, py - 1, pz - 1, Lt - 2, 2, 2)]
        else:
            L1c, L2c = L1, L2
            cub[up] = [box(px, py - 1.25, pz - 1.25, L1c, 2.5, 2.5), box(lx - 1.5, py - 1.5, pz - 1.5, 1.5, 3, 3)]
            cub[lo] = [box(lx, py - 1, pz - 1, L2c, 2, 2), box(tx - 1.5, py - 1.25, pz - 1.25, 1.5, 2.5, 2.5)]
            cub[tip] = [box(tx, py - 1, pz - 1, Lt - 3, 2, 2), box(tx + Lt - 4, py - 1.5, pz - 1.5, 1.5, 3, 3)]
    for n in list(cub):
        if "_left" in n:
            cub[n.replace("_left", "_right")] = [_mir(c) for c in cub[n]]
    return build(MOB, cub)


_CB = Cubes(bones)

PAL = {
    "a": dict(body=["#5a4c40", "#463a30", "#352b24", "#261e19"], leg=["#62554a", "#4c4139", "#3a312b", "#2a2420"],
              band="#a89884", abd=["#4a3f37", "#3a302a", "#2c241f", "#1f1915"], mark="#b5a58e", silk="#ddd8cf",
              fang="#1a1210", fang_hi="#4a3226", eye="#0b0b0e", glint="#8fe3f0", pad="#2a221d"),
    "b": dict(body=["#4f7577", "#35585a", "#294446", "#1a2b2c"], leg=["#44686a", "#2e4a4c", "#233a3c", "#162526"],
              band="#2a3d3f", abd=["#557d79", "#3a5e5b", "#2c4a48", "#1b2f2e"], mark="#7aa39d", silk="#c9d1cf",
              fang="#151a1a", fang_hi="#151a1a", eye="#c22a22", glint="#e0574c", pad="#182425"),
    "c": dict(body=["#7a4e8c", "#653f76", "#51325f", "#3c254a"], leg=["#8a5c9c", "#71497f", "#5a3a66", "#432b4c"],
              band="#c9a6d8", abd=["#b08ac4", "#9a72b0", "#825c98", "#6a4a7e"], mark="#4fd6c6", silk="#f2eaf6",
              fang="#3a2440", fang_hi="#6a4a72", eye="#120c16", glint="#ffffff", pad="#432b4c"),
}


def _ramp(lst, n, y_rel):
    if n[1] > 0:
        return lst[0]
    if n[1] < 0:
        return lst[3]
    return lst[1] if y_rel > 0.5 else lst[2]


def paint(style, bone, p, n):
    P = PAL[style]
    lo, hi, j = _CB(style, bone, p)
    x, y, z = p
    size = [hi[i] - lo[i] for i in range(3)]
    yr = (y - lo[1]) / max(1e-6, size[1])
    hsh = hash01(t(x), t(y), t(z), 7)
    if bone.startswith("web_strand"):
        return P["silk"] if hash01(t(y), t(z), 3) < 0.7 else None
    if bone.startswith("fang"):
        return P["fang_hi"] if n[1] > 0 or (style == "a" and y < lo[1] + 0.6) else P["fang"]
    if bone == "head":
        if n[2] < 0 and z <= lo[2] + 1e-3:
            e = _eyes(style, x, y, lo, hi, j)
            if e:
                return P[e]
        return _ramp(P["body"], n, yr)
    if bone in ("body", "spinnerets") or bone.startswith("palp"):
        c = _ramp(P["body"], n, yr)
        if style == "a" and n[1] > 0 and bone == "body":     # radial grooves of the carapace
            if abs(x) < 0.5 or abs(abs(x) - abs(z + 0.5)) < 0.4:
                return P["body"][2]
        if style != "b" and hsh < 0.12:
            return shade(c, 0.85)
        return c
    if bone == "abdomen":
        c = _ramp(P["abd"], n, yr)
        if style == "a":
            if n[1] > 0 or (n[0] != 0 and yr > 0.6):           # chevrons down the back
                k = (t(z) - t(6.5)) % 6
                if abs(t(abs(x)) - (6 - k)) <= 0 and k < 5:
                    return P["mark"]
                if abs(x) < 0.5 and t(z) % 3 == 0:
                    return P["mark"]
            if hash01(t(x) // 2, t(z) // 2, t(y) // 2, 5) < 0.14:   # silk wisps
                return P["silk"]
            if hsh < 0.1:
                return shade(c, 0.82)
        elif style == "c":
            cx, cz = (t(x) // 3, t(z) // 3)
            if hash01(cx, cz, t(y) // 3, 9) < 0.18 and (n[1] > 0 or n[0] != 0) and t(x) % 3 == 1 and t(z) % 3 == 1:
                return P["mark"]
            if n[1] > 0 and hsh < 0.25:
                return shade(c, 1.08)
        else:
            if n[1] > 0 and t(z) % 6 < 1:
                return P["mark"]
        return c
    if bone.startswith("leg_"):
        c = _ramp(P["leg"], n, yr)
        along = abs(x)
        if style == "a":
            if bone.endswith("_tip") and along > hi[0] - 1.2 if x > 0 else False:
                return P["pad"]
            if t(along) % 7 in (0,) and not bone.endswith("_tip"):
                return P["band"]
            if bone.endswith("lower") and t(along) % 5 == 0:
                return P["band"]
            if hsh < 0.15:
                return shade(c, 0.8)
        elif style == "c":
            if size[0] <= 3.1 and size[1] >= 2.9:                  # ball joints
                return P["band"]
            if t(along) % 6 < 2:
                return shade(c, 1.12)
        return c
    return _ramp(P["body"], n, yr)


def _eyes(style, x, y, lo, hi, j):
    ax = abs(x)
    if style == "a":
        if j == 1:                                     # eye mound: the two big main eyes, a small pair above
            if 0.5 <= ax < 1.5 and lo[1] + 0.0 <= y < lo[1] + 1.0:
                return "glint" if (t(ax) == t(0.5) and t(y) == t(lo[1] + 0.5)) else "eye"
            return None
        if 0.5 <= ax < 1.5 and hi[1] - 1.0 <= y < hi[1]:
            return "glint" if t(ax) == t(1.0) and t(y) == t(hi[1] - 0.5) else "eye"
        if 2.0 <= ax < 2.5 and hi[1] - 1.5 <= y < hi[1] - 0.5:
            return "eye"
        return None
    if style == "b":
        if (0.5 <= ax < 2.5 and 6.5 <= y < 7.5) or (2.5 <= ax < 3.5 and 7.5 <= y < 8.5):
            return "eye" if ax >= 1 else "glint"
        return None
    # C: two big shiny eyes and a small row above
    if j == 0:
        cx, cy = 2.0, 6.5
        if abs(ax - cx) < 1.5 and abs(y - cy) < 1.5:
            if 2.0 <= ax < 2.5 and 7.0 <= y < 7.5:
                return "glint"
            return "eye"
        if 0.5 <= ax < 1.0 and 8.5 <= y < 9.0:
            return "eye"
    return None


SPEC = spec(MOB, "a", "Netz-Höhlenspinne", bones, paint, min_contrast=(40, "dunkle Höhlenspinne"))
