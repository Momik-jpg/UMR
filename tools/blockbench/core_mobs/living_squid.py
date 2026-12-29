"""Squid of UMR Core: the vanilla squid (upright body, eight arms in a ring), but its arms bend in three places.

So it can close them round prey and spread them before the ink. ``glow`` paints the glow squid."""
from __future__ import annotations

import math

from core_mobs._vanilla import Kinds, Z, clip, kf, rot, tone
from surface import hash01
from umr_mob import Bone, box, cycle

TOP, HANG = 14.0, 6                                             # upper edge of the body, length of one piece of an arm
ARMS = 8
BLUE = ("#122737", "#223b4d", "#385265", "#46627a", "#546d80", "#708899")
TEAL = ("#095656", "#126d6e", "#227f80", "#2f9799", "#32a1a1", "#3ab5b2")
SPOTS = (((-4, 5), (-3, 5), (-4, 4)), ((2, 1), (3, 1), (3, 0)), ((3, 9), (4, 9)), ((-2, -1), (-1, -1)))


def make(glow: bool):
    kinds = Kinds()
    ramp = TEAL if glow else BLUE

    def bones() -> list[Bone]:
        base = TOP - 16
        out = [Bone("root", None, (0, 6, 0)), Bone("body", "root", (0, 6, 0), cubes=[("body", box(-6, base, -6, 12, 16, 12))])]
        for i in range(ARMS):
            a = 2 * math.pi * i / ARMS
            dx, dz = math.sin(a), -math.cos(a)                  # arm 0 in front, then round
            x, z = round(5 * dx), round(5 * dz)
            yaw = math.degrees(math.atan2(-dx, -dz))
            parent, y = "body", base + 1
            for k, part in enumerate(("", "_b", "_c")):
                name = f"arm_{i}{part}"
                out.append(Bone(name, parent, (x, y, z), (0, yaw, 0) if k == 0 else (0, 0, 0), [("arm", box(x - 1, y - HANG, z - 1, 2, HANG, 2))]))
                parent, y = name, y - HANG
        return kinds.strip(out)

    def paint(kind, bone, p, n):
        x, y, z = p
        if kind == "arm":
            depth = TOP - 15 - y
            if glow:
                return ("#a5ffcc" if depth > 16 else "#64d9cc", True) if depth > 14 + 2 * hash01(int(x + 20), int(z + 20), 7) else tone(ramp, p, n, 0.4 + depth / 7, 7, (1, 2))
            return tone(ramp[:3], p, n, 0.5, 7, (2, 3), 0.7)
        u, v = (x, z) if abs(n[1]) > 0.5 else (z if abs(n[0]) > 0.5 else x, y - TOP + 8)
        if n[1] < -0.5 and max(abs(u), abs(v)) < 4:             # the mouth between the arms
            rim = max(abs(u), abs(v)) > 3
            if rim:
                return ("#e9f7ef" if (math.floor(u) + math.floor(v)) % 2 else ("#2ec77b" if glow else "#961717"))
            return tone(("#2ec77b", "#54dd99", "#69e2a8") if glow else ("#5c0000", "#701919", "#961717"), p, n, 1.6, 9)
        if n[2] < -0.5 and -0.0 < v < 2:                        # eyes at the front, like vanilla
            for ex in (-1, 1):
                if 3 < u * ex < 5:
                    return "#ffffff" if u * ex > 4 or v > 1 else "#131314"
        if glow and abs(n[1]) < 0.5:
            f = int(n[0] + 2 * n[2] + 3)
            for k, spot in enumerate(SPOTS):
                if (k + f) % 2 and (math.floor(u), math.floor(v)) in spot:
                    return "#a5ffcc", True
        edge = max(abs(u) / 6, abs(v) / (6 if abs(n[1]) > 0.5 else 8))
        if edge > 0.86 or (abs(u) > 4 and abs(v) > (4 if abs(n[1]) > 0.5 else 6)):
            return tone(ramp[:2], p, n, 0.4 if n[1] > -0.5 else 0.9, 11, rough=0.6)
        if u < -1 and v > 3 and hash01(math.floor(u), math.floor(v), 13) < 0.3:
            return ramp[5]
        return tone(ramp, p, n, 3.6 if edge < 0.6 else 2.6, 11, rough=0.8)

    def arms(fn) -> dict:
        """{bone: rotation keys} from ``fn(arm, piece)`` -> {time: outward angle}."""
        return {f"arm_{i}{part}": rot({t: [-a, 0, 0] for t, a in fn(i, k).items()}) for i in range(ARMS) for k, part in enumerate(("", "_b", "_c"))}

    def pulse(period, wide, tip, steps=12):
        """The arms open slowly and close fast, their ends lag behind."""
        def open_(ph):
            ph %= 1
            return math.sin(math.pi * ph / 0.6) ** 2 if ph < 0.6 else 0.0
        return {f"arm_{i}{part}": {"rotation": cycle(period, steps, lambda ph, k=k: [-(wide * open_(ph) + 3 if k == 0 else tip * (open_(ph - 0.12 * k) - 0.35)), 0, 0])}
                for i in range(ARMS) for k, part in enumerate(("", "_b", "_c"))}

    def clips() -> dict:
        ahead = [-72, 0, 0]                                     # arms first, towards the prey
        reach = arms(lambda i, k: {0: 3, 0.35: 26 if k == 0 else 8, 1.2: 30 if k == 0 else 10, 1.3: 5 if k == 0 else -6, 1.6: 4 if k == 0 else -10, 2.2: 3 if k == 0 else 0})
        hold = arms(lambda i, k: {0: 3 if k == 0 else 0, 0.4: 34 if k == 0 else 10, 0.8: 12 if k == 0 else -22, 1.8: 10 if k == 0 else -26, 2.4: 3 if k == 0 else 0})
        burst = arms(lambda i, k: {0: 3 if k == 0 else 0, 0.12: 50 if k == 0 else 12, 0.25: 0 if k == 0 else -4, 0.7: 4 if k == 0 else 0, 1.0: 3 if k == 0 else 0})
        limp = arms(lambda i, k: {0: 3 if k == 0 else 0, 0.6: 24 if k == 0 else 14, 1.0: 28 if k == 0 else 16})
        return {
            "idle": clip(3.0, {"root": {"rotation": cycle(3.0, 12, lambda ph: [6 * math.sin(2 * math.pi * ph), 0, 0]), "position": cycle(3.0, 12, lambda ph: [0, 0.8 * math.sin(2 * math.pi * ph), 0])}, **pulse(3.0, 26, 16)}, loop=True),
            "walk": clip(1.6, {"root": rot({0: [68, 0, 0], 0.8: [74, 0, 0], 1.6: [68, 0, 0]}), **pulse(1.6, 34, 18)}, loop=True),
            "attack": clip(2.2, {"root": {"rotation": kf({0: Z, 0.35: ahead, 1.6: ahead, 2.2: Z}), "position": kf({0: Z, 0.35: [0, 0, 3], 1.2: [0, 0, 4], 1.3: [0, 0, -5], 1.6: [0, 0, -4], 2.2: Z})}, **reach}),
            "grab": clip(2.4, {"root": {"rotation": kf({0: Z, 0.4: ahead, 2.0: ahead, 2.4: Z}), "position": kf({0: Z, 0.4: [0, 0, 2], 0.8: [0, 0, -3], 1.9: [0, 0, 1], 2.4: Z})}, **hold}),
            "ink": clip(1.0, {"root": {"position": kf({0: Z, 0.12: [0, -1, 0], 0.3: [0, 5, 2], 0.7: [0, 4, 2], 1.0: Z})}, "body": {"scale": kf({0: [1, 1, 1], 0.12: [1.08, 0.94, 1.08], 0.25: [0.94, 1.05, 0.94], 0.6: [1, 1, 1], 1.0: [1, 1, 1]})}, **burst}),
            "hurt": clip(0.3, {"body": rot({0: Z, 0.08: [-8, 0, 4], 0.18: [4, 0, -3], 0.3: Z})}),
            "death": clip(1.0, {"root": rot({0: Z, 0.6: [0, 0, 88], 1.0: [0, 0, 90]}), **limp}, loop="hold_on_last_frame"),
        }

    return {"name": "Glow Squid" if glow else "Squid", "name_de": "Leuchttintenfisch" if glow else "Tintenfisch", "bones": bones, "clips": clips, "bounds": (3, 3),
            "materials": [("*", kinds.material(paint))], "min_contrast": (40, "the quiet blues of the vanilla squid")}


SPEC = make(False)
