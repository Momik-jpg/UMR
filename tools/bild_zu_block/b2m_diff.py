#!/usr/bin/env python3
"""Bild-zu-Block, Prüfen: Modell-Umriss gegen Bild-Umriss je Ansicht.

Aufruf: b2m_diff.py <intern.json> <bogen.png> <aus.png> [--kalib k.json] [--views front,left,back,right,top]
Gibt je Ansicht die Umriss-IoU aus und schreibt ein Differenzbild:
  grau = beide, BLAU = im Bild aber fehlt im Modell, ROT = Modell zu viel. Darunter das Bild mit Würfelkanten.
"""
import argparse, json, os, sys
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2m_ref as R
from b2m_paint import cube_xf, texels

ap = argparse.ArgumentParser()
ap.add_argument("intern"); ap.add_argument("sheet"); ap.add_argument("out")
ap.add_argument("--tex", help="Textur: Würfel mit Alpha (Flughaut) nur an deckenden Texeln zählen")
ap.add_argument("--tol", type=int, default=2, help="Bildpixel Weichrand, der in der zweiten Messung nicht zählt");
ap.add_argument("--kalib"); ap.add_argument("--views", default="front,left,back,right")
a = ap.parse_args()
model = json.load(open(a.intern)); V = R.views(a.sheet)
kal = json.load(open(a.kalib)) if a.kalib else {}
BD = {b["name"]: b for b in model["bones"]}
corners = []
for c in model["cubes"]:
    M, T = cube_xf(c, BD)
    lo = np.array(c["from"], float); sz = np.maximum(np.array(c["size"], float), 0.02)   # dünne Platten nicht aufblähen
    q = np.array([lo + sz * np.array([i, j, k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    corners.append(q @ M.T + T)
allp = np.concatenate(corners)
alpha_cubes = set(); APTS = None
if a.tex:
    tex = np.asarray(Image.open(a.tex).convert("RGBA"))
    P_, N_, UV_, SUB_, CI_ = texels(model)
    UV_ = np.floor(UV_).astype(int)    # Teile dürfen gebrochene UV haben
    UV_[:, 0] = UV_[:, 0].clip(0, tex.shape[1] - 1); UV_[:, 1] = UV_[:, 1].clip(0, tex.shape[0] - 1)
    al = tex[UV_[:, 1], UV_[:, 0], 3]
    for ci in set(CI_[al < 128].tolist()): alpha_cubes.add(ci)
    sel = np.isin(CI_, list(alpha_cubes)) & (al >= 128)
    APTS = SUB_[sel].reshape(-1, 3)
    def tsz(ci):   # Texelgrösse eines Alpha-Würfels in Modellpx
        c = model["cubes"][ci]; uv = c["uv"]
        for f, dim in (("east", 2), ("west", 2), ("north", 0), ("up", 0)):
            if f in uv and uv[f]["uv_size"][0]: return c["size"][dim] / uv[f]["uv_size"][0]
        return 0.5
    TS = {ci: tsz(ci) for ci in alpha_cubes}
    ARR = np.repeat(np.array([TS[ci] for ci in CI_[sel]]), SUB_.shape[1])
tiles, res, res_tol = [], {}, {}
TOL = a.tol
for n in a.views.split(","):
    v = V[n]; X0, Y0 = v["off"]
    A = dict(su=kal[n]["su"], sv=kal[n]["su"], ou=kal[n]["ou"] - X0, ov=kal[n]["ov"] - Y0) if n in kal else R.affine(n, allp, v)
    if n not in kal and "front" in kal:   # gleicher Massstab wie die kalibrierten Ansichten, nur Lage aus der Box
        s0 = kal["front"]["su"]; u, w = R.proj(n, allp); bx0, by0, bx1, by1 = v["bbox"]
        A = dict(su=s0, sv=s0, ou=(bx0 + bx1) / 2 - s0 * (u.max() + u.min()) / 2, ov=by1 - s0 * w.max())
    H, W = v["mask"].shape
    SS = 4   # Überabtastung 4x4, Pixel belegt ab halber Deckung (kein Randsaum durch PIL; Beitrag Flügel-Thread)
    mm = Image.new("L", (W * SS, H * SS), 0); dm = ImageDraw.Draw(mm)
    def S_(x_, y_): return (x_ * SS - 0.5, y_ * SS - 0.5)
    edge = Image.fromarray(v["img"]).convert("RGB"); de = ImageDraw.Draw(edge)
    if APTS is not None and len(APTS):
        u, w = R.to_img(n, APTS, A)
        for x_, y_, t_ in zip(u, w, ARR):
            rr = A["su"] * t_ / 6
            dm.rectangle([*S_(x_ - rr, y_ - rr), *S_(x_ + rr, y_ + rr)], fill=255)
    for ci, q in enumerate(corners):
        if ci in alpha_cubes: continue
        u, w = R.to_img(n, q, A); P = np.stack([u, w], 1)
        try:
            h = ConvexHull(P); pts = [tuple(P[i]) for i in h.vertices]
        except Exception:
            continue
        dm.polygon([S_(*q_) for q_ in pts], fill=255); de.polygon(pts, outline=(255, 0, 255))
    m = np.asarray(mm).reshape(H, SS, W, SS).mean((1, 3)) >= 127.5
    r = ndimage.binary_fill_holes(v["mask"])     # helle Glanzlichter im Bild sind kein Hintergrund
    iou = (m & r).sum() / max(1, (m | r).sum()); res[n] = round(float(iou), 3)
    # mit Toleranz: Abweichungen im 1-px-Weichrand des Bildes (Kantenglättung) zählen nicht
    band = ndimage.binary_dilation(r, iterations=TOL) & ~ndimage.binary_erosion(r, iterations=TOL)
    mt, rt = m & ~band, r & ~band
    res_tol[n] = round(float((m & r).sum() / max(1, (m & r).sum() + (mt ^ rt).sum())), 3)
    d = np.full((H, W, 3), 245, np.uint8)
    d[m & r] = (150, 150, 150); d[r & ~m] = (40, 90, 255); d[m & ~r] = (255, 50, 50)
    tiles.append(np.vstack([d, np.asarray(edge)]))
print("IoU mit", TOL, "Bildpx Toleranz", res_tol)
print("IoU", res, "Mittel", round(float(np.mean(list(res.values()))), 3))
Hm = max(t.shape[0] for t in tiles)
S = np.hstack([np.pad(t, ((0, Hm - t.shape[0]), (0, 8), (0, 0)), constant_values=255) for t in tiles])
Image.fromarray(S).save(a.out)
