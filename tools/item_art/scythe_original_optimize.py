"""SUPERSEDED (round 10): the scythes now come from tools/item_art/build_reaper_scythes.py; main() refuses to run.

Rebuild the blade+head of the original scythe geo from its painted sprite: 1 sprite texel = 1 model px,
thickness tapers from the sprite edge (1 px edge, 2, 3 body, 4 at the head collar). Staff, rings and the
wide detail parts stay; thin detail strips that would poke through the thinner blade are dropped."""
import json, sys, numpy as np
from PIL import Image
from scipy import ndimage

def blade_cells(geo):
    occ = set()
    for b in geo['bones']:
        for c in b.get('cubes', []):
            o, s = c['origin'], c['size']
            if o[0] == -2 and s[0] == 4 and o[1] > 30 and not (s[2] == 5):
                for z in range(int(o[2]), int(o[2] + s[2])):
                    for y in range(int(o[1]), int(o[1] + s[1])):
                        occ.add((z, y))
    return occ

def build(src_geo, src_png, dst_geo, dz=None, dy=None):
    data = json.load(open(src_geo)); geo = data['minecraft:geometry'][0]
    im = np.asarray(Image.open(src_png).convert('RGBA')); H, W = im.shape[:2]
    alpha = im[:32, :, 3] > 20
    lab, n = ndimage.label(alpha, structure=np.ones((3, 3)))
    sizes = ndimage.sum(alpha, lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 40])
    # long straight dark outline runs on the silhouette (e.g. the flat back of the head) read as a black post when
    # the blade is seen end-on in first person: drop them, the next column inward becomes the surface
    lumi = im[:32, :, :3] @ np.array([0.3, 0.6, 0.1])
    dark = lumi < 0.6 * np.median(lumi[keep])
    changed = True
    while changed:
        changed = False
        for u in range(W):
            v = 0
            while v < 32:
                side = keep[v, u] and dark[v, u] and (u == 0 or not keep[v, u - 1] or u == W - 1 or not keep[v, u + 1])
                if not side: v += 1; continue
                v1 = v
                while v1 + 1 < 32 and keep[v1 + 1, u] and dark[v1 + 1, u] and (u == 0 or not keep[v1 + 1, u - 1] or u == W - 1 or not keep[v1 + 1, u + 1]):
                    v1 += 1
                if v1 - v + 1 >= 4:
                    keep[v:v1 + 1, u] = False; changed = True
                v = v1 + 1
    occ = blade_cells(geo)
    if dz is None:  # best offset: z = u + dz, y = dy - v (pixel row v covers y in [dy-v-1, dy-v])
        best = None
        for a in range(-24, -14):
            for b in range(60, 69):
                cells = {(u + a, b - v - 1) for v, u in zip(*np.nonzero(keep))}
                iou = len(cells & occ) / len(cells | occ)
                if not best or iou > best[0]: best = (iou, a, b)
        iou, dz, dy = best
        print(src_geo, 'offset', dz, dy, 'IoU %.2f' % iou)
    dist = ndimage.distance_transform_cdt(np.pad(keep, 1), metric='chessboard')[1:-1, 1:-1]
    cubes = []
    for u in range(W):
        col = keep[:, u]; v = 0
        while v < 32:
            if not col[v]: v += 1; continue
            z, y = u + dz, dy - v - 1
            head = -3 <= z <= 6 and 35 <= y <= 46
            t = 4 if head else min(3, int(dist[v, u]))
            v1 = v
            while v1 + 1 < 32 and col[v1 + 1]:
                z1, y1 = u + dz, dy - v1 - 2
                h1 = -3 <= z1 <= 6 and 35 <= y1 <= 46
                if (4 if h1 else min(3, int(dist[v1 + 1, u]))) != t: break
                v1 += 1
            h = v1 - v + 1
            strip = {'uv': [u, v], 'uv_size': [1, h]}
            # end faces (seen when the blade points at the camera): one calm body colour, not the dark outline
            rows = list(range(v, v1 + 1)); lum = [float(im[r, u, :3] @ [0.3, 0.6, 0.1]) for r in rows]
            body = rows[sorted(range(len(rows)), key=lambda i: lum[i])[(len(rows) * 2) // 3]]
            end = {'uv': [u, body], 'uv_size': [1, 1]}
            cubes.append({'origin': [-t / 2, dy - v1 - 1, z], 'size': [t, h, 1],
                          'uv': {'north': end, 'south': end, 'east': strip, 'west': strip,
                                 'up': {'uv': [u, v], 'uv_size': [1, 1]}, 'down': {'uv': [u, v1], 'uv_size': [1, 1]}}})
            v = v1 + 1
    # replace: drop old blade/head cubes and thin strips, add the new ones to the bone that held the blade
    target = None
    removed_rects = []
    for b in geo['bones']:
        new = []
        for c in b.get('cubes', []):
            o, s = c['origin'], c['size']
            old_blade = o[0] == -2 and s[0] == 4 and o[1] > 30 and s[2] != 5
            thin_strip = s[0] < 2 and s[2] >= 7
            side_plate = s[0] == 1 and o[1] >= 55  # side plates of the old 4 px head, would float beside the thin blade
            if side_plate: continue
            if old_blade:
                target = target or b
                continue
            if thin_strip:
                for f in c['uv'].values():
                    removed_rects.append((f['uv'], f['uv_size']))
                continue
            new.append(c)
        if 'cubes' in b: b['cubes'] = new
    target['cubes'] = target.get('cubes', []) + cubes
    json.dump(data, open(dst_geo, 'w'), separators=(',', ':'))
    return len(cubes), removed_rects

def clean(png_in, png_out, rects, glow_in=None, glow_out=None):
    """Paint over the texture islands of the dropped thin strips (straight bars across the blade) with the blade
    colour right above or below them; clear them in the glowmask too."""
    im = np.asarray(Image.open(png_in).convert('RGBA')).copy(); H, W = im.shape[:2]
    mask = np.zeros((H, W), bool)
    for (u, v), (w, h) in rects:
        mask[int(v):int(np.ceil(v + h)), int(u):int(np.ceil(u + w))] = True
    mask &= im[..., 3] > 20
    out = im.copy()
    for y, x in zip(*np.nonzero(mask)):
        for d in range(1, 6):
            hit = None
            for yy in (y - d, y + d):
                if 0 <= yy < H and not mask[yy, x] and im[yy, x, 3] > 20: hit = im[yy, x]; break
            if hit is not None: out[y, x] = hit; break
    Image.fromarray(out).save(png_out)
    if glow_in:
        g = np.asarray(Image.open(glow_in).convert('RGBA')).copy(); g[mask] = 0; Image.fromarray(g).save(glow_out)
    return int(mask.sum())

BASELINE = "8370a26"  # project baseline with Momik's original Blockbench scythes
ASSETS = "src/main/resources/assets/usless_mobs"


def main():
    raise SystemExit("superseded by tools/item_art/build_reaper_scythes.py")
    """Run from the repo root: rebuilds geo/<kind>_scythe.geo.json, the texture and glowmask from the baseline."""
    import os, subprocess, tempfile
    tmp = tempfile.mkdtemp()

    def base(path, out):
        r = subprocess.run(["git", "show", f"{BASELINE}:{ASSETS}/{path}"], capture_output=True)
        if r.returncode: return None
        open(out, "wb").write(r.stdout); return out

    for k in ("sith", "voidbound", "balance", "celestial", "living"):
        g, t = base(f"geo/{k}_scythe.geo.json", f"{tmp}/{k}.geo.json"), base(f"textures/item/{k}_scythe.png", f"{tmp}/{k}.png")
        gm = base(f"textures/item/{k}_scythe_glowmask.png", f"{tmp}/{k}_g.png")
        n, rects = build(g, t, f"{ASSETS}/geo/{k}_scythe.geo.json", -19, 64)
        px = 0
        if rects:
            px = clean(t, f"{ASSETS}/textures/item/{k}_scythe.png", rects,
                       gm, f"{ASSETS}/textures/item/{k}_scythe_glowmask.png" if gm else None)
        print(f"{k}_scythe: {n} blade cubes, {px} texels of dropped strips painted over")


if __name__ == "__main__":
    main()
