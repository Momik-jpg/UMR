#!/usr/bin/env python3
"""Bild-zu-Block, Feinabgleich: verschiebt ganze Knochen-Äste (Kopf, Beine, Schwanz ...) so, dass der Umriss in allen
Ansichten am besten zum Bild passt (Koordinatenabstieg auf der mittleren IoU).

Aufruf: b2m_opt.py <intern.json> <textur.png> <bogen.png> <aus.json> --kalib k.json --bones kopf,vbein_r,...
        [--schritte 1,0.5] [--achsen xyz] [--sym]
Ausgabe: {knochen: [dx, dy, dz]} in Modellpixeln. Der Generator wendet sie an (env OFF=datei).
--sym: Knochen mit _r/_l werden gespiegelt gemeinsam verschoben (dx gegengleich).
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2m_ref as R
from b2m_paint import cube_xf, texels

ap = argparse.ArgumentParser()
ap.add_argument("intern"); ap.add_argument("tex"); ap.add_argument("sheet"); ap.add_argument("out")
ap.add_argument("--kalib", required=True); ap.add_argument("--bones", required=True)
ap.add_argument("--views", default="front,left,back,right")
ap.add_argument("--schritte", default="1,0.5"); ap.add_argument("--achsen", default="xyz")
ap.add_argument("--sym", action="store_true"); ap.add_argument("--max", type=float, default=4)
a = ap.parse_args()

model = json.load(open(a.intern)); V = R.views(a.sheet); kal = json.load(open(a.kalib))
BD = {b["name"]: b for b in model["bones"]}
kids = {}
for b in model["bones"]: kids.setdefault(b.get("parent"), []).append(b["name"])


def subtree(n):
    out = [n]
    for k in kids.get(n, []): out += subtree(k)
    return out


tex = np.asarray(Image.open(a.tex).convert("RGBA"))
P_, N_, UV_, SUB_, CI_ = texels(model)
al = tex[UV_[:, 1], UV_[:, 0], 3]
alpha_cubes = set(CI_[al < 128].tolist())
corners, cbone = [], []
for c in model["cubes"]:
    M, T = cube_xf(c, BD)
    lo = np.array(c["from"], float); sz = np.maximum(np.array(c["size"], float), 0.25)
    q = np.array([lo + sz * np.array([i, j, k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    corners.append(q @ M.T + T); cbone.append(c["bone"])
cbone = np.array(cbone)
sel = np.isin(CI_, list(alpha_cubes)) & (al >= 128)
APTS = SUB_[sel]; ABONE = cbone[CI_[sel]]

# Ansichten vorbereiten
VW = {}
for n in a.views.split(","):
    v = V[n]; X0, Y0 = v["off"]
    if n in kal:
        A = dict(su=kal[n]["su"], sv=kal[n]["su"], ou=kal[n]["ou"] - X0, ov=kal[n]["ov"] - Y0)
    else:
        allp = np.concatenate(corners); s0 = kal["front"]["su"]; u, w = R.proj(n, allp); bx0, by0, bx1, by1 = v["bbox"]
        A = dict(su=s0, sv=s0, ou=(bx0 + bx1) / 2 - s0 * (u.max() + u.min()) / 2, ov=by1 - s0 * w.max())
    VW[n] = (A, v["mask"])
names = [b for b in a.bones.split(",") if b in BD]


def shifts_for(off):
    """Verschiebung je Knochen (Summe über alle verschobenen Vorfahren)."""
    sh = {b: np.zeros(3) for b in BD}
    for b, d in off.items():
        for k in subtree(b): sh[k] = sh[k] + np.array(d)
    return sh


def score(off, ret_masks=False):
    sh = shifts_for(off); res = {}
    for n, (A, mask) in VW.items():
        H, W = mask.shape; mm = Image.new("L", (W, H), 0); dm = ImageDraw.Draw(mm)
        if len(APTS):
            pts = APTS.reshape(-1, 3) + np.repeat(np.array([sh[b] for b in ABONE]), 9, 0)
            u, w = R.to_img(n, pts, A); rr = A["su"] / 5
            for x_, y_ in zip(u, w): dm.rectangle([x_ - rr, y_ - rr, x_ + rr, y_ + rr], fill=255)
        for ci, q in enumerate(corners):
            if ci in alpha_cubes: continue
            u, w = R.to_img(n, q + sh[cbone[ci]], A); P = np.stack([u, w], 1)
            try:
                h = ConvexHull(P); dm.polygon([tuple(P[i]) for i in h.vertices], fill=255)
            except Exception:
                pass
        m = np.asarray(mm) > 0
        res[n] = (m & mask).sum() / max(1, (m | mask).sum())
    return float(np.mean(list(res.values()))), res


def mirror(b):
    """Name der Gegenseite: _r <-> _l irgendwo im Namen (vbein_r_u -> vbein_l_u)."""
    parts = b.split("_")
    sw = {"r": "l", "l": "r"}
    if not any(p in sw for p in parts[1:]): return None
    return "_".join([parts[0]] + [sw.get(p, p) for p in parts[1:]])


off = {}
best, det = score(off)
print("Start", round(best, 4), {k: round(v, 3) for k, v in det.items()})
for step in [float(x) for x in a.schritte.split(",")]:
    improved = True
    while improved:
        improved = False
        for b in names:
            if a.sym and "_l" in b and mirror(b) in names: continue
            for ax in "xyz":
                if ax not in a.achsen: continue
                i = "xyz".index(ax)
                for sgn in (1, -1):
                    trial = {k: list(v) for k, v in off.items()}
                    d = trial.get(b, [0, 0, 0]); d[i] += sgn * step
                    if abs(d[i]) > a.max: continue
                    trial[b] = d
                    m = mirror(b) if a.sym else None
                    if m and m in BD: trial[m] = [-d[0], d[1], d[2]]
                    t, dt = score(trial)
                    if t > best + 1e-4:
                        best, det, off, improved = t, dt, trial, True
                        print(f"  {b} {ax}{'+' if sgn > 0 else '-'}{step} -> {best:.4f}")
                        break
print("Ende", round(best, 4), {k: round(v, 3) for k, v in det.items()})
json.dump(off, open(a.out, "w"), indent=1)
