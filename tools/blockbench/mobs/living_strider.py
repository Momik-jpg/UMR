"""Lava Strider (Lava-Schreiter, V2 10.12.2026): Core's replacement for the vanilla strider.

Built like the Living Polar Bear and the Living Bat: the vanilla strider's own colours and markings
(strider.png / strider_cold.png / strider_saddle.png, sampled through surface.VanillaModel from the
1.20.1 StriderModel cubes), redrawn at 2 texels per model pixel with real shape added:

* body: the vanilla 16 x 15 x 16 block as one round, soft-cornered form (rider height and hitbox
  0.9 x 1.7 stay), mobs/_form.py;
* the vanilla face: small eyes under a heavy brow and the deep vanilla frown over a pouting lip
  (Momik: it should read as a mob);
* round legs with a knee, red above and ash grey below with one soft border, on a broad foot with
  three toes;
* three rows of hair per side: thick locks that taper and droop towards the tip, red at the root,
  tan in the middle, cream at the tip, like the vanilla strands;
* the vanilla saddle as an overlay on the body (half a pixel outside the body),
  transparent without a saddle.

Variants share one UV layout: ``_cold`` (strider_cold colours), ``_saddled``, ``_cold_saddled``.
No glowmask: vanilla striders do not glow (and GeckoLib refuses empty variant glowmasks).

Motion: long strides with a folding knee, the body rolls over the supporting leg (vanilla sways),
bristles lag behind. Idle breathes, bristles drift in the heat. ``shiver`` (cold): hunched, fast
trembles, limp bristles. ``rescue``: bristles spread out, a hop. Hurt flinches, death topples.
"""
from __future__ import annotations

import math
import zlib

from mobs._form import blob, column, egg, finish, light, loft
from mobs._fk_gait import Rig, plant_walk
from surface import VanillaModel, VanillaPart, hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

# vanilla StriderModel (1.20.1): body texOffs(0,0) box(-8,-6,-8,16,14,16) at (0,1,0); legs 4x16x4
PARTS = [
    VanillaPart("body", (0, 0), (-8, -6, -8, 16, 14, 16), pivot=(0, 1, 0)),
    VanillaPart("leg_left", (0, 55), (-2, 0, -2, 4, 16, 4), pivot=(4, 8, 0)),
    VanillaPart("leg_right", (0, 32), (-2, 0, -2, 4, 16, 4), pivot=(-4, 8, 0)),
]

# strand ramps (vanilla strider bristle colours): root, root shade, middle, tip, tip highlight
STRAND_WARM = ["#b8463f", "#d9785a", "#eeb985", "#f8dfbd", "#fff4e2"]
STRAND_COLD = ["#8e6a80", "#b08c96", "#d8bda4", "#efe0cc", "#fbf1e4"]
ASH = ["#3a363c", "#4f4a52", "#6f686f", "#8d878c"]
CLAW = "#221e22"  # blackened claw tips on the toes
EYE_WHITE, PUPIL, MOUTH = "#f2ede6", "#1a1010", "#4a1a1c"

BRISTLES = (("top", 27.5, 40), ("mid", 23.5, 55), ("low", 19.5, 68))  # (row, pivot y, rise degrees, as vanilla)

LOCK_LEN = {"top": 9, "mid": 10, "low": 8}
BODY = egg(21.5, 0, 8.4, 7.6, 8.3, 4.0)
SADDLE = egg(21.5, 0, 8.9, 8.1, 8.8, 4.0)


def _lock(y: float, z: float, length: float) -> list:
    """A thick lock of hair along +X: four pieces, thinner and lower towards the tip."""
    out, x = [], 6.5
    for share, thick, drop in ((0.38, 3, 0), (0.26, 2.5, 0.25), (0.2, 2, 0.75), (0.16, 1, 1.0)):
        ln = max(1.0, round((length + 1.5) * share * 2) / 2)
        out.append(box(x, y - thick / 2 - drop, z - thick / 2, ln, thick, thick))
        x += ln
    return out


def bones() -> list[Bone]:
    b = [Bone("root", None, (0, 0, 0)),
         Bone("body", "root", (0, 16, 0), cubes=[*loft(BODY, 14, 29, -8, 8, step=1),
                                                 # heavy brows over the small eyes and a pouting lower lip
                                                 # under the frown: the face gets depth instead of paint only
                                                 box(-6.5, 21, -8.75, 4, 1, 1.5), box(2.5, 21, -8.75, 4, 1, 1.5),
                                                 box(-4, 15.5, -8.5, 8, 1, 1.5), box(-3, 15, -8.25, 6, 1, 1.25)]),
         Bone("saddle", "body", (0, 29, 0), cubes=loft(SADDLE, 14, 29.5, -8.5, 8.5, step=1))]
    left = [Bone("leg_left", "root", (4, 16, 0), cubes=[*loft(column(0, [(7, 2.0), (11, 2.1), (16, 2.8)]), 8, 16, -3, 3, 4),
                                                        # the knee: a round bulge at the joint
                                                        *blob(4, 8.5, -0.25, 2.5, 1.75, 2.6)]),
            Bone("leg_left_lower", "leg_left", (4, 8, 0), cubes=loft(column(0, [(1, 2.2), (4, 1.8), (8, 2.0)]), 1, 8, -2.5, 2.5, 4)),
            Bone("foot_left", "leg_left_lower", (4, 1, 0), cubes=[
                box(2, 0, -2.5, 4, 1.5, 5), box(1.5, 0, -2, 5, 1, 4),
                # three round toes, the middle one longest; a heel spur behind
                box(1, 0, -3.75, 1.5, 1, 2), box(3.25, 0, -4.5, 1.5, 1, 2.25), box(5.5, 0, -3.75, 1.5, 1, 2), box(3.5, 0, 2.25, 1, 1, 1.25)])]
    for row, y, rise in BRISTLES:
        locks = []
        for z0 in (-4.5, 0, 4.5):  # three thick locks per row, the middle one longest
            locks += _lock(y, z0, LOCK_LEN[row] + (1.5 if z0 == 0 else 0))
        left.append(Bone(f"bristle_{row}_left", "body", (8, y, 0), rotation=(0, 0, -rise), cubes=locks))
    return b + left + mirror(left)


# ---------------------------------------------------------------- texture
def _i(v: float) -> int:
    return math.floor(v + 1e-4)


def _shade(c, f: float):
    r, g, b, a = c
    return (max(0, min(255, int(r * f))), max(0, min(255, int(g * f))), max(0, min(255, int(b * f))), a)


def _cells(a: float, b: float, size: float = 4.0):
    """Distance to the nearest and second nearest jittered cell centre in a 2D grid (deterministic)."""
    ia, ib = math.floor(a / size), math.floor(b / size)
    ds = []
    for da in (-1, 0, 1):
        for db in (-1, 0, 1):
            h = zlib.crc32(repr((ia + da, ib + db)).encode())
            ca = (ia + da + 0.2 + 0.6 * ((h & 255) / 255)) * size
            cb = (ib + db + 0.2 + 0.6 * (((h >> 8) & 255) / 255)) * size
            ds.append(math.hypot(a - ca, b - cb))
    ds.sort()
    return ds[0], ds[1]


def _crust(c, a: float, b: float, top: bool, ember: bool = True):
    """Cooled-lava crust over the back and upper flanks: plates of about 4 px with dark seams and a lit
    plate edge and a few warm ember glints in the top seams (not on the cold variant), fading out towards
    the belly (a strider lives in heat; vanilla is plain red here)."""
    fade = 1.0 if top else max(0.0, min(1.0, (b - 19) / 6))
    if fade <= 0:
        return c
    d1, d2 = _cells(a + 0.25, b + 0.25)
    gap = d2 - d1
    if gap < 0.55:  # the seam: dark, with a warm ember glint where it runs deepest
        if ember and gap < 0.3 and top and zlib.crc32(repr((math.floor(a / 3), math.floor(b / 3))).encode()) % 5 < 2:
            return (214, 96, 44, c[3])
        return _shade(c, 1 - 0.3 * fade)
    if gap < 1.1:
        return _shade(c, 1 + 0.1 * fade)
    return c


class Skin:
    def __init__(self, cold: bool, saddled: bool) -> None:
        self.cold, self.saddled = cold, saddled
        self.vm = VanillaModel("strider_cold.png" if cold else "strider.png", PARTS, tolerance=0.6)
        self.saddle_vm = VanillaModel("strider_saddle.png", PARTS[:1], tolerance=0.9)
        self.strand = STRAND_COLD if cold else STRAND_WARM
        self.mean = None

    def sample(self, p, n, only):
        c = self.vm.sample(p, n, only=only)
        if c is None:  # points just off the vanilla cubes (feet, ledges): nearest vanilla pixel anyway
            _, part, face, lp = self.vm.locate(p, n, only=only)
            u, v = part.texel(face, lp)
            img = self.vm.img
            c = img.getpixel((min(max(int(u), 0), img.size[0] - 1), min(max(int(v), 0), img.size[1] - 1)))
        return c

    # body ---------------------------------------------------------------------
    def calm(self, c):
        """Vanilla skin with the mottling halved: friendlier and cleaner at 2 texels per pixel."""
        if self.mean is None:
            px = [self.vm.img.getpixel((u, v)) for u in range(0, 64) for v in range(16, 30)]
            px = [q for q in px if q[3] > 0]
            self.mean = tuple(sum(q[i] for q in px) // len(px) for i in range(3))
        return tuple(int(c[i] * 0.5 + self.mean[i] * 0.5) for i in range(3)) + (c[3],)

    def body(self, p, n):
        x, y, z = p
        if z < -4:
            face = self.face(x, y, z)
            if face:
                return face
        # the flanks are unrolled round the body, the back is seen from above: no seams on the steps
        top = y > 27.5
        a, b = (x, z) if top else (math.atan2(x, -z) * 8.5, y)
        c = _crust(self.skin((a + 200) % 12 - 6, b if not top else 20 + (b + 8) / 2), a, b, top, ember=not self.cold)
        return _shade(c, 1.12 if y > 27 else 1.05 if y > 18 else 0.95)

    def skin(self, x: float, y: float):
        """Plain face skin (vanilla noise) from the clean forehead rows, for repainting the lower face."""
        return self.calm(self.sample((x, 26.5 - ((29 - y) % 2.0), -8), (0, 0, -1), ["body"]))

    def face(self, x: float, y: float, z: float):
        """Small eyes (white outside, pupil inside) in the shade of the brows, the deep vanilla frown
        with its corners pulled down, a lit lip below it."""
        ax = abs(x)
        if z < -8 and y > 20.9:
            return _shade(self.skin(x, y), 1.0 if y > 21.5 else 0.8)   # brow
        if z < -8 and y < 16.6:
            return _shade(self.skin(x, y), 1.25)                        # lip
        if 19 < y < 21 and 3 < ax < 5.5:
            return hexc(PUPIL) if ax < 4.5 else hexc(EYE_WHITE)
        if 17 < y < 18 and ax < 4.5 or 16 < y < 17.5 and 4.5 < ax < 5.5:
            return hexc(MOUTH)
        return None

    # legs ---------------------------------------------------------------------
    def leg(self, p, n, name: str):
        x, y, z = p
        if name.startswith("foot"):
            if z < -2.5 or z > 2.5:  # toes and heel spur: dark claw tips
                return hexc(CLAW if z < -3.25 or z > 3 else ASH[2])
            return hexc(ASH[2] if y > 0.5 else ASH[1])
        if y < 6.2 + 0.9 * math.sin(math.atan2(z, x - math.copysign(4, x)) * 3):  # ash climbs up from the foot
            return hexc(ASH[1] if y < 3 + 0.6 * math.sin(math.atan2(z, x - math.copysign(4, x)) * 2) else ASH[2])
        c = self.skin(x, 24)
        return _shade(c, 1.12 if 7.5 < y < 9.5 else 0.9)

    # bristles -----------------------------------------------------------------
    def bristle(self, p, n, name: str):
        """Warm red at the root, peach in the middle, cream at the tip."""
        t = (abs(p[0]) - 8.0) / (LOCK_LEN[name.split("_")[1]] + 0.5)
        t += 0.05 * math.sin(p[1] * 3 + p[2] * 2)
        return hexc(self.strand[0 if t < 0.16 else 1 if t < 0.36 else 2 if t < 0.62 else 3 if t < 0.85 else 4])

    # saddle -------------------------------------------------------------------
    def saddle(self, p, n):
        if not self.saddled:
            return None
        return self.saddle_vm.sample(p, n, only=["body"])

    def paint(self, bone: str, p, n):
        if bone == "saddle":
            return self.saddle(p, n)
        if bone.startswith("bristle"):
            return self.bristle(p, n, bone)
        if bone.startswith(("leg", "foot")):
            return self.leg(p, n, bone)
        return self.body(p, n)


def _mat(cold: bool, saddled: bool):
    return [("*", surface_material(Skin(cold, saddled).paint))]


# ---------------------------------------------------------------- animation
def _bristles(fn) -> dict:
    out = {}
    for i, (row, _, _) in enumerate(BRISTLES):
        # s * positive value lowers the bristle on both sides
        for side, s in (("left", 1), ("right", -1)):
            out[f"bristle_{row}_{side}"] = {"rotation": fn(i, s)}
    return out


def clips() -> dict:
    # Idle (3 s): slow breathing, bristles drift in the heat haze, one after another.
    idle_p = 3.0
    idle = {"body": {"position": cycle(idle_p, 12, lambda ph: [0, 0.25 * wave(ph), 0]),
                     "rotation": cycle(idle_p, 12, lambda ph: [0.8 * wave(ph, 0.25), 0, 0.6 * wave(ph)])}}
    idle.update(_bristles(lambda i, s: cycle(idle_p, 12, lambda ph, i=i, s=s: [2 * wave(ph, 0.2 * i), 0, s * 5 * wave(ph, 0.15 * i + 0.1)])))
    # the long legs carry the breathing: knees give a little as the body sinks, the weight drifts
    # from one leg to the other with the roll, the feet stay planted (ankle counters the knee)
    for side, s in (("left", 1), ("right", -1)):
        idle[f"leg_{side}"] = {"rotation": cycle(idle_p, 12, lambda ph, s=s: [-1.5 * (1 - wave(ph, 0.25)), 0, 0.8 * s * wave(ph)])}
        idle[f"leg_{side}_lower"] = {"rotation": cycle(idle_p, 12, lambda ph: [3 * (1 - wave(ph, 0.25)), 0, 0])}
        idle[f"foot_{side}"] = {"rotation": cycle(idle_p, 12, lambda ph, s=s: [-1.5 * (1 - wave(ph, 0.25)), 0, -0.8 * s * wave(ph)])}

    # Walk (0.8 s): long strides, the knee folds while the foot swings forward, the planted sole stays
    # where it touches the lava while the hips ride over it (LivingStriderEntity's ``umrClipGroundSpeed``);
    # the body rolls over the supporting leg and bobs at mid-stance; bristles flop a beat later.
    walk_p = 0.8
    walk = {"body": {"rotation": cycle(walk_p, 12, lambda ph: [1.5 * wave(2 * ph), 3 * wave(ph, 0.25), 6 * wave(ph)])}}
    plant_walk(Rig(bones()), walk, {f"leg_{side}": (f"leg_{side}_lower", f"foot_{side}") for side in ("left", "right")},
               walk_p, duty=0.55, stride=14.0, phases={"leg_left": 0.75, "leg_right": 0.25},
               bend={"leg_left": 1, "leg_right": 1}, fold=48, steps=20)
    walk.update(_bristles(lambda i, s: cycle(walk_p, 12, lambda ph, i=i, s=s: [4 * wave(2 * ph, 0.1 * i), 0, s * (8 * wave(ph, 0.3 + 0.08 * i) - 2)])))

    # Shiver (cold, 0.5 s loop): hunched, fast small trembles, bristles hang limp.
    sh_p = 0.5
    shiver = {"body": {"position": cycle(sh_p, 10, lambda ph: [0.25 * wave(3 * ph), -1.0, 0]),
                       "rotation": cycle(sh_p, 10, lambda ph: [2, 0, 1.5 * wave(5 * ph)])}}
    for side in ("left", "right"):
        shiver[f"leg_{side}"] = {"rotation": cycle(sh_p, 10, lambda ph: [-6, 0, 0])}
        shiver[f"leg_{side}_lower"] = {"rotation": cycle(sh_p, 10, lambda ph: [12, 0, 0])}
        shiver[f"foot_{side}"] = {"rotation": cycle(sh_p, 10, lambda ph: [-6, 0, 0])}
    shiver.update(_bristles(lambda i, s: cycle(sh_p, 10, lambda ph, i=i, s=s: [0, 0, s * (12 - 2 * i + 2 * wave(4 * ph, 0.2 * i))])))

    # Rescue (0.8 s): the bristles spread out, a hop, then everything settles.
    rescue = {"body": {"position": kf({0: [0, 0, 0], 0.12: [0, -1, 0], 0.3: [0, 2.5, 0], 0.5: [0, -0.5, 0], 0.8: [0, 0, 0]}),
                       "rotation": kf({0: [0, 0, 0], 0.12: [4, 0, 0], 0.3: [-6, 0, 0], 0.5: [2, 0, 0], 0.8: [0, 0, 0]})}}
    for side in ("left", "right"):
        rescue[f"leg_{side}_lower"] = {"rotation": kf({0: [0, 0, 0], 0.12: [18, 0, 0], 0.3: [0, 0, 0], 0.5: [10, 0, 0], 0.8: [0, 0, 0]})}
    rescue.update(_bristles(lambda i, s: kf({0: [0, 0, 0], 0.15: [0, 0, s * (28 + 6 * i)], 0.4: [0, 0, s * (20 + 6 * i)],
                                             0.6: [0, 0, s * 4], 0.8: [0, 0, 0]})))

    # Attack (not used by the AI, a defensive bump for completeness): rear back, shove with the brow.
    attack = {"body": {"rotation": kf({0: [0, 0, 0], 0.15: [-10, 0, 0], 0.3: [12, 0, 0], 0.5: [0, 0, 0]}),
                       "position": kf({0: [0, 0, 0], 0.15: [0, 0, 1.5], 0.3: [0, 0, -2], 0.5: [0, 0, 0]})}}
    for side in ("left", "right"):  # knees bend to load the shove, then push the body forward
        attack[f"leg_{side}"] = {"rotation": kf({0: [0, 0, 0], 0.15: [-8, 0, 0], 0.3: [10, 0, 0], 0.5: [0, 0, 0]})}
        attack[f"leg_{side}_lower"] = {"rotation": kf({0: [0, 0, 0], 0.15: [16, 0, 0], 0.3: [2, 0, 0], 0.5: [0, 0, 0]})}
        attack[f"foot_{side}"] = {"rotation": kf({0: [0, 0, 0], 0.15: [-8, 0, 0], 0.3: [-10, 0, 0], 0.5: [0, 0, 0]})}
    attack.update(_bristles(lambda i, s: kf({0: [0, 0, 0], 0.15: [0, 0, s * (14 + 4 * i)], 0.3: [0, 0, -s * 10], 0.5: [0, 0, 0]})))

    hurt = {"body": {"rotation": kf({0: [0, 0, 0], 0.08: [-8, 6, -5], 0.18: [3, -4, 3], 0.3: [0, 0, 0]})}}
    hurt.update(_bristles(lambda i, s: kf({0: [0, 0, 0], 0.08: [0, 0, -s * 18], 0.18: [0, 0, s * 6], 0.3: [0, 0, 0]})))
    for side, s in (("left", 1), ("right", -1)):  # the knees buckle under the hit and spring back
        hurt[f"leg_{side}_lower"] = {"rotation": kf({0: [0, 0, 0], 0.08: [12, 0, 0], 0.18: [-3, 0, 0], 0.3: [0, 0, 0]})}
        hurt[f"foot_{side}"] = {"rotation": kf({0: [0, 0, 0], 0.08: [-6, 0, 0], 0.3: [0, 0, 0]})}

    # Death (1.0 s): the knees give way, the body tips onto its side; the bristles go limp.
    death = {"root": {"rotation": kf({0: [0, 0, 0], 0.3: [0, 0, 8], 0.6: [0, 0, 88], 0.7: [0, 0, 84], 1.0: [0, 0, 86]}),
                      "position": kf({0: [0, 0, 0], 0.3: [0, -3, 0], 0.6: [0, -6, 0], 1.0: [0, -6, 0]})}}
    for side in ("left", "right"):
        death[f"leg_{side}"] = {"rotation": kf({0: [0, 0, 0], 0.3: [-20, 0, 0], 1.0: [-25, 0, 0]})}
        death[f"leg_{side}_lower"] = {"rotation": kf({0: [0, 0, 0], 0.3: [40, 0, 0], 1.0: [35, 0, 0]})}
    death.update(_bristles(lambda i, s: kf({0: [0, 0, 0], 0.6: [0, 0, s * 8], 1.0: [0, 0, s * 14]})))

    return {"idle": clip(idle_p, idle, loop=True), "walk": clip(walk_p, walk, loop=True),
            "shiver": clip(sh_p, shiver, loop=True), "rescue": clip(0.8, rescue), "attack": clip(0.5, attack),
            "hurt": clip(0.3, hurt), "death": clip(1.0, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Lava Strider", "name_de": "Lava-Schreiter", "faction": "Living",
    "summary": "Core-Ersatz für den Schreiter in den Vanilla-Farben, neu aufgebaut: Knie, Aschefüsse mit Zehen, einzelne gelockte Borsten, schärferes Gesicht, Vanilla-Sattel. Rettet Gegenstände und den gestürzten Reiter aus der Lava, wartet nach dem Absteigen und lässt dich vom Sattel aus in der Lava fischen.",
    "abilities": ["Lavataxi: schneller, Reiter brennt nicht", "Rettet Gegenstände aus der Lava",
                  "Fängt den gestürzten Reiter auf", "Wartet nach dem Absteigen", "Lava-Fischen vom Sattel"],
    "sounds": ["entity.strider.*"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 3),
    "density": 2,
    "materials": _mat(False, False),
    "texture_variants": {"_cold": _mat(True, False), "_saddled": _mat(False, True), "_cold_saddled": _mat(True, True)},
    "triggers": ["rescue"],
    "min_contrast": (68.7, "vanilla strider.png itself measures p5-p95 = 68.7 (red skin, no glow); this one must not be flatter"),
    "post_geo": finish, "details": light(1.4, 1.0, shadow=False, skip=("saddle",), folds=True, warm=0.1),
}
