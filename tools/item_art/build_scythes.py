"""SUPERSEDED (13.12.2026): Momik preferred his original Blockbench scythes, which are back in the assets; the hold
lives in tools/item_art/scythe_displays.py. Running this script overwrites the originals, so it needs --overwrite-original.

Write the five reaper scythes (Sith, Voidbound, Balance, Celestial, Living): atlas, glowmask, GeckoLib geo and
item model.

Run from the repo root: python tools/item_art/build_scythes.py [--assets DIR]

Design (rebuild 13.12.2026, the stepped "claw" plates with spike combs read as noise in game):
* One classic reaper silhouette for all five, the set is carried by materials: a straight square staff with two
  rings, a wrapped grip and a pommel, a collar block with a gem at the head, and a long smooth crescent blade.
* Everything is laid out on a 64 x 64 sprite grid (0.5 item px per texel, same footprint, grip and pivot as before,
  so the swing animation and the hand transforms carry over).
* Blade = the crescent painted texel by texel on the sprite (left half of the 128 x 64 atlas) and extruded in three
  depths: spine 1.5 px, body 1 px, cutting edge 0.5 px. Front and back faces show the sprite, so the blade has no
  segment joints; rectangles are merged greedily (axis aligned cubes, no rotation, no gaps).
* Calm surfaces: wide tone bands that follow the blade (dark spine with one light rim, mid body with a soft fuller
  line, bright edge line), 1 texel dark outline, a few highlight texels. Glowmask = edge line + gem (+ fuller).
* Item models (models/item/*_scythe.json) keep their display; only the first- and third-person entries are rewritten.
* Voidbound: the fuller is a "portal" bone, drawn with the vanilla end portal shader by ScythePortalLayer.
"""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[1] / "src/main/resources/assets/usless_mobs"
NS = "usless_mobs"
KINDS = ("sith", "voidbound", "balance", "celestial", "living")
N = 64                  # sprite grid
TEXEL = 0.5             # item px per sprite texel
GRIP_PX = (3.5, 3.5)    # item px of the hand on the staff
ATLAS = (128, 64)

# staff axis on the sprite grid (y down): butt bottom left, head top centre; hand at GRIP_T (0 head .. 1 butt)
BUTT, HEAD = (5.5, 59.5), (35.0, 10.0)
GRIP_T = 0.86
# blade: back (spine) and cutting edge as cubic beziers that meet at the tip
SPINE = ((33.0, 7.0), (50.0, 1.5), (63.0, 15.0), (58.5, 47.0))
EDGE = ((35.5, 13.0), (49.0, 7.5), (59.5, 21.0), (58.5, 47.0))

# first person (round 7, a slanted staff was rejected): staff nearly straight up out of the hand in the lower right,
# blade pointing forward away from the player like a hoe, so only its narrow side shows
FIRST_PERSON = {"rotation": [45, 90, -25], "translation": [-1, 3, 0], "scale": [0.45, 0.45, 0.45]}
# third person (round 5, reaper guard): staff upright in front of the right half of the body, low hand on the
# snath at the belly, high hand above it (arm angles in WeaponArmPoses SCYTHE), blade over the head leaning
# forward-left so it reads from the front, the side and from behind (default F5 view)
THIRD_PERSON = {"rotation": [110, 80, -40], "translation": [-0.5, -2, -1.5], "scale": [1.1, 1.1, 1.1]}

# ramps: outline, dark, mid-dark, mid, light, highlight
RAMPS = {
    "steel":   ["0c0c10", "24242c", "383842", "4e4e5a", "6c6c7a", "9a9aaa"],
    "crimson": ["2a0408", "5e0a12", "8e1420", "c4202c", "ee4a44", "ff9a86"],
    "cloth":   ["1e0306", "3e0810", "62101a", "842028", "a43834", "c45a48"],
    "obsid":   ["06030c", "140c22", "211634", "2f2048", "443062", "65508e"],
    "vmag":    ["30063a", "620e70", "9a1aaa", "cc3cd8", "ec7cf2", "fbb0fc"],
    "onyx":    ["08070c", "17131f", "241e30", "332b42", "483e5c", "6a6086"],
    "ivory":   ["463c2e", "86795f", "aea289", "cfc6ad", "e9e2cf", "fbf8ee"],
    "gold":    ["4a2c06", "86560c", "b67e14", "dca826", "f6d458", "fff2b8"],
    "holy":    ["2c3854", "56688e", "8698bc", "b6c6e0", "dde7f6", "ffffff"],
    "sky":     ["0e2a56", "1d4f90", "3784c8", "68b4ee", "a6dcfe", "e8f7ff"],
    "bark":    ["1a1007", "33200f", "4e3419", "684826", "7f5c33", "9c7646"],
    "leaf":    ["0c2208", "1c4314", "2e6620", "44882e", "62aa40", "98d070"],
    "lcrys":   ["06301b", "0c5a33", "17884d", "2cba68", "6ee49a", "c8ffdc"],
    "portal":  ["03080c", "0b2a30", "155a5c", "2ea89c", "7ee8d4", "e6fff8"],
}
RGB = {k: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in v] for k, v in RAMPS.items()}

# per set: blade spine / body / edge, staff, rings + collar trim, grip wrap, gem; glow: which roles glow
SETS = {
    "sith":      dict(spine="steel", body="steel", body_tone=3, edge="crimson", staff="steel", ring="crimson",
                      wrap="cloth", head="steel", gem="crimson", glow={"edge", "gem"}),
    "voidbound": dict(spine="obsid", body="obsid", body_tone=3, edge="vmag", staff="obsid", ring="vmag",
                      wrap="vmag", head="obsid", gem="vmag", glow={"edge", "gem"}, portal=True),
    "balance":   dict(spine="onyx", body="ivory", body_tone=3, edge="gold", staff="onyx", ring="gold",
                      wrap="ivory", head="onyx", gem="gold", glow=set()),
    "celestial": dict(spine="gold", body="holy", body_tone=3, edge="sky", staff="ivory", ring="gold",
                      wrap="sky", head="holy", gem="sky", glow={"edge", "gem"}),
    "living":    dict(spine="bark", body="leaf", body_tone=3, edge="lcrys", staff="bark", ring="leaf",
                      wrap="leaf", head="bark", gem="lcrys", glow={"edge", "gem"}),
}


def r4(v):
    return round(v, 4)


def unit(v):
    ln = math.hypot(*v) or 1.0
    return (v[0] / ln, v[1] / ln)


def bez(p, t):
    a, b, c, d = p
    u = 1 - t
    return (u * u * u * a[0] + 3 * u * u * t * b[0] + 3 * u * t * t * c[0] + t * t * t * d[0],
            u * u * u * a[1] + 3 * u * u * t * b[1] + 3 * u * t * t * c[1] + t * t * t * d[1])


def curve(p, n=240):
    return [bez(p, i / (n - 1)) for i in range(n)]


def dist_poly(pt, pts):
    """Distance from pt to a polyline and the curve parameter (0..1) of the nearest point."""
    best, bt = 1e9, 0.0
    for i in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy or 1e-9
        s = max(0.0, min(1.0, ((pt[0] - ax) * dx + (pt[1] - ay) * dy) / L))
        d = math.hypot(pt[0] - (ax + s * dx), pt[1] - (ay + s * dy))
        if d < best:
            best, bt = d, (i + s) / (len(pts) - 1)
    return best, bt


# ------------------------------------------------------------------------------------------------ blade sprite
def paint_blade(kind):
    """Sprite (64 x 64): per texel (rgb, role, depth class) or None. Depth class 3 spine, 2 body, 1 edge."""
    s = SETS[kind]
    sp, ed = curve(SPINE), curve(EDGE)
    # silhouette at 4x, thresholded: crisp pixel outline of the smooth crescent
    big = Image.new("L", (N * 4, N * 4), 0)
    ImageDraw.Draw(big).polygon([(x * 4, y * 4) for x, y in sp + ed[::-1]], fill=255)
    mask = big.resize((N, N), Image.BOX)
    inside = [[mask.getpixel((x, y)) >= 110 for x in range(N)] for y in range(N)]
    grid = [[None] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            if not inside[y][x]:
                continue
            c = (x + 0.5, y + 0.5)
            ds, ts = dist_poly(c, sp)
            de, te = dist_poly(c, ed)
            w = ds + de                      # local blade width
            tt = ts                          # along the blade (0 root .. 1 tip)
            edge_band = 1.2 if w > 3.2 else 0.0
            spine_band = min(2.0, 0.4 * w)
            border = any(not (0 <= x + dx < N and 0 <= y + dy < N and inside[y + dy][x + dx])
                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if de <= edge_band + 0.35 and not (border and de > ds):
                # cutting edge: a bright line, lighter towards the root, one tone darker at the very tip
                tone = 4 if tt < 0.85 else 3
                grid[y][x] = (RGB[s["edge"]][tone], "edge", 1)
            elif ds <= spine_band:
                tone = 1 if border else (4 if ds < 0.9 and y < 30 else 2)
                grid[y][x] = (RGB[s["spine"]][tone], "spine", 3)
            else:
                bt = s["body_tone"]
                # soft fuller line along the middle of the body, a light band on the edge side
                mid = abs(ds - de) < 0.6 and w > 5.0 and 0.08 < tt < 0.78
                tone = bt - 1 if mid else (bt + 1 if de < edge_band + 1.6 else bt)
                if border:
                    tone = 1
                role = "fuller" if mid else "body"
                grid[y][x] = (RGB[s["body"]][tone], role, 2)
    # a few highlight texels on the spine rim (upper curve), never more than one per 6 texels
    hi = RGB[s["spine"]][5]
    for i, (x, y) in enumerate(sp[20:150:22]):
        xi, yi = int(x), int(y) + 1
        if 0 <= yi < N and grid[yi][xi] and grid[yi][xi][1] == "spine":
            grid[yi][xi] = (hi, "spine", 3)
    return grid


# ------------------------------------------------------------------------------------------------ atlas
class Atlas:
    """Left half: the blade sprite. Right half: shelf-packed painted faces of staff, rings, collar, pommel."""

    def __init__(self):
        self.img = Image.new("RGBA", ATLAS, (0, 0, 0, 0))
        self.glow = Image.new("RGBA", ATLAS, (0, 0, 0, 0))
        self.x, self.y, self.row_h = 64, 0, 0
        self.cache = {}

    def alloc(self, w, h):
        if self.x + w > ATLAS[0]:
            self.x, self.y, self.row_h = 64, self.y + self.row_h, 0
        if self.y + h > ATLAS[1]:
            raise RuntimeError("scythe atlas full")
        pos = (self.x, self.y)
        self.x += w
        self.row_h = max(self.row_h, h)
        return pos

    def face(self, w, h, fn, key):
        """fn(i, j) -> (rgb, glow) at texel column i, row j; cached by key; returns (u, v, w, h)."""
        if key in self.cache:
            return self.cache[key]
        x0, y0 = self.alloc(w, h)
        for j in range(h):
            for i in range(w):
                c, g = fn(i, j)
                self.img.putpixel((x0 + i, y0 + j), tuple(c) + (255,))
                if g:
                    self.glow.putpixel((x0 + i, y0 + j), tuple(c) + (255,))
        rect = (x0, y0, w, h)
        self.cache[key] = rect
        return rect


# ------------------------------------------------------------------------------------------------ geometry
class Builder:
    def __init__(self):
        gx = HEAD[0] + GRIP_T * (BUTT[0] - HEAD[0])
        gy = HEAD[1] + GRIP_T * (BUTT[1] - HEAD[1])
        self.gx, self.gy = int(gx) + 0.5, int(gy) + 0.5
        self.cubes, self.portal = [], []

    def item(self, x, y):
        return (GRIP_PX[0] + (x - self.gx) * TEXEL, GRIP_PX[1] + (self.gy - y) * TEXEL)

    @staticmethod
    def uvmap(faces):
        uv = {}
        for f, (u, v, w, h) in faces.items():
            uv[f] = {"uv": [u, v], "uv_size": [w, h]}
        if "south" in faces and "north" not in faces:
            u, v, w, h = faces["south"]
            uv["north"] = {"uv": [u + w, v], "uv_size": [-w, h]}
        return uv

    def rect(self, x0, y0, x1, y1, z0, z1, faces, portal=False):
        """Axis-aligned box over the sprite rect [x0, x1) x [y0, y1) (texels), depth z0..z1 in item px."""
        (ax, ay), (bx, by) = self.item(x0, y1), self.item(x1, y0)
        cube = {"origin": [r4(8 - bx), r4(ay - 8), r4(z0)], "size": [r4(bx - ax), r4(by - ay), r4(z1 - z0)],
                "uv": self.uvmap(faces)}
        (self.portal if portal else self.cubes).append(cube)

    def bar(self, a, b, half_w, depth, faces, z0=None):
        """Box along the sprite segment a -> b, half_w texels to each side, depth in item px (centred)."""
        ax_s = unit((b[0] - a[0], b[1] - a[1]))
        ax_i = (ax_s[0], -ax_s[1])
        theta = math.degrees(math.atan2(ax_i[1], ax_i[0]))
        P = self.item(*a)
        length = math.hypot(b[0] - a[0], b[1] - a[1]) * TEXEL
        hw = half_w * TEXEL
        c0 = -depth / 2 if z0 is None else z0
        cube = {"origin": [r4(8 - (P[0] + length)), r4(P[1] - hw - 8), r4(c0)],
                "size": [r4(length), r4(2 * hw), r4(depth)],
                "pivot": [r4(8 - P[0]), r4(P[1] - 8), 0], "rotation": [0, 0, r4(theta)],
                "uv": self.uvmap(faces)}
        self.cubes.append(cube)


def greedy(cells):
    """cells: set of (x, y) -> list of rectangles (x0, y0, x1, y1): row runs merged downwards."""
    left = set(cells)
    rects = []
    for y in range(N):
        x = 0
        while x < N:
            if (x, y) not in left:
                x += 1
                continue
            x1 = x
            while (x1, y) in left:
                x1 += 1
            y1 = y + 1
            while all((i, y1) in left for i in range(x, x1)):
                y1 += 1
            for yy in range(y, y1):
                for i in range(x, x1):
                    left.discard((i, yy))
            rects.append((x, y, x1, y1))
            x = x1
    return rects


def build_kind(kind, assets):
    s = SETS[kind]
    glow = s["glow"]
    atlas = Atlas()
    B = Builder()
    grid = paint_blade(kind)

    # sprite into the left half (+ glowmask)
    for y in range(N):
        for x in range(N):
            g = grid[y][x]
            if g is None:
                continue
            c, role, _ = g
            atlas.img.putpixel((x, y), c + (255,))
            if role in glow:
                atlas.glow.putpixel((x, y), c + (255,))

    # ---- blade: extruded per depth class
    depth_px = {3: 1.0, 2: 0.6, 1: 0.3}
    for cls, d in depth_px.items():
        cells = {(x, y) for y in range(N) for x in range(N) if grid[y][x] and grid[y][x][2] == cls}
        for x0, y0, x1, y1 in greedy(cells):
            w, h = x1 - x0, y1 - y0
            faces = {"south": (x0, y0, w, h),
                     "up": (x0, y0, w, 1), "down": (x0, y1 - 1, w, 1),
                     "east": (x0, y0, 1, h), "west": (x1 - 1, y0, 1, h)}
            B.rect(x0, y0, x1, y1, -d / 2, d / 2, faces)
    if s.get("portal"):
        # end-portal inlay over the fuller, a hair proud of both body faces
        cells = {(x, y) for y in range(N) for x in range(N) if grid[y][x] and grid[y][x][1] == "fuller"}
        for x0, y0, x1, y1 in greedy(cells):
            faces = {"south": (x0, y0, x1 - x0, y1 - y0)}
            B.rect(x0, y0, x1, y1, -0.53, 0.53, faces, portal=True)

    # ---- staff parts (boxes along the staff axis)
    ax = unit((HEAD[0] - BUTT[0], HEAD[1] - BUTT[1]))
    L = math.hypot(HEAD[0] - BUTT[0], HEAD[1] - BUTT[1])

    def at(t):   # t: 0 head .. 1 butt
        return (HEAD[0] - ax[0] * t * L, HEAD[1] - ax[1] * t * L)

    def tone_face(ramp, w, h, across, key, glow_role=None, along=None):
        """Face painted with tone bands across its height (across[j]) and an optional pattern along it."""
        rgb = RGB[ramp]

        def fn(i, j):
            t = across[min(len(across) - 1, j * len(across) // max(1, h))]
            if along:
                t = along(i, j, t)
            return rgb[max(0, min(5, t))], glow_role in glow
        return atlas.face(w, h, fn, key)

    def part(t0, t1, half_w, depth, ramp, key, across=(1, 3, 4, 3, 2), along=None, glow_role=None):
        a, b = at(t0), at(t1)
        ln = max(1, round(abs(t1 - t0) * L))
        wd = max(1, round(2 * half_w))
        dp = max(1, round(depth / TEXEL))
        front = tone_face(ramp, ln, wd, across, key + "f", glow_role, along)
        side = tone_face(ramp, ln, dp, (2, 3, 2), key + "s", glow_role, along)
        end = tone_face(ramp, dp, wd, (2, 3, 2), key + "e", glow_role)
        # box runs head -> butt, so "up" is the upper long side
        B.bar(b, a, half_w, depth, {"south": front, "up": side, "down": side, "east": end, "west": end})

    # shaft: plain, a faint lighter line every 9 texels (wood grain / forged bands), no noise
    part(0.02, 1.0, 1.0, 1.0, s["staff"], "shaft",
         along=lambda i, j, t: t + (1 if i % 9 == 4 and t >= 3 else 0))
    for k, tr in enumerate((0.34, 0.6)):
        part(tr, tr + 0.03, 1.4, 1.4, s["ring"], f"ring{k}", across=(1, 3, 4, 3, 1))
    # grip wrap: diagonal bands
    part(0.76, 0.95, 1.25, 1.25, s["wrap"], "wrap", across=(2, 3, 3, 2),
         along=lambda i, j, t: t + (1 if (i + j) % 4 < 2 else -1))
    # pommel: cap + short point
    part(0.985, 1.03, 1.5, 1.5, s["ring"], "pommel", across=(1, 3, 4, 3, 1))
    part(1.03, 1.06, 0.8, 0.8, s["ring"], "pommelpt", across=(2, 4, 2))
    # collar at the head: block in the head material with ring trim, gem on both faces
    part(-0.06, 0.06, 2.0, 1.7, s["head"], "collar", across=(1, 2, 3, 4, 3, 3, 2))
    part(0.06, 0.08, 1.6, 1.5, s["ring"], "collartrim", across=(1, 3, 4, 3, 1))
    gem = RGB[s["gem"]]
    gem_rect = atlas.face(3, 3, lambda i, j: (gem[[[3, 4, 3], [4, 5, 4], [2, 3, 2]][j][i]], "gem" in glow), "gem")
    side_gem = atlas.face(2, 3, lambda i, j: (gem[2 + (j == 1)], "gem" in glow), "gemside")
    a, b = at(-0.03), at(0.03)
    B.bar(b, a, 1.5, 1.9, {"south": gem_rect, "up": side_gem, "down": side_gem, "east": side_gem,
                           "west": side_gem})

    # ---- write
    item = f"{kind}_scythe"
    atlas.img.save(assets / f"textures/item/{item}.png")
    glow_path = assets / f"textures/item/{item}_glowmask.png"
    if atlas.glow.getbbox() is not None:
        atlas.glow.save(glow_path)
    elif glow_path.exists():
        glow_path.unlink()
    pivot = [r4(8 - GRIP_PX[0]), r4(GRIP_PX[1] - 8), 0]
    bones = [{"name": "scythe", "pivot": pivot, "cubes": B.cubes}]
    if B.portal:
        bones.append({"name": "portal", "parent": "scythe", "pivot": pivot, "cubes": B.portal})
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{item}", "texture_width": ATLAS[0], "texture_height": ATLAS[1],
                        "visible_bounds_width": 4, "visible_bounds_height": 3.5, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}
    (assets / f"geo/{item}.geo.json").write_text(json.dumps(geo, separators=(",", ":")) + "\n", encoding="utf-8")
    model_path = assets / f"models/item/{item}.json"
    if model_path.exists():
        model = json.loads(model_path.read_text(encoding="utf-8"))
        model["credit"] = "UMR reaper scythes: generated by tools/item_art/build_scythes.py"
        model["display"]["firstperson_righthand"] = FIRST_PERSON
        r = FIRST_PERSON["rotation"]
        model["display"]["firstperson_lefthand"] = dict(FIRST_PERSON, rotation=[r[0], -r[1], -r[2]])
        model["display"]["thirdperson_righthand"] = THIRD_PERSON
        r = THIRD_PERSON["rotation"]
        model["display"]["thirdperson_lefthand"] = dict(THIRD_PERSON, rotation=[r[0], -r[1], -r[2]])
        model_path.write_text(json.dumps(model, indent=1) + "\n", encoding="utf-8")
    cols = len({c[:3] for _, c in atlas.img.getcolors(1 << 16) if c[3]})
    return len(B.cubes) + len(B.portal), cols


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", type=Path, default=ASSETS)
    ap.add_argument("--overwrite-original", action="store_true")
    a = ap.parse_args()
    if not a.overwrite_original:
        raise SystemExit("build_scythes.py would replace the original scythes; pass --overwrite-original if you mean it")
    for sub in ("textures/item", "geo"):
        (a.assets / sub).mkdir(parents=True, exist_ok=True)
    for kind in KINDS:
        n, cols = build_kind(kind, a.assets)
        print(f"{kind}_scythe: {n} cubes, {cols} atlas colours")


if __name__ == "__main__":
    main()
