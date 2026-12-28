"""Pack Wolf (Rudelwolf), the UMR rework of the vanilla wolf, in plain Minecraft blocks (density 2, faces -Z).

It keeps vanilla's plan (block body, wide mane, block head with a long muzzle) and gains a neck, a hinged jaw, jointed
legs with paws and a bushy tail in three links. Coats: grey (temperate), sandy (``_warm``), snow white (``_cold``) and
black (``_black``, deep forest). Optional bones: ``collar`` (white, tinted in the dye colour) with ``collar_tag``,
``angry`` (red eyes under a drawn brow) and one barding of horse armour per material, ``armor_*`` and ``helmet_*``.
"""
from __future__ import annotations

import math

from mobs._farm import eye
from mobs._fk_gait import Rig, plant_walk
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box, clip, cycle, kf, wave

KINDS = Kinds()
LEGS = ("leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right")
TAIL = {"tail": 42, "tail_2": 10, "tail_3": -12}           # rest bend of the links, hanging back
COATS = {                                                  # back -> belly
    "": ("#5f5856", "#77706d", "#938a87", "#aea5a1", "#c7bfba", "#dbd4cf", "#eee9e4"),
    "_warm": ("#5e3c25", "#7a5231", "#976a41", "#b28558", "#caa278", "#dfc19c", "#f0dec3"),
    "_cold": ("#a3a9b2", "#bbc1c8", "#d0d5d9", "#e1e4e6", "#edefef", "#f6f6f4", "#fdfdfb"),
    "_black": ("#151418", "#201f24", "#2c2b31", "#39373e", "#4a474f", "#605c64", "#7f7a81"),
}
ARMOR = {                                                  # light, plain, shade, seam, trim
    "leather": ("#a8683c", "#8c532d", "#6f3f21", "#4a2915", "#c9a062"),
    "iron": ("#f0f2f4", "#d2d6da", "#a9aeb4", "#6d7279", "#8c4a34"),
    "gold": ("#fff3a6", "#f5cf4a", "#d29f28", "#8c6015", "#7c2f2a"),
    "diamond": ("#b8fff4", "#5fe3d8", "#2fb4b0", "#17706f", "#e9f7f6"),
}
NOSE, MOUTH, FANG = "#1b1719", "#8a4350", "#f4eee2"


# ---------------------------------------------------------------- model
def _legs(side: str, s: int) -> list[Bone]:
    def b(a, y, z, w, h, d):
        return box(a if s > 0 else -(a + w), y, z, w, h, d)
    return [
        Bone(f"leg_front_{side}", "root", (s * 2.25, 8.5, -3.5), cubes=tag("coat", b(1, 4.5, -4.75, 2.5, 5, 2.5))),
        Bone(f"leg_front_{side}_lower", f"leg_front_{side}", (s * 2.25, 5, -3.5), cubes=[
            *tag("leg", b(1.25, 1, -4.5, 2, 4.5, 2)), *tag("paw", b(1, 0, -5.25, 2.5, 1.5, 3))]),
        Bone(f"leg_back_{side}", "root", (s * 2.25, 8.5, 6), cubes=tag("coat", b(1, 4, 4, 2.5, 6, 3.5))),
        Bone(f"leg_back_{side}_lower", f"leg_back_{side}", (s * 2.25, 4.5, 6), cubes=[
            *tag("leg", b(1.25, 1, 5.5, 2, 4, 2)), *tag("paw", b(1, 0, 4.5, 2.5, 1.5, 3))]),
    ]


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 9.5, 0), cubes=[
            *tag("coat", box(-3, 7, -1, 6, 6, 9)), *tag("mane", box(-4, 6.5, -6, 8, 7.5, 6))]),
        Bone("neck", "body", (0, 10.5, -5), cubes=tag("coat", box(-2.5, 8, -8, 5, 5.5, 3.5))),
        Bone("collar", "neck", (0, 10.5, -6.5), cubes=tag("collar", box(-3.5, 7.5, -7.5, 7, 6.5, 1.5))),
        Bone("collar_tag", "neck", (0, 7.5, -7.5), cubes=tag("tag", box(-0.75, 6, -8.5, 1.5, 2, 1))),
        Bone("head", "neck", (0, 11, -7), cubes=[
            *tag("head", box(-3, 9, -12, 6, 6, 5)), *tag("ruff", box(-3.5, 8.5, -9.5, 7, 4.5, 2.5)),
            *tag("muzzle", box(-1.5, 10, -16, 3, 2.5, 4.5))]),
        Bone("angry", "head", (0, 13, -12), cubes=[
            *tag("rage", [box(1, 12, -12.25, 2, 1, 1), box(-3, 12, -12.25, 2, 1, 1)]), *tag("brow", box(-3, 13, -12.75, 6, 1, 1.5))]),
        Bone("jaw", "head", (0, 10, -11.5), cubes=tag("jaw", box(-1, 9, -15.5, 2, 1.5, 4))),
    ]
    for side, s in (("left", 1), ("right", -1)):
        out.append(Bone(f"ear_{side}", "head", (s * 2, 14.5, -9), rotation=(0, 0, s * 6), cubes=tag("ear", [
            box(1 if s > 0 else -3, 14.5, -9.5, 2, 2, 1), box(1.5 if s > 0 else -2.5, 16, -9.5, 1, 1, 1)])))
        out += _legs(side, s)
    out += [
        Bone("tail", "body", (0, 12, 7.5), rotation=(TAIL["tail"], 0, 0), cubes=tag("tail", box(-1, 8.5, 6.5, 2, 4.5, 2))),
        Bone("tail_2", "tail", (0, 9, 7.5), rotation=(TAIL["tail_2"], 0, 0), cubes=tag("tail", box(-1.5, 4.5, 6, 3, 5, 3))),
        Bone("tail_3", "tail_2", (0, 5, 7.5), rotation=(TAIL["tail_3"], 0, 0), cubes=tag("tail", box(-1, 2, 6.5, 2, 3.5, 2))),
    ]
    for metal in ARMOR:
        out += [
            Bone(f"armor_{metal}", "body", (0, 10, 0), cubes=tag(f"plate_{metal}", [
                box(-4.5, 9, -6.5, 9, 5.5, 6.75), box(-3.5, 9.5, 0, 7, 4, 7), box(-1, 14, -5.5, 2, 1.5, 4.5)])),
            Bone(f"helmet_{metal}", "head", (0, 14, -9), cubes=tag(f"plate_{metal}", [
                box(-3.5, 13, -11, 7, 2.5, 3), box(-1, 12.25, -14, 2, 1, 4)]))]
    return KINDS.strip(out)


# ---------------------------------------------------------------- texture
def _t(v: float) -> int:
    return math.floor(v * 2 + 1e-6)


def _plate(metal: str, bone: str, p, n):
    x, y, z = p
    c = ARMOR[metal]
    along = x if abs(n[2]) > 0.5 else z
    if n[1] < -0.5:
        return hexc(c[3])
    if bone.startswith("helmet"):
        if y < 13.5:
            return hexc(c[4] if abs(x) < 0.5 and n[1] > 0.5 else c[2])
        return hexc(c[0] if n[1] > 0.5 and abs(x) < 1 else c[1] if n[1] > 0.5 or y > 14 else c[2])
    if y > 14.5 or n[1] > 0.5 and abs(x) < 1 and z < -1:
        return hexc(c[4])                                          # the crest and its strap
    low = 9.0 if z < 0.25 else 9.5
    if n[1] < 0.5 and y < low + 0.5:
        return hexc(c[4])                                          # trimmed lower edge
    if _t(along + 0.25) % 7 == 0:
        return hexc(c[3])                                          # seams between the plates
    if _t(along + 0.25) % 7 == 1:
        return hexc(c[0])
    return hexc(c[0] if n[1] > 0.5 else c[1] if y > low + 2 else c[2])


def _painter(name: str):
    coat = COATS[name]

    def tone(k: float, a: float, b: float):
        """Coat tone with tufts: the borders between two tones step in blocks two texels wide."""
        h = hash01(_t(a) // 2, _t(b) // 3, 7)
        return hexc(coat[max(0, min(6, math.floor(k + (0.45 if h > 0.76 else -0.35 if h < 0.13 else 0))))])

    def paint(kind, bone, p, n):
        x, y, z = p
        ax = abs(x)
        along = x if abs(n[2]) > 0.5 else z
        if kind.startswith("plate_"):
            return _plate(kind[6:], bone, p, n)
        if kind in ("coat", "mane"):
            if n[1] > 0.5:
                return tone(1.0 if ax < 1.5 else 1.8, x, z)
            if n[1] < -0.5:
                return tone(5.4, x, z)
            k = 2.2 + max(0.0, 10 - y) * 0.6
            if kind == "mane":
                k = 1.8 + max(0.0, 11 - y) * 0.7
                if n[2] < -0.5:
                    k = 6.2 - ax * 0.7 if y < 11.5 else 2.6
            return tone(k, along, y)
        if kind == "leg":
            return tone(4 + max(0, 3 - y) * 0.6, along, y)
        if kind == "paw":
            if n[2] < -0.5 and y < 1:
                return hexc(coat[2] if _t(ax - 1) in (1, 3) else coat[6])
            return hexc(coat[6 if n[1] > 0 or y > 0.5 else 5])
        if kind == "collar":                                           # tinted by the renderer
            return hexc("#b9b9b9" if n[1] or _t(y) % 13 == 0 else "#ffffff" if y > 10 else "#dedede")
        if kind == "tag":
            return hexc("#ffe98a" if n[1] > 0 or y > 7.5 else "#e8b93a" if y > 6.5 else "#a9771c")
        if kind == "rage":
            if n[2] < -0.5:
                return hexc("#ff5a48" if ax < 2 else "#b3150f")
            return hexc("#b3150f")
        if kind == "brow":
            return hexc(coat[0 if y > 13.5 or n[1] else 1])
        if kind == "head":
            e = eye(p, n, top=13, front=-12, half=3, colours=("#17120f", "#f7f1e6", coat[1]))
            if e:
                return e
            if n[2] < -0.5:
                return tone(5.2 if y < 11 or ax > 2.5 else 2.4 if ax < 1 else 3.6, x, y)
            if n[1] > 0.5:
                return tone(1.2 if ax < 1 else 2.0, x, z)
            if n[1] < -0.5:
                return hexc(coat[6])
            return tone(2.4 if y > 12 else 4.4, along, y)
        if kind == "ruff":
            return tone(6 if y < 10.5 else 4, along, y)
        if kind == "muzzle":
            if z < -15 and (n[2] < -0.5 or n[1] > 0.5) and y > 11.5:
                return hexc(NOSE)
            if n[1] < -0.5:
                return hexc(MOUTH)
            if abs(n[0]) > 0.5 and y < 10.5 and -15.5 < z < -15:
                return hexc(FANG)
            return hexc(coat[2 if n[1] > 0.5 and ax < 0.5 else 4 if n[1] > 0.5 else 6 if y < 11.5 else 5])
        if kind == "jaw":
            return hexc(MOUTH if n[1] > 0.5 else coat[6 if y > 9.5 else 5])
        if kind == "ear":
            if n[2] < -0.5 and y < 16 and 1.5 < ax < 2.5:
                return hexc("#b98583" if name != "_black" else "#6d4a4c")
            return hexc(coat[1 if y < 16 else 0])
        if bone == "tail_3" and y < 3 + 0.5 * (_t(along) % 2):         # tail: dark above, pale below, pale tip
            return hexc(coat[6 if name != "_cold" else 1])
        return tone(1.6 if n[2] > 0.5 else 4.6 if n[2] < -0.5 else 3.0, along, y)
    return KINDS.material(paint)


# ---------------------------------------------------------------- animation
def clips() -> dict:
    z = [0, 0, 0]
    ears = lambda a, b: {"ear_left": {"rotation": a}, "ear_right": {"rotation": b}}  # noqa: E731

    def tail(period, up, sway, beats=1, lag=0.12):
        return {b: {"rotation": cycle(period, 16, lambda ph, k=k: [up * (1 if k == 0 else 0.35), 0, sway * (1 + 0.4 * k) * wave(beats * ph, -lag * k)])}
                for k, b in enumerate(TAIL)}

    # Idle (4 s): a calm breath, a look to both sides, an ear flicks, the tail sways.
    p = 4.0
    idle = {"body": {"rotation": cycle(p, 16, lambda ph: [0.5 * wave(2 * ph), 0, 0])},
            "neck": {"rotation": cycle(p, 16, lambda ph: [1.5 * wave(2 * ph, 0.1), 5 * wave(ph), 0])},
            "head": {"rotation": cycle(p, 16, lambda ph: [1.5 * wave(2 * ph, 0.2), 7 * wave(ph, -0.05), 2 * wave(ph, 0.3)])},
            "jaw": {"rotation": cycle(p, 16, lambda ph: [6 + 4 * wave(6 * ph), 0, 0])},
            **ears(kf({0: z, 1.0: z, 1.08: [-14, 0, 10], 1.2: [6, 0, -3], 1.35: z, p: z}), kf({0: z, 2.7: z, 2.78: [-12, 0, -12], 2.95: z, p: z})),
            **tail(p, 0, 9, 3)}

    # Walk (0.8 s): a light trot on diagonal legs.
    rig = Rig(bones())
    w = 0.8
    walk = {"body": {"rotation": cycle(w, 12, lambda ph: [0.8 * wave(2 * ph), 0, 1.2 * wave(ph)])},
            "neck": {"rotation": cycle(w, 12, lambda ph: [4 + 2 * wave(2 * ph, 0.1), 0, 0])},
            "head": {"rotation": cycle(w, 12, lambda ph: [-3 - 1.5 * wave(2 * ph, 0.2), 0, 1.5 * wave(ph)])},
            "jaw": {"rotation": cycle(w, 12, lambda ph: [6 + 3 * wave(2 * ph), 0, 0])},
            **ears(cycle(w, 12, lambda ph: [-4 + 4 * wave(2 * ph), 0, 0]), cycle(w, 12, lambda ph: [-4 + 4 * wave(2 * ph), 0, 0])),
            **tail(w, 10, 10)}
    chain = {leg: f"{leg}_lower" for leg in LEGS}
    bend = {leg: -1 if "front" in leg else 1 for leg in LEGS}
    plant_walk(rig, walk, chain, w, duty=0.55, stride=8.5, bend=bend, fold=34, steps=20,
               phases={"leg_front_left": 0.0, "leg_back_right": 0.02, "leg_front_right": 0.5, "leg_back_left": 0.52})

    # Run (0.5 s): a bounding gallop, ears flat, tail streaming.
    r = 0.5
    run = {"body": {"rotation": cycle(r, 12, lambda ph: [6 * wave(ph, 0.1), 0, 0])},
           "neck": {"rotation": cycle(r, 12, lambda ph: [12 - 5 * wave(ph, 0.05), 0, 0])},
           "head": {"rotation": cycle(r, 12, lambda ph: [-11 - 3 * wave(ph), 0, 0])},
           "jaw": {"rotation": cycle(r, 12, lambda ph: [14 + 5 * wave(ph), 0, 0])},
           **ears(cycle(r, 12, lambda ph: [-34 + 5 * wave(ph), 0, 0]), cycle(r, 12, lambda ph: [-34 + 5 * wave(ph), 0, 0])),
           **tail(r, 32, 6)}
    plant_walk(rig, run, chain, r, duty=0.32, stride=12.5, bend=bend, fold=52, steps=20, hop=1.0,
               phases={"leg_front_left": 0.0, "leg_front_right": 0.12, "leg_back_left": 0.5, "leg_back_right": 0.6})

    # Sit (2 s loop): the haunches sink over the hind legs, the chest stays up, the tail sweeps the ground.
    s = 2.0
    sit = {"body": {"rotation": cycle(s, 12, lambda ph: [-38 + 0.6 * wave(ph), 0, 0]), "position": kf({0: [0, -1.6, 0.5], s: [0, -1.6, 0.5]})},
           "neck": {"rotation": cycle(s, 12, lambda ph: [22 + wave(ph, 0.1), 0, 0])},
           "head": {"rotation": cycle(s, 12, lambda ph: [16 - wave(ph, 0.1), 0, 0])},
           "jaw": {"rotation": cycle(s, 12, lambda ph: [9 + 5 * wave(4 * ph), 0, 0])}, **ears(kf({0: z, s: z}), kf({0: z, s: z})),
           "tail": {"rotation": cycle(s, 16, lambda ph: [54, 0, 14 * wave(2 * ph)])},
           "tail_2": {"rotation": cycle(s, 16, lambda ph: [6, 0, 12 * wave(2 * ph, -0.12)])},
           "tail_3": {"rotation": cycle(s, 16, lambda ph: [6, 0, 10 * wave(2 * ph, -0.24)])}}
    for side in ("left", "right"):
        sit[f"leg_back_{side}"] = {"position": kf({0: [0, -4, -1.5], s: [0, -4, -1.5]}), "rotation": kf({0: z, s: z})}
        sit[f"leg_back_{side}_lower"] = {"position": kf({0: [0, 4, -1], s: [0, 4, -1]}), "rotation": kf({0: z, s: z})}

    # Attack (0.45 s): the bite has landed when the clip starts, so the jaws snap within a tenth of a second.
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

    # Shake (1.6 s): the water flies out of the coat, from the head to the tail.
    k = 1.6
    def wring(amount, lag):  # noqa: E306
        return kf({0: z, k: z, **{round(0.1 * i, 2): [0, 0, amount * (-1) ** i * math.sin(math.pi * min(1, max(0, 0.1 * i - lag) / (k - 0.3)))] for i in range(1, 16)}})
    shake = {"body": {"rotation": wring(13, 0.1)}, "neck": {"rotation": wring(16, 0.05)}, "head": {"rotation": wring(24, 0)}, "jaw": {"rotation": kf({0: [5, 0, 0], k: [5, 0, 0]})},
             **ears(wring(-34, 0), wring(-34, 0)), "tail": {"rotation": wring(26, 0.2)}, "tail_2": {"rotation": wring(20, 0.22)}, "tail_3": {"rotation": wring(16, 0.24)}}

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
    for i, leg in enumerate(LEGS):
        f = -1 if "front" in leg else 1
        death[leg] = {"rotation": kf({0: z, 0.3: [f * 20, 0, 0], 0.65 + 0.02 * i: [f * 8, 0, 0], d: [f * 12, 0, 0]})}
        death[f"{leg}_lower"] = {"rotation": kf({0: z, 0.3: [f * 24, 0, 0], d: [f * 16, 0, 0]})}
    return {"idle": clip(p, idle, loop=True), "walk": clip(w, walk, loop=True), "run": clip(r, run, loop=True), "sit": clip(s, sit, loop=True),
            "attack": clip(0.45, attack), "shake": clip(k, shake), "hurt": clip(0.3, hurt), "death": clip(d, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Pack Wolf", "name_de": "Rudelwolf", "faction": "Living",
    "summary": "Der überarbeitete Wolf: Hals, Kiefer, Pfoten und buschiger Schwanz, vier Felle je nach Gegend. Gezähmt hält er doppelt so viel aus, "
               "trägt Pferderüstung, bringt verschossene Pfeile zurück und zieht sich verletzt zurück, statt zu sterben.",
    "abilities": ["40 Lebenspunkte, Futter heilt doppelt", "Trägt Pferderüstung", "Bringt Pfeile zurück", "Meidet Lava und Feuer", "Zieht sich verletzt zurück"],
    "sounds": [], "triggers": ["shake"], "density": 2, "post_geo": finish,
    "details": light(skip=("collar", "collar_tag", "angry"), shadow=False, folds=True),
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2),
    "materials": [("*", _painter(""))],
    "texture_variants": {name: [("*", _painter(name))] for name in ("_warm", "_cold", "_black")},
}
