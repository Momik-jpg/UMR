#!/usr/bin/env python3
"""Bild-zu-Block, Schritt 3: texturiertes 3D-Netz -> Minecraft-Würfelmodell (GeckoLib/Blockbench geo.json).

Aufruf: b2m_vox.py <netz.glb|obj> <ausgabe-ordner> [--pitch 1] [--farben 24] [--knochen teile.json]

- Das Netz muss schon ausgerichtet sein (b2m_fit.py): Einheit = 1 Modellpixel, y oben, Kopf nach -z, Boden y 0.
- Voxel 1 px, Inneres gefüllt, jede sichtbare Voxelfläche bekommt die Farbe des nächsten Netzpunkts (UV -> Textur).
- Farben optional auf eine Palette reduziert (k-means), damit es nach Pixel-Art aussieht statt nach Foto.
- Würfel: gierig zusammengefasst (nur Belegung), Textur 1 Texel = 1 px je Fläche -> exakt die Voxelfarben.
- Ausgabe: voxel.geo.json, voxel.png, intern.json (für render.py / blockforge import).
"""
import argparse, json, math, os
import numpy as np
import trimesh
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("mesh"); ap.add_argument("out")
ap.add_argument("--pitch", type=float, default=1.0)
ap.add_argument("--farben", type=int, default=0, help="Palette auf N Farben (0 = aus)")
ap.add_argument("--name", default="b2m")
ap.add_argument("--carve", help="Bogen: Voxel ausserhalb der Umrisse (Ansichten aus --carve-views) wegschnitzen")
ap.add_argument("--kalib", help="Kalibrierung je Ansicht (wie b2m_paint)")
ap.add_argument("--carve-views", default="front,left,back")
ap.add_argument("--tol", type=int, default=6, help="Toleranz in Bildpixeln (Maske wird so weit vergrössert)")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

sc = trimesh.load(a.mesh)
mesh = sc.to_geometry() if isinstance(sc, trimesh.Scene) else sc

# --- Voxel ---------------------------------------------------------------------------------------
vg = mesh.voxelized(pitch=a.pitch)
try:
    vf = vg.fill()
except Exception:
    vf = vg
occ = vf.matrix.copy()
T = vf.transform                    # Index -> Welt (Mitte der Zelle)
origin = T[:3, 3] - a.pitch / 2     # Ecke der Zelle (0,0,0)
nx, ny, nz = occ.shape
print("Voxel", occ.shape, int(occ.sum()))
if a.carve:   # Visual Hull: KI-Netz an den echten Umrissen beschneiden
    import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import b2m_ref as R
    from scipy import ndimage as _nd
    Vw = R.views(a.carve); kal = json.load(open(a.kalib)) if a.kalib else {}
    ii = np.argwhere(occ); C = T[:3, 3] + ii * a.pitch
    keep = np.ones(len(ii), bool)
    for n in a.carve_views.split(","):
        v = Vw[n]; X0, Y0 = v["off"]
        A = dict(su=kal[n]["su"], sv=kal[n]["su"], ou=kal[n]["ou"] - X0, ov=kal[n]["ov"] - Y0) if n in kal else R.affine(n, C, v)
        u, w = R.to_img(n, C, A)
        mk = _nd.binary_dilation(v["mask"], iterations=a.tol)
        ui = np.round(u).astype(int); wi = np.round(w).astype(int)
        inb = (ui >= 0) & (ui < mk.shape[1]) & (wi >= 0) & (wi < mk.shape[0])
        k = np.zeros(len(ii), bool); k[inb] = mk[wi[inb], ui[inb]]
        print(f"  schnitzen {n}: weg {int((keep & ~k).sum())}")
        keep &= k
    occ[tuple(ii[~keep].T)] = False
    print("nach Schnitzen", int(occ.sum()))

# --- Farben der Oberflächen-Voxel aus dem Netz ------------------------------------------------------
pad = np.pad(occ, 1)
surf = occ & ~(pad[2:, 1:-1, 1:-1] & pad[:-2, 1:-1, 1:-1] & pad[1:-1, 2:, 1:-1] & pad[1:-1, :-2, 1:-1]
               & pad[1:-1, 1:-1, 2:] & pad[1:-1, 1:-1, :-2])
idx = np.argwhere(surf)
centers = origin + (idx + 0.5) * a.pitch


def sample_colors(mesh, pts):
    cp, dist, tri = trimesh.proximity.closest_point(mesh, pts)
    vis = mesh.visual
    if isinstance(vis, trimesh.visual.TextureVisuals) and vis.uv is not None and vis.material is not None:
        img = getattr(vis.material, "baseColorTexture", None) or getattr(vis.material, "image", None)
        if img is not None:
            img = np.asarray(img.convert("RGB"))
            bc = trimesh.triangles.points_to_barycentric(mesh.triangles[tri], cp)
            uv = (vis.uv[mesh.faces[tri]] * bc[:, :, None]).sum(1)
            H, W = img.shape[:2]
            u = np.clip((uv[:, 0] % 1.0) * (W - 1), 0, W - 1).astype(int)
            v = np.clip((1 - uv[:, 1] % 1.0) * (H - 1), 0, H - 1).astype(int)
            col = img[v, u].astype(np.float32)
            f = getattr(vis.material, "baseColorFactor", None)
            if f is not None: col *= np.array(f[:3], np.float32) / (255.0 if np.max(f) > 1 else 1.0)
            return col
    vis2 = mesh.visual if hasattr(mesh.visual, "vertex_colors") else mesh.visual.to_color()
    vc = vis2.vertex_colors[:, :3].astype(np.float32)
    return vc[mesh.faces[tri]].mean(1)


cols = sample_colors(mesh, centers)
if a.farben:
    from scipy.cluster.vq import kmeans2
    lab = cols / 255.0
    cent, lbl = kmeans2(lab, a.farben, minit="++", seed=1, iter=30)
    cols = np.clip(cent[lbl] * 255, 0, 255)
COL = np.zeros(occ.shape + (3,), np.float32)
COL[tuple(idx.T)] = cols
HAS = np.zeros(occ.shape, bool); HAS[tuple(idx.T)] = True

# --- gierige Würfel (nur Belegung) ------------------------------------------------------------------
def greedy(occ):
    left = occ.copy(); boxes = []
    for x in range(nx):
        for y in range(ny):
            for z in range(nz):
                if not left[x, y, z]: continue
                z1 = z
                while z1 + 1 < nz and left[x, y, z1 + 1]: z1 += 1
                y1 = y
                while y1 + 1 < ny and left[x, y1 + 1, z:z1 + 1].all(): y1 += 1
                x1 = x
                while x1 + 1 < nx and left[x1 + 1, y:y1 + 1, z:z1 + 1].all(): x1 += 1
                left[x:x1 + 1, y:y1 + 1, z:z1 + 1] = False
                boxes.append((x, y, z, x1 + 1, y1 + 1, z1 + 1))
    return boxes


boxes = greedy(occ)
print("Würfel", len(boxes))

# Fläche -> Voxel: (achse, seite); Texel (i, j) wie CORN in drache_teile.py (tl, tr, bl)
CORN = {"north": ((1, 1, 0), (0, 1, 0), (1, 0, 0)), "south": ((0, 1, 1), (1, 1, 1), (0, 0, 1)),
        "east": ((1, 1, 1), (1, 1, 0), (1, 0, 1)), "west": ((0, 1, 0), (0, 1, 1), (0, 0, 0)),
        "up": ((0, 1, 0), (1, 1, 0), (0, 1, 1)), "down": ((0, 0, 1), (1, 0, 1), (0, 0, 0))}
NORM = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}

from scipy import ndimage
# Farbe für jedes Voxel: nächstes Oberflächen-Voxel (für Flächen, die an innere Voxel grenzen)
_, near = ndimage.distance_transform_edt(~HAS, return_indices=True)
COLF = COL[near[0], near[1], near[2]]

tiles = []
for bi, (x0, y0, z0, x1, y1, z1) in enumerate(boxes):
    lo = np.array([x0, y0, z0]); hi = np.array([x1, y1, z1]); sz = hi - lo
    for f, (tl, tr, bl) in CORN.items():
        n = np.array(NORM[f])
        P = [lo + np.array(q) * sz for q in (tl, tr, bl)]
        w = int(round(np.linalg.norm(P[1] - P[0]))); h = int(round(np.linalg.norm(P[2] - P[0])))
        if w == 0 or h == 0: continue
        # Fläche ganz verdeckt? (Nachbarvoxel überall belegt) -> trotzdem 1 Kachel nötig, aber billig
        img = np.zeros((h, w, 3), np.uint8)
        ex = (P[1] - P[0]) / w; ey = (P[2] - P[0]) / h
        for j in range(h):
            for i in range(w):
                p = P[0] + (i + 0.5) * ex + (j + 0.5) * ey - n * 0.5      # Mitte des Voxels hinter dem Texel
                vi = np.clip(np.floor(p).astype(int), 0, np.array(occ.shape) - 1)
                img[j, i] = COLF[tuple(vi)]
        tiles.append((bi, f, w, h, img))

# --- Atlas ------------------------------------------------------------------------------------------
TEXW = 256
while True:
    order = sorted(range(len(tiles)), key=lambda k: (-tiles[k][3], -tiles[k][2]))
    xc = yc = rh = 0; pos = {}
    for k in order:
        _, _, w, h, _ = tiles[k]
        if xc + w > TEXW: xc = 0; yc += rh; rh = 0
        pos[k] = (xc, yc); xc += w; rh = max(rh, h)
    if yc + rh <= TEXW * 2: break
    TEXW *= 2
TEXH = 1 << math.ceil(math.log2(max(16, yc + rh)))
tex = np.zeros((TEXH, TEXW, 4), np.uint8)
uvs = [dict() for _ in boxes]
for k, (bi, f, w, h, img) in enumerate(tiles):
    u, v = pos[k]; tex[v:v + h, u:u + w, :3] = img; tex[v:v + h, u:u + w, 3] = 255
    uvs[bi][f] = {"uv": [u, v], "uv_size": [w, h]}
Image.fromarray(tex).save(os.path.join(a.out, "voxel.png"))

# --- Ausgabe (Welt-Koordinaten in px) ---------------------------------------------------------------
cubes = []
for bi, (x0, y0, z0, x1, y1, z1) in enumerate(boxes):
    frm = (origin + np.array([x0, y0, z0]) * a.pitch).round(3).tolist()
    size = (np.array([x1 - x0, y1 - y0, z1 - z0]) * a.pitch).round(3).tolist()
    cubes.append({"bone": "body", "from": frm, "size": size, "rot": None, "pivot": None, "uv": uvs[bi]})
bones = [{"name": "root", "parent": None, "pivot": [0, 0, 0], "rotation": None},
         {"name": "body", "parent": "root", "pivot": [0, 0, 0], "rotation": None}]
json.dump({"tex": TEXW, "texh": TEXH, "bones": bones, "cubes": cubes}, open(os.path.join(a.out, "intern.json"), "w"))
gb = []
for bn in bones:
    g = {"name": bn["name"], "pivot": [-bn["pivot"][0], bn["pivot"][1], bn["pivot"][2]], "cubes": []}
    if bn["parent"]: g["parent"] = bn["parent"]
    for c in cubes:
        if c["bone"] == bn["name"]:
            g["cubes"].append({"origin": [round(-(c["from"][0] + c["size"][0]), 4), c["from"][1], c["from"][2]],
                               "size": c["size"], "uv": c["uv"]})
    gb.append(g)
geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.{a.name}",
       "texture_width": TEXW, "texture_height": TEXH, "visible_bounds_width": 6, "visible_bounds_height": 5,
       "visible_bounds_offset": [0, 2, 0]}, "bones": gb}]}
json.dump(geo, open(os.path.join(a.out, "voxel.geo.json"), "w"))
print("fertig", len(cubes), "Würfel, Textur", TEXW, "x", TEXH)
