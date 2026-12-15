"""Neu gebaute Fassungen für Mobs mit vielen Gliedern (Krake, Riesenkalmare, Silberfische), 2026-12-15.

Das Skelett (Knochennamen, Gelenke, Ruhewinkel) bleibt, damit die Clips laufen. Jeder Würfel wird
neu geformt und jede Textur neu gemalt (nichts aus der alten Textur):
A naturgetreu: runde Querschnitte (Kern + zwei schmalere Bänder), die sich zum Ende hin verjüngen;
  gefleckte Haut mit Farbzellen, helle Saugnäpfe in Reihen auf der Unterseite, Augen mit Lid und Glanz.
B Minecraft-Stil: eine glatte Kiste pro Glied auf ganzen Pixeln, flache Farben, einfache Augen.
C Charakter: dicke, weiche Glieder (Querschnitt 1.3x), grosse Augen mit Glanzpunkt, kräftige Farben
  mit Punktmuster.
"""
from __future__ import annotations

import json

from mobs._hand import ROOT, Cubes, box, hash01, shade, spec, t
from mobs._neu import fix_zfight
from umr_mob import Bone

# mob -> palettes per style and options
PAL = {
    "octopus": {
        "a": dict(skin=["#c0684e", "#a4523c", "#843f2e", "#642e22"], dot="#5a2418", pale="#efc7b0", eye="#d9b04a", pupil="#120c08"),
        "b": dict(skin=["#d0563c", "#d0563c", "#b04530", "#8c3424"], dot="#b04530", pale="#f0a890", eye="#ffffff", pupil="#101010"),
        "c": dict(skin=["#ff8a7a", "#f2705f", "#d8584c", "#b8443e"], dot="#ffd0c4", pale="#ffe4da", eye="#ffffff", pupil="#1a1020")},
    "giant_squid": {
        "a": dict(skin=["#b0444a", "#93343c", "#74282f", "#561d24"], dot="#4a1218", pale="#f0d0cc", eye="#e8e2d0", pupil="#0a0808"),
        "b": dict(skin=["#d0585c", "#b8444a", "#8c2e34", "#5a1a20"], dot="#8c2e34", pale="#e0b0ac", eye="#ffffff", pupil="#101010"),
        "c": dict(skin=["#e0508a", "#c83c74", "#a82e60", "#88244e"], dot="#ffc2dc", pale="#ffe0ee", eye="#ffffff", pupil="#1a0c20")},
    "giant_glow_squid": {
        "a": dict(skin=["#2f6f78", "#245a63", "#1b464e", "#13333a"], dot=("#6ff7e8", True), pale="#a8e6e0", eye="#c8fff8", pupil="#06141a"),
        "b": dict(skin=["#3a8c94", "#2a6d74", "#1d5056", "#12363a"], dot=("#5ff0e0", True), pale="#8fd8d0", eye="#bffff6", pupil="#06141a"),
        "c": dict(skin=["#35a6b8", "#2a8ea0", "#217686", "#185e6c"], dot=("#b4fff6", True), pale="#d8fffa", eye="#ffffff", pupil="#06202a")},
    "corrupted_silverfish": {
        "a": dict(skin=["#a7a2ae", "#86808f", "#625a6e", "#3c3046"], dot="#c0306a", pale="#d6dae0", eye="#ff4a8a", pupil="#200810",
                  joint="#3a2240", crystal=["#5a1840", "#a02868", ("#ff5aa8", True)]),
        "b": dict(skin=["#b4bac2", "#8e949c", "#686e76", "#464a50"], dot="#a8285a", pale="#b8bec6", eye="#ff3a7a", pupil="#ff3a7a",
                  joint="#4a2a50", crystal=["#8a2060", "#8a2060", ("#ff4a9a", True)]),
        "c": dict(skin=["#b4a8d8", "#9a8ec0", "#8074a6", "#665c8a"], dot="#ff7ab4", pale="#e8e0ff", eye="#ffffff", pupil="#2a1030",
                  joint="#5a4a80", crystal=["#d0509a", "#ff7ab4", ("#ffd0ea", True)])},
    "silverfish_queen": {
        "a": dict(skin=["#a89ab8", "#8c7ea0", "#706484", "#544a66"], dot="#e0b040", pale="#e6dcef", eye="#ffd24a", pupil="#201008",
                  joint="#3a2c4a", crystal=["#8a6418", "#d8a030", ("#ffe27a", True)]),
        "b": dict(skin=["#bcaed0", "#9a8cae", "#74688a", "#504664"], dot="#e0b040", pale="#c8bcd6", eye="#ffd24a", pupil="#ffd24a",
                  joint="#40324e", crystal=["#c08a20", "#c08a20", ("#ffd24a", True)]),
        "c": dict(skin=["#c8a0e8", "#b088d4", "#9670ba", "#7a589c"], dot="#ffe070", pale="#f4e4ff", eye="#ffffff", pupil="#2a1030",
                  joint="#5a3c7a", crystal=["#e0a030", "#ffe070", ("#fff4c0", True)])},
}


def _src(mob):
    from mobs.generic_neu import EXTERNAL
    if mob in EXTERNAL:
        p = EXTERNAL[mob][0]
    else:
        p = ROOT / "Modelle" / "Blockbench" / mob / f"{mob}.geo.json"
    return json.loads(open(p).read())["minecraft:geometry"][0]


def _bn(n):
    return n.replace("_-1", "_n1") if n else n


def _sn(v):
    return round(v * 2) / 2


ORIG = {}


def bones_for(mob, style):
    g = _src(mob)
    out = []
    org = ORIG.setdefault((mob, style), {})
    for b in g["bones"]:
        piv = tuple(b.get("pivot", [0, 0, 0]))
        cubes = []
        for i_old, c in enumerate(b.get("cubes", [])):
            n0 = len(cubes)
            (ox, oy, oz), (sx, sy, sz) = c["origin"], c["size"]
            s = [sx, sy, sz]
            if min(s) < 0.01:                                  # planes (fins) stay planes
                cubes.append(box(ox, oy, oz, *s))
                org[(_bn(b["name"]), n0)] = (b["name"], i_old, cubes[n0])
                continue
            ax = max(range(3), key=lambda i: s[i])             # the long axis of the limb
            cen = [ox + sx / 2, oy + sy / 2, oz + sz / 2]
            if style == "b":
                ss = [max(1, round(v)) for v in s]
                o = [round(cen[i] - ss[i] / 2) for i in range(3)]
                cubes.append(box(*o, *ss))
                org[(_bn(b["name"]), n0)] = (b["name"], i_old, cubes[n0])
                continue
            k = 1.3 if style == "c" else 1.0
            ss = [max(1, _sn(s[i])) if i == ax else max(1, _sn(s[i] * k)) for i in range(3)]
            o = [_sn(cen[i] - ss[i] / 2) for i in range(3)]
            cubes.append(box(*o, *ss))
            # rounding: two narrower bands, each one pixel in on one of the cross axes
            cross = [i for i in range(3) if i != ax]
            for ci in cross:
                if ss[ci] >= 3:
                    s2 = list(ss)
                    o2 = list(o)
                    s2[ci] += 1
                    o2[ci] -= 0.5
                    other = [i for i in cross if i != ci][0]
                    if s2[other] >= 3:
                        s2[other] -= 2
                        o2[other] += 1
                        cubes.append(box(*o2, *s2))
            # A: a tapered end piece on long limbs
            if style == "a" and ss[ax] >= 4 and min(ss[i] for i in cross) >= 2:
                s3 = list(ss)
                o3 = list(o)
                for i in cross:
                    s3[i] = max(1, ss[i] - 1)
                    o3[i] = o[i] + 0.5
                far = cen[ax] - piv[ax]
                s3[ax] = 1
                o3[ax] = o[ax] + ss[ax] if far >= 0 else o[ax] - 1
                cubes.append(box(*o3, *s3))
            for j in range(n0, len(cubes)):
                org[(_bn(b["name"]), j)] = (b["name"], i_old, cubes[n0])
        out.append(Bone(_bn(b["name"]), _bn(b.get("parent")), piv, rotation=tuple(b.get("rotation", [0, 0, 0])),
                        cubes=cubes))
    return fix_zfight(out)


_CACHE = {}
_TOPS = {}


def _tops(mob, style):
    """Top of the biggest cube in each bone: anything above it is a back crystal."""
    if (mob, style) not in _TOPS:
        d = {}
        for b in bones_for(mob, style):
            if b.cubes:
                big = max(b.cubes, key=lambda c: c[1][0] * c[1][1] * c[1][2])
                d[b.name] = big[0][1] + big[1][1]
        _TOPS[(mob, style)] = d
    return _TOPS[(mob, style)]


def _cb(mob):
    if mob not in _CACHE:
        _CACHE[mob] = Cubes(lambda st: bones_for(mob, st))
    return _CACHE[mob]


def paint_for(mob):
    def paint(style, bone, p, n):
        P = PAL[mob][style]
        lo, hi, j = _cb(mob)(style, bone, p)
        x, y, z = p
        sz = [hi[i] - lo[i] for i in range(3)]
        yr = (y - lo[1]) / max(1e-6, sz[1])
        skin = P["skin"]
        base = skin[0] if n[1] > 0 else skin[3] if n[1] < 0 else skin[1] if yr > 0.5 else skin[2]
        if min(sz) < 0.01:                                     # fins and membranes
            u = (abs(x) - min(abs(lo[0]), abs(hi[0]))) / max(1e-6, sz[0]) if sz[0] > 0.01 else (z - lo[2]) / max(1e-6, sz[2])
            if hash01(t(x), t(z), 2) < 0.06 and style != "b":
                return P["dot"]
            return shade(skin[1], 1.08) if u < 0.7 else skin[0]
        if "eye" in bone and "lid" not in bone and "horn" not in bone:
            if "pupil" in bone:
                return P["pupil"]
            if "glint" in bone:
                return "#ffffff"
            ax_ = 0 if sz[0] <= min(sz[1], sz[2]) + 1e-6 else 2
            if (ax_ == 0 and n[0] != 0) or (ax_ == 2 and n[2] < 0) or ("octopus" == mob and n[0] != 0):
                cy_, cz_ = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
                r = ((y - cy_) ** 2 + (z - cz_) ** 2) ** 0.5
                rad = min(sz[1], sz[2]) / 2
                if style == "c" and r < rad * 0.45 and y > cy_ and z < cz_:
                    return "#ffffff"
                if r < rad * (0.35 if style == "a" else 0.5):
                    return P["pupil"]
                return P["eye"]
            return base
        if "head" in bone and mob.endswith(("silverfish", "queen")) and n[2] < 0 and z <= lo[2] + 1e-3:
            if abs(abs(x) - (sz[0] / 2 - 1)) < 0.5 and abs(y - (lo[1] + sz[1] * 0.6)) < 0.5:
                return P["eye"]
        if "crystal" in P:
            top = _tops(mob, style).get(bone)
            if top is not None and lo[1] >= top - 0.25 and max(sz[0], sz[2]) <= 3.5:   # crystal spike on the back
                fr = (y - lo[1]) / max(1e-6, sz[1])
                return P["crystal"][2] if fr > 0.7 or n[1] > 0 else P["crystal"][1] if fr > 0.35 else P["crystal"][0]
            if any(k in bone for k in ("leg", "tibia", "mandible")):
                return P["joint"] if n[1] <= 0 else shade(P["joint"], 1.25)
            if "segment" in bone and n[1] == 0 and n[2] != 0:
                return P["joint"]                              # dark gaps between body plates
            if style == "a" and n[1] > 0 and (t(x) + t(z)) % 5 == 0 and hash01(t(x), t(z), 9) < 0.5:
                return shade(base, 1.1)
            return base
        under = n[1] < 0 or (n[0] != 0 and yr < 0.25)
        limb = any(k in bone for k in ("arm", "tentacle", "leg", "tibia"))
        if limb and under and style != "b":                    # sucker rows
            a = t(z) if abs(n[0]) < 0.5 and abs(n[2]) < 0.5 else t(z) + t(x)
            if (t(x) + t(z)) % 3 == 0:
                return P["pale"]
        if mob == "giant_glow_squid" and n[0] != 0 and abs(y - (lo[1] + hi[1]) / 2) < 0.5 and (style != "b" or t(z) % 2 == 0):
            return P["dot"]                                    # glowing lateral line, the species mark
        if style == "a":
            if hash01(t(x) // 2, t(y) // 2, t(z) // 2, 11) < (0.03 if mob == "giant_glow_squid" else 0.06):
                return P["dot"]
            if n[1] > 0 and hash01(t(x) // 2, t(z) // 2, 12) < 0.25:
                return shade(base, 0.9) if not isinstance(base, tuple) else base
        elif style == "c":
            if n[1] >= 0 and t(x) % 4 == 1 and t(z) % 4 == 1 and hash01(t(x) // 4, t(z) // 4, 3) < 0.5:
                return P["dot"]
        elif mob.endswith(("silverfish", "queen")) and n[1] > 0 and t(z) % 4 == 0:
            return P["dot"]
        return base
    return paint


# ---------------------------------------------------------------- restyled old texture (wolf/rabbit/vex rigs, bosses)
HUE_C = {"witch_hound": 0.72, "witch_decoy": 0.9, "root_spirit": 0.30, "living_boss": 0.06, "witch_boss": 0.12,
         "void_reaper": 0.55}


def paint_restyle(mob):
    """New colour scheme per style on the new geometry; eyes, glow spots and other markings of the
    old mob stay where they were (re-toned). A: clean natural tones with cell texture and lit rims,
    B: one flat colour per cube with a lit top, C: own colour family, saturated, big soft spots."""
    import colorsys
    from mobs.generic_neu import Painter, _hex
    pts = {}

    def hls(c):
        return colorsys.rgb_to_hls(*(v / 255 for v in c[:3]))

    def rgb(h, l, s_):
        return _hex(tuple(v * 255 for v in colorsys.hls_to_rgb(h % 1, max(0.02, min(0.96, l)), max(0, min(1, s_)))))

    def paint(style, bone, p, n):
        if style not in pts:
            pts[style] = Painter(mob, style)
        pt = pts[style]
        lo, hi, j = _cb(mob)(style, bone, p)
        ob, oi, main = ORIG[(mob, style)][(bone, j)]
        key = (ob, oi)
        mlo = main[0]
        mhi = tuple(main[0][i] + main[1][i] for i in range(3))
        msz = [mhi[i] - mlo[i] for i in range(3)]
        q = tuple(min(mhi[i], max(mlo[i], p[i])) for i in range(3))
        x, y, z = p
        f, fs, ft = pt.face_st(n, q, mlo, mhi, msz)
        fs, ft = min(0.999, max(0, fs)), min(0.999, max(0, ft))
        if not pt.src.alpha(key, f, fs, ft):
            return None
        feat = pt.feature(key, n, q, mlo, mhi, msz)
        own = pt.src.sample(key, f, fs, ft)
        avg = pt.src.col.get(key, (128, 128, 128))
        if feat and style != "c":
            return feat
        h, l, sa = hls(own or avg)
        ha, la, saa = hls(avg)
        if style == "a":
            l = la + (l - la) * 0.55                           # calmer than the old texel noise
            cell = hash01(t(x) // 2, t(y) // 2, t(z) // 2, 21)
            l *= 0.94 + 0.12 * cell
            if n[1] > 0:
                l *= 1.08
            elif n[1] < 0:
                l *= 0.72
            elif msz[1] > 1.5 and y > hi[1] - 0.5:
                l *= 1.1
            elif msz[1] > 1.5 and y < lo[1] + 0.5:
                l *= 0.84
            h += 0.012 if l < la else -0.008                   # cool shadows, warm lights
            return rgb(h, l, sa * 0.9)
        if style == "b":
            l = round(la * 8) / 8
            l *= 1.12 if n[1] > 0 else 0.78 if n[1] < 0 else 1.0
            edge = (msz[0] >= 3 and min(x - lo[0], hi[0] - x) < 0.5) or (msz[2] >= 3 and min(z - lo[2], hi[2] - z) < 0.5)
            if n[1] > 0 and edge:
                l *= 0.86
            return rgb(ha, l, round(saa * 6) / 6)
        # C: own colour family
        if feat:
            fh, fl, fsat = hls(tuple(int(feat[i:i + 2], 16) for i in (1, 3, 5)))
            return rgb(fh if fsat < 0.2 else fh + HUE_C.get(mob, 0.5), fl, fsat)
        hh = (h + HUE_C.get(mob, 0.5)) if sa > 0.08 else HUE_C.get(mob, 0.5) + 0.02
        ss = min(1, max(sa, 0.25) * 1.35 + 0.05)
        ll = l * 1.06 + 0.03
        if n[1] >= 0 and hash01(t(x) // 4, t(y) // 4, t(z) // 4, 5) < 0.2:
            ll *= 1.15
        return rgb(hh, ll, ss)
    return paint
