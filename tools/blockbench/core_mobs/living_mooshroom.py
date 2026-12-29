"""Myceling Cow of UMR Core: the Core cow in mushroom red or brown, pale spots, mycelium on the legs, mushrooms in three stages."""
from __future__ import annotations

import math

from core_mobs import living_cow
from core_mobs._quad import quad, ramp
from core_mobs._vanilla import Kinds, face_uv, rows, tone
from mobs.living_mooshroom import COATS, DOTS, GILL, MYCEL, STEM
from umr_mob import Bone, box

KINDS = Kinds()
SPOTS = (("body", -3, -4, 22), ("body", 3, 1, 22), ("body", -2, 7, 22), ("head", 0, -11, 24))      # bone, x, z, ground
STAGES = ((2, 1, 2, 1), (2, 2, 4, 2), (2, 4, 6, 2))                                                # stem width, height; cap width, height


def bones() -> list[Bone]:
    out = [b for b in living_cow.parts(bell=False)]
    head = next(b for b in out if b.name == "head")
    head.cubes = [c for c in head.cubes if c[0] != "lock"]
    for stage, (stem, tall, cap, thick) in enumerate(STAGES, 1):
        for host in ("body", "head"):
            cubes = []
            for i, (bone, x, z, y) in enumerate(SPOTS):
                if bone == host:
                    h = max(1, tall - i % 2)
                    cubes += [("stem", box(x - stem / 2, y, z - stem / 2, stem, h, stem)), ("cap", box(x - cap / 2, y + h, z - cap / 2, cap, thick, cap))]
                    if stage == 3:
                        cubes.append(("cap", box(x - 2, y + h + thick, z - 2, 4, 1, 4)))
            out.append(Bone(f"shroom_{stage}" + ("_head" if host == "head" else ""), host, (0, 22, 0) if host == "body" else (0, 24, -11), cubes=cubes))
    return KINDS.strip(out)


def painter(name: str):
    coat, skin, cap, dot = COATS[name]
    fur, nose, mycel = ramp(coat), ramp(skin), ramp(MYCEL)

    def paint(kind, bone, p, n):
        x, y, z = p
        up, down = n[1] > 0.5, n[1] < -0.5
        u, v, _ = face_uv(p, n)
        if kind == "stem":
            return STEM[(u + v) % 3 == 0]
        if kind == "cap":
            if down:
                return GILL if (u + v) % 2 else STEM[1]
            i, (_, cx, cz, _) = min(enumerate(SPOTS), key=lambda s: (s[1][1] - x) ** 2 + (s[1][2] - z) ** 2)
            a, b = math.floor(x - cx), math.floor(z - cz)
            stage = int(bone[7])
            if stage == 3 and (up and (a, b) in {(-1, -1), (0, -1), (-1, 0), (0, 0), (-3, 1), (2, -2), (1, 2)} or not up and (a + b) % 5 == 0):
                return dot
            if stage == 2 and (up and (a, b) in {(-1, 0), (0, -1)} or not up and (a + b) % 4 == 0):
                return dot
            return cap[0 if up else 1 if (u + v) % 3 else 2]
        if kind == "horn":
            return ("#efe4c8", "#d3c19a", "#6d5a4a")[2 if y > 25 else 0 if up or y > 24 else 1]
        if kind == "udder":
            return "#d8c8cd"
        if kind == "muzzle":
            return nose[0] if n[2] < -0.5 and 18 <= y < 19 and 1 < abs(x) < 2 else nose[2 if y > 17 and not down else 1]
        if kind == "head" and n[2] < -0.5:
            c = rows(living_cow.FACE, p, 24)
            if c != ".":
                return {"k": "#15100d", "w": "#fbf7ee", "b": fur[0]}[c] if abs(x) > 1 else mycel[3]
        if kind == "ear":
            return "#c9a2a4" if n[2] < -0.5 and y < 21 and abs(x) < 6 else fur[2]
        if kind == "tuft":
            return tone(mycel, p, n, 2.2, 4, (1, 3))
        if kind == "leg":
            if y < 2:
                return "#463b42" if y < 1 or down else "#5b4d55"
            if y < 5 + (u % 3 == 0) + (u % 2):
                return tone(mycel, p, n, 1.8, 5)
            return tone(fur, p, n, 2.4, 6, (2, 3))
        if kind == "coat":
            if down or y < 13 + (u % 3 == 0) + (u % 4 == 1):
                return tone(mycel, p, n, 2.2, 7)
            if abs(n[0]) > 0.5 and any(abs(z - 1 - cz) < r and abs(y - 1 - cy) < r and abs(z - 1 - cz) + abs(y - 1 - cy) < 2 * r - 0.9 for cz, cy, r in DOTS[1 if x > 0 else -1]):
                return mycel[3]
        return tone(fur, p, n, 2.9 if y > 17 else 2.2, 8)
    return KINDS.material(paint)


def clips() -> dict:
    return quad("living_mooshroom", bones(), 12, (1.1, 0.799), (0.52, 3.906), (9, 2, 38), 6)


SPEC = {"name": "Mooshroom", "name_de": "Mooshroom", "bones": bones, "clips": clips, "materials": [("*", painter(""))],
        "texture_variants": {"_brown": [("*", painter("_brown"))]}}
