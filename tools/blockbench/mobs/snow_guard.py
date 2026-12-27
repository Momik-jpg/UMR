"""Snow Guard (Schneewächter), the UMR rework of the snow golem, in plain Minecraft blocks (density 2, faces -Z).

Still two blocks of snow, two sticks and a carved pumpkin. New are the drift he slides on, a knitted scarf, arms with an
elbow and twig fingers that really throw, and under the pumpkin a snowman's face with coal eyes and a carrot. The bone
``ice`` holds the crystals of a guard hardened with packed ice; the texture ``_ice`` belongs to it.
"""
from __future__ import annotations

from mobs._farm import Coat, along, t
from mobs._folk import Kinds, pixels, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box, clip, cycle, kf, wave
from mobs._fk_gait import eased

KINDS = Kinds()
SNOW = {"": Coat("#ffffff", "#f6fbfc", "#e8f2f5", "#d5e4ea", "#bfd2db"), "_ice": Coat("#e6f5fd", "#d3ebf8", "#b9dcf0", "#9cc8e4", "#7fb0d3")}
ICE = Coat("#dff4ff", "#b4e0f7", "#86c4ea", "#5fa3d4")
PUMPKIN = Coat("#e08a22", "#cc7718", "#b06212", "#8d4c0e")
CARROT = Coat("#ee8a2c", "#d8721c", "#b95a14")
STICK = Coat("#7d5a37", "#68492b", "#523820")
SCARF = Coat("#a5382d", "#8a2b23", "#6d201b")
Z = [0, 0, 0]
CARVED = ("..........", "..........", "..........", "......oo..", "....oooo..", "....oooo..", "..........", "..........", "..........",
          "o.........", "oo.....ooo", "oooo..oooo", "oooooooooo", "oo..oooooo", "o....ooo..", "..........", "..........", "..........")
COAL = ("........", "........", "........", "....kk..", "....kk..", "........", "........", "........", "........", "......k.",
        ".....k..", "kkkk....", "........", "........", "........", "........")


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 0, 0), cubes=[*tag("drift", box(-7, 0, -7, 14, 3, 14)), *tag("snow", box(-6, 2.5, -6, 12, 8.5, 12))]),
        Bone("chest", "body", (0, 10.5, 0), cubes=[*tag("snow", box(-5, 10.5, -5, 10, 9.5, 10)), *tag("scarf", box(-4.75, 19, -4.75, 9.5, 2.5, 9.5))]),
        Bone("scarf_tail", "chest", (3, 19.5, -5), rotation=(-4, 0, 4), cubes=tag("scarf", box(1.75, 12.5, -6, 2.5, 7.5, 1))),
        Bone("ice", "chest", (0, 18, 0), cubes=tag("ice", [box(4.5, 18, -2, 2, 4, 3), box(5, 20.5, -1, 1.5, 3, 1.5), box(-6.5, 18, -1, 2, 3.5, 3), box(-6.5, 20, 0, 1.5, 4, 1.5),
                                                          box(-3.5, 17.5, 4.5, 3, 4.5, 2), box(0.5, 17.5, 4.5, 2.5, 6, 1.5)])),
        Bone("head", "chest", (0, 21, 0), cubes=tag("face", box(-4, 21, -4, 8, 8, 8))),
        Bone("carrot", "head", (0, 25, -4), cubes=tag("carrot", [box(-1, 24, -7, 2, 2, 3.5), box(-0.5, 24.5, -9, 1, 1, 2.5)])),
        Bone("pumpkin", "head", (0, 21, 0), cubes=[*tag("pumpkin", box(-5, 20.5, -5, 10, 9, 10)), *tag("stem", box(-1, 29, -1, 2, 2, 2))]),
    ]
    for side, s in (("left", 1), ("right", -1)):
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [Bone(f"arm_{side}", "chest", (s * 4.5, 17.5, 0), rotation=(0, s * 14, s * 22), cubes=tag("stick", b(4, 16.75, -0.75, 6.5, 1.5, 1.5))),
                Bone(f"arm_{side}_lower", f"arm_{side}", (s * 10, 17.5, 0), rotation=(0, s * 30, s * -14), cubes=[
                    *tag("stick", b(9.5, 17, -0.5, 6, 1, 1)), *tag("stick", [b(13, 17.5, -0.5, 1, 2.5, 1), b(14.5, 15.5, -0.5, 1, 2, 1)])])]
    out.append(Bone("ball", "arm_right_lower", (-15.5, 17.5, 0), cubes=tag("ball", box(-18, 16.25, -1.5, 3, 3, 3))))
    return KINDS.strip(out)


def _painter(name: str):
    snow = SNOW[name]

    def paint(kind, bone, p, n):
        x, y, z = p
        a = along(p, n)
        up, down = n[1] > 0.5, n[1] < -0.5
        if kind in ("snow", "drift", "ball"):
            if kind == "snow" and n[2] < -0.5 and abs(x) < 1:         # coal buttons
                if (bone == "chest" and (13 <= y < 14 or 16.5 <= y < 17.5)) or (bone == "body" and 7 <= y < 8):
                    return hexc("#26262b" if x < 0 else "#37373e")
            if up or down:
                return snow(0 if up else 3, x, z)
            low = y < (4 if kind == "snow" else 1) if bone == "body" else y < 12
            return snow(1 + low + (kind == "drift") * 0.4, a, y)
        if kind == "ice":
            return ICE(0 if up else 1 + (t(a) % 3 == 2) + (y < 19), soft=False)
        if kind == "face":
            if n[2] < -0.5 and pixels(COAL, p, 29, 4) == "k":
                return hexc("#1f1f24")
            return snow(0 if up else 1 + (y < 23), a, y)
        if kind == "carrot":
            return CARROT(0 if up else 2 if down or t(z) % 4 == 0 else 1, soft=False)
        if kind == "pumpkin":
            if n[2] < -0.5 and pixels(CARVED, p, 29.5, 5) == "o":
                return hexc("#3a1c08" if y > 22.5 else "#4c260b")
            if up or down:
                r = max(abs(x), abs(z))
                return PUMPKIN(3 if r < 1.5 else 1 if t(r) % 3 else 2, soft=False)
            rib = t(a + 5) % 4 == 0                                    # the ribs of the fruit
            return PUMPKIN((2 if rib else 0.6) + (y < 22.5) + (not rib and hash01(t(a), t(y) // 3, 4) > 0.8), soft=False)
        if kind == "stem":
            return hexc("#6f7a35" if up else "#59632a")
        if kind == "scarf":
            if bone == "scarf_tail":
                return SCARF(2 if y < 13.5 and t(x) % 2 else 0 if 14.5 < y < 15.5 else 1, soft=False)
            return SCARF(0 if up else 1 + ((t(a) + t(y)) % 4 == 0), soft=False)
        return STICK(0 if up else 2 if down else 1 + (hash01(t(a) // 2, t(y), 3) > 0.7), soft=False)
    return KINDS.material(paint)


def clips() -> dict:
    def tail(p, amp, beats=1, lift=0):
        return {"scarf_tail": {"rotation": cycle(p, 16, lambda ph: [-lift + amp * wave(beats * ph, 0.2), 0, amp * 0.6 * wave(beats * ph)])}}

    def arms(fn):
        return {f"arm_{side}": {"rotation": fn(s)} for side, s in (("left", 1), ("right", -1))}

    hide = {"ball": {"scale": kf({0: [0, 0, 0]})}}
    p = 5.0                                             # idle: settles, looks round
    idle = {"chest": {"scale": cycle(2.5, 12, lambda ph: [1 + 0.012 * wave(ph), 1 - 0.012 * wave(ph), 1 + 0.012 * wave(ph)])},
            "head": {"rotation": eased({0: Z, 0.8: [0, 26, 3], 1.8: [0, 26, 3], 2.3: [0, -24, -3], 3.4: [0, -24, -3], 3.9: Z, p: Z})},
            **arms(lambda s: cycle(p, 20, lambda ph: [0, 0, s * 4 * wave(2 * ph)])), **tail(p, 3, 2), **hide}

    def hop(period, height, squash, lean):              # slides in small hops: pressed on the ground, stretched in the air
        def air(ph):
            return max(0.0, wave(ph, 0.0))
        return clip(period, {
            "root": {"position": cycle(period, 20, lambda ph: [0, height * air(ph), 0])},
            "body": {"scale": cycle(period, 20, lambda ph: [1 + squash * (0.5 - air(ph)), 1 - squash * (0.5 - air(ph)), 1 + squash * (0.5 - air(ph))]),
                     "rotation": cycle(period, 20, lambda ph: [lean, 0, 0])},
            "chest": {"rotation": cycle(period, 20, lambda ph: [lean * 0.6 + 3 * wave(ph, 0.3), 0, 0])},
            "head": {"rotation": cycle(period, 20, lambda ph: [-lean * 1.4 - 4 * wave(ph, 0.35), 0, 0])},
            **arms(lambda s: cycle(period, 20, lambda ph: [0, 0, s * (-6 + 14 * wave(ph, 0.45))])), **tail(period, 10, 1, lean), **hide}, loop=True)

    a = 0.7                                             # throw: the ball leaves the hand at 0.12 s, then he packs the next one
    throw = {"chest": {"rotation": eased({0: Z, 0.04: [-6, -26, 0], 0.12: [12, 30, 0], 0.28: [8, 22, 0], a: Z}, 1)},
             "head": {"rotation": eased({0: Z, 0.04: [4, 22, 0], 0.12: [-8, -26, 0], 0.28: [-6, -18, 0], a: Z}, 1)},
             "arm_right": {"rotation": eased({0: Z, 0.04: [0, 50, 62], 0.12: [0, -86, 34], 0.28: [0, -70, 0], a: Z}, 1)},
             "arm_right_lower": {"rotation": eased({0: Z, 0.04: [0, 30, 40], 0.12: [0, 10, 0], 0.28: Z, a: Z}, 1)},
             "arm_left": {"rotation": eased({0: Z, 0.12: [0, 0, -26], a: Z})},
             "ball": {"scale": kf({0: [1, 1, 1], 0.11: [1, 1, 1], 0.13: [0, 0, 0], a: [0, 0, 0]})}}
    w = 1.6                                             # greet: waves with a stick arm
    greet = {"arm_left": {"rotation": eased({0: Z, 0.25: [0, 0, -78], 0.45: [0, 0, -52], 0.65: [0, 0, -80], 0.85: [0, 0, -52], 1.05: [0, 0, -80], 1.25: [0, 0, -56], w: Z})},
             "head": {"rotation": eased({0: Z, 0.3: [0, 0, 9], 1.2: [0, 0, 9], w: Z})}, "chest": {"rotation": eased({0: Z, 0.3: [0, 0, 3], 1.2: [0, 0, 3], w: Z})}, **hide}
    hurt = {"chest": {"rotation": kf({0: Z, 0.07: [-10, 6, 4], 0.18: [4, -2, -2], 0.3: Z})}, "head": {"rotation": kf({0: Z, 0.07: [-12, -8, 6], 0.2: [5, 3, -2], 0.3: Z})},
            **arms(lambda s: kf({0: Z, 0.07: [0, 0, s * -34], 0.3: Z})), **hide}
    # death: he sinks into his own heap, the head comes to rest on it, tilted
    death = {"root": {"position": eased({0: Z, 0.25: [0, -2, 0], 0.8: [0, -15, 0], 1.0: [0, -16, 0]})},
             "body": {"scale": eased({0: [1, 1, 1], 0.3: [1.05, 1, 1.05], 0.8: [1.25, 1, 1.25], 1.0: [1.3, 1, 1.3]})},
             "head": {"rotation": eased({0: Z, 0.3: [8, 0, -4], 0.8: [10, 12, 12], 1.0: [8, 14, 14]})},
             "arm_left": {"rotation": eased({0: Z, 1.0: [0, 0, -44]})}, "arm_right": {"rotation": eased({0: Z, 1.0: [0, 0, 34]})}, **hide}
    return {"idle": clip(p, idle, loop=True), "walk": hop(0.7, 1.6, 0.10, 4), "run": hop(0.48, 2.6, 0.16, 8), "attack": clip(a, throw), "greet": clip(w, greet),
            "hurt": clip(0.3, hurt), "death": clip(1.0, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Snow Guard", "name_de": "Schneewächter", "faction": "Living",
    "summary": "Der überarbeitete Schneegolem: Schal, Astarme zum Werfen und unter dem Kürbis ein Schneemanngesicht. Seine Schneebälle "
               "tun weh und lassen Monster erfrieren, er bewacht seinen Platz und wird mit Packeis hitzefest.",
    "abilities": ["Schneebälle frieren Monster ein", "Bewacht seinen Platz", "Mit Packeis gehärtet schmilzt er nirgends", "Lässt sich mit Schneebällen flicken"],
    "sounds": [], "triggers": ["attack", "greet"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 3), "density": 2,
    "materials": [("*", _painter(""))], "texture_variants": {"_ice": [("*", _painter("_ice"))]},
    "post_geo": finish, "details": light(shadow=False),
}
