#!/usr/bin/env python3
"""Bild-zu-Block, Schritt 1: 6-Ansichten-Bogen lesen und Modell darauf ausrichten.

Bogen-Layout wie im Prompt (3 x 2): oben FRONT, LEFT SIDE, BACK; unten TOP, RIGHT SIDE, BOTTOM.
Modell-Koordinaten: y oben, Kopf nach -z, rechte Seite des Tieres = +x (wie drache_teile.py / GeckoLib intern).

Funktionen:
  views(sheet)            -> dict name -> {mask, bbox, img}   (Hintergrund = hell/grau, Beschriftung weg)
  proj(name, P)           -> (u, v) Bildachsen der Ansicht für Punkte P (N,3), noch ohne Massstab
  affine(name, P, view)   -> Massstab/Versatz, die die Modell-Box auf die Bild-Box legen
  fit_orientation(P, V)   -> beste von 24 Achsen-Drehungen (+ Feindrehung), IoU je Ansicht
"""
import numpy as np
from PIL import Image
from scipy import ndimage

LAYOUT = [["front", "left", "back"], ["top", "right", "bottom"]]


def views(sheet_path, layout=LAYOUT):
    """Findet die 6 Ansichten als grösste zusammenhängende Flächen (Text/Gitter fallen weg) und ordnet sie
    nach Lage im Raster (Zeilen nach y, dann x)."""
    im = np.asarray(Image.open(sheet_path).convert("RGB")).astype(np.int16)
    sat = im.max(2) - im.min(2)
    fg = (sat > 40) | (im.max(2) < 150) | (im[..., 0] - im[..., 2] >= 15)   # helles Creme (Glanz) ist kein Hintergrund
    fg = ndimage.binary_opening(fg, iterations=1)
    lab, n = ndimage.label(ndimage.binary_dilation(fg, iterations=4))
    sizes = ndimage.sum(fg, lab, range(1, n + 1))
    k = len(layout) * len(layout[0])
    big = 1 + np.argsort(sizes)[::-1][:k]
    comps = []
    for L in big:
        ys, xs = np.nonzero(lab == L)
        comps.append((ys.mean(), xs.mean(), L, xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    comps.sort()
    rows = len(layout); per = len(layout[0])
    out = {}
    for r in range(rows):
        row = sorted(comps[r * per:(r + 1) * per], key=lambda c: c[1])
        for c, (cy, cx, L, x0, y0, x1, y1) in enumerate(row):
            pad = 6
            X0, Y0 = max(0, x0 - pad), max(0, y0 - pad)
            X1, Y1 = min(im.shape[1], x1 + pad), min(im.shape[0], y1 + pad)
            m = (lab[Y0:Y1, X0:X1] == L) & fg[Y0:Y1, X0:X1]
            m = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=2))
            ys, xs = np.nonzero(m)
            out[layout[r][c]] = dict(mask=m, bbox=(xs.min(), ys.min(), xs.max() + 1, ys.max() + 1),
                                     img=im[Y0:Y1, X0:X1].astype(np.uint8), off=(X0, Y0))
    return out


def proj(name, P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    return {"front": (-x, -y), "left": (z, -y), "back": (x, -y),
            "top": (x, z), "right": (-z, -y), "bottom": (-x, z)}[name]


# Blickrichtung der Kamera (vom Modell weg zur Kamera) je Ansicht, für Farbwahl/Sichtbarkeit
CAM = {"front": (0, 0, -1), "back": (0, 0, 1), "left": (-1, 0, 0), "right": (1, 0, 0), "top": (0, 1, 0), "bottom": (0, -1, 0)}


def affine(name, P, view, uniform=True):
    u, v = proj(name, P)
    bx0, by0, bx1, by1 = view["bbox"]
    su = (bx1 - bx0) / max(1e-6, u.max() - u.min()); sv = (by1 - by0) / max(1e-6, v.max() - v.min())
    s = (su + sv) / 2 if uniform else None
    if uniform:
        cu = (u.max() + u.min()) / 2; cv = (v.max() + v.min()) / 2
        return dict(su=s, sv=s, ou=(bx0 + bx1) / 2 - s * cu, ov=(by0 + by1) / 2 - s * cv)
    return dict(su=su, sv=sv, ou=bx0 - su * u.min(), ov=by0 - sv * v.min())


def to_img(name, P, A):
    u, v = proj(name, P)
    return A["su"] * u + A["ou"], A["sv"] * v + A["ov"]


def silhouette(name, P, A, shape, r=1):
    u, v = to_img(name, P, A)
    m = np.zeros(shape, bool)
    ui = np.clip(np.round(u).astype(int), 0, shape[1] - 1); vi = np.clip(np.round(v).astype(int), 0, shape[0] - 1)
    m[vi, ui] = True
    return ndimage.binary_fill_holes(ndimage.binary_closing(ndimage.binary_dilation(m, iterations=r), iterations=2))


def iou(a, b):
    return (a & b).sum() / max(1, (a | b).sum())


def rot24():
    Rs = []
    for perm in [(0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)]:
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    R = np.zeros((3, 3)); R[0, perm[0]] = sx; R[1, perm[1]] = sy; R[2, perm[2]] = sz
                    if np.linalg.det(R) > 0: Rs.append(R)
    return Rs


def score(P, V, names, r=1):
    out = {}
    for n in names:
        if n not in V: continue
        A = affine(n, P, V[n])
        out[n] = iou(silhouette(n, P, A, V[n]["mask"].shape, r), V[n]["mask"])
    return out


def fit_orientation(P, V, names=("front", "left", "back", "right"), fine=True):
    best = None
    for R in rot24():
        Q = P @ R.T
        s = score(Q, V, names)
        t = np.mean(list(s.values()))
        if best is None or t > best[0]: best = (t, R, s)
    t, R, s = best
    if fine:
        for ax in (1, 0, 2):
            for d in (-12, -8, -4, 4, 8, 12):
                a = np.radians(d); c, sn = np.cos(a), np.sin(a)
                Ra = {0: np.array([[1, 0, 0], [0, c, -sn], [0, sn, c]]), 1: np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]]),
                      2: np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]])}[ax]
                R2 = Ra @ R
                s2 = score(P @ R2.T, V, names); t2 = np.mean(list(s2.values()))
                if t2 > t: t, R, s = t2, R2, s2
    return R, t, s
