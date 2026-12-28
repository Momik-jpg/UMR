"""Myceling Cow (Myzelkuh), the UMR rework of the mooshroom, in plain Minecraft blocks (density 2, faces -Z).

The body, face and legs are the Alpine Cow's; the coat is mushroom red (or brown, ``_brown``) with pale caps' spots and
a web of mycelium on the hooves and belly. The mushrooms are real blocks on her back and between her ears and grow in
three stages: ``shroom_1`` (buds), ``shroom_2`` (young caps), ``shroom_3`` (full caps). Shorn she shows none of them.
"""
from __future__ import annotations

from mobs import living_cow
from mobs._farm import Coat, along, eye, quad_clips, t
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box

KINDS = Kinds()
MYCEL = Coat("#e6dfe2", "#cfc5cb", "#b1a5ae", "#8d818c")
COATS = {   # coat light -> dark, muzzle, cap light -> dark, spots on the cap
    "": (Coat("#b3282c", "#9b1e23", "#82161b", "#671014", "#4b0a0e"), Coat("#d9cfd0", "#bfb2b5", "#8f8388"),
         ("#e2362f", "#c0231f", "#8f1617"), "#fbf4ec"),
    "_brown": (Coat("#a07a5c", "#8a654a", "#73513a", "#5a3e2c", "#422c1f"), Coat("#dcd0c4", "#c2b3a5", "#90827a"),
               ("#c69a74", "#a67a57", "#7a563b"), "#e6cbae"),
}
STEM, GILL = ("#f3ead9", "#d8cbb4"), "#b8a58c"
# where a mushroom stands: bone, x, z, ground height
SPOTS = (("body", -2.5, -5, 22), ("body", 2.5, 0, 22), ("body", -2, 5.5, 21), ("head", 0, -13, 24.5))


def bones() -> list[Bone]:
    out = [b for b in living_cow.parts() if b.name != "bell"]
    for stage, (stem, cap, tall) in enumerate(((1, 2, 1), (1.5, 3.5, 2), (2, 5, 3.5)), 1):
        for host in ("body", "head"):
            cubes = []
            for i, (bone, x, z, y) in enumerate(SPOTS):
                if bone != host:
                    continue
                w = cap - (0.5 if i % 2 else 0) - (1 if host == "head" and stage == 3 else 0)
                w, h = max(2, w), tall - (0.5 if i == 2 and stage > 1 else 0)
                cubes += tag("stem", box(x - stem / 2, y - 1, z - stem / 2, stem, h + 1.5, stem))
                cubes += tag("cap", box(x - w / 2, y + h - 0.5, z - w / 2, w, 1.5 if stage < 3 else 2, w))
                if stage == 3:
                    cubes += tag("cap", box(x - w / 2 + 1, y + h + 1, z - w / 2 + 1, w - 2, 1, w - 2))
            out.append(Bone(f"shroom_{stage}" + ("_head" if host == "head" else ""), host, (0, 22, 0) if host == "body" else (0, 24, -13), cubes=cubes))
    return KINDS.strip(out)


def _painter(name: str):
    coat, skin, cap, dot = COATS[name]

    def spot(a, b) -> bool:
        """Pale round-cornered patches, large and few, like the spots on a toadstool."""
        i, j = t(a) // 8, t(b) // 7
        u, v = t(a) % 8, t(b) % 7
        w = 3 + (hash01(i, j, 3) > 0.5)
        return hash01(i, j, 9) > 0.6 and 1 <= u <= w + 1 and 1 <= v <= 4 and not (u in (1, w + 1) and v in (1, 4))

    def paint(kind, bone, p, n):
        x, y, z = p
        a = along(p, n)
        up, down = n[1] > 0.5, n[1] < -0.5
        if kind == "stem":
            return hexc(STEM[0 if t(a) % 3 else 1])
        if kind == "cap":
            if down:
                return hexc(GILL if (t(x) + t(z)) % 2 else STEM[1])
            if hash01(t(a) // 2, t(z if up else y) // 2, 21) > 0.8 and bone[7] != "1":
                return hexc(dot)
            return hexc(cap[0 if up else 1])
        if kind in ("horn", "tip"):
            return hexc(("#efe4c8", "#d3c19a", "#6d5a4a")[2 if kind == "tip" and y > 25.5 else 0 if up or kind == "tip" else 1])
        if kind == "udder":
            return hexc("#a78f97" if down and t(x) % 4 == 0 and t(z) % 5 == 0 else "#d8c8cd" if y > 10.2 else "#c2b0b6")
        if kind == "muzzle":
            if n[2] < -0.5 and 18.5 < y < 20 and 1 < abs(x) < 2:
                return skin(2, soft=False)
            return skin((y < 17.5 or z > -17.5 and y < 18) + down, soft=False)
        if kind == "jaw":
            return hexc("#7d3f47") if up else skin(1, soft=False)
        if kind == "head":
            e = eye(p, n, top=22, front=-16, half=3.5, colours=("#15100d", "#fbf7ee", coat.ramp[4]))
            if e:
                return e
            if n[2] < -0.5 and abs(x) < 1:
                return MYCEL(0.6, x, y)
            return coat((0.4 if up else 1.2) + (y < 19), a, y)
        if kind == "lock":
            return coat(0.4 + (y < 23.5), x, y)
        if kind == "ear":
            return hexc("#c9a2a4") if n[2] < -0.5 and 21 <= y < 22 and abs(x) < 6 else coat(1.6, x, y)
        if kind == "tuft":
            return MYCEL(0.6 + (t(x) + t(z)) % 2, soft=False)
        if kind == "coat" and not bone.startswith("leg"):
            if down or y < 12.5 + 1.2 * hash01(t(a) // 2, 4):         # a skirt of mycelium
                return MYCEL(1 + down, a, z)
            if bone == "body" and not up and y > 14.5 and spot(a + 40, y + 40 + 9 * (x > 0)):
                return MYCEL(0.4 if up else 1, a, y)
            return coat(0.4 if up else 1 + (y < 17) * 0.6, a, z if up else y)
        if down or y < 1.5:
            return hexc("#2a2226") if n[2] < -0.5 and t(abs(x) - 2) == 3 else hexc("#5b4d55" if y > 0.5 else "#463b42")
        if y < 5 + 1.6 * hash01(t(a) // 2, 3):                       # mycelium creeps up the legs
            return MYCEL(1 + (y < 3), a, y)
        return coat(1.6 + (y < 7), a, y)
    return KINDS.material(paint)


def clips() -> dict:
    return quad_clips(bones(), walk=(1.1, 0.64, 9.0, 36), run=(0.52, 0.4, 13.0, 58), graze=(58, 16), tail=9, nod=3, tails=("tail", "tail_2"))


SPEC = {
    "name": "Myceling Cow", "name_de": "Myzelkuh", "faction": "Living",
    "summary": "Die überarbeitete Pilzkuh: Kuhkörper der Almkuh, Myzel an Bauch und Beinen, echte Pilze auf dem Rücken. Geschoren bleibt sie "
               "eine Pilzkuh, ihre Pilze wachsen in drei Stufen nach, und auf Myzel sät sie neue.",
    "abilities": ["Bleibt nach dem Scheren eine Pilzkuh", "Pilze wachsen in drei Stufen nach", "Sät Pilze auf Myzel und Podsol"],
    "sounds": [], "triggers": ["graze"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2.5), "density": 2,
    "materials": [("*", _painter(""))],
    "texture_variants": {"_brown": [("*", _painter("_brown"))]},
    "post_geo": finish, "details": light(),
}
