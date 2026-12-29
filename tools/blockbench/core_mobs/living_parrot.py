"""Lookout Parrot of UMR Core: the vanilla parrot in our five plumages, with the hooked beak and the crest that rises on alarm."""
from __future__ import annotations

import math

from core_mobs._quad import SIDES, carried
from core_mobs._vanilla import Kinds, Z, face_uv, rot
from mobs.living_parrot import COATS, _beat
from umr_mob import Bone, box, cycle, wave

KINDS = Kinds()
CREST = ("..hh.", ".hhhh", "hhhh.", "hhh..", ".....")            # from the top; towards the back


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 5, 0)),
        Bone("trunk", "body", (0, 7.5, -3), rotation=(28, 0, 0), cubes=[("body", box(-1.5, 1.5, -4.5, 3, 6, 3))]),
        Bone("head", "body", (0, 8.3, -2.8), cubes=[("head", box(-1, 6.8, -3.8, 2, 3, 2)), ("brow", box(-1, 9.8, -5.8, 2, 1, 4)),
                                                   ("beak", box(-0.5, 7.8, -4.8, 1, 2, 1)), ("beak", box(-0.5, 8, -5.8, 1, 2, 1))]),
        Bone("crest", "head", (0, 10.5, -2.6), rotation=(-13, 0, 0), cubes=[("crest", box(0, 9.5, -4.6, 0, 5, 5))]),
        Bone("tail", "body", (0, 3, 1.2), cubes=[]),
        Bone("tail_fan", "tail", (0, 3, 1.2), rotation=(58, 0, 0), cubes=[("tail", box(-1.5, 0, 0.2, 3, 4, 1)), ("tail", box(-0.5, -3, 0.2, 1, 3, 1))]),
    ]
    for side, s in SIDES:
        out += [Bone(f"wing_{side}", "body", (s * 1.5, 7, -2.8)),
                Bone(f"wing_{side}_blade", f"wing_{side}", (s * 1.5, 7, -2.8), rotation=(40, 0, 0), cubes=[("wing", box(1.5 if s > 0 else -2.5, 2, -4.3, 1, 5, 3))]),
                Bone(f"leg_{side}", "root", (s, 2, -1), cubes=[("leg", box(0.5 if s > 0 else -1.5, 0, -1.5, 1, 2, 1)), ("leg", box(0.5 if s > 0 else -1.5, 0, -2.5, 1, 1, 1))])]
    return KINDS.strip(out)


def painter(name: str):
    main, breast, covert, quill, cheek, beak, tip = COATS[name]
    grey = name == "_grey"

    def paint(kind, bone, p, n):
        x, y, z = p
        u, v, _ = face_uv(p, n)
        if kind == "crest":
            i, j = math.floor(z + 4.6 + 1e-6), math.floor(14.5 - y + 1e-6)
            if not (0 <= i < 5 and 0 <= j < 5) or CREST[j][i] != "h":
                return None
            return "#f4dc74" if grey else (covert if name == "_yellow" else main[0]) if j > 1 else quill[0]
        if kind == "beak":
            return beak[1 if y < 9 or name not in ("", "_green") and n[1] < 0.5 else 0]
        if kind == "brow":
            return "#f4dc74" if grey else "#d8412e" if name == "_green" and z < -3.8 else main[0]
        if kind == "head":
            if abs(n[0]) > 0.5 and 8.8 <= y and z < -2.8:
                return "#17110f"
            if grey:
                return cheek if abs(n[0]) > 0.5 and y < 8.8 and z > -2.8 else "#f4dc74"
            return cheek if (abs(n[0]) > 0.5 and z < -2.8 or n[2] < -0.5) and y < 8.8 else main[1]
        if kind == "body":
            return breast[(u + v) % 3 == 0] if n[2] < -0.5 or abs(n[0]) > 0.5 and z < -3.5 else main[1 if (u + 2 * v) % 3 else 2]
        if kind == "wing":
            return main[0 if (u + v) % 3 else 1] if y > 5 else covert if y > 4 else quill[u % 2]
        if kind == "tail":
            return tip if y < -1 else quill[1] if u % 2 == 0 and y < 1 else main[1 if y > 1 else 2]
        return "#c59a94" if grey else "#5b5357"
    return KINDS.material(paint)


def clips() -> dict:
    out = carried("living_parrot", bones())
    for c in out.values():                                    # the wings are one piece: no shaking them loose, no swelling
        c["bones"].get("body", {}).pop("scale", None)
        c["bones"] = {k: v for k, v in c["bones"].items() if v}
    out["hurt"]["bones"].setdefault("body", rot({0: Z}))
    flat = [-40, 0, 0]                                        # the folded wing hangs back; spread, it stands square to the beat
    for name, keys in (("fly", {0: flat}), ("alarm", {0: Z, 0.1: flat, 0.75: flat, 1.0: Z}), ("attack", {0: Z, 0.06: flat, 0.4: Z})):
        out[name]["bones"] |= {f"wing_{side}_blade": rot(keys) for side, _ in SIDES}
    out["fly"]["bones"] |= {f"wing_{side}": {"rotation": cycle(0.36, 12, lambda ph, s=s: _beat(s * (92 + 34 * wave(ph)), -38))} for side, s in SIDES}
    return out


SPEC = {"name": "Parrot", "name_de": "Papagei", "bones": bones, "clips": clips, "materials": [("*", painter(""))],
        "texture_variants": {k: [("*", painter(k))] for k in COATS if k}}
