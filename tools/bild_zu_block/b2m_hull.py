#!/usr/bin/env python3
"""Bild-zu-Block 1:1: Modell direkt aus dem 6-Ansichten-Bogen schnitzen und mit den Bildfarben bemalen.

Aufruf: b2m_hull.py <bogen.png> <ausgabe-ordner> --kalib k.json [--pitch 0.5] [--fluegel f.json]

1. Umriss je Ansicht (vorne, hinten, links, rechts) aus dem Bogen; Kalibrierung su/ou/ov je Ansicht
   (u = su * proj_u + ou, v = su * proj_v + ov, Achsen wie b2m_ref.proj).
2. Voxel (Kante = pitch Modellpixel) bleiben, wenn sie in ALLEN vier Umrissen liegen (Visual Hull).
3. Flügel (--fluegel): dünne Fläche x = f(y, z) (aus 3D-Punkten ausgeglichen), belegt genau dort, wo die
   Seitenansicht Flügel zeigt -> von der Seite 1:1; der Hull-Klotz im Flügelbereich fällt weg.
4. Jede sichtbare Voxelfläche bekommt die Bildfarbe der Ansicht, die sie zuerst sieht (Tiefentest);
   ±y-Flächen nehmen die Seitenansicht.
5. Würfel gierig zusammengefasst, je Voxelfläche 1 Texel -> geo.json, png, intern.json (für render.py/blockforge).
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2m_ref as R

ap = argparse.ArgumentParser()
ap.add_argument("sheet"); ap.add_argument("out")
ap.add_argument("--kalib", required=True)
ap.add_argument("--pitch", type=float, default=0.5)
ap.add_argument("--fluegel", help="JSON: {punkte: [[x,y,z],...], zone: {zmin, ymin, xmin}}")
ap.add_argument("--box", default="-26,26,0,50,-4,66", help="x0,x1,y0,y1,z0,z1 in Modellpx")
ap.add_argument("--vorlage", help="intern.json eines Teile-Modells: Hull nur innerhalb dieses Volumens (+ --dil)")
ap.add_argument("--nur-horn", action="store_true", help="Vorlage nur gegen Zacken-Bretter (orange im Seitenbild), sonst reiner Hull")
ap.add_argument("--dil", type=float, default=2.0, help="Vorlage um so viele Modellpx aufblasen")
ap.add_argument("--seitenzone", type=float, help="ab diesem z (Schwanzspitze, Zange) zählen nur die Seitenansichten: "
                "vorne/hinten zeigen dort oft etwas anderes (Zange seitlich statt senkrecht offen)")
ap.add_argument("--rund", type=float, default=2.5, help="Superellipsen-Exponent je Schicht (0 = eckig lassen)")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

IM = np.asarray(Image.open(a.sheet).convert("RGB")).astype(np.float32)
H, W = IM.shape[:2]
V = R.views(a.sheet)
K = json.load(open(a.kalib))
VIEWS = [v for v in ("front", "back", "left", "right") if v in K]
MASK = {}
for v in VIEWS:
    m = np.zeros((H, W), bool); ox, oy = V[v]["off"]; mm = V[v]["mask"]
    m[oy:oy + mm.shape[0], ox:ox + mm.shape[1]] = mm
    MASK[v] = m


# Farbe nur aus dem Umriss: jeder Bildpunkt ausserhalb nimmt den nächsten Punkt innerhalb (kein Hintergrund-Weiss an Kanten)
NEAR = {}
for v in VIEWS:
    m = ndimage.binary_erosion(MASK[v], iterations=2)
    _, (iy_, ix_) = ndimage.distance_transform_edt(~m, return_indices=True)
    NEAR[v] = (iy_, ix_)


def uv(v, P):
    pu, pv = R.proj(v, P)
    k = K[v]
    return k["su"] * pu + k["ou"], k["su"] * pv + k["ov"]


def inmask(v, P):
    u, w = uv(v, P)
    ui = np.clip(np.round(u).astype(int), 0, W - 1); vi = np.clip(np.round(w).astype(int), 0, H - 1)
    ok = (u >= 0) & (u < W) & (w >= 0) & (w < H)
    return ok & MASK[v][vi, ui]


p = a.pitch
x0, x1, y0, y1, z0, z1 = [float(t) for t in a.box.split(",")]
nx, ny, nz = int((x1 - x0) / p), int((y1 - y0) / p), int((z1 - z0) / p)
gx = x0 + (np.arange(nx) + 0.5) * p; gy = y0 + (np.arange(ny) + 0.5) * p; gz = z0 + (np.arange(nz) + 0.5) * p
X, Y, Z = np.meshgrid(gx, gy, gz, indexing="ij")
P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
occ = np.ones(len(P), bool)
SZ = np.zeros(len(P), bool) if a.seitenzone is None else (P[:, 2] >= a.seitenzone)
for v in VIEWS:
    if v in ("front", "back"):
        occ &= inmask(v, P) | SZ
    else:
        occ &= inmask(v, P)
occ = occ.reshape(nx, ny, nz)
print("Hull", int(occ.sum()), "Voxel", file=sys.stderr)

# Vorlage: 4 Ansichten allein lassen Platten stehen (z. B. Schwanzzacken x Rumpfbreite). Die Teile-Vorlage
# (aufgeblasen) sagt, wo in der Tiefe überhaupt Körper sein kann; Umriss und Farbe kommen weiter aus dem Bild.
if a.vorlage:
    from b2m_paint import cube_xf
    vm = json.load(open(a.vorlage)); BD = {b["name"]: b for b in vm["bones"]}
    tmpl = np.zeros(len(P), bool); thorn = np.zeros(len(P), bool)
    for c in vm["cubes"]:
        if c.get("mat") == "haut": continue
        M, T = cube_xf(c, BD)
        lo = np.array(c["from"], float); hi = lo + np.array(c["size"], float)
        L = (P - T) @ M          # lokal = M^T (P - T)
        if c.get("mat") in ("horn", "glut", "kralle", "zahn"):
            dd = np.array([0.4, 1.2, 1.2])          # dünne Teile (Zacken, Geweih): seitlich knapp, sonst Bretter
        else:
            dd = np.array([a.dil * 0.5, a.dil * 0.35, a.dil])   # seitlich/oben wenig: sonst werden Rückenzacken zu Querbrettern
        inside = np.all((L >= lo - dd) & (L <= hi + dd), axis=1)
        tmpl |= inside
        if c.get("mat") in ("horn", "glut"): thorn |= inside
    # Orange im Seitenbild (Zacken, Geweih, Zange) gibt es nur, wo die Vorlage Horn/Glut hat
    org = np.zeros(len(P), bool)
    for v in ("left", "right"):
        u, w = uv(v, P)
        ui = np.clip(np.round(u).astype(int), 0, W - 1); wi = np.clip(np.round(w).astype(int), 0, H - 1)
        c3 = IM[wi, ui]
        org |= (c3[:, 0] > 170) & (c3[:, 1] > 50) & (c3[:, 1] < 200) & (c3[:, 2] < 90) & (c3[:, 0] - c3[:, 2] > 120)
    if a.nur_horn:
        tmpl = ~org | thorn
    else:
        tmpl &= ~org | thorn
    occ &= tmpl.reshape(occ.shape)
    print("mit Vorlage", int(occ.sum()), "Voxel", file=sys.stderr)

# Runden: je waagrechter Schicht (y) jede Teilfläche auf eine Superellipse in ihrem Rechteck beschneiden.
# Die Ränder in Vorder- und Seitenansicht bleiben (die Ellipse berührt die Rechteckkanten), schräg wird es rund.
if a.rund > 0:
    for j in range(ny):
        sl = occ[:, j, :]
        if not sl.any(): continue
        lab2, n2 = ndimage.label(sl)
        for L, sli in enumerate(ndimage.find_objects(lab2), 1):
            ci, ck = sli
            if ci.stop - ci.start < 4 or ck.stop - ck.start < 4: continue
            sub = lab2[sli] == L
            ii = (np.arange(ci.start, ci.stop) + 0.5 - (ci.start + ci.stop) / 2) / ((ci.stop - ci.start) / 2)
            kk = (np.arange(ck.start, ck.stop) + 0.5 - (ck.start + ck.stop) / 2) / ((ck.stop - ck.start) / 2)
            E = np.abs(ii)[:, None] ** a.rund + np.abs(kk)[None, :] ** a.rund <= 1.0 + 1e-6
            sl[sli][sub & ~E] = False
        occ[:, j, :] = sl
    print("gerundet", int(occ.sum()), "Voxel", file=sys.stderr)

WING = np.zeros_like(occ)
if a.fluegel:
    F = json.load(open(a.fluegel))
    Q = np.array(F["punkte"], float)                      # rechte Seite (x > 0)
    zone = F["zone"]
    A_ = np.stack([np.ones(len(Q)), Q[:, 1], Q[:, 2], Q[:, 1] * Q[:, 2], Q[:, 2] ** 2], 1)
    coef = np.linalg.lstsq(A_, Q[:, 0], rcond=None)[0]
    xf = lambda yy, zz: coef[0] + coef[1] * yy + coef[2] * zz + coef[3] * yy * zz + coef[4] * zz * zz
    inzone = np.zeros_like(occ)
    for zn in [zone] + F.get("zonen", []):          # weitere Rechteck-Zonen, z. B. Flügelunterkante neben der Schulter
        inzone |= (np.abs(X) >= zn["xmin"]) & (Y >= zn["ymin"]) & (Y <= zn.get("ymax", 1e9)) & (Z >= zn.get("zmin", -1e9))
    occ &= ~inzone                                         # Hull-Klotz im Flügelbereich weg
    for s, sv in ((1, "right"), (-1, "left")):
        # Seitenansicht des Flügels: Punkte (y,z) im Seiten-Umriss, Flügelzone
        YY, ZZ = np.meshgrid(gy, gz, indexing="ij")
        xs = s * xf(YY, ZZ)
        Pw = np.stack([xs.ravel(), YY.ravel(), ZZ.ravel()], 1)
        ok = inmask(sv, Pw) & (np.abs(xs.ravel()) >= zone["xmin"]) & (YY.ravel() >= zone.get("yflug", zone["ymin"])) & (YY.ravel() <= zone.get("ymax", 1e9)) \
            & (ZZ.ravel() >= zone.get("zflug", zone["zmin"]))
        ix = np.clip(((Pw[:, 0] - x0) / p).astype(int), 0, nx - 1)
        iy = np.clip(((Pw[:, 1] - y0) / p).astype(int), 0, ny - 1)
        iz = np.clip(((Pw[:, 2] - z0) / p).astype(int), 0, nz - 1)
        WING[ix[ok], iy[ok], iz[ok]] = True
    # Lücken in der Treppe schliessen: Nachbar in x mit auffüllen, wenn die Fläche um mehr als 1 Voxel springt
    WING |= ndimage.binary_closing(WING, structure=np.ones((3, 1, 1)), iterations=1) & ~occ
    occ |= WING
    print("Flügel", int(WING.sum()), "Voxel, Ebene x = f(y,z):", np.round(coef, 3), file=sys.stderr)

# kleine Inseln weg
lab, n = ndimage.label(occ)
if n > 1:
    sz = ndimage.sum(occ, lab, range(1, n + 1))
    keep = np.isin(lab, 1 + np.nonzero(sz >= 40)[0])
    occ &= keep

# ------------------------------------------------------------------ Farben je sichtbarer Voxelfläche
# Flächen: (Achse, Vorzeichen) -> Ansicht. Tiefentest: erste belegte Zelle entlang der Blickrichtung.
FACES = {"west": (0, -1), "east": (0, 1), "down": (1, -1), "up": (1, 1), "north": (2, -1), "south": (2, 1)}
VIEW_OF = {"east": "right", "west": "left", "north": "front", "south": "back"}
# Sichtbarkeit je Ansicht: vordersten Voxel je Strahl bestimmen
first = {}
first["front"] = np.argmax(occ, axis=2)                               # kleinstes z
first["back"] = nz - 1 - np.argmax(occ[:, :, ::-1], axis=2)
first["left"] = np.argmax(occ, axis=0)                                # kleinstes x
first["right"] = nx - 1 - np.argmax(occ[::-1], axis=0)


def sample(v, Pt):
    u, w = uv(v, Pt)
    u = np.clip(u, 0, W - 1.001); w = np.clip(w, 0, H - 1.001)
    # Mittel über die Voxel-Fläche (p * su Bildpx): 3x3 Stichproben
    r = p * K[v]["su"] * 0.33
    acc = np.zeros((len(u), 3))
    for du in (-r, 0, r):
        for dw in (-r, 0, r):
            uu = np.clip(np.round(u + du).astype(int), 0, W - 1); ww = np.clip(np.round(w + dw).astype(int), 0, H - 1)
            ny_, nx_ = NEAR[v][0][ww, uu], NEAR[v][1][ww, uu]
            acc += IM[ny_, nx_]
    return acc / 9


def face_color(f, I, J, Kk):
    """Farben für Voxelflächen f an Zellen (I,J,K)."""
    Pc = np.stack([gx[I], gy[J], gz[Kk]], 1)
    ax, sg = FACES[f]
    Pc = Pc.copy(); Pc[:, ax] += sg * p * 0.5
    if f in VIEW_OF:
        v = VIEW_OF[f]
        col = sample(v, Pc)
        if v == "front": vis = first["front"][I, J] == Kk
        elif v == "back": vis = first["back"][I, J] == Kk
        elif v == "left": vis = first["left"][J, Kk] == I
        else: vis = first["right"][J, Kk] == I
        # verdeckte Flächen: Farbe der Seitenansicht derselben Körperseite
        if (~vis).any():
            sv = np.where(gx[I] >= 0, 1, 0)
            Pn = Pc[~vis]
            alt = np.where((gx[I][~vis] >= 0)[:, None], sample("right", Pn), sample("left", Pn)) if f in ("north", "south") \
                else np.where((Kk[~vis] < nz / 2)[:, None], sample("front", Pn), sample("back", Pn))
            col[~vis] = alt
        return col
    # oben/unten: Seitenansicht der eigenen Körperseite (sieht die Kante), bei |x| klein beide mitteln
    cr, cl = sample("right", Pc), sample("left", Pc)
    w_r = np.clip(0.5 + gx[I] / 4, 0, 1)[:, None]
    return cr * w_r + cl * (1 - w_r)


# ------------------------------------------------------------------ Würfel gierig zusammenfassen (z, dann y, dann x)
cubes = []
todo = occ.copy()
for i in range(nx):
    for j in range(ny):
        k = 0
        while k < nz:
            if not todo[i, j, k]:
                k += 1; continue
            k2 = k
            while k2 + 1 < nz and todo[i, j, k2 + 1]: k2 += 1
            j2 = j
            while j2 + 1 < ny and todo[i, j2 + 1, k:k2 + 1].all(): j2 += 1
            i2 = i
            while i2 + 1 < nx and todo[i2 + 1, j:j2 + 1, k:k2 + 1].all(): i2 += 1
            todo[i:i2 + 1, j:j2 + 1, k:k2 + 1] = False
            cubes.append((i, j, k, i2 + 1, j2 + 1, k2 + 1))
            k = k2 + 1
print("Würfel", len(cubes), file=sys.stderr)

# Flächen-Kacheln: je Würfelfläche w x h Texel, nur Texel, deren Nachbarzelle leer ist, sind sichtbar
CORN = {"north": ((1, 1, 0), (0, 1, 0), (1, 0, 0)), "south": ((0, 1, 1), (1, 1, 1), (0, 0, 1)),
        "east": ((1, 1, 1), (1, 1, 0), (1, 0, 1)), "west": ((0, 1, 0), (0, 1, 1), (0, 0, 0)),
        "up": ((0, 1, 0), (1, 1, 0), (0, 1, 1)), "down": ((0, 0, 1), (1, 0, 1), (0, 0, 0))}
tiles = []
for ci, (i0, j0, k0, i1, j1, k1) in enumerate(cubes):
    lo = np.array([i0, j0, k0]); hi = np.array([i1, j1, k1])
    for f, (tl, tr, bl) in CORN.items():
        A = np.where(np.array(tl), hi, lo); B = np.where(np.array(tr), hi, lo); C = np.where(np.array(bl), hi, lo)
        du = B - A; dv = C - A
        w = int(np.abs(du).sum()); h = int(np.abs(dv).sum())
        ax, sg = FACES[f]
        # Zellindizes je Texel
        ii, jj = np.meshgrid(np.arange(w), np.arange(h))
        su = np.sign(du); sv = np.sign(dv)
        cell = A[None, None, :] + su[None, None, :] * (ii[..., None] + 0.5) + sv[None, None, :] * (jj[..., None] + 0.5)
        cell = np.floor(cell).astype(int)
        cell[..., ax] = (hi[ax] - 1) if sg > 0 else lo[ax]
        nb = cell.copy(); nb[..., ax] += sg
        inside = (nb[..., ax] >= 0) & (nb[..., ax] < occ.shape[ax])
        nbc = np.clip(nb, 0, np.array(occ.shape) - 1)
        visible = ~(inside & occ[nbc[..., 0], nbc[..., 1], nbc[..., 2]])
        img = np.zeros((h, w, 4), np.uint8)
        if visible.any():
            I, J, Kk = cell[visible].T
            img[visible, :3] = np.clip(face_color(f, I, J, Kk), 0, 255)
            img[visible, 3] = 255
            # verdeckte Texel: Farbe des Nachbarn (gegen dunkle Kanten beim Filtern)
        img[~visible, :3] = img[visible, :3].mean(0) if visible.any() else 128
        img[~visible, 3] = 255
        tiles.append((ci, f, w, h, img, bool(visible.any())))

# Atlas (nur Flächen mit sichtbaren Texeln bekommen eigenen Platz; der Rest teilt sich ein 1x1-Feld)
TEXW = 1024
order = sorted([k for k, t in enumerate(tiles) if t[5]], key=lambda k: (-tiles[k][3], -tiles[k][2]))
xc = yc = rh = 0; pos = {}
for k in order:
    w, h = tiles[k][2], tiles[k][3]
    if xc + w > TEXW: xc = 0; yc += rh; rh = 0
    pos[k] = (xc, yc); xc += w; rh = max(rh, h)
dummy = (0, yc + rh); TEXH = 1 << math.ceil(math.log2(yc + rh + 2))
tex = np.zeros((TEXH, TEXW, 4), np.uint8); tex[dummy[1], 0] = (60, 60, 60, 255)
uvs = [dict() for _ in cubes]
for k, (ci, f, w, h, img, vis) in enumerate(tiles):
    if vis:
        u0, v0 = pos[k]; tex[v0:v0 + h, u0:u0 + w] = img
        uvs[ci][f] = {"uv": [u0, v0], "uv_size": [w, h]}
    else:
        uvs[ci][f] = {"uv": [0, dummy[1]], "uv_size": [1, 1]}
Image.fromarray(tex).save(os.path.join(a.out, "voxel_drache.png"))
Image.fromarray(np.zeros((TEXH, TEXW), np.uint8)).save(os.path.join(a.out, "glowmask.png"))

# Ausgabe (Modellpx); geo: origin x gespiegelt wie drache_ref3.py
out_c = []
for ci, (i0, j0, k0, i1, j1, k1) in enumerate(cubes):
    frm = [x0 + i0 * p, y0 + j0 * p, z0 + k0 * p]; sz = [(i1 - i0) * p, (j1 - j0) * p, (k1 - k0) * p]
    out_c.append({"bone": "root", "from": frm, "size": sz, "rot": None, "pivot": None, "uv": uvs[ci], "mat": "bild"})
bones = [{"name": "root", "parent": None, "pivot": [0, 0, 0], "rotation": None}]
json.dump({"tex": TEXW, "texh": TEXH, "bones": bones, "cubes": out_c}, open(os.path.join(a.out, "intern.json"), "w"))
geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.b2m_hull",
       "texture_width": TEXW, "texture_height": TEXH, "visible_bounds_width": 6, "visible_bounds_height": 5,
       "visible_bounds_offset": [0, 2, 0]},
       "bones": [{"name": "root", "pivot": [0, 0, 0], "cubes": [
           {"origin": [round(-(c["from"][0] + c["size"][0]), 4), c["from"][1], c["from"][2]], "size": c["size"], "uv": c["uv"]}
           for c in out_c]}]}]}
json.dump(geo, open(os.path.join(a.out, "voxel_drache.geo.json"), "w"))
print("fertig", len(out_c), "Würfel, Textur", TEXW, "x", TEXH)
