"""Lookout Parrot (Späherpapagei), the UMR rework of the vanilla parrot, in plain Minecraft blocks (density 2, faces -Z).

Vanilla's parrot is three thin boxes. This one has a deep chest, a head with a hooked beak and a bare cheek, a crest
that rises when it is alarmed, wings in two links that fold and spread, a long tail and gripping feet. Five plumages
like vanilla: scarlet (base texture), ``_blue``, ``_green``, ``_yellow`` (blue and gold) and ``_grey`` (cockatiel).
"""
from __future__ import annotations

import math

from mobs._farm import along, t
from mobs._fk_gait import eased
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from mobs._pelt import tooth
from surface import hexc
from umr_mob import Bone, box, clip, cycle, kf, wave

KINDS = Kinds()
Z = [0, 0, 0]
TILT = 24                                                   # the body leans forward, the tail hangs behind
#            main light/plain/dark              breast light/plain          coverts     quills light/dark        cheek      beak light/dark       tail
COATS = {
    "": (("#e8402f", "#cb2a20", "#a01a16"), ("#e8402f", "#cb2a20"), "#f0b62e", ("#2f7fd0", "#1f5aa8"), "#f6ede0", ("#e9dcc4", "#2b2628"), "#1f5aa8"),
    "_blue": (("#3f7de0", "#2b5fc4", "#1d4397"), ("#3f7de0", "#2b5fc4"), "#2450a8", ("#1d3f88", "#142c63"), "#f2c53a", ("#3a3a42", "#232329"), "#142c63"),
    "_green": (("#72c53c", "#54a42c", "#3a7d1f"), ("#8fd654", "#72c53c"), "#d8412e", ("#2f7fd0", "#1f5aa8"), "#eef0d8", ("#f0c178", "#b5763c"), "#2f7fd0"),
    "_yellow": (("#3aa0dc", "#2583c0", "#17629a"), ("#ffd548", "#f0b62e"), "#2583c0", ("#17629a", "#104872"), "#f6ede0", ("#3a3a42", "#232329"), "#f0b62e"),
    "_grey": (("#b4b2b6", "#97959b", "#75737a"), ("#c3c1c5", "#aeacb1"), "#e6e4e6", ("#6a686f", "#4c4a51"), "#f58a3c", ("#8d8688", "#5e595c"), "#5a5860"),
}


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 5, 0), rotation=(TILT, 0, 0), cubes=[*tag("body", [box(-2, 3, -1.75, 4, 6.5, 4), box(-1.5, 3.5, -2.5, 3, 4.5, 1.5)]), *tag("rump", box(-1.5, 2, -0.5, 3, 2, 2.5))]),
        Bone("head", "body", (0, 9, 0), rotation=(-TILT, 0, 0), cubes=[
            *tag("head", box(-2, 8.5, -2.5, 4, 4, 4)), *tag("beak", [box(-1, 9.5, -4, 2, 2, 2), box(-0.5, 8.5, -4.5, 1, 2.5, 1)])]),
        Bone("jaw", "head", (0, 9.5, -2.5), cubes=tag("jaw", box(-0.5, 8.5, -3.5, 1, 1.5, 1.5))),
        Bone("crest", "head", (0, 12, -1), rotation=(-20, 0, 0), cubes=tag("crest", [box(-0.5, 12, -1.5, 1, 1.5, 3), box(-0.5, 13, 0, 1, 1, 3), box(-0.5, 13.5, 2, 1, 1, 1.5)])),
        Bone("tail", "body", (0, 3, 1.5), rotation=(14, 0, 0), cubes=tag("tail", [box(-1.5, -1, 0.75, 3, 4.5, 1), box(-1, -4, 1, 2, 4, 1), box(-0.5, -6, 1.25, 1, 3, 1)])),
    ]
    for side, s in (("left", 1), ("right", -1)):
        out += [
            Bone(f"wing_{side}", "body", (s * 2, 8.5, 0), cubes=tag("wing", [box(1.75 if s > 0 else -2.75, 4.5, -1.5, 1, 5, 4), box(2.25 if s > 0 else -3.25, 7, -1.5, 1, 2.5, 3)])),
            Bone(f"wing_{side}_tip", f"wing_{side}", (s * 2.25, 5, 0.5), cubes=tag("quill", box(1.5 if s > 0 else -2.5, 1, -0.5, 1, 4.5, 3))),
            Bone(f"leg_{side}", "root", (s * 1, 3, 0.5), cubes=[*tag("leg", box(0.5 if s > 0 else -1.5, 0.5, 0, 1, 3, 1)), *tag("foot", [box(0.25 if s > 0 else -1.75, 0, -2, 1.5, 1, 3.5)])]),
        ]
    return KINDS.strip(out)


def _painter(name: str):
    main, breast, covert, quill, cheek, beak, tailtip = COATS[name]
    grey = name == "_grey"
    ring, line = "#ffffff" if name != "_blue" else "#ffe27a", {"_blue": "#d9a92a", "_green": "#cfd6b0"}.get(name, "#d6b9ac")

    def rows(ramp, a, y, seed, k=0):
        """Feathers in rows three texels high; each row shows the dark tips of the one above, set off by one."""
        r, c = t(y) % 3, (t(a) + (t(y) // 3 + seed) % 2) % 2
        return hexc(ramp[min(len(ramp) - 1, k + (r == 0 or r == 1 and c == 0 and seed != 0))])

    def paint(kind, bone, p, n):
        x, y, z = p
        a, ax = along(p, n), abs(x)
        up, down, side = n[1] > 0.5, n[1] < -0.5, abs(n[0]) > 0.5
        if kind in ("body", "rump"):
            if n[2] < -0.5 or down or (side or up) and z < -1:
                return hexc(breast[int(down or y < 4.5 or t(y) % 4 == 0 and (t(a) + t(y) // 4) % 3 == 0)])
            return rows(main, a, y, 0, int(y < 5))
        if kind == "head":
            if side and 10 <= y < 11.5 and -2 <= z < -0.5:                  # a large bird's eye in a pale ring
                if 10.5 <= y and -1.5 <= z:
                    return hexc("#fffdf6" if y >= 11 and z < -1 else "#17110f")
                return hexc(main[0] if grey else ring)
            if (side and z < 0 or n[2] < -0.5) and y < 11 and not grey:      # the bare cheek with its fine lines
                return hexc(cheek if y >= 10.5 or t(y) % 2 else line)
            if grey:
                if side and 9 <= y < 10 and -1 <= z < 0.5:
                    return hexc(cheek)
                return hexc("#f4dc74" if z < 0.5 - 0.5 * tooth(y if side else x, 2) else main[1])
            if name == "_green" and y > 11.5 and z < -1:
                return hexc("#d8412e")                              # a red brow
            return hexc(main[0 if up or y > 11.5 else 1])
        if kind == "beak":
            pale = name in ("", "_green") and (up or y > 9.5) and z > -4
            return hexc(beak[0] if pale else beak[1] if name in ("", "_green") else beak[0 if up or y > 10.5 else 1])
        if kind == "jaw":
            return hexc(beak[1])
        if kind == "crest":
            return hexc("#f4dc74" if grey else covert if name == "_yellow" else main[0 if y > 13 else 1] if y < 14 else quill[0])
        if kind == "wing":
            if y < 5.5 + 0.5 * (t(z) % 2):
                return hexc(covert)
            return hexc(main[0]) if up else rows(main, z if side else x, y, 1, int(y < 7))
        if kind == "quill":
            return hexc(quill[int(t(z if side else x) % 2 == 0 or y < 1.5)])
        if kind == "tail":
            if y < -4.5:
                return hexc(quill[1])
            return hexc((tailtip if y < 0 else main[1]) if t(x) % 2 or not (n[2] or up) else quill[1] if y < 0 else main[2])
        return hexc("#5b5357" if up or y > 1 else "#3a3438") if not grey else hexc("#c59a94" if up or y > 1 else "#9d746f")
    return KINDS.material(paint)


def _wings(fold, tip) -> dict:
    """``fold(side)`` and ``tip(side)``: keys of the two links, side = 1 left, -1 right."""
    return {k: v for side, s in (("left", 1), ("right", -1)) for k, v in ((f"wing_{side}", {"rotation": fold(s)}), (f"wing_{side}_tip", {"rotation": tip(s)}))}


def _beat(angle: float, lean: float) -> list[float]:
    """A wing raised by ``angle`` in a plane turned by ``lean``: the beat stays upright although the body leans forward."""
    a, l = math.radians(angle), math.radians(lean)
    # Rx(lean) * Rz(angle), written as the Rz * Ry * Rx the renderer applies
    y = math.asin(-math.sin(l) * math.sin(a))
    return [round(math.degrees(v), 3) for v in (math.atan2(math.sin(l) * math.cos(a), math.cos(l)), y, math.atan2(math.cos(l) * math.sin(a), math.cos(a)))]


def clips() -> dict:
    still = _wings(lambda s: kf({0: Z}), lambda s: kf({0: Z}))
    # idle (4 s): the head jerks from side to side as birds do, once the wings are shaken out
    p = 4.0
    idle = {"body": {"scale": cycle(2.0, 10, lambda ph: [1 + 0.02 * wave(ph), 1, 1 + 0.02 * wave(ph)])},
            "head": {"rotation": kf({0: Z, 0.7: Z, 0.78: [0, 32, 0], 1.5: [0, 32, 0], 1.58: [6, 10, 14], 2.2: [6, 10, 14], 2.28: [0, -34, 0], 3.1: [0, -34, 0], 3.2: Z, p: Z})},
            "crest": {"rotation": kf({0: Z, 0.75: Z, 0.85: [-18, 0, 0], 1.4: [-10, 0, 0], 2.2: Z, p: Z})},
            "tail": {"rotation": cycle(p, 16, lambda ph: [3 * wave(3 * ph), 0, 2 * wave(ph)])},
            **_wings(lambda s: kf({0: Z, 3.3: Z, 3.4: [0, 0, s * 24], 3.5: [0, 0, s * 6], 3.6: [0, 0, s * 18], 3.75: Z, p: Z}), lambda s: kf({0: Z, p: Z}))}
    # walk (0.5 s): a waddle
    w = 0.5
    walk = {"root": {"position": cycle(w, 10, lambda ph: [0, 0.35 * abs(wave(ph)), 0])}, "body": {"rotation": cycle(w, 10, lambda ph: [2, 0, 6 * wave(ph)])},
            "head": {"rotation": cycle(w, 10, lambda ph: [-3 + 5 * wave(2 * ph), 0, -5 * wave(ph)])}, "tail": {"rotation": cycle(w, 10, lambda ph: [4 * wave(2 * ph), 0, 6 * wave(ph, 0.2)])},
            "leg_left": {"rotation": cycle(w, 10, lambda ph: [34 * wave(ph), 0, 0])}, "leg_right": {"rotation": cycle(w, 10, lambda ph: [-34 * wave(ph), 0, 0])}, **still}
    # fly (0.36 s): body level, feet tucked, wings beat with trailing tips
    f = 0.36
    fly = {"root": {"position": cycle(f, 12, lambda ph: [0, 1 + 0.6 * wave(ph, 0.5), 0])}, "body": {"rotation": cycle(f, 12, lambda ph: [38 + 2 * wave(ph), 0, 0])},
           "head": {"rotation": cycle(f, 12, lambda ph: [-34 - 2 * wave(ph), 0, 0])}, "crest": {"rotation": kf({0: [14, 0, 0], f: [14, 0, 0]})},
           "tail": {"rotation": cycle(f, 12, lambda ph: [-4 + 5 * wave(ph, 0.3), 0, 0])},
           "leg_left": {"rotation": kf({0: [62, 0, 0], f: [62, 0, 0]})}, "leg_right": {"rotation": kf({0: [62, 0, 0], f: [62, 0, 0]})},
           **_wings(lambda s: cycle(f, 12, lambda ph: _beat(s * (74 + 46 * wave(ph)), -34)), lambda s: cycle(f, 12, lambda ph: [0, 0, s * (8 + 30 * wave(ph, -0.2))]))}
    # sit (3 s): crouched on its feet, plumage fluffed up
    s_ = 3.0
    sit = {"root": {"position": kf({0: [0, -1.5, 0], s_: [0, -1.5, 0]})}, "body": {"rotation": kf({0: [-6, 0, 0], s_: [-6, 0, 0]}), "scale": cycle(s_, 12, lambda ph: [1.06 + 0.02 * wave(ph), 1, 1.06 + 0.02 * wave(ph)])},
           "head": {"rotation": kf({0: [6, 0, 0], 1.0: [6, 0, 0], 1.1: [8, 24, 6], 2.0: [8, 24, 6], 2.1: [6, 0, 0], s_: [6, 0, 0]})}, "tail": {"rotation": kf({0: [22, 0, 0], s_: [22, 0, 0]})},
           "leg_left": {"position": kf({0: [0, 1.5, 0], s_: [0, 1.5, 0]}), "rotation": kf({0: Z, s_: Z})}, "leg_right": {"position": kf({0: [0, 1.5, 0], s_: [0, 1.5, 0]}), "rotation": kf({0: Z, s_: Z})}, **still}
    # dance (0.8 s): bobs and sways to the record, the crest up
    d = 0.8
    dance = {"root": {"position": cycle(d, 12, lambda ph: [1.2 * wave(ph), -0.8 + 0.8 * wave(2 * ph), 0])}, "body": {"rotation": cycle(d, 12, lambda ph: [0, 0, 16 * wave(ph)])},
             "head": {"rotation": cycle(d, 12, lambda ph: [12 * wave(2 * ph), 0, -28 * wave(ph)])}, "crest": {"rotation": kf({0: [-34, 0, 0], d: [-34, 0, 0]})}, "tail": {"rotation": cycle(d, 12, lambda ph: [0, 0, -18 * wave(ph)])},
             "leg_left": {"position": cycle(d, 12, lambda ph: [-1.2 * wave(ph), 0.8 - 0.8 * wave(2 * ph), 0])}, "leg_right": {"position": cycle(d, 12, lambda ph: [-1.2 * wave(ph), 0.8 - 0.8 * wave(2 * ph), 0])},
             **_wings(lambda s: cycle(d, 12, lambda ph: [0, 0, s * (22 + 18 * wave(2 * ph))]), lambda s: kf({0: Z, d: Z}))}
    # attack (0.4 s): a peck; the hit has landed when the clip starts
    attack = {"body": {"rotation": eased({0: Z, 0.05: [-10, 0, 0], 0.12: [34, 0, 0], 0.4: Z}, 1)}, "head": {"rotation": eased({0: Z, 0.05: [-14, 0, 0], 0.12: [30, 0, 0], 0.4: Z}, 1)},
              "jaw": {"rotation": kf({0: Z, 0.05: [30, 0, 0], 0.12: Z, 0.4: Z})}, "crest": {"rotation": kf({0: Z, 0.05: [-40, 0, 0], 0.25: [-34, 0, 0], 0.4: Z})},
              **_wings(lambda s: eased({0: Z, 0.06: [0, 0, s * 60], 0.4: Z}, 1), lambda s: eased({0: Z, 0.06: [0, 0, s * 26], 0.4: Z}, 1))}
    # alarm (1 s): crest and wings up, calls
    alarm = {"body": {"rotation": eased({0: Z, 0.15: [-12, 0, 0], 0.8: [-10, 0, 0], 1.0: Z})}, "head": {"rotation": eased({0: Z, 0.15: [-12, 0, 0], 0.35: [-6, 0, 0], 0.5: [-14, 0, 0], 0.7: [-6, 0, 0], 1.0: Z})},
             "jaw": {"rotation": kf({0: Z, 0.15: [32, 0, 0], 0.35: [6, 0, 0], 0.5: [32, 0, 0], 0.7: [4, 0, 0], 1.0: Z})}, "crest": {"rotation": eased({0: Z, 0.12: [-46, 0, 0], 0.8: [-42, 0, 0], 1.0: Z})},
             **_wings(lambda s: eased({0: Z, 0.15: [0, 0, s * 78], 0.3: [0, 0, s * 50], 0.45: [0, 0, s * 80], 0.6: [0, 0, s * 52], 1.0: Z}), lambda s: eased({0: Z, 0.15: [0, 0, s * 30], 0.8: [0, 0, s * 20], 1.0: Z}))}
    hurt = {"body": {"rotation": eased({0: Z, 0.07: [-14, 8, 6], 0.18: [6, -4, -2], 0.35: Z})}, "head": {"rotation": eased({0: Z, 0.07: [-18, -10, 0], 0.35: Z})}, "crest": {"rotation": eased({0: Z, 0.07: [-40, 0, 0], 0.35: Z})},
            **_wings(lambda s: eased({0: Z, 0.08: [0, 0, s * 70], 0.35: Z}), lambda s: eased({0: Z, 0.08: [0, 0, s * 24], 0.35: Z}))}
    fall = {"root": {"rotation": eased({0: Z, 0.3: [-20, 0, 0], 0.7: [-88, 0, 0], 1.0: [-84, 0, 0]}, 1), "position": eased({0: Z, 0.3: [0, 1, 0], 0.7: [0, 2.5, 0], 1.0: [0, 2.5, 0]}, 1)},
            "head": {"rotation": eased({0: Z, 0.3: [-14, 0, 0], 1.0: [22, 18, 0]})}, "leg_left": {"rotation": eased({0: Z, 0.7: [-24, 0, 0], 1.0: [-20, 0, 6]})}, "leg_right": {"rotation": eased({0: Z, 0.7: [-16, 0, 0], 1.0: [-12, 0, -6]})},
            **_wings(lambda s: eased({0: Z, 0.25: [0, 0, s * 80], 0.7: [0, 0, s * 58], 1.0: [0, 0, s * 64]}), lambda s: eased({0: Z, 0.7: [0, 0, s * 20], 1.0: [0, 0, s * 16]}))}
    return {"idle": clip(p, idle, loop=True), "walk": clip(w, walk, loop=True), "fly": clip(f, fly, loop=True), "sit": clip(s_, sit, loop=True), "dance": clip(d, dance, loop=True),
            "attack": clip(0.4, attack), "alarm": clip(1.0, alarm), "hurt": clip(0.35, hurt), "death": clip(1.0, fall, loop="hold_on_last_frame")}


SPEC = {
    "name": "Lookout Parrot", "name_de": "Späherpapagei", "faction": "Living",
    "summary": "Der überarbeitete Papagei: Hakenschnabel, Federhaube und zweiteilige Flügel in fünf Farben. Er bleibt beim Springen auf der "
               "Schulter, warnt vor Monstern im Rücken, hackt nach Angreifern, lässt sich heilen und züchten.",
    "abilities": ["Bleibt beim Springen auf der Schulter", "Warnt vor Monstern im Rücken", "Hackt nach Angreifern", "Heilbar mit Samen, züchtbar mit Melonenscheiben"],
    "sounds": [], "triggers": ["alarm"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 1.5), "density": 2,
    "materials": [("*", _painter(""))],
    "texture_variants": {name: [("*", _painter(name))] for name in COATS if name},
    "post_geo": finish, "details": light(shadow=False),
}
