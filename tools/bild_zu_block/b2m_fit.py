#!/usr/bin/env python3
"""Bild-zu-Block, Schritt 2b: KI-Netz auf den Bogen ausrichten und in Modellpixel bringen.

Aufruf: b2m_fit.py <netz.obj|glb> <bogen.png> <aus.glb> [--px 9] [--sym] [--views front,left,back,right]

- Beste Achsdrehung (24 + Feindrehung) nach Umriss-IoU in den Ansichten (b2m_ref.fit_orientation).
- Massstab: Höhe im Bild / px (Bildpixel je Modellpixel) = Höhe in Modellpixeln.
- Lage: Boden y 0, Mitte x 0, Schnauze (kleinstes z) bei z 0 wie die Teile-Modelle.
- --sym: Netz an x = 0 spiegeln und vereinigen. KI-Netze aus EINER Ansicht raten die abgewandte Seite schlecht
  (zweiter Flügel fehlt); Tiere sind fast immer symmetrisch, also nimmt man die bessere Hälfte doppelt.
"""
import argparse, os, sys
import numpy as np
import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2m_ref as R

ap = argparse.ArgumentParser()
ap.add_argument("mesh"); ap.add_argument("sheet"); ap.add_argument("out")
ap.add_argument("--px", type=float, default=9.0, help="Bildpixel je Modellpixel")
ap.add_argument("--sym", action="store_true")
ap.add_argument("--seite", choices=["auto", "plus", "minus"], default="auto", help="welche Hälfte bei --sym behalten")
ap.add_argument("--views", default="front,left,back,right")
a = ap.parse_args()

sc = trimesh.load(a.mesh)
mesh = sc.to_geometry() if isinstance(sc, trimesh.Scene) else sc
V = R.views(a.sheet)
P = mesh.sample(6000)
P = P - P.mean(0)
Rm, t, s = R.fit_orientation(P, V, names=tuple(a.views.split(",")))
print("Ausrichtung IoU", round(t, 3), {k: round(v, 3) for k, v in s.items()})
mesh.apply_translation(-mesh.vertices.mean(0))
T4 = np.eye(4); T4[:3, :3] = Rm; mesh.apply_transform(T4)

hmask = V["left"]["bbox"][3] - V["left"]["bbox"][1]
scale = (hmask / a.px) / (mesh.bounds[1, 1] - mesh.bounds[0, 1])
mesh.apply_scale(scale)
b = mesh.bounds
mesh.apply_translation([-(b[0, 0] + b[1, 0]) / 2, -b[0, 1], -b[0, 2]])

if a.sym:
    v = mesh.vertices
    side = a.seite
    if side == "auto":   # Hälfte mit mehr Oberfläche (dort hat die KI mehr gesehen)
        fa = mesh.area_faces; cx = mesh.triangles_center[:, 0]
        side = "plus" if fa[cx > 0].sum() >= fa[cx < 0].sum() else "minus"
    keep = mesh.triangles_center[:, 0] > 0 if side == "plus" else mesh.triangles_center[:, 0] < 0
    half = mesh.submesh([np.nonzero(keep)[0]], append=True)
    mir = half.copy(); M = np.eye(4); M[0, 0] = -1; mir.apply_transform(M); mir.invert()
    mesh = trimesh.util.concatenate([half, mir])
    print("gespiegelt, behalten:", side)
print("Grösse px", np.round(mesh.bounds[1] - mesh.bounds[0], 1))
mesh.export(a.out)
