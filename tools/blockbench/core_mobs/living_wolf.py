"""Pack Wolf of UMR Core: the vanilla wolf in our coats: dark saddle, buff flanks, pale mask, amber eyes and a bushy tail."""
from __future__ import annotations

from core_mobs._quad import SIDES, legs, quad
from core_mobs._vanilla import Kinds, Z, clip, face_uv, kf, rot, rows, tone
from mobs.living_wolf import ARMOR, COATS, NOSE
from umr_mob import Bone, box, cycle, wave

KINDS = Kinds()
FACE = ("dddddd", "mpddpm", "kimmik", "pp..pp", "pp..pp", "pp..pp")
ANGRY = ("dd..dd", ".dddd.", ".r..r.", "......", "......", "......")


def bones() -> list[Bone]:
    mane = lambda grow: box(-4, 7, -6, 8, 7, 6, grow)  # noqa: E731
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 9.5, 0), cubes=[("coat", box(-3, 7, 0, 6, 6, 9)), ("mane", mane(0))]),
        Bone("collar", "body", (0, 10.5, -6), cubes=[("collar", box(-4, 7, -6, 8, 7, 1, 0.3))]),
        Bone("collar_tag", "body", (0, 7.5, -7), cubes=[("tag", box(-1, 5.5, -7, 2, 2, 1))]),
        Bone("neck", "body", (0, 10.5, -7)),
        Bone("head", "neck", (0, 10.5, -7), cubes=[("head", box(-3, 7.5, -9, 6, 6, 4)), ("muzzle", box(-1.5, 8.5, -12, 3, 2, 3)), ("nose", box(-0.5, 10, -12.5, 1, 1, 1))]),
        Bone("jaw", "head", (0, 8.5, -9), cubes=[("jaw", box(-1.5, 7.5, -12, 3, 1, 3))]),
        Bone("angry", "head", (0, 10.5, -7), cubes=[("angry", box(-3, 7.5, -9, 6, 6, 4, 0.05))]),
        Bone("tail", "body", (0, 12, 8), rotation=(36, 0, 0), cubes=[("tail", box(-1, 4, 7, 2, 8, 2)), ("tail", box(-1.5, 5, 6.5, 3, 5, 3))]),
    ]
    for side, s in SIDES:
        out.append(Bone(f"ear_{side}", "head", (s * 2, 13.5, -6.5), cubes=[("ear", box(1 if s > 0 else -3, 13.5, -7, 2, 2, 1))]))
    for metal in ARMOR:
        out += [Bone(f"armor_{metal}", "body", (0, 10, 0), cubes=[(f"plate_{metal}", mane(0.6)), (f"plate_{metal}", box(-3, 7, 0, 6, 6, 9, 0.5))]),
                Bone(f"helmet_{metal}", "head", (0, 10.5, -7), cubes=[(f"plate_{metal}", box(-3, 7.5, -9, 6, 6, 4, 0.4))])]
    return KINDS.strip(out + legs(1.5, -4, 7, 8, 2, parent="root"))


def _plate(metal: str, bone: str, p, n):
    x, y, z = p
    light, plain, shade, seam, trim = ARMOR[metal]
    u, _, _ = face_uv(p, n)
    if n[1] < -0.5:
        return None
    if bone.startswith("helmet"):
        if n[2] > 0.5 or y < (11.5 if n[2] < -0.5 else 10.5) and not n[1] > 0.5:
            return None
        return trim if abs(x) < 1 and (n[1] > 0.5 or n[2] < -0.5) else light if n[1] > 0.5 else plain if y > 12.5 else shade
    if n[2] < -0.5 and z > -1 or n[2] > 0.5 and z < 1 or y < 8 and n[1] < 0.5:
        return None
    if n[1] > 0.5 and abs(x) < 1 or y < 9 and n[1] < 0.5:
        return trim
    return seam if u % 4 == 0 and not n[2] < -0.5 else light if n[1] > 0.5 or u % 4 == 1 else plain if y > 11 else shade


def painter(name: str):
    dark, buff, pale, iris = COATS[name]
    letters = {"d": dark[1], "m": dark[2], "p": pale[0], "k": "#17120f", "i": iris, "r": "#ff4a38"}

    def paint(kind, bone, p, n):
        x, y, z = p
        up, down, front = n[1] > 0.5, n[1] < -0.5, n[2] < -0.5
        u, _, _ = face_uv(p, n)
        jag = (u % 3 == 0) + (u % 5 == 1)
        if kind.startswith("plate_"):
            return _plate(kind[6:], bone, p, n)
        if kind == "collar":                                 # tinted by the renderer
            return "#ffffff" if y > 8 else "#d8d8d8"
        if kind == "tag":
            return "#ffe98a" if up or y > 6.5 and x < 0 else "#e8b93a" if y > 6.5 else "#a9771c"
        if kind == "nose":
            return NOSE[0 if up else 1]
        if kind == "angry":
            c = rows(ANGRY, p, 13.5, 3) if front else "."
            return letters[c] if c != "." else None
        if kind == "head":
            if front:
                c = rows(FACE, p, 13.5, 3)
                return letters[c] if c != "." else pale[1]
            return dark[1] if up else pale[1] if down else dark[2] if y > 11 + (jag > 0) else pale[1 if z > -7 else 0]
        if kind == "muzzle":
            return tone(dark[1:], p, n, 1.0, 3) if up else pale[0] if y > 9.5 else pale[1]
        if kind == "jaw":
            return "#9a4b57" if up else pale[1]
        if kind == "ear":
            return ("#7a5254" if name == "_black" else "#c98f8a") if front and y < 14.5 else dark[0 if y > 14.5 else 1]
        if kind == "tail":
            return (pale[2] if name == "_black" else dark[0]) if y < 6 else tone(dark, p, n, 1.6, 4, (1, 3)) if n[2] > 0.5 or up or y > 9 else buff[0]
        if kind == "leg":
            return pale[0 if y > 1 else 1] if y < 3 or front else tone(buff + (pale[2],), p, n, 0.5, 5) if y < 6 else dark[2]
        if up:
            return tone(dark, p, n, 1.0 if abs(x) < 2 else 1.7, 6)
        if down:
            return pale[1]
        if front:
            return pale[0 if (u + int(y)) % 3 else 1] if abs(x) < 3 and y < 12 else dark[2]
        saddle, flank = (11.5, 8.5) if kind == "coat" else (12, 9)
        return tone(dark, p, n, 1.6, 7, (1, 2)) if y > saddle - jag * 0.7 else buff[int((u * 7 + int(y)) % 5 == 0)] if y > flank else pale[1]
    return KINDS.material(paint)


def clips() -> dict:
    out = quad("living_wolf", bones(), 8, (0.8, 1.210), (0.5, 4.890), None, 4)
    s = 2.0                                                   # sitting as in vanilla: chest up, hind legs flat on the ground
    hold = lambda v: kf({0: v, s: v})  # noqa: E731
    out["sit"] = clip(s, {
        "body": {"rotation": hold([-42, 0, 0]), "position": hold([0, -2, 1])}, "neck": {"rotation": hold([24, 0, 0])},
        "head": {"rotation": cycle(s, 12, lambda ph: [18 + 0.8 * wave(ph), 0, 0])}, "tail": {"rotation": cycle(s, 16, lambda ph: [62, 0, 14 * wave(2 * ph)])},
        **{f"leg_back_{side}": {"rotation": hold([-90, 0, 0]), "position": hold([0, -7, -1])} for side, _ in SIDES},
        **{f"leg_front_{side}": {"rotation": hold([-12, 0, 0]), "position": hold([0, 0.2, 0])} for side, _ in SIDES}}, loop=True)
    out["idle"]["bones"].pop("jaw", None)
    out["hurt"]["bones"]["head"] = rot({0: Z, 0.07: [-10, 0, 0], 0.3: Z})
    return out


SPEC = {"name": "Wolf", "name_de": "Wolf", "bones": bones, "clips": clips, "materials": [("*", painter(""))],
        "texture_variants": {k: [("*", painter(k))] for k in ("_warm", "_cold", "_black")}}
