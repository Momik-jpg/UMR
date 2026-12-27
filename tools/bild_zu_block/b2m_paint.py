#!/usr/bin/env python3
"""Bild-zu-Block, Schritt 4: Farben aus den Referenz-Ansichten direkt auf jede Würfelfläche projizieren.

Aufruf:
  b2m_paint.py <intern.json> <textur.png> <bogen.png> <aus.png> [--kalib kalib.json] [--keep auge,glut]
               [--mix 1.0] [--palette 0] [--debug ordner]

Funktioniert für jedes Würfelmodell im intern.json-Format (Knochen mit Pivot/Drehung, Würfel mit from/size/
rot/pivot/uv), also für gestaltete Teile-Modelle UND für die Voxel-Modelle aus b2m_vox.py.

Ablauf je Texel:
  1. Weltposition + Normale aus Würfel und Knochenkette.
  2. Für jede Ansicht: Tiefenpuffer aus allen Flächen (3x3 Unterproben je Texel) -> ist der Texel sichtbar?
  3. Beste Ansicht = sichtbar, Normale zeigt am meisten zur Kamera, Punkt liegt innerhalb der Bildmaske.
  4. Farbe = Mittel der Bildpixel unter dem Texel (bei 9 Bildpx/Modellpx der innere 5x5-Block).
  5. Unsichtbare Texel behalten die alte (gemalte) Farbe. Alpha bleibt wie im Original (Flughaut-Rand).

Kalibrierung: je Ansicht su (Bildpx je Modellpx), ou/ov (Bildpunkt von Modell-Ursprung), Bildachsen wie
b2m_ref.proj. Ohne --kalib: Modell-Box auf Masken-Box gelegt (b2m_ref.affine).
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2m_ref as R

CORN = {"north": ((1, 1, 0), (0, 1, 0), (1, 0, 0)), "south": ((0, 1, 1), (1, 1, 1), (0, 0, 1)),
        "east": ((1, 1, 1), (1, 1, 0), (1, 0, 1)), "west": ((0, 1, 0), (0, 1, 1), (0, 0, 0)),
        "up": ((0, 1, 0), (1, 1, 0), (0, 1, 1)), "down": ((0, 0, 1), (1, 0, 1), (0, 0, 0))}
NORM = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def rot(r):
    if not r: return np.eye(3)
    x, y, z = [math.radians(v) for v in r]
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def cube_xf(c, BD):
    M = np.eye(3); T = np.zeros(3)
    if c.get("rot"):
        Rc = rot(c["rot"]); pv = np.array(c["pivot"], float); M = Rc; T = pv - Rc @ pv
    bn = c["bone"]
    while bn:
        b = BD[bn]; Rb = rot(b.get("rotation")); pv = np.array(b["pivot"], float)
        M = Rb @ M; T = Rb @ (T - pv) + pv; bn = b.get("parent")
    return M, T


def texels(model):
    """Liste aller Texel: Weltpunkt, Welt-Normale, Atlas-(u,v), 3x3 Unterproben, Würfel-Index."""
    BD = {b["name"]: b for b in model["bones"]}
    P, N, UV, SUB, CI = [], [], [], [], []
    for ci, c in enumerate(model["cubes"]):
        M, T = cube_xf(c, BD)
        lo = np.array(c["from"], float); sz = np.array(c["size"], float)
        for f, d in c["uv"].items():
            tl, tr, bl = [lo + np.array(q) * sz for q in CORN[f]]
            w, h = d["uv_size"]; u0, v0 = d["uv"]
            ii, jj = np.meshgrid(np.arange(w), np.arange(h))
            ii = ii.ravel(); jj = jj.ravel()
            loc = tl + ((ii + 0.5) / w)[:, None] * (tr - tl) + ((jj + 0.5) / h)[:, None] * (bl - tl)
            subs = []
            for a in (0.17, 0.5, 0.83):
                for b in (0.17, 0.5, 0.83):
                    subs.append(tl + ((ii + a) / w)[:, None] * (tr - tl) + ((jj + b) / h)[:, None] * (bl - tl))
            P.append(loc @ M.T + T); N.append(np.repeat((M @ np.array(NORM[f], float))[None], len(ii), 0))
            UV.append(np.stack([u0 + ii, v0 + jj], 1)); SUB.append(np.stack(subs, 1) @ M.T + T)
            CI.append(np.full(len(ii), ci))
    return np.concatenate(P), np.concatenate(N), np.concatenate(UV), np.concatenate(SUB), np.concatenate(CI)


# Material -> erlaubte Farbklassen im Bild
MATKL = {"schuppe": {"teal", "dunkel"}, "bauch": {"creme"}, "kralle": {"creme"}, "zahn": {"creme"},
         "horn": {"orange", "gelb", "dunkel"}, "haut": {"orange", "gelb"}, "glut": {"orange", "gelb"}}


def klasse(col):
    r, g, b = col[:, 0], col[:, 1], col[:, 2]
    mx = col.max(1); mn = col.min(1); sat = mx - mn
    k = np.full(len(col), "anders", object)
    k[(sat < 60) & (mx > 170)] = "creme"
    k[(b > r + 25) & (g > r + 15)] = "teal"
    k[(r > g + 25) & (g > b) & (g < 0.72 * r)] = "orange"
    k[(r > b + 60) & (g >= 0.72 * r)] = "gelb"
    k[(mx < 70)] = "dunkel"
    return k


def klasse_passt(col, mats):
    k = klasse(col)
    ok = np.ones(len(col), bool)
    for m, allowed in MATKL.items():
        sel = mats == m
        ok[sel] = np.isin(k[sel], list(allowed))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("intern"); ap.add_argument("tex"); ap.add_argument("sheet"); ap.add_argument("out")
    ap.add_argument("--kalib", help="JSON {ansicht: {su, ou, ov}} in Bogen-Koordinaten")
    ap.add_argument("--views", default="front,left,back,right,top,bottom")
    ap.add_argument("--keep", default="auge,glut", help="Materialien, die ihre gemalte Farbe behalten")
    ap.add_argument("--mix", type=float, default=1.0, help="1 = nur Bildfarbe, 0.5 = halb alt/halb Bild")
    ap.add_argument("--mincos", type=float, default=0.35)
    ap.add_argument("--palette", type=int, default=0, help="Bildfarben auf N Töne (0 = aus)")
    ap.add_argument("--klassen", type=int, default=1, help="Bildfarbe nur übernehmen, wenn ihre Farbklasse zum Material passt")
    ap.add_argument("--stufen", type=int, default=5, help="je Material auf N Töne aus dem Bild (0 = aus)")
    ap.add_argument("--debug")
    a = ap.parse_args()

    model = json.load(open(a.intern))
    tex = np.asarray(Image.open(a.tex).convert("RGBA")).copy()
    V = R.views(a.sheet)
    names = [n for n in a.views.split(",") if n in V]
    P, N, UV, SUB, CI = texels(model)
    keep = set(a.keep.split(",")) if a.keep else set()
    mats = np.array([c.get("mat", "") for c in model["cubes"]])[CI]
    print("Texel", len(P))

    kal = json.load(open(a.kalib)) if a.kalib else {}
    best_w = np.zeros(len(P)); best_c = np.zeros((len(P), 3)); seen = np.zeros(len(P), bool)
    for n in names:
        v = V[n]; X0, Y0 = v["off"]
        if n in kal:   # Bogen-Koordinaten -> Ausschnitt-Koordinaten
            k = kal[n]; A = dict(su=k["su"], sv=k["su"], ou=k["ou"] - X0, ov=k["ov"] - Y0)
        else:
            A = R.affine(n, P, v)
        cam = np.array(R.CAM[n], float)
        cosn = N @ cam
        # Tiefenpuffer im Raster 1/3 Modellpx
        s = A["su"]; g = s / 3.0
        su_, sv_ = R.to_img(n, SUB.reshape(-1, 3), A)
        dep = (SUB.reshape(-1, 3) @ cam)
        gi = np.floor(su_ / g).astype(int); gj = np.floor(sv_ / g).astype(int)
        gi -= gi.min(); gj -= gj.min()
        W, H = gi.max() + 1, gj.max() + 1
        zb = np.full(W * H, -1e9); np.maximum.at(zb, gj * W + gi, dep)
        zt = zb[gj * W + gi].reshape(len(P), 9); dt = dep.reshape(len(P), 9)
        vis = ((dt >= zt - 0.35).mean(1) >= 0.5) & (cosn > a.mincos)
        # Bildfarbe unter dem Texel
        u, vv = R.to_img(n, P, A)
        mask = ndimage.binary_erosion(v["mask"], iterations=3)
        img = v["img"].astype(np.float32)
        Hh, Ww = mask.shape
        r = max(1, int(s * 0.28))
        ui = np.round(u).astype(int); vi = np.round(vv).astype(int)
        inside = (ui >= r) & (ui < Ww - r) & (vi >= r) & (vi < Hh - r)
        ok = vis & inside
        ok[ok] &= mask[vi[ok], ui[ok]]
        # Kastenmittel per Integralbild
        ii_ = np.pad(img, ((1, 0), (1, 0), (0, 0))).cumsum(0).cumsum(1)
        y0 = np.clip(vi - r, 0, Hh); y1 = np.clip(vi + r + 1, 0, Hh); x0 = np.clip(ui - r, 0, Ww); x1 = np.clip(ui + r + 1, 0, Ww)
        col = (ii_[y1, x1] - ii_[y0, x1] - ii_[y1, x0] + ii_[y0, x0]) / np.maximum(1, ((y1 - y0) * (x1 - x0)))[:, None]
        if a.klassen:   # Bildfarbe muss zum Material des Würfels passen, sonst diese Ansicht verwerfen
            ok &= klasse_passt(col, mats)
        w = np.where(ok, cosn ** 2, 0)
        better = w > best_w
        best_w[better] = w[better]; best_c[better] = col[better]; seen |= ok
        print(f"  {n}: su {s:.2f} sichtbar {int(vis.sum())} im Bild {int(ok.sum())} beste {int(better.sum())}")

    use = seen & ~np.isin(mats, list(keep))
    C = best_c[use]
    if a.stufen:   # je Material eigene Tonleiter aus den Bildfarben (Pixel-Art statt Foto-Rauschen)
        from scipy.cluster.vq import kmeans2
        mu = mats[use]
        for m in set(mu):
            sel = mu == m
            k = min(a.stufen, max(1, sel.sum() // 8))
            if k < 2: continue
            cent, lbl = kmeans2(C[sel] / 255.0, k, minit="++", seed=1, iter=30)
            C[sel] = cent[lbl] * 255
    if a.palette:
        from scipy.cluster.vq import kmeans2
        cent, lbl = kmeans2(C / 255.0, a.palette, minit="++", seed=1, iter=30)
        C = cent[lbl] * 255
    old = tex[UV[use, 1], UV[use, 0], :3].astype(np.float32)
    tex[UV[use, 1], UV[use, 0], :3] = np.clip(a.mix * C + (1 - a.mix) * old, 0, 255).astype(np.uint8)
    Image.fromarray(tex).save(a.out)
    print(f"bemalt {int(use.sum())} von {len(P)} Texeln ({100 * use.mean():.0f} %), Rest alt")


if __name__ == "__main__":
    main()
