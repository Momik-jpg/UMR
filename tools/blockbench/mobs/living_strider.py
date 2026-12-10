"""Lava Strider (Lava-Schreiter, V2 10.12.2026): Core's replacement for the vanilla strider.

Built like the Living Polar Bear and the Living Bat: the vanilla strider's own colours and markings
(strider.png / strider_cold.png / strider_saddle.png, sampled through surface.VanillaModel from the
1.20.1 StriderModel cubes), redrawn at 2 texels per model pixel with real shape added:

* body on the vanilla 16 x 14 x 16 (rider height and hitbox 0.9 x 1.7 stay), a lit top edge and a
  shaded belly so the block reads round;
* the face keeps the vanilla frown and the small eyes, drawn sharp: lid, white, pupil, glint; short
  brow ledges over the eyes give it depth;
* legs split at the knee (upper / lower) into a broad ash foot with three toes; the grey ash of the
  vanilla legs climbs up from the foot;
* three rows of bristles per side (planes, as in vanilla): separate curled strands, red at the root,
  tan in the middle, cream at the tip, like the vanilla strands;
* the vanilla saddle as an overlay on the body (inflated 0.5 like vanilla's saddle layer),
  transparent without a saddle.

Variants share one UV layout: ``_cold`` (strider_cold colours), ``_saddled``, ``_cold_saddled``.
No glowmask: vanilla striders do not glow (and GeckoLib refuses empty variant glowmasks).

Motion: long strides with a folding knee, the body rolls over the supporting leg (vanilla sways),
bristles lag behind. Idle breathes, bristles drift in the heat. ``shiver`` (cold): hunched, fast
trembles, limp bristles. ``rescue``: bristles spread out, a hop. Hurt flinches, death topples.
"""
from __future__ import annotations

import math

from surface import VanillaModel, VanillaPart, hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

# vanilla StriderModel (1.20.1): body texOffs(0,0) box(-8,-6,-8,16,14,16) at (0,1,0); legs 4x16x4
PARTS = [
    VanillaPart("body", (0, 0), (-8, -6, -8, 16, 14, 16), pivot=(0, 1, 0)),
    VanillaPart("leg_left", (0, 55), (-2, 0, -2, 4, 16, 4), pivot=(4, 8, 0)),
    VanillaPart("leg_right", (0, 32), (-2, 0, -2, 4, 16, 4), pivot=(-4, 8, 0)),
]

# strand ramps (vanilla strider bristle colours): root, root shade, middle, tip, tip highlight
STRAND_WARM = ["#ae3e3e", "#8c2f31", "#cda886", "#f6e0bf", "#fbeedb"]
STRAND_COLD = ["#886478", "#6b4a5d", "#cda886", "#f6e0bf", "#fbeedb"]
ASH = ["#3a363c", "#4f4a52", "#6f686f", "#8d878c"]
EYE_WHITE, PUPIL, GLINT = "#f4f0ea", "#140c0c", "#ffffff"

BRISTLES = (("top", 28.5, 50), ("mid", 24.0, 65), ("low", 19.5, 70))  # (row, pivot y, rise degrees, as vanilla)


def bones() -> list[Bone]:
    b = [Bone("root", None, (0, 0, 0)),
         Bone("body", "root", (0, 16, 0), cubes=[box(-8, 15, -8, 16, 14, 16),
                                                 box(-7.5, 20, -9, 3, 1, 1),   # brow ledges over the eyes
                                                 box(4.5, 20, -9, 3, 1, 1)]),
         Bone("saddle", "body", (0, 29, 0), cubes=[box(-8, 15, -8, 16, 14, 16, inflate=0.5)])]
    left = [Bone("leg_left", "root", (4, 16, 0), cubes=[box(2, 8, -2, 4, 8, 4)]),
            Bone("leg_left_lower", "leg_left", (4, 8, 0), cubes=[box(2, 1, -2, 4, 7, 4)]),
            Bone("foot_left", "leg_left_lower", (4, 1, 0), cubes=[box(1.5, 0, -2.5, 5, 1, 5),
                                                                  box(1.5, 0, -3.5, 1, 1, 1),   # three toes
                                                                  box(3.5, 0, -3.5, 1, 1, 1),
                                                                  box(5.5, 0, -3.5, 1, 1, 1)])]
    for row, y, rise in BRISTLES:
        left.append(Bone(f"bristle_{row}_left", "body", (8, y, -8), rotation=(0, 0, -rise),
                         cubes=[box(8, y, -8, 12, 0, 16)]))
    return b + left + mirror(left)


# ---------------------------------------------------------------- texture
def _i(v: float) -> int:
    return math.floor(v + 1e-4)


def _shade(c, f: float):
    r, g, b, a = c
    return (max(0, min(255, int(r * f))), max(0, min(255, int(g * f))), max(0, min(255, int(b * f))), a)


class Skin:
    def __init__(self, cold: bool, saddled: bool) -> None:
        self.cold, self.saddled = cold, saddled
        self.vm = VanillaModel("strider_cold.png" if cold else "strider.png", PARTS, tolerance=0.6)
        self.saddle_vm = VanillaModel("strider_saddle.png", PARTS[:1], tolerance=0.9)
        self.strand = STRAND_COLD if cold else STRAND_WARM

    def sample(self, p, n, only):
        c = self.vm.sample(p, n, only=only)
        if c is None:  # points just off the vanilla cubes (feet, ledges): nearest vanilla pixel anyway
            _, part, face, lp = self.vm.locate(p, n, only=only)
            u, v = part.texel(face, lp)
            img = self.vm.img
            c = img.getpixel((min(max(int(u), 0), img.size[0] - 1), min(max(int(v), 0), img.size[1] - 1)))
        return c

    # body ---------------------------------------------------------------------
    def body(self, p, n):
        x, y, z = p
        if z < -8 - 1e-3:  # brow ledges: the skin just above / below them, lit on top
            base = self.sample((x, y, -8), (0, 0, -1), ["body"])
            return _shade(base, 1.12 if n[1] > 0 else 0.8 if n[1] < 0 else 0.95)
        c = self.sample(p, n, ["body"])
        if n[2] < 0:
            eye = self.eye(x, y)
            if eye:
                return eye
        if n[1] > 0:  # top: a lit rim
            rim = max(abs(x), abs(z)) > 7.25
            return _shade(c, 1.12 if rim else 1.0)
        if n[1] < 0:
            return _shade(c, 0.7)
        row = 29 - y  # sides: lit top row, belly shadow at the bottom (reads rounder)
        f = 1.1 if row < 0.5 else 1.0 if row < 10 else 0.9 if row < 12.5 else 0.78
        return _shade(c, f)

    def eye(self, x: float, y: float):
        """The vanilla eyes, redrawn at 2 texels per pixel: dark lid, white, pupil towards the middle, glint."""
        c, r = _i((x + 8) * 2), _i((29 - y) * 2)  # 32 x 28 texels on the face
        a = min(c, 31 - c)  # mirrored: 0 at the outer edge
        if 17 <= r <= 19 and 2 <= a <= 5:  # vanilla eye pixels: face row 9, columns 1-2
            if r == 17:
                return _shade(self.sample((x, 20.4, -8), (0, 0, -1), ["body"]), 0.62)  # lid
            if a >= 4:
                return hexc(GLINT) if (r == 18 and a == 4) else hexc(PUPIL)
            return hexc(EYE_WHITE) if r == 18 else _shade(hexc(EYE_WHITE), 0.86)
        return None

    # legs ---------------------------------------------------------------------
    def leg(self, p, n, name: str):
        x, y, z = p
        side = "leg_left" if "_left" in name else "leg_right"
        if name.startswith("foot"):
            if z < -2.5 - 1e-3:  # toes
                return hexc(ASH[3] if n[1] > 0 else ASH[1])
            if n[1] < 0:
                return hexc(ASH[0])
            return hexc(ASH[2] if n[1] > 0 else ASH[1])
        c = self.sample(p, n, [side])
        if n[1] < 0:
            return _shade(c, 0.6)
        if "lower" in name and y > 7.0:
            return _shade(c, 0.82)  # knee crease
        if "lower" not in name and y < 9.0:
            return _shade(c, 1.08)  # knee cap, lit
        return c

    # bristles -----------------------------------------------------------------
    def bristle(self, p, n, name: str):
        x, y, z = p
        out = abs(x) - 8.0  # 0 at the body, 12 at the outer edge
        row = name.split("_")[1]
        salt = {"top": 0, "mid": 3, "low": 5}[row]
        # seven strands along the 16 px of the plane (vanilla spacing), each curls towards -z
        for k, z0 in enumerate((-6.5, -4.0, -1.5, 1.0, 3.5, 6.0, 7.5)):
            length = 8.0 + ((k * 5 + salt) % 4)  # 8 - 11 px
            if out > length:
                continue
            t = out / length
            centre = z0 - 2.0 * t * t  # the curl
            if abs(z - centre) <= 0.5:
                if t < 0.3:
                    tone = self.strand[0] if n[1] > 0 else self.strand[1]
                elif t < 0.72:
                    tone = self.strand[2]
                else:
                    tone = self.strand[4] if (t > 0.9 and n[1] > 0) else self.strand[3]
                return hexc(tone) if n[1] > 0 else _shade(hexc(tone), 0.85)
        return None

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

    # Walk (1.2 s): long strides, the knee folds while the foot swings forward, the body rolls over
    # the supporting leg and bobs at mid-stance; bristles flop a beat later.
    walk_p = 1.2
    walk = {"body": {"position": cycle(walk_p, 12, lambda ph: [0, -0.6 + 0.6 * abs(wave(ph)), 0]),
                     "rotation": cycle(walk_p, 12, lambda ph: [1.5 * wave(2 * ph), 3 * wave(ph, 0.25), 6 * wave(ph)])}}
    for side, off in (("left", 0.0), ("right", 0.5)):
        walk[f"leg_{side}"] = {"rotation": cycle(walk_p, 12, lambda ph, off=off: [28 * wave(ph, off), 0, 0])}
        walk[f"leg_{side}_lower"] = {"rotation": cycle(walk_p, 12, lambda ph, off=off: [22 * max(0.0, wave(ph, off - 0.2)), 0, 0])}
        walk[f"foot_{side}"] = {"rotation": cycle(walk_p, 12, lambda ph, off=off: [-14 * max(0.0, wave(ph, off - 0.1)), 0, 0])}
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

    hurt = {"body": {"rotation": kf({0: [0, 0, 0], 0.08: [-8, 6, -5], 0.18: [3, -4, 3], 0.3: [0, 0, 0]})}}
    hurt.update(_bristles(lambda i, s: kf({0: [0, 0, 0], 0.08: [0, 0, -s * 18], 0.18: [0, 0, s * 6], 0.3: [0, 0, 0]})))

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
}
