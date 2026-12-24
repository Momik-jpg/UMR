#!/usr/bin/env python3
"""Baut den Voxel-Drachen in Blender (bpy) aus intern.json + Textur und rendert ihn wie Momiks Referenzbild.
Aufruf: blender_drache.py <ordner> <ausgabe-präfix> [ansichten] [samples]
Speichert auch <ordner>/voxel_drache.blend.
"""
import bpy, json, math, sys, os
import numpy as np
from mathutils import Matrix, Euler, Vector

D, PREFIX = sys.argv[1], sys.argv[2]
VIEWS = (sys.argv[3] if len(sys.argv) > 3 else "front,side,top,iso").split(",")
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 24
data = json.load(open(os.path.join(D, "intern.json")))
TEX = data["tex"]; TEXH = data.get("texh", TEX)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def rotm(r, piv):
    """Rotation wie Blockbench/three.js (Euler-Reihenfolge ZYX = Matrix Rz*Ry*Rx) um einen Drehpunkt, im y-oben-Raum."""
    if not r: return Matrix.Identity(4)
    e = Euler((math.radians(r[0]), math.radians(r[1]), math.radians(r[2])), "XYZ")  # Blender XYZ = Rz*Ry*Rx
    t = Matrix.Translation(Vector(piv))
    return t @ e.to_matrix().to_4x4() @ t.inverted()

bones = {b["name"]: b for b in data["bones"]}
def bone_matrix(name):
    m = Matrix.Identity(4); n = name
    chain = []
    while n:
        chain.append(bones[n]); n = bones[n]["parent"]
    for b in chain:  # innerster zuerst anwenden -> links multiplizieren mit Eltern
        m = rotm(b["rotation"], b["pivot"]) @ m
    return m

Y2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # (x,y,z)_bb -> (x,-z,y)_blender
SCALE = 1 / 16

verts, faces, uvs = [], [], []
def add_face(corners, uvrect, flipu=False, flipv=False):
    u, v = uvrect["uv"]; w, h = uvrect["uv_size"]
    # Ecken in Reihenfolge: oben-links, oben-rechts, unten-rechts, unten-links (wie von aussen gesehen)
    tl, tr, br, bl = (u, v), (u + w, v), (u + w, v + h), (u, v + h)
    base = len(verts); verts.extend(corners)
    faces.append((base + 3, base + 2, base + 1, base + 0))  # gegen den Uhrzeigersinn von aussen: bl, br, tr, tl
    for (uu, vv) in (bl, br, tr, tl):
        uvs.append((uu / TEX, 1 - vv / TEXH))

for c in data["cubes"]:
    x0, y0, z0 = c["from"]; w, h, d = c["size"]; x1, y1, z1 = x0 + w, y0 + h, z0 + d
    M = Y2B @ Matrix.Scale(SCALE, 4) @ bone_matrix(c["bone"]) @ rotm(c["rot"], c["pivot"] or (0, 0, 0))
    def P(x, y, z): return tuple(M @ Vector((x, y, z)))
    uv = c["uv"]
    # Ecken je Seite: oben-links, oben-rechts, unten-rechts, unten-links, von aussen betrachtet
    sides = {
        "north": [P(x1, y1, z0), P(x0, y1, z0), P(x0, y0, z0), P(x1, y0, z0)],
        "south": [P(x0, y1, z1), P(x1, y1, z1), P(x1, y0, z1), P(x0, y0, z1)],
        "east":  [P(x1, y1, z1), P(x1, y1, z0), P(x1, y0, z0), P(x1, y0, z1)],
        "west":  [P(x0, y1, z0), P(x0, y1, z1), P(x0, y0, z1), P(x0, y0, z0)],
        "up":    [P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)],
        "down":  [P(x0, y0, z1), P(x1, y0, z1), P(x1, y0, z0), P(x0, y0, z0)],
    }
    for f, corners in sides.items():
        if f not in uv: continue
        tl, tr, br, bl = corners
        add_face([bl, br, tr, tl][::-1][::-1] and [tl, tr, br, bl], uv[f])

me = bpy.data.meshes.new("drache")
me.from_pydata(verts, [], faces)
uvl = me.uv_layers.new(name="UV")
for i, lp in enumerate(me.loops):
    uvl.data[i].uv = uvs[i]
me.validate(); me.update()
ob = bpy.data.objects.new("Voxel_Drache", me); sc.collection.objects.link(ob)
BEV = float(os.environ.get("BEVEL", "0"))    # weich abgerundete Würfelkanten wie im Referenzbild (in Modell-px)
if BEV > 0:
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me); bm.free(); me.update()
    md = ob.modifiers.new("bevel", "BEVEL"); md.width = BEV * SCALE; md.segments = 3
    md.limit_method = "ANGLE"; md.angle_limit = math.radians(40); md.harden_normals = False
    md.use_clamp_overlap = True
    for pg in me.polygons: pg.use_smooth = False

# Material: Pixeltextur, Alpha, Glühen
mat = bpy.data.materials.new("drache"); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
img = bpy.data.images.load(os.path.join(os.path.abspath(D), "voxel_drache.png")); img.alpha_mode = "STRAIGHT"
gimg = bpy.data.images.load(os.path.join(os.path.abspath(D), "glowmask.png")); gimg.colorspace_settings.name = "Non-Color"
ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img; ti.interpolation = "Closest"
gi = nt.nodes.new("ShaderNodeTexImage"); gi.image = gimg; gi.interpolation = "Closest"
nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(ti.outputs["Alpha"], bsdf.inputs["Alpha"])
nt.links.new(ti.outputs["Color"], bsdf.inputs["Emission Color"])
mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY_ADD"; mul.inputs[1].default_value = 1.3
mul.inputs[2].default_value = float(os.environ.get("FLAT", "0"))   # Grund-Eigenleuchten (Farben aus Foto enthalten schon Licht)
nt.links.new(gi.outputs["Color"], mul.inputs[0]); nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
bsdf.inputs["Roughness"].default_value = 0.85
ob.data.materials.append(mat)

# Licht wie im Referenzbild: weich, hell, leichte Schatten
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = tuple(float(v) for v in os.environ.get("BG", "0.78,0.77,0.76").split(",")) + (1,)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = float(os.environ.get("WSTR", "0.9"))
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = float(os.environ.get("SUN", "2.6")); sun.angle = math.radians(35)
so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so)
so.rotation_euler = Euler((math.radians(40), math.radians(25), math.radians(200)))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.render.film_transparent = os.environ.get("TRANSP", "0") == "1"
sc.render.resolution_x = sc.render.resolution_y = 800

# Bodenschatten: Schattenfänger
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
pl = bpy.context.active_object; pl.is_shadow_catcher = True
TOPCAT = pl

cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
# Mittelpunkt des Modells (Blender-Raum)
arr = np.array(verts); mn, mx = arr.min(0), arr.max(0); ctr = Vector(((mn + mx) / 2).tolist())
def look(pos, tgt):
    cam.location = pos; d = (Vector(tgt) - Vector(pos)); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
VIEWS_DEF = {
    "front": dict(pos=(0, 20, ctr.z), ortho=3.7),
    "side": dict(pos=(-20, ctr.y, ctr.z), ortho=4.5),
    "top": dict(pos=(0, ctr.y, 20), ortho=4.5, up=True),
    "back": dict(pos=(0, -20, ctr.z), ortho=3.7),
    "right": dict(pos=(20, ctr.y, ctr.z), ortho=4.5),
    "iso": dict(pos=(-4.4, 4.2, 2.6), persp=True),
    "headf": dict(pos=(0, 20, 2.3), ortho=1.4, tgt=(0, 1.4, 2.3)),
    "heads": dict(pos=(-20, 1.75, 2.3), ortho=1.4, tgt=(0, 1.75, 2.3)),
}
ORB = float(os.environ.get("ORB", "8.5"))
for k in range(12):   # Rundum-Prüfung: 12 Perspektiven, je 30 Grad, abwechselnd hoch/tief
    a = math.radians(k * 30); el = 0.35 if k % 2 == 0 else 0.12
    VIEWS_DEF[f"o{k:02d}"] = dict(pos=(ctr.x + ORB * math.sin(a), ctr.y + ORB * math.cos(a), ctr.z + ORB * el), persp=True)
KT = tuple(float(v) for v in os.environ.get("KOPF", "0,0.95,2.05").split(","))   # Kopfmitte (Blender-Raum)
VIEWS_DEF["kopfn"] = dict(pos=(KT[0] - 1.5, KT[1] + 1.6, KT[2] + 0.5), persp=True, near=KT)
VIEWS_DEF["kopff"] = dict(pos=(KT[0], KT[1] + 2.4, KT[2] + 0.2), persp=True, near=KT)
VIEWS_DEF["kopfs"] = dict(pos=(KT[0] - 2.4, KT[1] - 0.2, KT[2] + 0.1), persp=True, near=KT)
if os.environ.get("RES"): sc.render.resolution_x = sc.render.resolution_y = int(os.environ["RES"])
VIEWS = sum(([f"o{k:02d}" for k in range(12)] if v == "rund" else [v] for v in VIEWS), [])
for v in VIEWS:
    o = VIEWS_DEF[v]
    if o.get("persp"):
        cam_d.type = "PERSP"; cam_d.lens = 50
        if o.get("near"):
            look(o["pos"], o["near"])
        else:
            look(o["pos"], (ctr.x, ctr.y + 0.2, ctr.z - 0.1))
    else:
        cam_d.type = "ORTHO"; cam_d.ortho_scale = o["ortho"]
        if os.environ.get("FIT") and v in ("front", "back", "side", "right", "top"):   # ganzes Modell einpassen
            ext = mx - mn; ax = {"front": (0, 2), "back": (0, 2), "side": (1, 2), "right": (1, 2), "top": (0, 1)}[v]
            cam_d.ortho_scale = float(max(ext[ax[0]], ext[ax[1]])) * 1.06
        tgt = o.get("tgt") or (ctr.x if v not in ("side", "right") else 0, ctr.y if v not in ("front", "back") else 0, ctr.z if v != "top" else 0)
        if v == "top":
            cam.location = o["pos"]; cam.rotation_euler = Euler((0, 0, 0))
        else:
            look(o["pos"], tgt if v not in ("front", "back", "side", "right") else ((0, 0, ctr.z) if v in ("front", "back") else (0, ctr.y, ctr.z)))
            if v in ("headf", "heads"): look(o["pos"], o["tgt"])
    TOPCAT.hide_render = (v == "top")      # von oben kein Bodenschatten (sonst grauer Fleck im Bogen)
    sc.render.filepath = os.path.join(os.path.abspath(D), f"{PREFIX}_{v}.png")
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(D), os.environ.get("BLEND", "voxel_drache.blend")))
print("fertig", len(faces), "Flächen")
