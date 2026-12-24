#!/usr/bin/env python3
"""Glutwildnis-Drache aus bewusst gestalteten Einzelteilen (wie Excalibur/Sensen).

Masse aus dem geschnitzten Modell (runde 4-7): Länge ~62 px, Höhe ~40 px, Rumpf ±9 px.
Bild = Designreferenz: Teal-Schuppen, cremefarbene Bauchplatten, Hirschgeweih, orange Flughaut
mit grünen Fingerknochen und Zackenkante, orange Rückenzacken, glühende Schwanzzange.

Koordinaten (Modellpixel, 1 px = 1/16 Block): y oben, Kopf nach -z, rechte Drachenseite = +x.
Ausgabe <ordner>/: intern.json (für blender_drache.py), voxel_drache.geo.json (GeckoLib/Blockbench,
für blockforge import), voxel_drache.png (Textur 1 Texel = 1 px), glowmask.png.

Alle Würfel haben ganzzahlige Masse, damit jede Fläche auf demselben 1-px-Raster liegt.
Texturen werden von Hand-Regeln je Material gemalt (Schuppen, Bauchplatten, Horn, Haut, Kralle, Auge).
"""
import json, math, os, sys
import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/teile"
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ Palette (aus dem Referenzbild gemessen)
C = lambda *v: np.array(v, np.float32)
TEAL = [C(8, 40, 42), C(4, 62, 66), C(10, 88, 88), C(6, 112, 116), C(20, 150, 155), C(48, 185, 188)]      # Referenz 3
CREME = [C(190, 165, 122), C(222, 196, 156), C(245, 222, 188), C(252, 236, 208), C(255, 248, 225)]
HORN = [C(140, 48, 6), C(200, 72, 6), C(240, 100, 8), C(252, 128, 16), C(255, 160, 30)]
HAUT = [C(232, 92, 8), C(250, 120, 12), C(255, 146, 16), C(255, 172, 24), C(255, 196, 40)]
GLUT = [C(170, 60, 16), C(214, 96, 22), C(240, 140, 40), C(252, 184, 80), C(255, 220, 140)]
DUNKEL = C(18, 14, 14)
MAUL = [C(70, 22, 24), C(104, 34, 34), C(140, 52, 48)]
AUGE = [C(255, 220, 110), C(250, 176, 50), C(220, 110, 20)]

# ------------------------------------------------------------------ Bausteine
BONES = []   # name, parent, pivot, rotation
CUBES = []   # dict(bone, from, size, rot, pivot, mat, opts)


def bone(name, parent, pivot, rot=None):
    BONES.append({"name": name, "parent": parent, "pivot": [float(v) for v in pivot], "rotation": rot})


def box(bn, frm, size, mat, rot=None, pivot=None, **opts):
    CUBES.append(dict(bone=bn, frm=[float(v) for v in frm], size=[float(v) for v in size], rot=rot,
                      pivot=pivot, mat=mat, opts=opts))


def sym(fn):
    """fn(s, side) für rechts (s=+1, 'r') und links (s=-1, 'l')."""
    for s, sd in ((1, "r"), (-1, "l")):
        fn(s, sd)


def xbox(s, x0, x1):
    """x-Bereich [x0,x1] auf der Seite s (rechts +x) -> (from_x, size_x)."""
    a, b = (x0, x1) if s > 0 else (-x1, -x0)
    return a, b - a


def bar(bn, A, B, t, mat, plane_z=0.0, cut=0.0, **opts):
    """Stab von A nach B (x,y in der Bone-Ebene), Dicke t, nur um z gedreht (Minecraft-tauglich).
    cut: so viel kürzer (Finger enden knapp unter der Hautkante statt als Stecken darunter)."""
    dx, dy = B[0] - A[0], B[1] - A[1]
    ln = max(1, round(math.hypot(dx, dy) + t * 0.5 - cut))
    rz = -math.degrees(math.atan2(dx, dy))
    box(bn, [A[0] - t / 2, A[1] - t / 4, plane_z - t / 2], [t, ln, t], mat, rot=[0, 0, rz],
        pivot=[A[0], A[1], plane_z], **opts)


def zacke(bn, y, z, h, d=3, rx=35):
    box(bn, [-1.25, y, z], [2.5, h, d], "horn", spike=True, rot=[rx, 0, 0], pivot=[0, y, z + d / 2])


def glied(bn, cx, y0, z0, w, h, L, b=1.5, unten=True, oben=True, vo=False, vu=False, ho=False, mat="schuppe", **opts):
    """Abgerundetes Glied entlang z: Kern + schmalere Kappe oben (und unten) + 45-Grad-Fasenplatten
    an den Längskanten. So wirkt der Querschnitt achteckig statt kastig (wie die Fasen der Excalibur).
    vo/vu/ho: zusätzlich Fase quer an der Vorderkante oben/unten bzw. Hinterkante oben (z0 = vorne)."""
    if ECKIG:                                  # eckige Variante: ein ganzer Block
        box(bn, [cx - w / 2, y0, z0], [w, h, L], mat, **opts)
        return
    bu = b if unten else 0
    bo = b if oben else 0
    box(bn, [cx - w / 2, y0 + bu, z0], [w, h - bo - bu, L], mat, **opts)
    opts = {k: v for k, v in opts.items() if k != "lip"}     # Lippenlinie nur am Kern, nicht an Kappen/Fasen
    d = b * math.sqrt(2)
    t = max(0.5, d / 2 + 0.25)                 # Fase füllt das ganze Eck-Dreieck (kein hohler Tunnel)
    zo0, zo1 = z0 + (b if vo else 0), z0 + L - (b if ho else 0)      # Länge der oberen Kappe
    zu0 = z0 + (b if vu else 0)
    if oben:
        box(bn, [cx - w / 2 + b, y0 + h - b, zo0], [w - 2 * b, b, zo1 - zo0], mat, **dict(opts, ridge=True))
    if unten:
        box(bn, [cx - w / 2 + b, y0, zu0], [w - 2 * b, b, z0 + L - zu0], mat, **opts)
    for s in (1, -1):
        ex = cx + s * (w / 2 - b / 2)
        if oben:
            yc = y0 + h - b / 2
            box(bn, [ex - d / 2, yc + 0.25 - t, zo0 + 0.02], [d, t, zo1 - zo0 - 0.04], mat, bevel=True,
                rot=[0, 0, -45 * s], pivot=[ex, yc, zo0], **opts)
        if unten:
            yc = y0 + b / 2
            box(bn, [ex - d / 2, yc - 0.25, zu0 + 0.02], [d, t, z0 + L - zu0 - 0.04], mat, bevel=True, low=True,
                rot=[0, 0, 45 * s], pivot=[ex, yc, zu0], **opts)
    wq = w - 2 * b + 0.6                       # Querfase etwas breiter: deckt die Ecke der Längsfasen
    for on, yy, zz, rx, aussen_oben in ((vo and oben, y0 + h - b / 2, z0 + b / 2, -45, True),
                                        (vu and unten, y0 + b / 2, z0 + b / 2, 45, False),
                                        (ho and oben, y0 + h - b / 2, z0 + L - b / 2, 45, True)):
        if on:
            ya = yy + 0.25 - t if aussen_oben else yy - 0.25
            box(bn, [cx - wq / 2, ya, zz - d / 2], [wq, t, d], mat, bevel=True,
                low=not aussen_oben, rot=[rx, 0, 0], pivot=[cx, yy, zz], **opts)


# ================================================================== Gestaltung (Referenz 2, 1:1 auf dem Bildraster)
# Masse direkt aus referenz2.png: 9 Bildpixel = 1 Modellpixel. y = Rasterzeile über dem Boden,
# x = Rasterspalte der Vorderansicht (Mitte 0), z = Rasterspalte der Seitenansicht (Schnauzenspitze z 1).
ECKIG = True
TILT = 0.0


def bar3(bn, A, B, t, mat, **opts):
    """Stab von A nach B im Raum (Querschnitt t x t), gedreht um x und z."""
    d = np.array(B, float) - np.array(A, float)
    L = float(np.linalg.norm(d)); d /= L
    a = math.degrees(math.asin(np.clip(d[2], -1, 1)))
    c = math.degrees(math.atan2(-d[0], d[1]))
    box(bn, [A[0] - t / 2, A[1] - t / 3, A[2] - t / 2], [t, round(L + t * 0.6, 1), t], mat, rot=[a, 0, c],
        pivot=list(map(float, A)), **opts)


RUND = os.environ.get("RUND", "0") == "1"      # runde Variante: Längskanten grosser Teile 45 Grad abgeschrägt


def rund_box(bn, lo, hi, mat, ax, b=None, **o):
    """Würfel mit abgeschrägten Kanten entlang Achse ax (0=x, 1=y, 2=z): zwei Kernwürfel (Kreuz-Querschnitt)
    + vier 45-Grad-Prismen an den Ecken -> achteckiger Querschnitt. Prisma-Mitte = Ecke - b, Seite b*sqrt2."""
    lo = np.array(lo, float); hi = np.array(hi, float)
    p, q = [i for i in range(3) if i != ax]
    if b is None:
        b = float(np.clip(min(hi[p] - lo[p], hi[q] - lo[q]) * float(os.environ.get('RUNDB', '0.3')), 0.6, 2.6))
    for sh in (p, q):
        a0, a1 = lo.copy(), hi.copy(); a0[sh] += b; a1[sh] -= b
        box(bn, list(a0), list(a1 - a0), mat, **o)
    sd = b * math.sqrt(2)
    o2 = {k: v for k, v in o.items() if k not in ("lip", "vplates")}
    for cp in (lo[p], hi[p]):
        for cq in (lo[q], hi[q]):
            c = np.zeros(3); c[ax] = (lo[ax] + hi[ax]) / 2
            c[p] = cp + (b if cp == lo[p] else -b); c[q] = cq + (b if cq == lo[q] else -b)
            size = np.zeros(3); size[ax] = hi[ax] - lo[ax] - 0.04; size[p] = sd; size[q] = sd
            frm = c - size / 2
            rot = [0, 0, 0]; rot[ax] = 45
            box(bn, list(frm), list(size), mat, rot=rot, pivot=list(c), bevel=True, **o2)


VOX = os.environ.get("VOX", "0") == "1"    # runde Teile aus 1-px-Schichten (wie die Mini-Blöcke im Bild)


def vox_part(bn, lo, hi, mat, ax, ell=0.0, **o):
    """Ellipsen-Zylinder entlang ax aus 1-px-Schichten; je Schicht 3 Quader (gestufter Kreis).
    ell > 0: Enden zum Ellipsoid gerundet (0..1 = wie stark)."""
    lo = np.array(lo, float); hi = np.array(hi, float)
    p, q = [i for i in range(3) if i != ax]
    c = (lo + hi) / 2; ra0 = (hi[p] - lo[p]) / 2; rb0 = (hi[q] - lo[q]) / 2
    L = hi[ax] - lo[ax]; n = max(1, int(math.ceil(L - 1e-6)))
    o2 = {k: v for k, v in o.items() if k not in ("lip", "vplates", "face", "snout")}
    for k in range(n):
        a0 = lo[ax] + k * L / n; a1 = lo[ax] + (k + 1) * L / n
        t = ((a0 + a1) / 2 - lo[ax]) / L * 2 - 1
        f = 1.0 if ell <= 0 else (1 - ell) + ell * math.sqrt(max(0.0, 1 - t * t)) ** 0.7
        ra, rb = ra0 * max(f, 0.45), rb0 * max(f, 0.45)
        for fa, fb in ((0.97, 0.5), (0.8, 0.8), (0.5, 0.97)):
            wa, wb = max(0.5, round(2 * ra * fa * 2) / 2), max(0.5, round(2 * rb * fb * 2) / 2)
            frm = np.zeros(3); sz = np.zeros(3)
            frm[ax] = a0; sz[ax] = a1 - a0
            frm[p] = c[p] - wa / 2; sz[p] = wa; frm[q] = c[q] - wb / 2; sz[q] = wb
            box(bn, list(frm), list(sz), mat, **(o if k == 0 and fa == 0.97 else o2))


def blk(bn, x0, x1, y0, y1, z0, z1, mat="schuppe", r=None, ell=0.0, **o):
    if VOX and r is not None and mat == "schuppe" and min(x1 - x0, y1 - y0, z1 - z0) >= 2.5:
        vox_part(bn, [x0, y0, z0], [x1, y1, z1], mat, "xyz".index(r), ell=ell, **o)
        return
    if RUND and r is not None:
        rund_box(bn, [x0, y0, z0], [x1, y1, z1], mat, "xyz".index(r), **o)
        return
    box(bn, [x0, y0, z0], [x1 - x0, y1 - y0, z1 - z0], mat, **o)


def rbox(bn, frm, size, mat, r=None, **o):
    blk(bn, frm[0], frm[0] + size[0], frm[1], frm[1] + size[1], frm[2], frm[2] + size[2], mat, r=r, **o)


def sblk(bn, x0, x1, y0, y1, z0, z1, mat="schuppe", **o):
    """Würfel rechts (x0..x1) und gespiegelt links. bn mit {sd} wird ersetzt."""
    for s, sd in ((1, "r"), (-1, "l")):
        a, w = xbox(s, x0, x1)
        box(bn.format(sd=sd), [a, y0, z0], [w, y1 - y0, z1 - z0], mat, **o)



bone("root", None, [0, 0, 0])
bone("body", "root", [0, 14, 20])
B_ = "body"
# Rumpf (Referenz 3): Seite z 10.5..31, Rücken y 19, Bauch y 9.5; Vorne x ±7
blk(B_, -6, 6, 11, 19.5, 10.0, 19, r="z", belly=True, ell=0.35)              # Brust
blk(B_, -6.5, 6.5, 10.6, 19.5, 18, 25, r="z", belly=True)                   # Mitte
blk(B_, -6, 6, 10.6, 17.5, 24, 30.6, r="z", belly=True, ell=0.35)                  # Becken
blk(B_, -4.5, 4.5, 18.5, 20, 12, 28) if not RUND else None                          # Rückenwölbung
blk(B_, -3, 3, 10, 11, 13, 27, "bauch")                        # Bauchplatten unten
for k, z in enumerate(range(12, 27, 2)):                         # Bauch-Schindeln, seitlich sichtbar (wie im Bild)
    ww = 5.2 if 15 <= z <= 24 else 4.4
    box(B_, [-ww, 10.0, z], [2 * ww, 1.4, 2.2], "bauch", shingle=True, rot=[12, 0, 0], pivot=[0, 11.4, z])
blk(B_, -2.3, 2.3, 9, 20, 10.2, 10.8, "bauch")                 # Brustband Unterlage
blk(B_, -4.8, 4.8, 12.5, 18, 8.6, 10.4, r="y", belly=True)    # Brustwölbung (Brust steht vor wie im Bild)
blk(B_, -2.6, 2.6, 12.5, 18.5, 8.1, 8.7, "bauch")               # Brustband vorn
for k, yt in enumerate((20, 18.2, 16.4, 14.6, 12.8, 11.0)):      # Brust-Schindeln: untere Kante steht vor
    ww = 2.7 - 0.06 * k
    zf = {20: 9.2, 18.2: 7.6, 16.4: 7.5, 14.6: 7.7, 12.8: 8.6, 11.0: 9.4}[yt] - 0.12 * k
    box(B_, [-ww, yt - 2.1, zf], [2 * ww, 2.1, 1.3], "bauch", shingle=True,
        rot=[-14, 0, 0], pivot=[0, yt, zf + 1.3])
blk(B_, -2, 2, 9, 10.6, 10, 14, "bauch", vplates=True)         # Spitze zwischen den Vorderbeinen
for z in (11.5, 15.5, 19.5, 23.5, 27.5):
    blk(B_, -1.4, 1.4, 19.5 if z < 27 else 18.5, 20.8, z, z + 2.4, "horn", plate=True)   # Rückenplatten
blk(B_, -1, 1, 17, 18.5, 29.5, 31.5, "horn", plate=True)

# --- Hals: schlanke senkrechte Säule (Seite z 8.5..15, y 18..30.5; vorne x ±3.5, creme ±2.2) ---
HSEG = [(18, 21, 8.5, 15.2, 3.5), (21, 23.5, 8.4, 15.0, 3.5), (23.5, 26, 8.6, 14.8, 3.4),
        (26, 28.5, 8.9, 14.6, 3.3), (28.5, 30.5, 9.3, 14.3, 3.2)]
prev = B_
for i, (y0, y1, z0, z1, hw) in enumerate(HSEG):
    bn = f"hals{i + 1}"
    bone(bn, prev, [0, y0, (z0 + z1) / 2])
    blk(bn, -hw, hw, y0, y1 + 0.3, z0 + 1, z1, r="y")
    blk(bn, -2, 2, y0, y1 + 0.3, z0 + 0.6, z0 + 1.2, "bauch")
    hh = (y1 + 0.3 - y0)
    for k2 in range(2):                                                              # Kehl-Schindeln
        yt = y1 + 0.3 - k2 * hh / 2
        box(bn, [-2.6, yt - hh / 2 - 0.25, z0 - 1.3 + (0.7 if i >= 2 else 0.2)], [5.2, hh / 2 + 0.25, 2.3], "bauch", shingle=True,
            rot=[-14, 0, 0], pivot=[0, yt, z0 + 1])
    blk(bn, -hw - 0.4, hw + 0.4, y1 - 0.9, y1 + 0.3, z0 + 2.0, z1 + 0.4, ridge=True)                 # Schuppenring
    zacke(bn, y1 - 2.2, z1 - 1.0, 2.4, 3.4, rx=55)                                          # Rückenzacke
    prev = bn
HALS_ENDE = 9

# --- Kopf: Schnauze z 0..4 (y 30..32), Schädel z 3.5..11.5 (y 30..34.5), Kiefer creme y 28.5..30.3 ---
bone("kopf", "hals5", [0, 30, 12], [float(os.environ.get("KOPFX", "0")), 0, 0])
K = "kopf"
# Schädel gestuft wie im Bild (Seite): Stirn steigt von z 3.5 (y 32) bis z 6.3 (y 34), Hinterkopf fällt zum Hals
blk(K, -4.5, 4.5, 30, 32.2, 3.5, 12.5, r="z", face=True)                                 # Schädel unten
blk(K, -4.3, 4.3, 32, 33.3, 4.0, 10.5, face=True)                                        # Schädel Mitte
blk(K, -3.5, 3.5, 33.1, 34.4, 5.8, 9.2, face=True)                                       # Schädeldach
sym(lambda s, sd: box(K, [xbox(s, 1, 4.4)[0], 33.0, 4.0], [3.4, 0.8, 2.4], "schuppe", brow=True,
                      rot=[0, 0, 12 * s], pivot=[1 * s, 33.4, 5]))                # Brauen schräg
blk(K, -1, 1, 34.3, 35.2, 6.5, 9.0, ridge=True)                                      # Scheitelkamm
blk(K, -2.5, 2.5, 30.2, 32, 0, 4, r="z", b=0.6, face=True, snout=True, lip=True)                 # Schnauze
blk(K, -2, 2, 32, 32.6, 0.5, 4.5, ridge=True)                                      # Nasenrücken
sym(lambda s, sd: box(K, [xbox(s, 0.6, 1.6)[0], 31, -0.1], [1, 0.6, 0.2], "nuester"))
sym(lambda s, sd: box(K, [xbox(s, 4.45, 4.75)[0], 30.8, 5.2], [0.3, 2, 2.4], "hoehle"))
sym(lambda s, sd: box(K, [xbox(s, 4.5, 4.9)[0], 31, 5.5], [0.4, 1.5, 1.6], "auge"))
sym(lambda s, sd: box(K, [xbox(s, 1.8, 3.7)[0], 31.5, 3.25], [1.9, 1.5, 0.3], "auge", fe=True))   # Augen von vorne
sym(lambda s, sd: box(K, [xbox(s, 3.5, 5.5)[0], 33.5, 9], [2, 1, 2.5], "horn", plate=True,
                      rot=[-25, 0, -25 * s], pivot=[4.5 * s, 34, 10]))           # Ohrzacken (orange)
sym(lambda s, sd: box(K, [xbox(s, 4.3, 5.8)[0], 30.5, 9.5], [1.5, 1, 2], "horn", plate=True,
                      rot=[-20, 0, -15 * s], pivot=[4.5 * s, 31, 10.5]))
blk(K, -2.3, 2.3, 30, 30.3, 0.5, 9, "maul")                                          # Maulspalt
sym(lambda s, sd: box(K, [xbox(s, 1.3, 2.1)[0], 28.6, 0.4], [0.8, 1.5, 0.8], "zahn"))  # Fänge vorn
for zz in (2.2, 4, 5.8, 7.6):
    sym(lambda s, sd, zz=zz: box(K, [xbox(s, 2.3, 3)[0], 29.4, zz], [0.7, 0.9, 0.8], "zahn"))
bone("kiefer", K, [0, 29.5, 10])
blk("kiefer", -3, 3, 28.5, 30.1, 0.6, 10.5, "bauch", jaw=True)                      # Unterkiefer creme
blk("kiefer", -2, 2, 30, 30.2, 1.5, 9, "maul")

# --- Geweih: Stange (2.5, 34.5, 9.5) -> (12.5, 43.5, 21), Sprossen senkrecht, untere Seitenstange ---
def geweih(s, sd):
    bn = f"geweih_{sd}"
    R0 = (2.5 * s, 34.5, 9.5)
    bone(bn, K, list(R0), [0, -49 * s, 0])
    q = lambda u, v: (R0[0] + u * s, R0[1] + v)
    pz = R0[2]
    box(bn, [R0[0] - 1.25, 34, pz - 1.25], [2.5, 1.5, 2.5], "horn", burr=True)
    bar(bn, q(0, 0), q(7.5, 4.5), 1.6, "horn", plane_z=pz, base=True)
    bar(bn, q(7.5, 4.5), q(15.2, 9), 1.4, "horn", plane_z=pz)
    bar(bn, q(15.2, 9), q(15.2, 10.8), 1.4, "horn", plane_z=pz, tip=True)
    bar(bn, q(3.6, 2.1), q(3.6, 6.8), 1.2, "horn", plane_z=pz, tip=True)           # Sprosse 1
    bar(bn, q(9.2, 5.5), q(9.2, 8), 1.2, "horn", plane_z=pz, tip=True)             # Sprosse 2
    bar(bn, q(1.6, 1.0), q(7.5, 2.2), 1.2, "horn", plane_z=pz)                     # untere Stange
    bar(bn, q(7.5, 2.2), q(12.5, 3.2), 1.2, "horn", plane_z=pz)
    bar(bn, q(12.5, 3.2), q(12.5, 4.8), 1.2, "horn", plane_z=pz, tip=True)
sym(geweih)


# --- Vorderbeine: Seite z 11.5..17.5, Pfote z 10..16.5, Krallen z 7.5..9.2; vorne x 2..8.5 ---
def bein_vorn(s, sd):
    bn = f"vbein_{sd}"
    bone(bn, B_, [5.5 * s, 14, 14.5])
    rbox(bn, [xbox(s, 3, 8.5)[0], 9, 11.0], [5.5, 6.5, 6.3], "schuppe", r="y", leg=True, ell=0.6)       # Schulter/Oberarm
    rbox(bn, [xbox(s, 3.6, 7.9)[0], 6, 12.2], [4.3, 3.4, 4.6], "schuppe", r="y", leg=True)     # Ellbogen
    bone(bn + "_u", bn, [5.5 * s, 7.5, 14.5])
    rbox(bn + "_u", [xbox(s, 4, 7.5)[0], 2, 12.3], [3.5, 6, 3.8], "schuppe", r="y", leg=True)   # Unterarm schmal
    box(bn + "_u", [xbox(s, 4, 7.5)[0], 6, 11.1], [3.5, 3.5, 1], "schuppe", leg=True)       # Knie vorn
    box(bn + "_u", [xbox(s, 2, 8.5)[0], 0, 12.0], [6.5, 2.5, 4.4], "schuppe", foot=True)
    for k, xo in enumerate((2.1, 3.7, 5.3, 6.9)):
        dz = (0.0, 1.1, 2.2, 3.3)[k]                                   # Zehen gefächert: von der Seite 4 Krallen
        box(bn + "_u", [xbox(s, xo, xo + 1.5)[0], 0, 8.9 + dz], [1.5, 2.2, 12.2 - 8.9 - dz], "schuppe", foot=True)
        box(bn + "_u", [xbox(s, xo + 0.05, xo + 1.45)[0], 0, 7.3 + dz], [1.4, 1.9, 1.7], "kralle")
    rbox(bn, [xbox(s, 8.3, 9.3)[0], 9.5, 12.0], [1.0, 5.5, 4.8], "schuppe", leg=True, bulge=True)   # Schulterwulst
sym(bein_vorn)


# --- Hinterbeine: Oberschenkel z 23..31 (y 7.5..17), Fuss z 24..32, Krallen z 22..24 ---
def bein_hinten(s, sd):
    bn = f"hbein_{sd}"
    bone(bn, B_, [5.75 * s, 14, 27])
    rbox(bn, [xbox(s, 3, 8.5)[0], 7.0, 23.2], [5.5, 10, 8.5], "schuppe", r="y", leg=True, ell=0.8)
    box(bn, [xbox(s, 8.5, 9)[0], 9.5, 24.9], [0.5, 6, 5], "schuppe", leg=True)          # Schenkelmuskel
    bone(bn + "_u", bn, [6 * s, 8, 28.5])
    rbox(bn + "_u", [xbox(s, 4, 8)[0], 2, 25.3], [4, 6.5, 3.8], "schuppe", r="y", leg=True)      # Unterschenkel schmal
    box(bn + "_u", [xbox(s, 4.3, 7.7)[0], 6.5, 28.9], [3.4, 2.5, 1.2], "schuppe", leg=True)          # Ferse/Sprunggelenk
    bone(bn + "_f", bn + "_u", [6 * s, 2, 28])
    box(bn + "_f", [xbox(s, 3, 9)[0], 0, 25.6], [6, 2.6, 6.1], "schuppe", foot=True)
    for k, xo in enumerate((3.0, 4.55, 6.1, 7.65)):
        dz = (0.0, 1.1, 2.2, 3.3)[k]
        box(bn + "_f", [xbox(s, xo, xo + 1.4)[0], 0, 22.3 + dz], [1.4, 2.2, 25.8 - 22.3 - dz], "schuppe", foot=True)
        box(bn + "_f", [xbox(s, xo + 0.05, xo + 1.35)[0], 0, 20.8 + dz], [1.3, 1.8, 1.6], "kralle")
sym(bein_hinten)

# --- Schwanz: z 30..57, oben y 13 -> 9.7, unten y 9 -> 7.6, Breite 6 -> 2.4 ---
N = 9
prev = B_
for i in range(N):
    t0, t1 = i / N, (i + 1) / N
    z0, z1 = 30 + 27 * t0, 30 + 27 * t1
    top = 13.2 - 3.5 * t0
    bot = 8.1 - 0.9 * t0
    w = 6.5 - 4 * t0
    bn = f"schwanz{i + 1}"
    bone(bn, prev, [0, (top + bot) / 2, z0])
    blk(bn, -w / 2, w / 2, bot, top, z0 - 0.3, z1 + 0.2, r="z" if w > 3 else None, tail=True)
    blk(bn, -max(w / 2 - 0.15, 0.9), max(w / 2 - 0.15, 0.9), bot - 1.0, bot + 0.6, z0, z1 + 0.1, "bauch", shingle=True)
    if i < N - 1:
        zacke(bn, top - 0.8, z0 + 0.6, 1.8 if i < 5 else 1.5, 2.0)
    prev = bn
# Zange (Seite: senkrechte C-Zange z 56.5..62.5, oben y 10..11.7, unten y 5.3..7)
bone("zange", prev, [0, 8.6, 57])
blk("zange", -0.9, 0.9, 7.8, 9.6, 56.5, 58, "glut", tip=True)
blk("zange", -0.9, 0.9, 9.4, 11.7, 57.5, 58.7, "glut")
blk("zange", -0.9, 0.9, 10.5, 11.7, 58.5, 62, "glut")
blk("zange", -0.7, 0.7, 9.7, 10.6, 61, 62.5, "glut", tip=True)
blk("zange", -0.9, 0.9, 5.3, 7.9, 57.5, 58.7, "glut")
blk("zange", -0.9, 0.9, 5.3, 6.5, 58.5, 62, "glut")
blk("zange", -0.7, 0.7, 6.4, 7.3, 61, 62.5, "glut", tip=True)

# --- Flügel (Referenz 3): Schulter S -> Ellbogen E -> Knöchel Kn, Haut in der besten Ebene durch Kn, C, T, Finger ---
WS = dict(S=(4.5, 19, 17), E=(7.5, 26, 25.5), Kn=(11.3, 33.5, 23.3), C=(17.5, 27.5, 38), T=(19, 17.5, 43),
          F=[(12, 17, 30), (15.5, 17.5, 35.5), (17.5, 18, 40)], B0=(6, 18.5, 21))
WTRI = int(os.environ.get("WTRI", "1"))
if WTRI:   # gemessen: x aus Vorderansicht, z aus Seitenansicht, y gemittelt (Bild widerspricht sich um ~3 px)
    WS = dict(S=(3.8, 20.5, 17.5), E=(6.3, 25, 23.5), Kn=(10, 33.8, 22.2), C=(13.5, 30, 37.5), T=(18.7, 17, 43.2),
              F=[(10.2, 16.7, 28.8), (14.5, 17, 34.6), (16.6, 17, 39)], B0=(4.8, 19.2, 21))
_P = np.array([WS["Kn"], WS["C"], WS["T"]] + WS["F"], float)
_n = np.linalg.svd(_P - _P.mean(0))[2][2]
if _n[0] < 0: _n = -_n
_th = math.degrees(math.atan2(_n[0], _n[2])); _a = math.degrees(math.asin(-_n[1]))
WROT_R = [_a, _th, 0]


def _rot(r):
    x, y, z = [math.radians(v) for v in r]
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _plane_rot(pts):
    P = np.array(pts, float)
    n = np.linalg.svd(P - P.mean(0))[2][2]
    if n[0] < 0: n = -n
    return [math.degrees(math.asin(-n[1])), math.degrees(math.atan2(n[0], n[2])), 0]


def haut_panel(bn, hb, s, piv, pts, poly_keys, fingers, bots_keys, bars, exakt=False):
    """Ebene Hautfläche: eigener Knochen in der Ausgleichsebene der Punkte, Umriss + Finger in Ebenen-Koordinaten.
    exakt=True: Dreieck, Ebene genau durch die 3 Punkte (jede Ecke sitzt in Vorder- UND Seitenansicht richtig)."""
    M = lambda p: (p[0] * s, p[1], p[2])
    r = _plane_rot([pts[k] for k in poly_keys])
    if not exakt:
        r[1] = float(os.environ.get("WTH", "130"))      # Ebene mehr zur Vorderansicht drehen (Bild-Widerspruch)
    rot = [r[0], r[1] * s, 0]
    Pv = M(pts[piv])
    bone(hb, bn, list(Pv), rot)
    Ri = _rot(rot).T

    def loc(k):
        d = Ri @ (np.array(M(pts[k]), float) - np.array(Pv, float))
        return (Pv[0] + d[0], Pv[1] + d[1])
    L = {k: loc(k) for k in pts}
    pz = Pv[2]
    for A, B_k, t in bars:
        bar(hb, L[A], L[B_k], t, "schuppe", plane_z=pz, bone_bar=True, cut=1.5 if B_k.startswith("F") else 0.0)
    poly = [L[k] for k in poly_keys]
    xs = [p_[0] for p_ in poly]; ys = [p_[1] for p_ in poly]
    x0, x1 = math.floor(min(xs)) - 1, math.ceil(max(xs)) + 1
    y0, y1 = math.floor(min(ys)) - 1, math.ceil(max(ys)) + 1
    box(hb, [x0, y0, pz], [x1 - x0, y1 - y0, 0], "haut", poly=poly, bots=[L[k] for k in bots_keys], tops=[],
        fingers=[(L[A], L[B_k]) for A, B_k in fingers], side=s, bild=True, vtop=L["Kn"][1] - 2, vbot=min(ys))
    return r


def fluegel(s, sd):
    bn = f"fluegel_{sd}"
    M = lambda p: (p[0] * s, p[1], p[2])
    S, E, Kn = M(WS["S"]), M(WS["E"]), M(WS["Kn"])
    bone(bn, B_, list(S))
    box(bn, [S[0] - 1.75, S[1] - 1.75, S[2] - 1.75], [3.5, 3.5, 3.5], "schuppe")
    bar3(bn, S, E, 2.2, "schuppe")
    bar3(bn, E, Kn, 2.2, "schuppe")
    box(bn, [Kn[0] - 1.75, Kn[1] - 1.5, Kn[2] - 2.25], [3.5, 3, 4.5], "schuppe", ridge=True)   # Knöchelwürfel
    pts = dict(S=WS["S"], E=WS["E"], Kn=WS["Kn"], C=WS["C"], T=WS["T"], F1=WS["F"][0], F2=WS["F"][1],
               F3=WS["F"][2], B0=WS["B0"])
    if WTRI:   # Haut als Dreiecksfächer vom Knöchel: jede Ecke 3D-genau aus Vorder- und Seitenansicht gemessen
        tris = [("C", "T", [], [("Kn", "C", 1.8), ("C", "T", 1.4)]),
                ("T", "F2", ["F2", "T"], [("Kn", "F3", 1.2)]),
                ("F2", "F1", ["F1", "F2"], [("Kn", "F2", 1.2), ("Kn", "F1", 1.2)]),
                ("F1", "E", [], [])]
        for i, (A, B, bots, bars) in enumerate(tris):
            haut_panel(bn, f"fhaut{i}_{sd}", s, "Kn", pts, ["Kn", A, B], [], bots, bars, exakt=True)
        # Armhaut zwischen Ellbogen, erstem Finger, Körper und Schulter (nicht vom Knöchel aus, sonst Haut vor dem Arm)
        haut_panel(bn, f"fhaut8_{sd}", s, "E", pts, ["E", "F1", "B0"], [], ["B0", "F1"], [], exakt=True)
        haut_panel(bn, f"fhaut9_{sd}", s, "E", pts, ["E", "B0", "S"], [], [], [], exakt=True)
        return
    # aussen: Vorderkante Kn-C-T, Finger F1..F3
    r1 = haut_panel(bn, f"fhaut_{sd}", s, "Kn", pts, ["Kn", "C", "T", "F3", "F2", "F1"],
                    [("Kn", "F2"), ("Kn", "F3")], ["F1", "F2", "F3", "T"],
                    [("Kn", "C", 1.8), ("C", "T", 1.4), ("Kn", "F1", 1.0), ("Kn", "F2", 1.0), ("Kn", "F3", 1.0)])
    # innen: Arm-Haut zwischen Arm (E, S), Körper (B0) und erstem Finger
    r2 = haut_panel(bn, f"fhaut2_{sd}", s, "Kn", pts, ["Kn", "F1", "B0", "S", "E"], [], ["B0", "F1"], [])
    if s > 0: print("Hautebenen", [round(v, 1) for v in r1], [round(v, 1) for v in r2], file=sys.stderr)
sym(fluegel)

# ================================================================== Malen
def tonef(pal, t):
    """Stufenlos zwischen Palettenfarben, auf halbe Stufen gerundet (Pixel-Look)."""
    t = float(np.clip(round(t * 2) / 2, 0, len(pal) - 1))
    a = int(math.floor(t)); b = min(a + 1, len(pal) - 1); f = t - a
    return pal[a] * (1 - f) + pal[b] * f


def tone(pal, i):
    return pal[int(np.clip(i, 0, len(pal) - 1))]


def h2(a, b, c=0):
    """Fester Pseudo-Zufall je Rasterzelle (für Schuppen-Variation)."""
    v = math.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453
    return v - math.floor(v)


def paint_texel(cube, face, i, j, w, h, p):
    """Farbe (rgba) für Texel (i,j) einer Fläche w x h; p = 3D-Mitte des Texels (Würfelraum)."""
    m, o = cube["mat"], cube["opts"]
    top, bot = j == 0, j == h - 1
    edge = i == 0 or i == w - 1
    shade = {"up": 1, "down": -1}.get(face, 0)
    x, y, z = p
    if m == "schuppe":
        # Bauchseite creme: Unterseite und unteres Drittel vorne
        if o.get("belly") and face == "down":
            return bauchplatte(z, i, j, w, h, shade)
        if o.get("jaw") and face == "down":
            return bauchplatte(z, i, j, w, h, -1)
        # Würfel-Schattierung wie im Bild: Fläche ruhig, Mitte heller (Kugel-Licht), Kanten dunkler,
        # Oberkante Kantenlicht, Unterkante Schatten, Pixelzellen 1 px mit leichter Streuung
        if o.get("lip") and face in ("east", "west", "north") and bot: return tone(TEAL, 0)
        uu = (i + 0.5) / w * 2 - 1; vv = (j + 0.5) / h * 2 - 1
        r2 = min(1.0, (uu * uu + vv * vv) / 2 * (1.6 if min(w, h) > 3 else 0.8))
        t = 1.4 + 0.7 * shade + 2.4 * (1 - r2)
        t += -0.45 * vv if face not in ("up", "down") else 0      # oben heller als unten
        if face not in ("up", "down"):
            if top: t += 0.8
            if bot: t -= 0.8
        if o.get("ridge") or o.get("brow"): t += 0.6
        if o.get("belly") and face == "up": t -= 0.3
        if o.get("foot") and face != "up": t -= 0.4
        if o.get("bevel"): t += 0.3
        if o.get("bulge") or (o.get("leg") and face in ("east", "west") and min(w, h) >= 5): t += 0.5 * (1 - r2)
        t += (h2(math.floor(x * 1.0), math.floor(y * 1.0), math.floor(z * 1.0) + ord(face[0])) - 0.5) * 0.6 + 0.4
        return tonef(TEAL, t)
    if m == "bauch" and o.get("shingle"):
        if face == "north" or face == "south":
            t = 3.2 - 1.4 * (j / max(1, h - 1)) + (0.6 if top else 0) - (0.5 if edge else 0)
            return tonef(CREME, t + (h2(i, j, ci_hash(cube)) - 0.5) * 0.5)
        return tonef(CREME, 2.5 + 0.8 * shade - (0.6 if edge else 0))
    if m == "bauch":
        return bauchplatte(z if not o.get("vplates") else -y, i, j, w, h, shade)
    if m == "horn":
        t = 2 + shade
        if cube["bone"].startswith("geweih"):
            t = 1 + shade + int(np.clip((y - 29) / 6, 0, 2))     # unten dunkel, Spitzen hell
        if o.get("burr"):
            return tone(HORN, 0 if (i + j) % 2 else 1)
        if o.get("tip") and (face in ("up",) or top): t += 1
        if o.get("base") and bot: t -= 1
        if o.get("spike"):
            t = 3 if top else (1 if bot else 2)
        if o.get("plate"):
            t = 3 if (top or face == "up") else (1 if bot else 2)
            if edge: t -= 1
        # Längsrillen
        if face not in ("up", "down") and i % 3 == 1: t -= 1
        return tone(HORN, t)
    if m == "kralle":
        return tone(CREME, 4 if face == "up" or top else 3 if not bot else 1)
    if m == "zahn":
        return tone(CREME, 4)
    if m == "maul":
        return tone(MAUL, 1 if (i + j) % 3 else 0)
    if m == "hoehle":
        return tone(TEAL, 0)
    if m == "nuester":
        return tone(TEAL, 0) * 0.6
    if m == "auge":
        if o.get("fe") and face == "north":            # Auge von vorne: glühend orange, Schlitzpupille
            if i == w // 2: return DUNKEL
            return tone(AUGE, 2 if j == 0 else (0 if j == h - 1 else 1))
        if face not in ("east", "west"):
            return tone(TEAL, 0)
        # Auge 3 breit x 2 hoch: Schlitzpupille in der Mitte, oben dunkler Lidschatten
        # 3x2: Schlitzpupille, oberes Lid schräg (böser Blick), innerer Winkel dunkel
        front = (i == 0) if face == "east" else (i == w - 1)
        if i == w // 2:
            return DUNKEL
        if j == 0 and front:
            return tone(TEAL, 0)
        return AUGE[1] if j == 0 else AUGE[0]
    if m == "glut":
        t = 2 + shade
        if top: t += 1
        if o.get("tip"): t += 1
        if bot: t -= 1
        return tone(GLUT, t)
    return C(255, 0, 255)


def ci_hash(cube):
    return int(abs(cube["frm"][1] * 7 + cube["frm"][2] * 3)) % 97


def bauchplatte(z, i, j, w, h, shade):
    """Quer liegende Bauchplatten: 2 px Platte, 1 px dunkle Fuge; Rand dunkler."""
    k = math.floor(z) % 3
    t = 2 + shade
    if k == 2: t -= 1                       # Fuge
    elif k == 0: t += 1                     # Vorderkante hell
    if i == 0 or i == w - 1: t -= 1
    return tone(CREME, t)


# Flughaut: Polygon + Zacken + Verlauf
def in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for a in range(n):
        x1, y1 = poly[a]; x2, y2 = poly[(a + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xi: inside = not inside
    return inside


def seg_dist(px, py, A, B):
    ax, ay = A; bx, by = B
    vx, vy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy + 1e-9)))
    return math.hypot(px - ax - t * vx, py - ay - t * vy)


def paint_haut_bild(o, x, y):
    """Haut wie im Originalbild: Treppenrand unten zwischen den Fingern, Verlauf dunkelorange oben -> hellorange unten,
    gemalte 2x2-Blöcke."""
    P = o["poly"]
    if not in_poly(x, y, P) and min(seg_dist(x, y, P[k], P[(k + 1) % len(P)]) for k in range(len(P))) > 0.8:
        return None                       # 0.8 px Überlapp: keine hellen Fugen zwischen den Hautdreiecken
    bots = sorted(o["bots"], key=lambda p_: p_[0])
    # Unterkante zwischen zwei Fingern: Bogen nach oben, in 2-px-Stufen (Treppe)
    for A, B in zip(bots, bots[1:]):
        if A[0] <= x <= B[0]:
            tt = (x - A[0]) / (B[0] - A[0] + 1e-9)
            lift = 2.0 * math.sin(math.pi * tt)
            lift = math.floor(lift / 1.5) * 1.5                  # Treppenstufen
            base = A[1] + (B[1] - A[1]) * tt
            if y < base + lift:
                return None
    f = (o["vtop"] - y) / (o["vtop"] - o["vbot"])               # 0 oben .. 1 unten
    t = int(np.clip(round(f * 4.2), 0, 4))
    for A in o["tops"]:                                          # Adern neben den Fingern
        if abs(x - A[0]) < 1.4: t -= 1
    for A, B in o.get("fingers", []):
        if seg_dist(x, y, A, B) < 1.7: t -= 1
    if (math.floor(x / 2) + math.floor(y / 2)) % 2 == 0 and h2(math.floor(x / 2), math.floor(y / 2)) > 0.55:
        t += 1 if t < 4 else -1
    return np.append(tone(HAUT, t), 255)


def paint_haut(cube, x, y):
    o = cube["opts"]
    if o.get("bild"):
        return paint_haut_bild(o, x, y)
    poly = o["poly"]; tips = o["tips"]; W = o["wrist"]; s = o["side"]
    # Zackenkante: zwischen zwei Fingerspitzen wölbt sich die Kante nach innen (Bogen),
    # dazu 2-px-Stufen wie im Bild
    if not in_poly(x, y, poly):
        return None
    edge_pts = poly[3:]
    for a in range(len(edge_pts) - 1):
        A, B = edge_pts[a], edge_pts[a + 1]
        d = seg_dist(x, y, A, B)
        L = math.hypot(B[0] - A[0], B[1] - A[1])
        t = ((x - A[0]) * (B[0] - A[0]) + (y - A[1]) * (B[1] - A[1])) / (L * L + 1e-9)
        if 0 <= t <= 1:
            bow = 3.2 * math.sin(math.pi * t) * (1 if a < 3 else 0.6)
            step = (math.floor(t * L / 2) % 2) * 1.0
            if d < bow + step - 0.5:
                return None
    # Abstand zum Arm (Vorderkante) -> dunkler nahe am Arm, heller zur Kante
    dl = min(seg_dist(x, y, poly[0], poly[1]), seg_dist(x, y, poly[1], poly[2]))
    de = min(seg_dist(x, y, poly[3 + a], poly[4 + a]) for a in range(len(poly) - 4))
    f = dl / (dl + de + 1e-6)
    t = 1 + int(f * 3.2)
    if abs(x) < 13: t -= 1                 # Hautansatz am Körper im Schatten
    # Adern: entlang der Finger 1 px dunkler daneben
    for tip in tips[:3]:
        if seg_dist(x, y, W, tip) < 1.6:
            t -= 1
    # 2x2-Schachbrett-Struktur wie die gemalten Blöcke im Bild
    if (math.floor(x / 2) + math.floor(y / 2)) % 2 == 0 and t < 4:
        t += 0 if h2(math.floor(x / 2), math.floor(y / 2)) < 0.6 else 1
    return np.append(tone(HAUT, t), 255)


# ================================================================== Feinabgleich: Knochen-Äste verschieben
# (b2m_opt.py misst die beste Lage jedes Asts gegen den Bogen; Datei {knochen: [dx, dy, dz]})
OFFF = os.environ.get("OFF", os.path.join(os.path.dirname(os.path.abspath(__file__)), "off_ref3.json"))
if os.path.exists(OFFF):
    _off = json.load(open(OFFF))
    _kids = {}
    for b in BONES: _kids.setdefault(b["parent"], []).append(b["name"])

    def _sub(n):
        r = [n]
        for k in _kids.get(n, []): r += _sub(k)
        return r
    _sh = {b["name"]: np.zeros(3) for b in BONES}
    for b, d in _off.items():
        if b in _sh:
            for k in _sub(b): _sh[k] = _sh[k] + np.array(d, float)
    for b in BONES:
        b["pivot"] = [float(v) for v in np.array(b["pivot"], float) + _sh[b["name"]]]
    for c in CUBES:
        d = _sh[c["bone"]]
        c["frm"] = [float(v) for v in np.array(c["frm"], float) + d]
        if c.get("pivot") is not None: c["pivot"] = [float(v) for v in np.array(c["pivot"], float) + d]
    print("Feinabgleich", OFFF, file=sys.stderr)

# ================================================================== Würfel-Flächen, Atlas
CORN = {  # tl, tr, bl in Würfelkoordinaten (x0/x1 ...), wie blender_drache.py
    "north": ((1, 1, 0), (0, 1, 0), (1, 0, 0)), "south": ((0, 1, 1), (1, 1, 1), (0, 0, 1)),
    "east": ((1, 1, 1), (1, 1, 0), (1, 0, 1)), "west": ((0, 1, 0), (0, 1, 1), (0, 0, 0)),
    "up": ((0, 1, 0), (1, 1, 0), (0, 1, 1)), "down": ((0, 0, 1), (1, 0, 1), (0, 0, 0)),
}
FDIM = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}

tiles = []   # (cube_index, face, w, h, img)
TILE_P = []


def _R(r):
    if not r: return np.eye(3)
    x, y, z = [math.radians(v) for v in r]
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


_BD = {b["name"]: b for b in BONES}


def cube_xf(c):
    """Matrix M, Verschiebung T: Welt = M @ lokal + T (Würfel-Drehung, dann Knochenkette)."""
    M = np.eye(3); T = np.zeros(3)
    if c["rot"]:
        R = _R(c["rot"]); pv = np.array(c["pivot"], float); M = R; T = pv - R @ pv
    bn = c["bone"]
    while bn:
        b = _BD[bn]; R = _R(b["rotation"]); pv = np.array(b["pivot"], float)
        M = R @ M; T = R @ (T - pv) + pv; bn = b["parent"]
    return M, T
for ci, c in enumerate(CUBES):
    x0, y0, z0 = c["frm"]; sx, sy, sz = c["size"]
    faces = ("north", "south") if c["mat"] == "haut" else tuple(CORN)
    for f in faces:
        a, b = FDIM[f]
        w = max(1, int(round(c["size"][a]))); h = max(1, int(round(c["size"][b])))
        tl, tr, bl = [np.array([x0 + q[0] * sx, y0 + q[1] * sy, z0 + q[2] * sz]) for q in CORN[f]]
        img = np.zeros((h, w, 4), np.uint8)
        nrm = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}[f]
        P_loc = np.zeros((h, w, 3))
        for j in range(h):
            for i in range(w):
                p = tl + (i + 0.5) / w * (tr - tl) + (j + 0.5) / h * (bl - tl)
                P_loc[j, i] = p
                if c["mat"] == "haut":
                    col = paint_haut(c, p[0], p[1])
                    if col is None: continue
                    img[j, i] = np.clip(col, 0, 255)
                else:
                    img[j, i, :3] = np.clip(paint_texel(c, f, i, j, w, h, p), 0, 255); img[j, i, 3] = 255
        tiles.append((ci, f, w, h, img))
        TILE_P.append((P_loc, np.array(nrm, float)))

# Kontaktschatten: Halbkugel-Proben gegen alle anderen Würfel (wie weiches Umgebungslicht im Bild)
AO = float(os.environ.get("AO", "0.5"))
if AO > 0:
    XF = [cube_xf(c) for c in CUBES]
    INV = [(M.T, T) for M, T in XF]
    LO = [np.array(c["frm"], float) for c in CUBES]; HI = [LO[k] + np.array(c["size"], float) for k, c in enumerate(CUBES)]
    rng = np.random.default_rng(3)
    dirs = rng.normal(size=(20, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    dist = np.array([0.8, 1.6, 2.6])
    casters = [k for k, c in enumerate(CUBES) if c["mat"] != "haut" and min(c["size"]) >= 0.5]
    for k, (ci, f, w, h, img) in enumerate(tiles):
        if CUBES[ci]["mat"] in ("haut", "glut", "auge"): continue
        Pl, nl = TILE_P[k]
        M, T = XF[ci]
        Pw = Pl.reshape(-1, 3) @ M.T + T
        nw = M @ nl
        D = dirs * np.sign(dirs @ nw)[:, None]
        D = D + nw * 0.6; D /= np.linalg.norm(D, axis=1, keepdims=True)
        S = (Pw[:, None, None, :] + nw * 0.05 + D[None, :, None, :] * dist[None, None, :, None]).reshape(-1, 3)
        hit = np.zeros(len(S), bool)
        for q in casters:
            if q == ci: continue
            Mi, Tq = INV[q]
            L = (S - Tq) @ Mi.T
            hit |= np.all((L > LO[q]) & (L < HI[q]), axis=1)
        occ = hit.reshape(len(Pw), -1).mean(1).reshape(h, w)
        fac = 1 - AO * np.clip(occ * 1.6, 0, 1)
        img[..., :3] = np.clip(img[..., :3] * fac[..., None] * np.array([1, 1, 1.0]) + 0 , 0, 255).astype(np.uint8)

# Weiches Licht über ganze Körperteile (wie im Bild): je Knochen ein Ellipsoid um seine Schuppen-Würfel,
# Normale = Richtung vom Ellipsoid-Mitte zum Texel; Licht von oben vorne, beide Seiten gleich hell, Glanzfleck.
SOFT = float(os.environ.get("SOFT", "1"))
if SOFT > 0:
    XF2 = [cube_xf(c) for c in CUBES]
    grp = {}
    for ci, c in enumerate(CUBES):
        if c["mat"] != "schuppe" or c["opts"].get("bone_bar"): continue
        M, T = XF2[ci]; lo = np.array(c["frm"], float); sz = np.array(c["size"], float)
        q = np.array([lo + sz * np.array([i, j, k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]) @ M.T + T
        g = grp.setdefault(c["bone"], [np.full(3, 1e9), np.full(3, -1e9)])
        g[0] = np.minimum(g[0], q.min(0)); g[1] = np.maximum(g[1], q.max(0))
    HL = np.array([60, 205, 205], float)
    for k, (ci, f, w, h, img) in enumerate(tiles):
        c = CUBES[ci]
        if c["bone"] not in grp or c["mat"] != "schuppe" or c["opts"].get("bone_bar"): continue
        lo, hi = grp[c["bone"]]; ctr = (lo + hi) / 2; ext = np.maximum((hi - lo) / 2, 1.0)
        if c["bone"] == "body": ctr = ctr.copy(); ext = ext.copy(); ext[1] *= 0.8      # Rumpf: Licht oben an der Flanke
        Pl, nl = TILE_P[k]; M, T = XF2[ci]
        Pw = Pl.reshape(-1, 3) @ M.T + T
        qn = (Pw - ctr) / ext; qn = qn / ext * 1.0
        nw = M @ nl
        qn = qn / np.maximum(np.linalg.norm(qn, axis=1, keepdims=True), 1e-6) * 0.75 + nw * 0.25
        qn /= np.maximum(np.linalg.norm(qn, axis=1, keepdims=True), 1e-6)
        L = np.stack([np.sign(qn[:, 0]) * 0.55, np.full(len(qn), 0.85), np.full(len(qn), -0.35)], 1)
        L /= np.linalg.norm(L, axis=1, keepdims=True)
        d = (qn * L).sum(1)
        fac = (0.78 + 0.42 * np.clip(d, -0.4, 1)).reshape(h, w)
        spec = (np.clip((d - 0.82) / 0.18, 0, 1) ** 1.5 * 0.55 * SOFT).reshape(h, w)
        col = img[..., :3].astype(float) * (1 + (fac[..., None] - 1) * SOFT)
        col = col * (1 - spec[..., None]) + HL * spec[..., None]
        img[..., :3] = np.clip(col, 0, 255).astype(np.uint8)

# Regal-Packen (gross zuerst), 1 px Abstand gegen Ausbluten
TEXW = 256
order = sorted(range(len(tiles)), key=lambda k: (-tiles[k][3], -tiles[k][2]))
xcur = ycur = rowh = 0
pos = {}
for k in order:
    _, _, w, h, _ = tiles[k]
    if xcur + w > TEXW:
        xcur = 0; ycur += rowh + 1; rowh = 0
    pos[k] = (xcur, ycur); xcur += w + 1; rowh = max(rowh, h)
TEXH = 1 << math.ceil(math.log2(ycur + rowh + 1))
tex = np.zeros((TEXH, TEXW, 4), np.uint8)
uvs = [dict() for _ in CUBES]
for k, (ci, f, w, h, img) in enumerate(tiles):
    u, v = pos[k]
    tex[v:v + h, u:u + w] = img
    uvs[ci][f] = {"uv": [u, v], "uv_size": [w, h]}

Image.fromarray(tex).save(os.path.join(OUT, "voxel_drache.png"))
glow = np.zeros((TEXH, TEXW), np.uint8)
for k, (ci, f, w, h, img) in enumerate(tiles):
    if CUBES[ci]["mat"] in ("glut", "auge"):
        u, v = pos[k]; glow[v:v + h, u:u + w] = np.where(img[..., 3] > 0, 90 if CUBES[ci]["mat"] == "glut" else 110, 0)
Image.fromarray(glow).save(os.path.join(OUT, "glowmask.png"))

# ================================================================== Ausgabe
cubes = []
for ci, c in enumerate(CUBES):
    cubes.append({"bone": c["bone"], "from": c["frm"], "size": c["size"], "rot": c["rot"],
                  "pivot": c["pivot"], "uv": uvs[ci], "mat": c["mat"]})
json.dump({"tex": TEXW, "texh": TEXH, "bones": BONES, "cubes": cubes}, open(os.path.join(OUT, "intern.json"), "w"), indent=0)
gb = []
for bn in BONES:
    g = {"name": bn["name"], "pivot": [-bn["pivot"][0], bn["pivot"][1], bn["pivot"][2]]}
    if bn["parent"]: g["parent"] = bn["parent"]
    if bn["rotation"]: g["rotation"] = [-bn["rotation"][0], -bn["rotation"][1], bn["rotation"][2]]
    g["cubes"] = []
    for c in cubes:
        if c["bone"] != bn["name"]: continue
        gc = {"origin": [round(-(c["from"][0] + c["size"][0]), 4), c["from"][1], c["from"][2]], "size": c["size"], "uv": c["uv"]}
        if c["rot"]:
            gc["rotation"] = [-c["rot"][0], -c["rot"][1], c["rot"][2]]; gc["pivot"] = [-c["pivot"][0], c["pivot"][1], c["pivot"][2]]
        g["cubes"].append(gc)
    gb.append(g)
geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.glutdrache",
       "texture_width": TEXW, "texture_height": TEXH, "visible_bounds_width": 6, "visible_bounds_height": 5,
       "visible_bounds_offset": [0, 2, 0]}, "bones": gb}]}
json.dump(geo, open(os.path.join(OUT, "voxel_drache.geo.json"), "w"), indent=1)
print("fertig", len(cubes), "Würfel,", len(BONES), "Knochen, Textur", TEXW, "x", TEXH)
