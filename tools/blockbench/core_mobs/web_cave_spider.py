"""Cave spider of UMR Core: the vanilla spider body and legs, dark teal, with a small patch of web spun over the back.

The web says that she shoots webs. The red eyes glow like those of every vanilla spider."""
from __future__ import annotations

import math

from core_mobs._vanilla import Kinds, Z, clip, kf, rot, rows, tone
from umr_mob import Bone, box, cycle, wave

KINDS = Kinds()
SHELL = ("#001313", "#0b1b18", "#122620", "#153a34", "#1d4a45")
WEB, WEB_LOW = "#b9c4c0", "#7f8f8a"
FACE = ("........", "........", ".r....r.", "........", "rr....rr", "rr.rr.rr", "........", ".f.ff.f.")
LEGS = (("leg_front", -1, 45, 45, 0.0), ("leg_mid_front", 0, 22.5, 33.3, 0.5), ("leg_mid_back", 1, -22.5, 33.3, 0.25), ("leg_back", 2, -45, 45, 0.75))
PAD = ("..w.w..w..", "...www.w..", ".wwwwwww..", "w..w.w..w.", ".wwwwwwww.", "...w.w....", "..w..w.w..")


def bones() -> list[Bone]:
    out = [Bone("root", None, (0, 0, 0)),
           Bone("body", "root", (0, 9, 0), cubes=[("shell", box(-3, 6, -3, 6, 6, 6))]),
           Bone("head", "body", (0, 9, -3), cubes=[("head", box(-4, 5, -11, 8, 8, 8))]),
           Bone("abdomen", "body", (0, 9, 3), cubes=[("abdomen", box(-5, 5, 3, 10, 8, 12))]),
           Bone("spinnerets", "abdomen", (0, 8, 15), cubes=[("silk", box(-1, 7, 15, 2, 2, 1))])]
    for name, z, yaw, roll, _ in LEGS:
        out.append(Bone(f"{name}_left", "body", (4, 9, z), (0, yaw, roll), [("leg", box(3, 8, z - 1, 16, 2, 2))]))
        out.append(Bone(f"{name}_right", "body", (-4, 9, z), (0, -yaw, -roll), [("leg", box(-19, 8, z - 1, 16, 2, 2))]))
    return KINDS.strip(out)


def paint(kind, bone, p, n):
    x, y, z = p
    if kind == "head" and n[2] < -0.5:
        c = rows(FACE, p, 13)
        if c == "r":
            return ("#e01010" if y < 10 else "#a80e0e"), True
        if c == "f":
            return "#8c8277"
    if kind == "silk":
        return WEB if n[1] > -0.5 else WEB_LOW
    if kind == "abdomen" and n[1] > 0.5 and 5 <= z < 12:
        if PAD[math.floor(z - 5)][math.floor(x + 5)] == "w":
            return WEB_LOW if (int(x + 9) + int(z)) % 3 == 0 else WEB
    if kind == "leg":
        return tone(SHELL, p, n, 1.5, 91, (3, 2))
    return tone(SHELL, p, n, 1.8 if y > 9 else 1.3, 93)


def _scuttle(period: float, amount: float) -> dict:
    """The vanilla spider walk: every pair sweeps and lifts a quarter step after the next one."""
    out = {}
    for name, _, _, _, off in LEGS:
        for side, s in (("left", 1), ("right", -1)):
            phase = off + (0 if s > 0 else 0.5)
            out[f"{name}_{side}"] = {"rotation": cycle(period, 16, lambda ph, q=phase, s=s: [0, amount * wave(2 * ph, q), -s * amount * abs(wave(ph, q / 2 + 0.125))])}
    return out


def _curl(points) -> dict:
    """All legs together: {time: angle towards the ground}."""
    return {f"{name}_{side}": rot({t: [0, 0, s * a] for t, a in points.items()}) for name, *_ in LEGS for side, s in (("left", 1), ("right", -1))}


def clips() -> dict:
    still = {"head": rot({0: Z, 2.0: Z}), "abdomen": {"rotation": cycle(2.0, 8, lambda ph: [1.5 * wave(ph), 0, 0])}}
    turn = {i * 0.1: [0, 0, 180 * math.sqrt(i / 6)] for i in range(7)}
    front = {f"leg_front_{side}": rot({0: Z, 0.06: [0, s * 10, -s * 42], 0.15: [0, s * 22, -s * 8], 0.6: Z}) for side, s in (("left", 1), ("right", -1))}
    return {
        "idle": clip(2.0, still, loop=True),
        "walk": clip(0.75, {**_scuttle(0.75, 23), "head": rot({0: Z, 0.75: Z})}, loop=True),
        "attack": clip(0.6, {**front, "body": {"position": kf({0: Z, 0.06: [0, 1, 2], 0.15: [0, 0, -4], 0.3: [0, 0, -2], 0.6: Z})},
                             "head": rot({0: Z, 0.06: [-14, 0, 0], 0.15: [10, 0, 0], 0.6: Z})}),
        "web_cast": clip(0.6, {**front, "head": rot({0: Z, 0.1: [-16, 0, 0], 0.2: [6, 0, 0], 0.6: Z}), "abdomen": rot({0: Z, 0.1: [22, 0, 0], 0.2: [-6, 0, 0], 0.6: Z})}),
        "hurt": clip(0.3, {"body": rot({0: Z, 0.08: [-6, 0, 0], 0.3: Z}), **_curl({0: 0, 0.08: 7, 0.3: 0})}),
        "death": clip(1.0, {"root": {"rotation": kf({**turn, 1.0: [0, 0, 180]}), "position": kf({t: [0, 13 * v[2] / 180, 0] for t, v in turn.items()} | {1.0: [0, 13, 0]})},
                            **_curl({0: 0, 0.5: 0, 0.8: 24, 1.0: 24})}, loop="hold_on_last_frame"),
    }


SPEC = {"name": "Cave Spider", "name_de": "Höhlenspinne", "bones": bones, "clips": clips, "bounds": (3, 2), "materials": [("*", KINDS.material(paint))],
        "min_contrast": (20, "the dark shell of the vanilla cave spider")}
