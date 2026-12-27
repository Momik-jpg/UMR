"""Witch Hound (Hexenhund): the hunting hound the Witch of Life sends after a hexed player.

A lean, high-shouldered wolf in plain Minecraft blocks (density 2, faces -Z, model left = +X):
* the vanilla wolf's plan (block body, wide mane, block head with a long muzzle), one size heavier: a deep chest,
  a tucked waist, a ridge of raised hackles along the spine;
* tall pointed ears (the right one torn), a hinged lower jaw with fangs, small violet eyes under a heavy brow;
* a leather collar with gold studs and the witch's amethyst;
* a bushy tail in three links whose tip smoulders violet.
Coat: charcoal back, violet-grey flanks, pale belly, throat and paws, set in tufts like the ocelot's coat.
Glowmask: eyes, amethyst and the tail tip.
"""
from __future__ import annotations

import math

from mobs._fk_gait import Rig, plant_walk
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box, clip, cycle, kf, wave

KINDS = Kinds()
LEGS = ("leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right")
TAIL = {"tail": 48, "tail_2": 12, "tail_3": -14}          # rest bend of the links, hanging back


# ---------------------------------------------------------------- model
def _legs(side: str, s: int) -> list[Bone]:
    def b(a, y, z, w, h, d):
        """A box whose inner side lies ``a`` px from the centre line on this side."""
        return box(a if s > 0 else -(a + w), y, z, w, h, d)
    return [
        Bone(f"leg_front_{side}", "root", (s * 2.25, 9, -3.5), cubes=tag("coat", b(1, 5, -5, 2.5, 6, 3.5))),
        Bone(f"leg_front_{side}_lower", f"leg_front_{side}", (s * 2.25, 5.5, -3.5), cubes=[
            *tag("leg", b(1.25, 1, -4.5, 2, 5, 2)), *tag("paw", b(1, 0, -5.5, 2.5, 1.5, 3.5))]),
        Bone(f"leg_back_{side}", "root", (s * 2.25, 9, 7), cubes=tag("coat", b(1, 4.5, 5, 2.5, 6.5, 4))),
        Bone(f"leg_back_{side}_lower", f"leg_back_{side}", (s * 2.25, 5, 7.5), cubes=[
            *tag("leg", b(1.25, 1, 7, 2, 4.5, 2)), *tag("paw", b(1, 0, 5.5, 2.5, 1.5, 3.5))]),
    ]


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 10, 0), cubes=[
            *tag("coat", [box(-3, 7.5, -1, 6, 6, 10)]),                          # trunk
            *tag("mane", [box(-4, 6.5, -6.5, 8, 8.5, 7)]),                       # deep chest and wide mane
            *tag("hackle", [box(-1, 14.5, -5.5, 2, 2, 2.5), box(-1, 14, -2, 2, 2, 2.5),
                            box(-1, 13, 1.5, 2, 1.5, 2), box(-1, 13, 5, 2, 1, 2)])]),
        Bone("neck", "body", (0, 11.5, -5.5), cubes=[
            *tag("coat", box(-2.5, 8.5, -9, 5, 5.5, 4)),
            *tag("collar", box(-3, 8, -8, 6, 6.5, 1.5)), *tag("gem", box(-1, 6.5, -8.5, 2, 2, 1.5))]),
        Bone("head", "neck", (0, 12, -8), cubes=[
            *tag("head", box(-3, 9.5, -13, 6, 6, 5)), *tag("ruff", box(-3.5, 9, -10.5, 7, 4.5, 2.5)),
            *tag("brow", box(-3, 13.5, -13.5, 6, 1, 1.5)), *tag("muzzle", box(-1.5, 10.5, -17, 3, 2.5, 4.5))]),
        Bone("jaw", "head", (0, 10.5, -12.5), cubes=tag("jaw", box(-1, 9.5, -16.5, 2, 1.5, 4))),
    ]
    for side, s in (("left", 1), ("right", -1)):
        x = 1 if s > 0 else -3
        out.append(Bone(f"ear_{side}", "head", (s * 2, 15, -9.5), rotation=(0, 0, s * 8), cubes=tag("ear", [
            box(x, 15, -10, 2, 2.5 if s > 0 else 2, 1)] + [box(1.5, 17, -10, 1, 1.5, 1)] * (s > 0) + [box(-3, 16.5, -10, 1, 1, 1)] * (s < 0))))
        out += _legs(side, s)
    out += [
        Bone("tail", "body", (0, 12.5, 8.5), rotation=(TAIL["tail"], 0, 0), cubes=tag("tail", box(-1, 8.5, 7.5, 2, 5, 2))),
        Bone("tail_2", "tail", (0, 9, 8.5), rotation=(TAIL["tail_2"], 0, 0), cubes=tag("tail", box(-1.5, 4, 7, 3, 5.5, 3))),
        Bone("tail_3", "tail_2", (0, 4.5, 8.5), rotation=(TAIL["tail_3"], 0, 0), cubes=tag("tail", box(-1, 1, 7.5, 2, 4, 2))),
    ]
    return KINDS.strip(out)


# ---------------------------------------------------------------- texture
COAT = ["#17131f", "#231d2e", "#322a40", "#443a55", "#5a4e6c", "#786c88", "#9a8fa6"]       # back -> belly
LEATHER = ["#3a2318", "#57371f"]
GOLD = ["#a8741c", "#e0ad38"]
GEM = ["#6a26b0", "#a44cf0", "#dca6ff"]
EYE, PUPIL_LIGHT = "#c64cff", "#f3d2ff"
NOSE, MOUTH, FANG = "#0e0b12", "#5c2440", "#efe6d8"


def _t(v: float) -> int:
    return math.floor(v * 2 + 1e-6)


def _tone(k: float, a: float, b: float):
    """Coat tone with tufts: the borders between two tones step in blocks two texels wide."""
    h = hash01(_t(a) // 2, _t(b) // 3, 7)
    return hexc(COAT[max(0, min(6, math.floor(k + (0.45 if h > 0.62 else -0.35 if h < 0.2 else 0))))])


def _paint(kind, bone, p, n):
    x, y, z = p
    ax = abs(x)
    along = x if abs(n[2]) > 0.5 else z
    if kind == "eye":
        return hexc(EYE), True
    if kind in ("coat", "mane"):
        if n[1] > 0.5:
            return _tone(1.4 if ax < 1.5 else 2.2, x, z)
        if n[1] < -0.5:
            return _tone(4.6, x, z)
        k = 2.2 + max(0.0, 10.5 - y) * 0.55
        if kind == "mane":
            k = 1.7 + max(0.0, 11.5 - y) * 0.6
            if n[2] < -0.5:
                k = 5.6 - ax * 0.7 if y < 12 else 2.4
        return _tone(k, along, y)
    if kind == "hackle":
        return hexc(COAT[0 if n[1] <= 0 and y < 14.5 else 1])
    if kind == "leg":
        return _tone(2.6 + max(0, 3 - y) * 0.7, along, y)
    if kind == "paw":
        if n[2] < -0.5 and y < 1:
            return hexc(COAT[0] if _t(ax - 1) in (1, 3) else COAT[5])
        return hexc(COAT[5 if n[1] > 0 or y > 0.5 else 4])
    if kind == "collar":
        if n[1]:
            return hexc(LEATHER[0])
        stud = _t(along + 0.25) % 4 in (0, 1) and _t(y) % 5 in (1, 2)
        return hexc(GOLD[1 if _t(y) % 5 == 2 else 0]) if stud else hexc(LEATHER[1 if y > 11 else 0])
    if kind == "gem":
        return hexc(GEM[2 if n[1] > 0 or (y > 8 and x < 0) else 1 if y > 7 else 0]), True
    if kind == "head":
        if n[2] < -0.5 and z < -12.5:
            if 12.5 < y < 13.5 and 1.5 < ax < 3:                            # two texels of violet, bright inside
                return hexc(PUPIL_LIGHT if ax < 2 else EYE), True
            if 12 < y < 12.5 and 1.5 < ax < 3:
                return hexc(COAT[0])
            return _tone(4.4 if y < 11.5 else 2.6, x, y)
        if n[1] > 0.5:
            return _tone(1.2 if ax < 1 else 2.2, x, z)
        if n[1] < -0.5:
            return hexc(COAT[5])
        if abs(n[0]) > 0.5 and z < -12.5 and 12.5 < y < 13.5:
            return hexc(EYE), True
        return _tone(2.4 if y > 12 else 3.8, along, y)
    if kind == "brow":
        return hexc(COAT[1])
    if kind == "ruff":
        return _tone(5.2 if y < 11 else 3.6, along, y)
    if kind == "muzzle":
        if z < -16 and (n[2] < -0.5 or n[1] > 0.5) and y > 12:
            return hexc(NOSE)
        if y < 11 and n[1] >= 0:                                         # the lip line with a fang on each side
            if n[2] < -0.5 and 1 < ax or abs(n[0]) > 0.5 and (-16.5 > z or -15 < z < -14.5):
                return hexc(FANG)
            return hexc(COAT[0])
        if n[1] < -0.5:
            return hexc(MOUTH)
        return hexc(COAT[1] if n[1] > 0.5 and ax < 0.5 else COAT[3 if n[1] > 0.5 else 4])
    if kind == "jaw":
        return hexc(MOUTH if n[1] > 0.5 else COAT[5 if y > 10 else 4])
    if kind == "ear":
        if n[2] < -0.5 and y < 17 and 1.5 < ax < 2.5:
            return hexc("#6b4668")
        return hexc(COAT[1 if y < 17 else 0])
    # tail: dark above, pale below, the tip smoulders
    if bone == "tail_3" and y < 2.5 + 0.5 * (_t(along) % 2):
        return hexc(GEM[1 if y < 1.5 else 0]), True
    return _tone(2.0 if n[2] > 0.5 else 4.0 if n[2] < -0.5 else 3.0, along, y)


# ---------------------------------------------------------------- animation
def clips() -> dict:
    z = [0, 0, 0]
    ears = lambda a, b: {"ear_left": {"rotation": a}, "ear_right": {"rotation": b}}  # noqa: E731

    def tail(period, up, sway, beats=1, lag=0.12):
        return {b: {"rotation": cycle(period, 16, lambda ph, k=k: [up * (1 if k == 0 else 0.35), 0, sway * (1 + 0.4 * k) * wave(beats * ph, -lag * k)])}
                for k, b in enumerate(TAIL)}

    # Idle (4 s): a low breath, the head scans slowly, an ear flicks, the tail sways like embers in the wind.
    p = 4.0
    idle = {"body": {"rotation": cycle(p, 16, lambda ph: [0.5 * wave(2 * ph), 0, 0])},
            "neck": {"rotation": cycle(p, 16, lambda ph: [4 + 1.5 * wave(2 * ph, 0.1), 5 * wave(ph), 0])},
            "head": {"rotation": cycle(p, 16, lambda ph: [-3 + 1.5 * wave(2 * ph, 0.2), 7 * wave(ph, -0.05), 2 * wave(ph, 0.3)])},
            "jaw": {"rotation": cycle(p, 16, lambda ph: [5 + 3 * wave(4 * ph), 0, 0])},
            **ears(kf({0: z, 1.0: z, 1.08: [-14, 0, 10], 1.2: [6, 0, -3], 1.35: z, p: z}), kf({0: z, 2.7: z, 2.78: [-12, 0, -12], 2.95: z, p: z})),
            **tail(p, 0, 7, 2)}

    # Walk (0.8 s): a trot on diagonal legs, head low like a hound on a trail.
    rig = Rig(bones())
    w = 0.8
    walk = {"body": {"rotation": cycle(w, 12, lambda ph: [0.8 * wave(2 * ph), 0, 1.2 * wave(ph)])},
            "neck": {"rotation": cycle(w, 12, lambda ph: [14 + 2 * wave(2 * ph, 0.1), 0, 0])},
            "head": {"rotation": cycle(w, 12, lambda ph: [-10 - 1.5 * wave(2 * ph, 0.2), 0, 1.5 * wave(ph)])},
            "jaw": {"rotation": cycle(w, 12, lambda ph: [6 + 3 * wave(2 * ph), 0, 0])},
            **ears(cycle(w, 12, lambda ph: [-6 + 4 * wave(2 * ph), 0, 0]), cycle(w, 12, lambda ph: [-6 + 4 * wave(2 * ph), 0, 0])),
            **tail(w, 14, 9)}
    chain = {leg: f"{leg}_lower" for leg in LEGS}
    bend = {leg: -1 if "front" in leg else 1 for leg in LEGS}
    plant_walk(rig, walk, chain, w, duty=0.55, stride=9.0, bend=bend, fold=34, steps=20,
               phases={"leg_front_left": 0.0, "leg_back_right": 0.02, "leg_front_right": 0.5, "leg_back_left": 0.52})

    # Run (0.5 s): a bounding gallop, spine working, ears flat, tail streaming.
    r = 0.5
    run = {"body": {"rotation": cycle(r, 12, lambda ph: [6 * wave(ph, 0.1), 0, 0])},
           "neck": {"rotation": cycle(r, 12, lambda ph: [16 - 5 * wave(ph, 0.05), 0, 0])},
           "head": {"rotation": cycle(r, 12, lambda ph: [-14 - 3 * wave(ph), 0, 0])},
           "jaw": {"rotation": cycle(r, 12, lambda ph: [14 + 5 * wave(ph), 0, 0])},
           **ears(cycle(r, 12, lambda ph: [-38 + 5 * wave(ph), 0, 0]), cycle(r, 12, lambda ph: [-38 + 5 * wave(ph), 0, 0])),
           **tail(r, 34, 6)}
    plant_walk(rig, run, chain, r, duty=0.32, stride=13.0, bend=bend, fold=52, steps=20, hop=1.0,
               phases={"leg_front_left": 0.0, "leg_front_right": 0.12, "leg_back_left": 0.5, "leg_back_right": 0.6})

    # Attack (0.45 s): the bite has landed when the clip starts, so jaws snap within a tenth of a second.
    attack = {"root": {"position": kf({0: z, 0.05: [0, -0.6, 1], 0.12: [0, 1, -4], 0.22: [0, 0.4, -3], 0.45: z})},
              "body": {"rotation": kf({0: z, 0.05: [5, 0, 0], 0.12: [-9, 0, 0], 0.25: [-3, 0, 0], 0.45: z})},
              "neck": {"rotation": kf({0: z, 0.05: [-16, 0, 0], 0.12: [20, 0, 0], 0.2: [16, 12, 0], 0.28: [16, -12, 0], 0.45: z})},
              "head": {"rotation": kf({0: z, 0.05: [-12, 0, 0], 0.12: [6, 0, 0], 0.2: [4, 6, 10], 0.28: [4, -6, -10], 0.45: z})},
              "jaw": {"rotation": kf({0: [5, 0, 0], 0.05: [42, 0, 0], 0.12: [2, 0, 0], 0.3: [2, 0, 0], 0.45: [5, 0, 0]})},
              **ears(kf({0: z, 0.05: [-40, 0, 0], 0.3: [-36, 0, 0], 0.45: z}), kf({0: z, 0.05: [-40, 0, 0], 0.3: [-36, 0, 0], 0.45: z})),
              "tail": {"rotation": kf({0: z, 0.12: [30, 0, 0], 0.28: [22, 0, 0], 0.45: z})}}
    for leg in LEGS:
        reach = -22 if "front" in leg else 18
        attack[leg] = {"rotation": kf({0: z, 0.05: [-reach * 0.4, 0, 0], 0.12: [reach, 0, 0], 0.25: [reach * 0.6, 0, 0], 0.45: z})}

    hurt = {"body": {"rotation": kf({0: z, 0.07: [-6, 7, 5], 0.17: [3, -4, -2], 0.3: z})},
            "neck": {"rotation": kf({0: z, 0.07: [-14, -12, 0], 0.18: [6, 5, 0], 0.3: z})},
            "head": {"rotation": kf({0: z, 0.07: [-6, -8, 8], 0.18: [3, 3, 0], 0.3: z})},
            "jaw": {"rotation": kf({0: [5, 0, 0], 0.07: [30, 0, 0], 0.3: [5, 0, 0]})},
            **ears(kf({0: z, 0.07: [-34, 0, 0], 0.3: z}), kf({0: z, 0.07: [-34, 0, 0], 0.3: z})),
            "tail": {"rotation": kf({0: z, 0.08: [-26, 0, 0], 0.3: z})}}

    d = 1.0
    death = {"root": {"rotation": kf({0: z, 0.2: [6, 0, 6], 0.5: [0, 0, 92], 0.6: [0, 0, 86], 0.72: [0, 0, 90], d: [0, 0, 90]}),
                      "position": kf({0: z, 0.2: [0, -1.5, 0], 0.5: [0, 4, 0], d: [0, 4, 0]})},
             "neck": {"rotation": kf({0: z, 0.2: [-18, 0, 0], 0.55: [12, 0, -8], d: [16, 0, -4]})},
             "head": {"rotation": kf({0: z, 0.55: [10, 0, 0], d: [8, 0, 0]})},
             "jaw": {"rotation": kf({0: [5, 0, 0], 0.2: [34, 0, 0], 0.6: [18, 0, 0], d: [14, 0, 0]})},
             "tail": {"rotation": kf({0: z, 0.3: [24, 0, 0], 0.65: [-14, 0, 0], d: [-18, 0, 0]})}}
    for k, leg in enumerate(LEGS):
        s = -1 if "front" in leg else 1
        death[leg] = {"rotation": kf({0: z, 0.3: [s * 20, 0, 0], 0.65 + 0.02 * k: [s * 8, 0, 0], d: [s * 12, 0, 0]})}
        death[f"{leg}_lower"] = {"rotation": kf({0: z, 0.3: [-s * -24, 0, 0], d: [s * 16, 0, 0]})}
    return {"idle": clip(p, idle, loop=True), "walk": clip(w, walk, loop=True), "run": clip(r, run, loop=True),
            "attack": clip(0.45, attack), "hurt": clip(0.3, hurt), "death": clip(d, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Witch Hound", "name_de": "Hexenhund", "faction": "Living",
    "summary": "Der Jagdhund der Hexe des Lebens: hohe Schultern, gesträubter Rückenkamm, violett glimmende Augen und Schwanzspitze, am Lederhalsband der Amethyst seiner Herrin. Er hetzt verhexte Spieler im Rudel.",
    "abilities": ["Jagt verhexte Spieler", "Verschwindet mit seiner Herrin"],
    "sounds": ["witch_hound/ambient", "witch_hound/hurt", "witch_hound/death"],
    "triggers": [], "density": 2, "post_geo": finish, "details": light(shadow=False, folds=True),
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2),
    "materials": [("*", KINDS.material(_paint))],
    "min_contrast": (60, "a night-dark coat; eyes, amethyst and tail tip glow"),
}
