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
from mobs._pelt import band, disc, hair, tooth
from surface import hexc
from umr_mob import Bone, box

KINDS = Kinds()
# pale round spots of the coat: z, y, half width; the first row on her left side, the second on her right
DOTS = {1: ((-5.5, 18, 2), (0.5, 15.5, 1.5), (5.5, 18.5, 2)), -1: ((-3.5, 15.5, 1.5), (0, 19, 2), (6, 16, 2))}
MYCEL = Coat("#e6dfe2", "#cfc5cb", "#b1a5ae", "#8d818c")
COATS = {   # coat light -> dark, muzzle, cap light -> dark, spots on the cap
    "": (Coat("#b3282c", "#9b1e23", "#82161b", "#671014", "#4b0a0e"), Coat("#d9cfd0", "#bfb2b5", "#8f8388"),
         ("#e2362f", "#c0231f", "#8f1617"), "#fbf4ec"),
    "_brown": (Coat("#a07a5c", "#8a654a", "#73513a", "#5a3e2c", "#422c1f"), Coat("#dcd0c4", "#c2b3a5", "#90827a"),
               ("#c69a74", "#a67a57", "#7a563b"), "#e6cbae"),
}
STEM, GILL = ("#f3ead9", "#d8cbb4"), "#b8a58c"
# where a mushroom stands: bone, x, z, ground height
SPOTS = (("body", -2.5, -5, 22), ("body", 3, 0.5, 21), ("body", -2, 6, 21.5), ("head", 0, -13, 24.5))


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

    def paint(kind, bone, p, n):
        x, y, z = p
        a = along(p, n)
        up, down = n[1] > 0.5, n[1] < -0.5
        if kind == "stem":
            return hexc(STEM[0 if t(a) % 3 else 1])
        if kind == "cap":
            if down:
                return hexc(GILL if (t(x) + t(z)) % 2 else STEM[1])
            i, (_, cx, cz, ground) = min(enumerate(SPOTS), key=lambda s: (s[1][1] - x) ** 2 + (s[1][2] - z) ** 2)
            stage = int(bone[7])
            low = ground + (1, 2, 3.5)[stage - 1] - (0.5 if i == 2 and stage > 1 else 0) - 0.5      # lower edge of the cap
            u, v = (x - cx, z - cz) if up else (a - (cx if abs(n[2]) > 0.5 else cz), y - low)
            if stage > 1 and (disc(u, v, 1) or abs(u) > 1.5 and abs(v) > 1.5 if up else abs(u) < 1 and 0.5 <= v < 1.5):
                return hexc(dot)
            return hexc(cap[0 if up else 2 if v < 0.5 else 1])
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
                return MYCEL(0, soft=False)
            return hair(coat, (0 if up else 1) + (y < 19.5 - 0.5 * tooth(a, 3)), a, y, 5)
        if kind == "lock":
            return coat(0 + (y < 23.5 - 0.5 * tooth(a, 1)), soft=False)
        if kind == "ear":
            return hexc("#c9a2a4") if n[2] < -0.5 and 21 <= y < 22 and abs(x) < 6 else coat(1, soft=False)
        if kind == "tuft":
            return MYCEL(0.6 + (t(x) + t(z)) % 2, soft=False)
        if kind == "coat" and not bone.startswith("leg"):
            if down or y < 13.5 - tooth(a, 4):         # a skirt of mycelium
                return MYCEL(down + (y < 11.5), soft=False)
            if bone == "body" and abs(n[0]) > 0.5 and any(disc(z - cz, y - cy, r) for cz, cy, r in DOTS[1 if x > 0 else -1]):
                return MYCEL(0, soft=False)
            return hair(coat, int(abs(x) > 3.5 + 0.5 * tooth(z, 4)) if up else 1 + band(y, a, (16.5,), 1), a, z if up else y, 5)
        if down or y < 1.5:
            return hexc("#2a2226") if n[2] < -0.5 and t(abs(x) - 2) == 3 else hexc("#5b4d55" if y > 0.5 else "#463b42")
        if y < 6.5 - tooth(a, 3):                       # mycelium creeps up the legs
            return MYCEL(int(y < 3.5 - 0.5 * tooth(a, 1)), soft=False)
        return hair(coat, 1 + (y < 9 - tooth(a, 2)), a, y, 6)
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
