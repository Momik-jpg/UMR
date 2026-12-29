"""Farm Chicken of UMR Core: the vanilla chicken with a tail and a small comb; roosters and chicks keep their own shape."""
from __future__ import annotations

from core_mobs._quad import SIDES, carried, swing
from core_mobs._vanilla import Kinds, Z, clip, face_uv, fall_clip, rot
from mobs.living_chicken import BEAK, CHICK, COMB, EYE, LEG, PLUMES
from umr_mob import Bone, box, cycle, wave

KINDS = Kinds()


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 7, 0), cubes=[("plume", box(-3, 5, -4, 6, 6, 8))]),
        Bone("tail", "body", (0, 9, 4), cubes=[("tail", box(-2, 9, 3, 4, 3, 2))]),
        Bone("rooster_tail", "tail", (0, 11, 4), cubes=[("tail", box(-1, 12, 3, 2, 3, 3)), ("tail", box(-1, 11, 6, 2, 3, 1))]),
        Bone("head", "body", (0, 9, -4), cubes=[("head", box(-2, 9, -6, 4, 6, 3)), ("beak", box(-2, 11, -8, 4, 2, 2)), ("comb", box(-1, 9, -7, 2, 2, 2)),
                                                ("comb", box(-0.5, 15, -6, 1, 1, 2))]),
        Bone("rooster_comb", "head", (0, 15, -5), cubes=[("comb", box(-0.5, 15, -7, 1, 2, 4)), ("comb", box(-0.5, 17, -5, 1, 1, 2))]),
        Bone("rooster_hackle", "head", (0, 10, -4), cubes=[("hackle", box(-2, 9, -6, 4, 3, 3, 0.4))]),
        Bone("chick_body", "body", (0, 5, 0), cubes=[("chick", box(-3, 5, -3, 6, 5, 6))]),
        Bone("chick_head", "head", (0, 9, -4), cubes=[("chickhead", box(-3, 9, -7, 6, 6, 5)), ("beak", box(-1, 11, -8, 2, 1, 1))]),
    ]
    for side, s in SIDES:
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [Bone(f"wing_{side}", "body", (s * 3, 11, 0), cubes=[("wing", b(3, 7, -3, 1, 4, 6))]),
                Bone(f"chick_wing_{side}", f"wing_{side}", (s * 3, 9, 0), cubes=[("chick", b(3, 6, -1, 1, 2, 3))]),
                Bone(f"leg_{side}", "body", (s * 1.5, 5, 0.5), cubes=[("leg", b(1, 0, 0, 1, 5, 1)), ("leg", b(0.5, 0, -2, 2, 1, 2))])]
    return KINDS.strip(out)


def painter(name: str):
    body, hackle, tail = (c.ramp for c in PLUMES[name])

    def paint(kind, bone, p, n):
        x, y, z = p
        up, down = n[1] > 0.5, n[1] < -0.5
        u, v, _ = face_uv(p, n)
        tips = v % 2 == 0 and (u + v // 2) % 3 == 0                 # the odd dark feather tip
        if kind in ("comb", "beak"):
            c = COMB if kind == "comb" else BEAK
            return c[0 if up else 2 if down else 1 if kind == "comb" or y < 12 else 0]
        if kind == "leg":
            return LEG[0 if up else 1]
        if kind == "head":
            if abs(n[0]) > 0.5 and 13 <= y < 14 and z < -5:
                return EYE
            return (hackle if name else body)[0 if up or y > 12 else 1]
        if kind == "hackle":
            return None if up or down else hackle[1 + (v % 2 == 0 and u % 2 == 0)] if y > 10 or u % 2 else None
        if kind == "chickhead":
            if abs(n[0]) > 0.5 and 12 <= y < 13 and z < -6:
                return EYE
            return CHICK.ramp[0 if up else 1]
        if kind == "chick":
            return CHICK.ramp[0 if up else 2 if down or y < 6 or tips else 1]
        if kind == "tail":
            return tail[0 if up else 1 + (u % 2 == 0)]
        if kind == "wing":
            return body[1 if up or y > 8 and not tips else 2]
        return body[0 if up else 2 if down or tips else 1 if y < 8 else 0]
    return KINDS.material(paint)


def _gait(period: float, speed: float, flap: float) -> dict:
    a = swing(speed / 0.8, period, 5)                              # drawn at 0.8
    legs = {f"leg_{side}": {"rotation": cycle(period, 16, lambda ph, s=s: [s * a * wave(ph, 0.25), 0, 0])} for side, s in SIDES}
    wings = {f"wing_{side}": {"rotation": cycle(period, 16, lambda ph, s=s: [0, 0, -s * flap * (1 + wave(2 * ph))])} for side, s in SIDES}
    return clip(period, {"head": rot({0: Z, period: Z}), **legs, **wings}, loop=True)


def clips() -> dict:
    return {**carried("living_chicken", bones(), ("walk", "run", "death")), "walk": _gait(0.5, 0.776, 0), "run": _gait(0.3, 2.222, 14), "death": fall_clip(1.0, 3)}


SPEC = {"name": "Chicken", "name_de": "Huhn", "bones": bones, "clips": clips, "materials": [("*", painter(""))],
        "texture_variants": {k: [("*", painter(k))] for k in ("_warm", "_cold")}}
