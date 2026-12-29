"""Alpine Cow of UMR Core: the vanilla cow with our curved horns, ears that stand out, forelock, broad muzzle and tail.

The coats of the Complete cow stay: brown and white, black and white, the red Highland cow and the pale zebu."""
from __future__ import annotations

from core_mobs._quad import SIDES, legs, quad, ramp
from core_mobs._vanilla import Kinds, face_uv, rows, tone
from mobs.living_cow import COATS, GOLD, HORN, STRAP, _patch
from umr_mob import Bone, box

KINDS = Kinds()
FACE = ("...ww...", "...ww...", ".b.ww.b.", "kw.ww.wk", "...ww...", "........", "........", "........")


def parts(bell: bool = True) -> list[Bone]:
    """Bones with tagged cubes; the Myceling Cow builds on them."""
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 15, 0), cubes=[("coat", box(-6, 12, -8, 12, 10, 18)), ("udder", box(-2, 11, 4, 4, 1, 6))]),
        Bone("neck", "body", (0, 20, -8)),
        Bone("head", "neck", (0, 20, -8), cubes=[("head", box(-4, 16, -14, 8, 8, 6)), ("muzzle", box(-3, 16, -16, 6, 4, 2)), ("lock", box(-2, 23, -15, 4, 2, 3))]),
        Bone("tail", "body", (0, 21, 10), rotation=(10, 0, 0), cubes=[("tail", box(-0.5, 13, 10, 1, 8, 1)), ("tuft", box(-1, 10, 9.5, 2, 4, 2))]),
    ]
    if bell:
        out.append(Bone("bell", "neck", (0, 16, -9), cubes=[("strap", box(-4, 16, -10, 8, 8, 1, 0.5)), ("bell", box(-1.5, 12, -11, 3, 3, 3)), ("bell", box(-0.5, 11, -10, 1, 1, 1))]))
    for side, s in SIDES:
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [Bone(f"ear_{side}", "head", (s * 4, 21, -10), rotation=(0, 0, 10 * s), cubes=[("ear", b(4, 20, -11, 3, 2, 1))]),
                Bone(f"horn_{side}", "head", (s * 4, 23, -11), cubes=[("horn", b(4, 23, -12, 2, 1, 1)), ("horn", b(5, 24, -12, 1, 2, 1))])]
    return out + legs(4, -6, 7, 12)


def bones() -> list[Bone]:
    return KINDS.strip(parts())


def painter(name: str):
    coat, white, skin = COATS[name]
    fur, pale, nose = ramp(coat), ramp(white or coat), ramp(skin)

    def paint(kind, bone, p, n):
        x, y, z = p
        u, v, _ = face_uv(p, n)
        if kind == "strap":
            return STRAP[(u + v) % 4 == 0]
        if kind == "bell":
            return GOLD[3 if n[1] < -0.5 or y < 12 else 0 if n[1] > 0.5 or n[2] < -0.5 and -1 < x < 0 and y > 13 else 1 if y > 13 else 2]
        if kind == "udder":
            return "#c98681" if n[1] < -0.5 and u % 2 and v % 3 == 0 else "#eab8ac"
        if kind == "horn":
            return HORN[2 if y > 25 else 0 if n[1] > 0.5 or y > 24 else 1]
        if kind == "muzzle":
            if n[2] < -0.5 and 18 <= y < 19 and 1 < abs(x) < 2:
                return nose[0]
            return nose[2 if y > 17 and n[1] > -0.5 else 1]
        if kind == "head" and n[2] < -0.5:
            c = rows(FACE, p, 24)
            if c in "kb" or c == "w" and (white or abs(x) > 2):
                return {"k": "#15100d", "w": "#fbf7ee", "b": fur[0]}[c]
        if kind == "lock":
            return tone(pale, p, n, 2.4 if white else 3.2, 3, (1, 2))
        if kind == "ear":
            return "#d59c92" if n[2] < -0.5 and y < 21 and abs(x) < 6 else fur[2]
        if kind == "tuft":
            return tone(pale, p, n, 1.8 if white else 0.6, 4, (1, 3))
        if kind == "leg":
            if y < 2:
                return "#392c25" if y < 1 or n[1] < -0.5 else "#4a3a30"
            if white and y < 5 + (u % 3 == 0) + (u % 2):
                return tone(pale, p, n, 2.2, 5)
            return tone(fur, p, n, 2.2 if y > 7 else 1.6, 6, (2, 3))
        if white and kind == "coat" and _patch((x, y - 1, z - 1), n):
            return tone(pale, p, n, 2.6, 7, (2, 2), 0.7)
        long_hair = name == "_cold" and abs(n[1]) < 0.5
        return tone(fur, p, n, 2.9 if y > 17 else 2.1, 8, (1, 4) if long_hair else (2, 2), 1.4 if long_hair else 1.0)
    return KINDS.material(paint)


def clips() -> dict:
    return quad("living_cow", bones(), 12, (1.1, 0.799), (0.52, 3.906), (9, 2, 38), 6)


SPEC = {"name": "Cow", "name_de": "Kuh", "bones": bones, "clips": clips, "materials": [("*", painter(""))],
        "texture_variants": {k: [("*", painter(k))] for k in ("_black", "_cold", "_warm")}}
