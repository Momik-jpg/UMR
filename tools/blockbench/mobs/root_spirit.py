"""Root Spirit (Wurzelgeist): the small spirit the Living Warden and the Witch of Life call out of the ground.

It keeps the vanilla vex's plan (big block head, small body without legs, two arms, two wings, a blade in the right
hand) but is grown instead of dressed (density 2, faces -Z, model left = +X):
* a stump of a head with a bark brow over two glowing eyes, a cap of leaves that hangs over its edge and two
  twig antlers with buds;
* a knotted trunk with a glowing heart of sap, running out into three dangling roots;
* root arms: the left one ends in a claw, the right one holds a sword grown from a thorn, with a guard, a grip
  and a vein of sap down the blade;
* two leaf wings with a midrib.
"_charging" uses the same UVs: while it dives through the walls its sap boils amber and shows in the bark.
"""
from __future__ import annotations

import math

from mobs._folk import Kinds, plate, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

KINDS = Kinds()
WING = (0, 48, 0)
ROOTS = {"root_mid": 14, "root_mid_tip": 16}


# ---------------------------------------------------------------- model
def _wing(u, v):
    """Outline of a leaf wing in its own plane: u from the back outwards, v up."""
    t = u / 8.5
    if not 0 <= t <= 1:
        return False
    mid = 9.5 + 3.2 * t
    half = 2.9 * math.sin(math.pi * min(1, 0.12 + 0.88 * t) ** 0.8) + 0.35
    return abs(v - mid) < half and not (v < mid and int(u) in (3, 6) and v < mid - half + 1)


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 8, 0), cubes=[
            *tag("bark", [box(-2, 6.5, -1.5, 4, 3, 3), box(-1.5, 4.5, -1, 3, 2.5, 2)]),
            *tag("heart", box(-1, 7, -2, 2, 2, 1)),
            *tag("moss", box(-2.5, 8.5, -2, 5, 1, 4))]),
        Bone("head", "body", (0, 9.5, 0), cubes=[
            *tag("face", box(-3, 9.5, -3, 6, 5.5, 6)), *tag("bark", box(-3.5, 13, -3.5, 7, 1, 2)),
            *tag("bark", box(-1, 11, -3.5, 2, 1.5, 1)),
            *tag("leaf", [box(-3.5, 14.5, -3.5, 7, 1.5, 7), box(-2.5, 15.5, -2.5, 5, 1, 5), box(-4, 12.5, 0.5, 1, 2.5, 2),
                          box(3, 12, -1, 1, 3, 2), box(-2, 12, 3, 3, 3, 1)])]),
        Bone("root_mid", "body", (0, 5, 0), rotation=(ROOTS["root_mid"], 0, 0), cubes=tag("bark", box(-1, 2, -1, 2, 3.5, 2))),
        Bone("root_mid_tip", "root_mid", (0, 2.5, 0), rotation=(ROOTS["root_mid_tip"], 0, 0), cubes=tag("tip", box(-0.5, -0.5, -0.5, 1, 3.5, 1))),
    ]
    left = [
        Bone("antler_left", "head", (2, 16, 0), rotation=(0, 0, 22), cubes=[
            *tag("bark", [box(1.5, 15.5, -0.5, 1, 4.5, 1), box(2.5, 17.5, -0.5, 1.5, 1, 1)]), *tag("bud", box(1.25, 19.5, -0.75, 1.5, 1.5, 1.5))]),
        Bone("root_side_left", "body", (1.5, 5.5, 0), rotation=(6, 0, -16), cubes=tag("tip", box(1, 2, -0.5, 1, 4, 1))),
        Bone("arm_left", "body", (2.5, 9, 0), rotation=(0, 0, -14), cubes=tag("bark", box(2, 5.5, -0.75, 1.5, 4, 1.5))),
        Bone("wing_left", "body", (1, 8.5, 1.5), rotation=WING, cubes=tag("wing", plate(lambda z, y: _wing(z - 1.5, y), 1.5, 10, 6.5, 16, 0.5, 1.5, "x"))),
    ]
    flipped = mirror([Bone(b.name, b.parent, b.pivot, b.rotation, [c for _, c in b.cubes]) for b in left])
    for b, src in zip(flipped, left):
        b.cubes = [(k, c) for (k, _), c in zip(src.cubes, b.cubes)]
    out += left + flipped + [
        Bone("forearm_left", "arm_left", (2.75, 6, 0), cubes=[
            *tag("bark", box(1.75, 2.5, -1, 2, 3.5, 2)),
            *tag("claw", [box(1.5, 1, -1.25, 1, 2, 1), box(3, 1, -1.25, 1, 2, 1), box(2.25, 1, 0.25, 1, 2, 1)])]),
        Bone("forearm_right", "arm_right", (-2.75, 6, 0), cubes=[
            *tag("bark", box(-3.75, 3, -1, 2, 3, 2)), *tag("leaf", box(-4, 3, -1.5, 2.5, 1, 3))]),
        # the thorn sword, held forward like the vex's: pommel bud, bark grip, a guard of two thorns bent towards the
        # tip, a broad flat blade that tapers in steps and a raised rib with a vein of sap down its middle
        Bone("blade", "forearm_right", (-2.75, 3.5, 0), rotation=(-62, 0, 0), cubes=[
            *tag("bud", box(-3.5, 6, -0.75, 1.5, 1.5, 1.5)), *tag("grip", box(-3.25, 1.5, -0.5, 1, 4.5, 1)),
            *tag("guard", [box(-3.75, 0.5, -2.5, 2, 1.5, 5), box(-3.25, -1, -3, 1, 2, 1), box(-3.25, -1, 2, 1, 2, 1)]),
            *tag("blade", [box(-3.25, -6, -1.5, 1, 6.5, 3), box(-3.25, -8, -1, 1, 2, 2), box(-3.25, -9.5, -0.5, 1, 1.5, 1)]),
            *tag("rib", box(-3.5, -7, -0.5, 1.5, 7.5, 1))])]
    return KINDS.strip(out)


# ---------------------------------------------------------------- texture
BARK = ["#2b1a10", "#432a19", "#5d3c24", "#785133", "#966b45"]
LEAF = ["#24451a", "#356324", "#4b8230", "#67a03e", "#8cbf57"]
SAP = {False: ["#6fbf2a", "#b4ee4a", "#ecffb0"], True: ["#d8641a", "#ffa630", "#ffe9a0"]}
THORN = ["#4a3a26", "#7d6a45", "#b3a677", "#d6cb9f", "#fdf8e4"]


def _i(v):
    return math.floor(v * 2 + 1e-6)


def _bark(a, y, salt=0, base=2):
    """Bark in upright plates: long dark grooves, one lit edge beside each."""
    lane = math.floor((a + 40) / 1.5)
    u = _i(a + 40) % 3
    h = hash01(lane, math.floor(y / 2.5 + 0.5 * (lane % 2)), salt)
    return hexc(BARK[base - 1 if u == 0 and h > 0.25 else base + 1 if u == 1 and h > 0.5 else base])


def _paint(charging: bool):
    sap = SAP[charging]

    def paint(kind, bone, p, n):
        x, y, z = p
        ax = abs(x)
        a = x if abs(n[2]) > 0.5 else z
        if kind == "face":
            if n[2] < -0.5:
                if 11.5 < y < 13 and 1 < ax < 2.5:                      # square eyes, bright in the middle
                    return hexc(sap[2] if y > 12 and ax < 2 else sap[1]), True
                if 11 < y < 13 and 0.5 < ax < 3:
                    return hexc(BARK[0])
                if 10.5 < y < 11 and ax < 1.5 or 10 < y < 10.5 and 1.5 < ax < 2.5:
                    return hexc(BARK[0])                                # a crooked slit of a mouth
            if charging and n[1] == 0 and hash01(math.floor(a), math.floor(y / 2), 5) > 0.86 and _i(a) % 2:
                return hexc(sap[1]), True
            return _bark(a, y, 1, 1 if n[1] < 0 else 2)
        if kind == "bark":
            if n[1]:
                return hexc(BARK[4 if n[1] > 0 else 1] if (_i(x) + _i(z)) % 5 else BARK[2])
            if charging and hash01(_i(a), math.floor(y), 8) > 0.94:
                return hexc(sap[1]), True
            return _bark(a, y, 2, 3 if y > 13 and bone == "head" else 2)
        if kind == "heart":
            return hexc(sap[2] if n[2] < 0 and ax < 0.5 and y > 8 else sap[1] if n[2] < 0 else sap[0]), True
        if kind == "tip":
            return hexc(BARK[max(0, min(3, math.floor(y / 1.6)))])
        if kind == "claw":
            return hexc(THORN[1 if y > 2 else 2])
        if kind == "moss":
            return hexc(LEAF[3 if n[1] > 0 else 2 if hash01(_i(a) // 2, 3) > 0.4 else 1])
        if kind == "leaf":
            if n[1] < -0.5:
                return hexc(LEAF[0])
            h = hash01(math.floor(a), math.floor(y if not n[1] else z), 4)
            k = 3 if n[1] > 0.5 else 2
            return hexc(LEAF[k + (1 if h > 0.7 else -1 if h < 0.25 else 0)])
        if kind == "bud":
            return hexc(sap[1 if n[1] > 0 or n[2] < 0 else 0]), True
        if kind == "blade":                                             # both edges ground bright, darker towards the rib
            half = 1.5 if y > -6 else 1 if y > -8 else 0.5
            if abs(n[0]) < 0.5 or half - abs(z) < 0.5:
                return hexc(THORN[4 if z < 0 or n[1] < 0 else 3])
            return hexc(THORN[3 if z < 0 and hash01(math.floor(y / 1.5), 6) > 0.35 else 2])
        if kind == "rib":
            if abs(n[0]) > 0.5 and z < 0:
                return hexc(sap[2 if y > -2 else 1 if y > -5 else 0]), True
            return hexc(THORN[1])
        if kind == "guard":
            if n[1] > 0 or y > 1.5 and not n[1]:
                return hexc(BARK[4])
            return hexc(THORN[2 if y < -0.5 else 1] if abs(z) > 2 else BARK[3 if _i(z + 9) % 3 else 1])
        if kind == "grip":
            return hexc(BARK[1 if _i(y + (z if n[0] else 0)) % 3 == 0 else 3])
        # wing: a leaf with a lit midrib and side veins
        mid = 9.5 + 3.2 * (z - 1.5) / 8.5
        if abs(y - mid) < 0.35:
            return hexc(LEAF[4])
        if _i(z - abs(y - mid)) % 5 == 0:
            return hexc(LEAF[1])
        return hexc(LEAF[3 if y > mid else 2])
    return paint


# ---------------------------------------------------------------- animation
def clips() -> dict:
    z = [0, 0, 0]

    def hover(period, flap, lean, arm, trail):
        out = {"root": {"position": cycle(period * 4, 16, lambda ph: [0, 0.7 * wave(ph), 0])},
               "body": {"rotation": cycle(period * 4, 16, lambda ph: [lean + 2 * wave(ph, 0.2), 0, 2 * wave(ph, 0.1)])},
               "head": {"rotation": cycle(period * 4, 16, lambda ph: [-lean * 0.8 + 2 * wave(ph, 0.4), 4 * wave(ph, 0.3), 3 * wave(ph)])}}
        for s, side in ((1, "left"), (-1, "right")):
            out[f"wing_{side}"] = {"rotation": cycle(period, 8, lambda ph, s=s: [0, s * flap * wave(ph), s * 6 * wave(ph, 0.25)])}
            out[f"arm_{side}"] = {"rotation": cycle(period * 4, 16, lambda ph, s=s: [arm + 4 * wave(ph, 0.1 * s), 0, -s * 3 * wave(ph)])}
            out[f"forearm_{side}"] = {"rotation": cycle(period * 4, 16, lambda ph, s=s: [-14 + 4 * wave(ph, 0.2 * s), 0, 0])}
            out[f"root_side_{side}"] = {"rotation": cycle(period * 4, 16, lambda ph, s=s: [trail + 7 * wave(ph, 0.2 * s), 0, 5 * wave(ph, 0.3)])}
        out["root_mid"] = {"rotation": cycle(period * 4, 16, lambda ph: [trail + 6 * wave(ph, -0.1), 0, 5 * wave(ph)])}
        out["root_mid_tip"] = {"rotation": cycle(period * 4, 16, lambda ph: [trail * 0.6 + 10 * wave(ph, -0.25), 0, 8 * wave(ph, -0.15)])}
        return out

    idle, walk = hover(0.5, 20, 0, 0, 0), hover(0.3, 28, 16, 12, 22)
    # Charge (loop while it dives): stretched out, blade levelled at the victim, wings beating hard.
    charge = hover(0.15, 34, 38, 0, 34)
    charge["arm_right"] = {"rotation": cycle(0.6, 8, lambda ph: [-98 + 4 * wave(ph), 0, 0])}
    charge["forearm_right"] = {"rotation": cycle(0.6, 8, lambda ph: [-4 + 2 * wave(ph), 0, 0])}
    charge["arm_left"] = {"rotation": cycle(0.6, 8, lambda ph: [42 + 5 * wave(ph), 0, 0])}

    # Attack (0.4 s): the blow has landed when the clip starts: a short lift, a cut down across the body.
    attack = {"body": {"rotation": kf({0: z, 0.05: [-8, 14, 0], 0.12: [18, -26, 0], 0.22: [14, -20, 0], 0.4: z})},
              "head": {"rotation": kf({0: z, 0.05: [6, -10, 0], 0.12: [-12, 18, 0], 0.4: z})},
              "root": {"position": kf({0: z, 0.05: [0, 0.6, 0.8], 0.12: [0, -0.4, -2.5], 0.22: [0, -0.2, -2], 0.4: z})},
              "arm_right": {"rotation": kf({0: z, 0.05: [-140, 0, 14], 0.12: [-46, 0, -34], 0.22: [-36, 0, -30], 0.4: z})},
              "forearm_right": {"rotation": kf({0: [-14, 0, 0], 0.05: [-34, 0, 0], 0.12: z, 0.4: [-14, 0, 0]})},
              "arm_left": {"rotation": kf({0: z, 0.05: [-24, 0, 0], 0.12: [34, 0, -20], 0.4: z})},
              "wing_left": {"rotation": kf({0: z, 0.06: [0, -26, 0], 0.13: [0, 30, 0], 0.4: z})},
              "wing_right": {"rotation": kf({0: z, 0.06: [0, 26, 0], 0.13: [0, -30, 0], 0.4: z})}}
    hurt = {"body": {"rotation": kf({0: z, 0.07: [-16, 10, 8], 0.17: [6, -5, -3], 0.3: z})},
            "head": {"rotation": kf({0: z, 0.07: [-10, -12, 6], 0.18: [4, 4, 0], 0.3: z})},
            "arm_left": {"rotation": kf({0: z, 0.07: [-20, 0, -30], 0.3: z})},
            "arm_right": {"rotation": kf({0: z, 0.07: [-20, 0, 30], 0.3: z})}}
    # Death (1 s): the sap goes out, it curls up and drops like a dry root.
    d = 1.0
    death = {"root": {"rotation": kf({0: z, 0.2: [-14, 0, 0], 0.6: [70, 0, 20], 0.7: [80, 0, 24], d: [80, 0, 24]}),
                      "position": kf({0: z, 0.2: [0, 1.5, 0], 0.6: [0, 2.5, 0], 0.7: [0, 3, 0], d: [0, 3, 0]})},
             "head": {"rotation": kf({0: z, 0.2: [-20, 0, 0], 0.6: [24, 0, 0], d: [28, 0, 6]})}}
    for s, side in ((1, "left"), (-1, "right")):
        death[f"wing_{side}"] = {"rotation": kf({0: z, 0.15: [0, s * 30, 0], 0.6: [0, -s * 30, 0], d: [0, -s * 34, 0]})}
        death[f"arm_{side}"] = {"rotation": kf({0: z, 0.2: [-40, 0, -s * 40], 0.65: [-50, 0, s * 16], d: [-54, 0, s * 18]})}
        death[f"root_side_{side}"] = {"rotation": kf({0: z, 0.6: [-40, 0, 0], d: [-46, 0, 0]})}
    return {"idle": clip(2.0, idle, loop=True), "walk": clip(1.2, walk, loop=True), "charge": clip(0.6, charge, loop=True),
            "attack": clip(0.4, attack), "hurt": clip(0.3, hurt), "death": clip(d, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Root Spirit", "name_de": "Wurzelgeist", "faction": "Living",
    "summary": "Kleiner Waldgeist aus Rinde, Blättern und Saft: fliegt durch Wände, sein Dornenarm ist die Klinge. Beim Sturzflug kocht der Saft bernsteinfarben in der Rinde.",
    "abilities": ["Fliegt durch Wände", "Sturzangriff mit Dornenklinge", "Verlangsamt sein Ziel"],
    "sounds": ["root_spirit/ambient", "root_spirit/hurt", "root_spirit/death", "root_spirit/charge"],
    "triggers": [], "density": 2, "post_geo": finish, "details": light(shadow=False, folds=True),
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 2),
    "materials": [("*", KINDS.material(_paint(False)))],
    "texture_variants": {"_charging": [("*", KINDS.material(_paint(True)))]},
}
