"""Lava Strider (Lava-Schreiter, 10.12.2026): Core's replacement for the vanilla strider.

Build (faces -Z, left = +X), on the vanilla strider's proportions so the rider and the hitbox
(0.9 x 1.7) stay where players expect them: a 16 x 14 x 16 body on two long legs, the legs split
at the knee and ending in a broad foot, a protruding brow over two ember eyes and a thick lower
lip. Three rows of bristles hang from each side (planes, as in vanilla); every strand ends in a
glowing tip. Lava veins run over the hide and glow (glowmask) while the strider is warm.

Texture variants share one UV layout: ``_cold`` (out of lava: purple-grey, veins dark, no glow),
``_saddled`` and ``_cold_saddled``. The saddle is part of the model and transparent without a
saddle, so the rider sits on real leather.

Motion: the long legs stride with a folding knee and the body rolls over the supporting leg
(vanilla striders sway); bristles lag behind. Idle breathes and lets the bristles drift as if in
hot air. ``shiver`` (cold) trembles with drooping bristles. ``rescue`` flares the bristles and hops
when the strider catches items or its rider from the lava. Hurt flinches, death topples.
"""
from __future__ import annotations

import math

from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

# ---------------------------------------------------------------- palette (dark -> light)
WARM = ["#2a0a0e", "#3f1015", "#57171b", "#6e1f21", "#862a27", "#9e372e", "#b64a36", "#cc6340"]
COLD = ["#1c1424", "#281d33", "#352741", "#43324f", "#523e5d", "#634c6c", "#755c7c", "#8a6f8e"]
VEIN_HOT, VEIN_CORE, VEIN_RIM = "#ff8a1e", "#ffd45a", "#c2401c"
VEIN_COLD, VEIN_COLD_RIM = "#150f1b", "#21182a"
EYE_WARM, EYE_WARM_LIT, PUPIL = "#ffb33a", "#fff0a0", "#1a0505"
EYE_COLD, EYE_COLD_LIT = "#8c7a96", "#b8a8c0"
LIP_WARM, LIP_COLD, MOUTH = "#4a1216", "#2e2238", "#120406"
TIP_HOT, TIP_CORE, TIP_COLD = "#ff9b30", "#ffd76a", "#a48aa8"
SADDLE = ["#2d1a0e", "#46291a", "#5e3a24", "#7a4e30", "#966640"]
STEEL, STEEL_LIT = "#8a8f96", "#d2d6dc"

BRISTLES = (("top", 28.5, 42), ("mid", 24.0, 60), ("low", 19.5, 74))  # (row, pivot y, droop degrees)


def bones() -> list[Bone]:
    b = [Bone("root", None, (0, 0, 0)),
         Bone("body", "root", (0, 16, 0), cubes=[box(-8, 15, -8, 16, 14, 16),
                                                 box(-7, 27, -9, 14, 2, 1),      # brow over the eyes
                                                 box(-5, 17, -9, 10, 2, 1)]),    # thick lower lip
         Bone("saddle", "body", (0, 29, 0), cubes=[box(-5, 29, -4, 10, 1, 10),   # seat
                                                   box(-4, 30, 4, 8, 1, 2),      # cantle
                                                   box(8, 21, -1, 1, 8, 2),      # girth straps
                                                   box(-9, 21, -1, 1, 8, 2)])]
    left = [Bone("leg_left", "root", (4, 16, 0), cubes=[box(2, 8, -2, 4, 8, 4)]),
            Bone("leg_left_lower", "leg_left", (4, 8, 0), cubes=[box(2.25, 1, -1.75, 3, 7, 3)]),
            Bone("foot_left", "leg_left_lower", (4, 1, 0), cubes=[box(1.5, 0, -3, 5, 1, 5)])]
    for row, y, droop in BRISTLES:
        # a positive geo Z rotation lowers a +X plane (toolkit convention, checked in the client)
        left.append(Bone(f"bristle_{row}_left", "body", (8, y, -8), rotation=(0, 0, droop),
                         cubes=[box(8, y, -8, 12, 0, 16)]))
    return b + left + mirror(left)


# ---------------------------------------------------------------- texture
def _i(v: float) -> int:
    return math.floor(v + 1e-4)


def _voronoi_edge(p, cell: float, salt: int) -> float:
    """F2 - F1 of a jittered 3D lattice (in cells): small values trace a crack network that flows over
    cube edges."""
    q = [c / cell for c in p]
    base = [math.floor(c) for c in q]
    d1 = d2 = 9.0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k = (base[0] + dx, base[1] + dy, base[2] + dz)
                c = [k[i] + 0.5 + (hash01(k[0], k[1], k[2], i, salt) - 0.5) * 0.8 for i in range(3)]
                d = math.dist(q, c)
                if d < d1:
                    d1, d2 = d, d1
                elif d < d2:
                    d2 = d
    return d2 - d1


class Skin:
    def __init__(self, cold: bool, saddled: bool) -> None:
        self.cold, self.saddled = cold, saddled
        self.ramp = COLD if cold else WARM

    def tone(self, t: int):
        return hexc(self.ramp[max(0, min(len(self.ramp) - 1, t))])

    # hide with veins -------------------------------------------------------------
    def hide(self, p, n, base: int, veins: bool = True):
        x, y, z = p
        t = base + (0 if n[1] > 0 else -2 if n[1] < 0 else 0)
        # warts: a sparse, ordered pattern of lit bumps with a shadow below
        h = hash01(_i(x * 2), _i(y * 2), _i(z * 2), 7)
        if h > 0.93:
            t += 1
        elif h < 0.05:
            t -= 1
        if veins and n[1] >= 0:
            e = _voronoi_edge(p, 6.0, 3)
            if e < 0.05:
                if self.cold:
                    return hexc(VEIN_COLD)
                return hexc(VEIN_CORE if e < 0.02 else VEIN_HOT), True
            if e < 0.1:
                return hexc(VEIN_COLD_RIM) if self.cold else hexc(VEIN_RIM)
        return self.tone(t)

    def body(self, p, n):
        x, y, z = p
        if z < -8 - 1e-3:  # brow and lip
            if y > 26:
                return self.tone(5 if n[1] > 0 else 4 if n[2] < 0 else 3)
            if n[1] > 0:
                return hexc(MOUTH)  # the top of the lip shades the mouth slit
            return hexc(LIP_COLD if self.cold else LIP_WARM) if n[2] < 0 else self.tone(2)
        if n[2] < 0:
            return self.face(x, y)
        if n[1] < 0:
            return self.tone(1)
        # vertical gradient: dark belly, lit back
        row = _i(29 - y)
        base = 5 if row < 5 else 4 if row < 9 else 3 if row < 12 else 2
        return self.hide(p, n, base)

    def face(self, x: float, y: float):
        c, r = _i((x + 8) * 2), _i((29 - y) * 2)  # 32 x 28 texels, r = 0 at the top
        a = min(c, 31 - c)  # 0 = outer edge, 15 = centre
        if 5 <= r <= 10 and 5 <= a <= 11:  # eyes under the brow (between brow and lip)
            er, ea = r - 5, a - 5  # 6 x 7
            if er in (0, 5) and ea in (0, 6):
                return self.tone(1)  # rounded corners
            if 2 <= er <= 4 and ea in (2, 3):
                return hexc(PUPIL)  # slit pupil, a little inwards: the strider looks ahead
            if er == 1 and ea == 4:
                # the glint glows in every variant: GeckoLib refuses an empty glowmask (client crash)
                return hexc(EYE_COLD_LIT if self.cold else EYE_WARM_LIT), True
            return hexc(EYE_COLD if self.cold else EYE_WARM), not self.cold
        if r in (4, 11) and 4 <= a <= 12:
            return self.tone(1)  # dark rim round the eye
        if 20 <= r <= 21 and a >= 7:
            return hexc(MOUTH)  # mouth slit above the lip
        if r == 22 and a in (8, 12):
            return hexc("#e8dcc8")  # two small fangs
        if r < 4:
            return self.tone(4)  # shadow under the brow
        return self.hide((x, y, -8), (0, 0, -1), 4 if r < 14 else 3, veins=r > 23 or a < 4)

    def leg(self, p, n, name: str):
        x, y, z = p
        if name.startswith("foot"):
            if n[1] < 0:
                return self.tone(0)
            return self.tone(2 if n[1] > 0 else 1)
        base = 3 if "lower" in name else 4
        if "lower" not in name and y < 9:
            base -= 1  # knee shadow
        return self.hide(p, n, base, veins="lower" not in name)

    def bristle(self, p, n, name: str):
        x, y, z = p
        out = abs(x) - 8  # 0 at the body, 12 at the tip
        k = _i((z + 8) * 2)  # 32 texel columns along the body
        strand, w = divmod(k, 3)  # 2-texel strands with a 1-texel gap
        if w == 2:
            return None
        row = name.split("_")[1]
        length = 7.5 + 4.5 * hash01(strand, {"top": 1, "mid": 2, "low": 3}[row], 11)
        if out > length:
            return None
        lit = n[1] > 0
        if out > length - 1.5:  # glowing tip
            if self.cold:
                return hexc(TIP_COLD)
            return hexc(TIP_CORE if out > length - 0.75 else TIP_HOT), True
        t = 2 + _i(out / 3) + (1 if lit else 0) - (1 if w == 1 else 0)
        return self.tone(min(t, 6))

    def saddle(self, p, n, idx_hint: str):
        if not self.saddled:
            return None
        x, y, z = p
        if abs(x) > 8:  # girth straps with a steel buckle
            if 23 <= y < 25:
                return hexc(STEEL_LIT if n[1] > 0 or y >= 24 else STEEL)
            return hexc(SADDLE[1 if n[0] == 0 else 2])
        if y > 30 - 1e-3 and z > 4 - 1e-3:  # cantle
            return hexc(SADDLE[4] if n[1] > 0 else SADDLE[3])
        if n[1] > 0:
            edge = abs(x) > 4.4 or z < -3.6 or z > 5.6
            stitch = (abs(abs(x) - 4.0) < 0.3 or abs(z + 3.25) < 0.3) and _i((x + z) * 2) % 2 == 0
            return hexc(SADDLE[1] if edge else "#c9a070" if stitch else SADDLE[3])
        return hexc(SADDLE[1] if n[1] < 0 else SADDLE[2])

    def paint(self, bone: str, p, n):
        if bone == "saddle":
            return self.saddle(p, n, bone)
        if bone.startswith("bristle"):
            return self.bristle(p, n, bone)
        if bone.startswith(("leg", "foot")):
            return self.leg(p, n, bone)
        return self.body(p, n)


def _mat(cold: bool, saddled: bool):
    skin = Skin(cold, saddled)
    return [("*", surface_material(skin.paint))]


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

    # Rescue (0.8 s): the bristles flare out, a hop, then everything settles.
    rescue = {"body": {"position": kf({0: [0, 0, 0], 0.12: [0, -1, 0], 0.3: [0, 2.5, 0], 0.5: [0, -0.5, 0], 0.8: [0, 0, 0]}),
                       "rotation": kf({0: [0, 0, 0], 0.12: [4, 0, 0], 0.3: [-6, 0, 0], 0.5: [2, 0, 0], 0.8: [0, 0, 0]})}}
    for side in ("left", "right"):
        rescue[f"leg_{side}_lower"] = {"rotation": kf({0: [0, 0, 0], 0.12: [18, 0, 0], 0.3: [0, 0, 0], 0.5: [10, 0, 0], 0.8: [0, 0, 0]})}
    rescue.update(_bristles(lambda i, s: kf({0: [0, 0, 0], 0.15: [0, 0, -s * (28 + 6 * i)], 0.4: [0, 0, -s * (20 + 6 * i)],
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
    "summary": "Core-Ersatz für den Schreiter: Lavataxi mit glühenden Adern und Borstenspitzen. Rettet Gegenstände und den gestürzten Reiter aus der Lava, wartet nach dem Absteigen und lässt dich vom Sattel aus in der Lava fischen.",
    "abilities": ["Lavataxi: schneller, Reiter brennt nicht", "Rettet Gegenstände aus der Lava",
                  "Fängt den gestürzten Reiter auf", "Wartet nach dem Absteigen", "Lava-Fischen vom Sattel"],
    "sounds": ["entity.strider.*"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 3),
    "density": 2,
    "materials": _mat(False, False),
    "texture_variants": {"_cold": _mat(True, False), "_saddled": _mat(False, True), "_cold_saddled": _mat(True, True)},
    "triggers": ["rescue"],
}
