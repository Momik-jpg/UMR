"""Living Panda (Core replacement for the vanilla panda; rebuilt body, head and coat, 26.12.2026).

Natural reference (Ailuropoda melanoleuca): a heavy, barrel-shaped bear with a big round head,
short broad muzzle, round black ears, black eye patches that slant down and out like teardrops,
a black band over the shoulders that runs down into the black forelegs, black hind legs and a
short white tail. The white is creamy, the black a soft sooty brown-black.

Model (faces -Z, left = +X): plain box forms (mobs/_form.py). Chest and rump are two boxes with
one back line, the head is a big cube with large ears, the legs are
thick columns that reach into the trunk and into the paws.
Texture at 2 texels per model pixel: calm fur with tufted borders and a few locks. Gene variants
share the UV layout and differ only in the face (lazy half-closed eyes, worried brows, playful
tongue, aggressive brows, weak runny nose) and the brown palette. Hitbox 1.3 x 1.25 like vanilla.
"""
from __future__ import annotations

import math

from mobs._fk_gait import Rig, close_ends, eased, key_times, lift_clear, lift_root, plant_chain, smooth
from mobs._form import blob, column, egg, finish, light, loft, tube, union
from mobs._soft import lock, tuft, tx
from surface import hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

D = 2  # texels per model pixel

PALETTES = {
    # light ramp (white fur, light -> shadow), dark ramp (black fur, sheen -> deep)
    "black": (("#fffdf7", "#f7f2e7", "#ebe4d4", "#dcd2bd", "#c5b99f"),
              ("#5a565e", "#454249", "#37343b", "#2b292f", "#201f24")),
    "brown": (("#f7ead3", "#ecdcc0", "#dcc8a6", "#c8b08b", "#a98f6c"),
              ("#96704f", "#7d5a3e", "#6a4a32", "#573b27", "#452e1e")),
}
NOSE, NOSE_HI, MOUTH, GUM, TONGUE = "#1c1a1f", "#77747e", "#4a3b37", "#b5686c", "#e07f8a"
EYE, GLINT, PAD, SNOT = "#060607", "#ffffff", "#8a6f74", "#a8dcef"
CLAW = "#b9b2a4"
GENES = ("normal", "lazy", "worried", "playful", "aggressive", "weak", "brown")


# ---------------------------------------------------------------- model
FRONT_Z, BACK_Z, LEG_X = -7.0, 6.0, 4.5


_trunk = tube(top=[(-14, 17), (-12, 19.6), (-8, 21.2), (0, 21.8), (7, 21.2), (11, 19), (14, 14.5)],
              bottom=[(-14, 12.5), (-12, 10), (-8, 8), (0, 6.8), (7, 6.8), (11, 8), (14, 11.5)],
              width=[(-14, 4.5), (-12, 6.5), (-8, 8), (0, 9), (7, 8.8), (11, 7), (14, 3)])
_skull = union(egg(16.2, -15.8, 7.6, 6.4, 5.4, 2.4, back=5), egg(13.6, -16, 8.6, 3.9, 4.4, 2.3),
               lambda y, z: 6 if -20.5 < z < -17 and 13.5 < y < 19 else 0)    # flat face for the eyes


def bones() -> list[Bone]:
    core = [
        Bone("root", None, (0, 10, 0)),
        # one barrel, cut into chest and rump; they overlap, so the back line never breaks
        Bone("body", "root", (0, 13, 6), cubes=[box(-8.5, 7.5, -13, 17, 14, 16)]),
        Bone("hips", "body", (0, 13, 6), cubes=[box(-9, 7, 0, 18, 14.5, 12.5)]),
        # a big ball of a head with full cheeks low down
        Bone("head", "body", (0, 15, -11), cubes=loft(_skull, 9.5, 23, -20.5, -10.5)),
        Bone("snout", "head", (0, 13, -20.5), cubes=blob(0, 13.2, -21, 3.1, 2.2, 2.9, 2.6)),
        Bone("jaw", "head", (0, 11.5, -20.5), cubes=loft(egg(11.4, -20.6, 2.3, 1.3, 2.5, 2.8), 10, 12.5, -23.5, -18)),
        Bone("tail", "hips", (0, 17, 12), rotation=(-20, 0, 0), cubes=blob(0, 16, 13.2, 2, 1.8, 1.8)),
    ]
    left = [Bone("ear_left", "head", (5, 20.5, -16.5), cubes=loft(egg(21.4, -16.2, 2.6, 2.6, 1.0, 2.2), 18.5, 24, -17.5, -15, cx=5.5))]
    for label, parent, zc in (("front", "body", FRONT_Z), ("back", "hips", BACK_Z)):
        upper = f"leg_{label}_left"
        thigh = [(6, 3.4), (10, 3.7), (13, 3.9), (15, 3.4)] if label == "front" else [(6, 3.5), (9, 4), (12, 4.2), (15, 3.4)]
        # thick columns: elbow and knee sit at the belly line inside the body
        left += [Bone(upper, parent, (LEG_X, 14, zc), cubes=loft(column(zc, thigh, 1.0), 6, 15, zc - 4.5, zc + 4.5, cx=LEG_X)),
                 Bone(f"{upper}_lower", upper, (LEG_X, 8.5, zc),
                      cubes=loft(column(zc, [(1, 3.3), (4, 3.2), (9, 3.3)], 1.0), 1, 9.5, zc - 3.5, zc + 3.5, cx=LEG_X)),
                 Bone(f"paw_{label}_left", f"{upper}_lower", (LEG_X, 2, zc),
                      cubes=loft(egg(0, zc - 0.25, 3.6, 3.2, 3.6, 3), 0, 3.5, zc - 4, zc + 3.5, cx=LEG_X))]
    return core + left + mirror(left)


# ---------------------------------------------------------------- texture
class Painter:
    def __init__(self, gene: str) -> None:
        self.gene = gene
        light, dark = PALETTES["brown" if gene == "brown" else "black"]
        self.light = [hexc(c) for c in light]
        self.dark = [hexc(c) for c in dark]

    def tone(self, black: bool, i: int):
        ramp = self.dark if black else self.light
        return ramp[max(0, min(len(ramp) - 1, i))]

    def fur(self, black: bool, p, n, bands, salt: int, base: int = 0):
        """Tone by height with tufted borders (``bands``: heights where the next darker tone starts)
        and a few fur locks."""
        x, y, z = p
        a = z if abs(n[0]) > 0.5 else x if abs(n[2]) > 0.5 else z + x
        i = base + sum(y + 0.5 * tuft(a, salt) < b for b in bands)
        return self.tone(black, i + (1 if lock(a, y if abs(n[1]) < 0.5 else x + 20, salt + 1) else 0))

    # -- regions
    @staticmethod
    def shoulder_band(p) -> bool:
        """The black saddle over the shoulders; its edge is tufted, on the sides it sweeps back into the forelegs."""
        x, y, z = p
        return z <= -4.6 + 0.16 * max(0.0, 17 - y) + 0.5 * tuft(y if y < 18 else x, 91)

    @staticmethod
    def thigh_patch(p) -> bool:
        """Black of the hind legs reaching up onto the rump sides as a rounded patch."""
        x, y, z = p
        if abs(x) < 1.5 + 0.5 * tuft(y, 93):
            return False
        return ((z - BACK_Z - 0.5) / 5.4) ** 2 + ((y - 7.0) / 5.6) ** 2 <= 1.0 + 0.08 * tuft(z + y, 95)

    @staticmethod
    def eye_patch(ax: float, y: float) -> bool:
        """Teardrop patch slanting down and out (ax = |x| on the face), fuller below."""
        dx, dy, ang = ax - 3.75, y - 16.4, math.radians(-28)
        u = dx * math.cos(ang) - dy * math.sin(ang)
        v = dx * math.sin(ang) + dy * math.cos(ang)
        return (u / (2.35 + 0.6 * max(0.0, -v))) ** 2 + (v / 1.85) ** 2 <= 1.0

    # -- parts
    def paint(self, bone: str, p, n):
        x, y, z = p
        if bone == "body":
            black = self.shoulder_band(p)
            return self.fur(black, p, n, (17.0, 12.0, 8.5), 11, base=1 if black else 0)
        if bone == "hips":
            black = self.thigh_patch(p)
            return self.fur(black, p, n, (17.0, 12.0, 8.5), 11, base=1 if black else 0)
        if bone == "head":
            if z < -16.5:
                return self.face(p, n)
            return self.fur(False, p, n, (16.5, 12.5), 51)
        if bone == "snout":
            return self.snout(p, n)
        if bone == "jaw":
            if n[1] > 0.5:
                return hexc(GUM)
            if self.gene == "playful" and z < -22 and abs(x) < 1.1:
                return hexc(TONGUE)
            return self.tone(False, 3 if n[1] < -0.5 else 2)
        if bone.startswith("ear_"):
            if n[2] < -0.5 and math.hypot(abs(x) - 5.5, y - 21.2) < 1.3:
                return self.tone(True, 0)           # softer inside
            return self.tone(True, 1 if y > 22 else 2)
        if bone == "tail":
            return self.tone(False, 1 if n[1] > 0.5 or y > 16 else 2)
        if bone.startswith("paw_"):
            return self.paw(bone, p, n)
        return self.fur(True, p, n, (9.0, 4.5), 41, base=1)  # legs

    def face(self, p, n):
        x, y, z = p
        ax = abs(x)
        col, row = tx(ax), tx(y)
        eye_c, eye_r = tx(3.5), tx(17.0)                    # inner column, upper row of the eye
        g = self.gene
        if self.eye_patch(ax, y):
            c, r = col - eye_c, eye_r - row                 # a small eye, 2 x 2 with a glint
            if 0 <= c <= 1 and 0 <= r <= 1:
                if g == "lazy" and r < 1:
                    return self.tone(True, 0)               # heavy lid
                if (c, r) == (0, 0):
                    return hexc(SNOT if g == "weak" else GLINT)
                return hexc(EYE)
            return self.tone(True, 3 if y < 17 else 2)
        # brows (white forehead above the patches)
        if g == "worried" and row == tx(19.25) - (1 if col >= tx(3.4) else 0) and tx(2.0) <= col <= tx(4.4):
            return self.tone(False, 4)                      # inner ends raised
        if g == "aggressive" and tx(1.6) <= col <= tx(4.8):
            k = col - tx(1.6)
            if row in (tx(18.7) + k // 3, tx(18.7) + k // 3 + 1):
                return self.tone(True, 2)                   # dark brows sloping down to the middle
        return self.fur(False, p, n, (18.5, 13.0, 10.5), 51)

    def snout(self, p, n):
        x, y, z = p
        ax = abs(x)
        if z < -22.4 and y > 13 and ax < (1.5 if y > 14 else 1.0 if y > 13.5 else 0.5):
            return hexc(NOSE_HI if y > 14.5 and 0 < x < 1 and n[1] > 0.5 else NOSE)
        if self.gene == "weak" and z < -22.4 and 0 < x < 0.5 and 11.5 < y <= 13:
            return hexc(SNOT)
        if z < -23 and (ax < 0.5 and 12 < y <= 13 or ax < 1.5 and 11.5 < y <= 12):
            return hexc(MOUTH)
        return self.tone(False, 0 if y > 13.5 else 1 if y > 12 else 2)

    def paw(self, bone, p, n):
        x, y, z = p
        zf = z - ((FRONT_Z if "front" in bone else BACK_Z) - 3.75)  # 0 = tips of the toes
        c = tx(abs(x) - 1.5)                                        # 0 .. 11 across the toes
        if n[1] < -0.5:                                             # sole: toe beans and a heel pad
            if (0 <= zf < 1 and c % 3 != 2 and 0 <= c < 12) or (2 <= zf < 4.5 and 2.5 < abs(x) < 6.5):
                return hexc(PAD)
            return self.tone(True, 3)
        if zf < 1.6 and n[2] < -0.5 and y < 1.5:
            if c in (2, 5, 8):
                return self.tone(True, 4)                           # toe gaps
            return hexc(CLAW) if y < 0.5 and c in (0, 3, 7, 10) else self.tone(True, 1 if y > 1 else 2)
        return self.tone(True, 1 if n[1] > 0.5 else 2 if y > 1 else 3)


def material(gene: str):
    painter = Painter(gene)
    return [("*", surface_material(painter.paint))]


# ---------------------------------------------------------------- animation
# Every weight-bearing paw is solved with forward kinematics (mobs/_fk_gait.py) like the polar bear:
# the sole stays flat and planted, rolling heel to toe. Timings follow LivingPandaEntity: "sneeze"
# when the panda sneezes (its gift), "attack" at the hit, the poses (sit, lie, roll, scared) are
# locomotion loops chosen from the vanilla panda flags.
def _sole(side: str, kind: str):
    x = LEG_X if side == "left" else -LEG_X
    zc = FRONT_Z if kind == "front" else BACK_Z
    return (x, 0, zc - 3.5), (x, 0, zc + 3)


LEGS = {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"paw_{k}_{s}") + _sole(s, k)
        for k in ("front", "back") for s in ("left", "right")}
BEND = {f"leg_{k}_{s}": (1 if k == "front" else -1) for k in ("front", "back") for s in ("left", "right")}
_RIG = None


def _rig():
    global _RIG
    if _RIG is None:
        _RIG = Rig(bones())
    return _RIG


def _plant(c: dict, legs=None, times=None, targets=None) -> None:
    legs = {k: LEGS[k] for k in (legs or LEGS)}
    plant_chain(_rig(), c, legs, times if times is not None else key_times(c),
                targets or (lambda leg, t: (0.0, 0.0, 0.0)), BEND)


def _gait(period, duty, stride, lift, phases, heel=-6.0, toe=18.0):
    def target(leg, t):
        ph = (t / period - phases[leg]) % 1.0
        if ph < duty:
            u = ph / duty
            dz = -stride / 2 + stride * u
            pitch = heel * (1 - smooth(u / 0.18)) if u < 0.18 else toe * smooth((u - 0.7) / 0.3) if u > 0.7 else 0.0
            return dz, 0.0, pitch
        u = (ph - duty) / (1 - duty)
        dz = stride / 2 - stride * smooth(u)
        dy = lift * math.sin(math.pi * u) ** 0.8
        return dz, dy, toe + (heel - toe) * smooth(u)
    return target


def clips() -> dict:
    # ---- idle (6 s): slow breathing, the big head looks round and drops, an ear flicks, the nose
    # twitches; paws planted
    ip = 6.0
    idle = {"body": {"scale": cycle(3.0, 12, lambda ph: [1 + 0.015 * wave(ph), 1, 1 + 0.005 * wave(ph)]),
                     "rotation": cycle(ip, 8, lambda ph: [0, 0, 1.0 * wave(ph)]),
                     "position": cycle(ip, 8, lambda ph: [0.25 * wave(ph), -0.1 + 0.05 * wave(2 * ph), 0])},
            "head": {"rotation": cycle(ip, 12, lambda ph: [5 * wave(ph, 0.3) + 2, 14 * wave(ph), 3 * wave(ph, 0.1)])},
            "snout": {"rotation": kf({0: [0, 0, 0], 1.6: [0, 0, 0], 1.7: [-3, 0, 0], 1.8: [0, 0, 0],
                                      1.9: [-3, 0, 0], 2.0: [0, 0, 0], ip: [0, 0, 0]})},
            "ear_left": {"rotation": kf({0: [0, 0, 0], 4.0: [0, 0, 0], 4.08: [0, 0, -22], 4.2: [0, 0, 5], 4.3: [0, 0, 0], ip: [0, 0, 0]})},
            "tail": {"rotation": kf({0: [0, 0, 0], 2.6: [0, 0, 0], 2.7: [0, 14, 0], 2.82: [0, -10, 0], 2.95: [0, 0, 0], ip: [0, 0, 0]})}}
    _plant(idle, times=[i * ip / 16 for i in range(17)])

    # ---- walk (0.8 s at rate 1.0): lazy lateral four-beat amble, 62 % stance; the barrel rolls onto
    # the supporting side, the hips waddle, the head nods low. Stride 9 px in 0.5 s of stance:
    # 18 px/s = 1.13 blocks/s; LivingPandaEntity plays it at ground speed / 1.13.
    wp, duty, stride = 0.8, 0.62, 7.0
    phases = {"leg_back_left": 0.0, "leg_front_left": 0.25, "leg_back_right": 0.5, "leg_front_right": 0.75}
    walk = {"body": {"rotation": cycle(wp, 24, lambda ph: [0.8 * wave(2 * ph, 0.2), 2.0 * wave(ph, 0.1), 3.2 * wave(ph, 0.125)]),
                     "position": cycle(wp, 24, lambda ph: [0.35 * wave(ph, 0.125), -1.3 + 0.25 * wave(2 * ph), 0])},
            "hips": {"rotation": cycle(wp, 24, lambda ph: [0, -3 * wave(ph, 0.05), -3 * wave(ph, 0.375)])},
            "head": {"rotation": cycle(wp, 24, lambda ph: [3 + 3 * wave(2 * ph, 0.2), -4 * wave(ph, 0.25), -2 * wave(ph, 0.1)])},
            "ear_left": {"rotation": cycle(wp, 12, lambda ph: [0, 0, -5 * wave(2 * ph, 0.4)])},
            "ear_right": {"rotation": cycle(wp, 12, lambda ph: [0, 0, 5 * wave(2 * ph, 0.4)])},
            "tail": {"rotation": cycle(wp, 12, lambda ph: [0, 10 * wave(ph, 0.35), 0])}}
    _plant(walk, times=[i * wp / 24 for i in range(25)], targets=_gait(wp, duty, stride, 2.2, phases, heel=-8.0, toe=24.0))

    # ---- run (0.45 s): bounding gallop when panicking or chasing, 25 % stance, rounded back
    rp, rduty, rstride = 0.45, 0.25, 9.0
    rph = {"leg_back_left": 0.0, "leg_back_right": 0.1, "leg_front_left": 0.45, "leg_front_right": 0.55}
    run = {"body": {"rotation": cycle(rp, 24, lambda ph: [5 * wave(ph, 0.3), 0, 1.2 * wave(ph, 0.1)]),
                    "position": cycle(rp, 24, lambda ph: [0, -2.6 + 0.9 * max(0.0, wave(2 * ph, -0.45)), 0])},
           "hips": {"rotation": cycle(rp, 24, lambda ph: [-7 * wave(ph, 0.3), 0, 0])},
           "head": {"rotation": cycle(rp, 24, lambda ph: [-4 + 5 * wave(ph, 0.6), 0, 0])},
           "ear_left": {"rotation": cycle(rp, 12, lambda ph: [0, 0, 16])},
           "ear_right": {"rotation": cycle(rp, 12, lambda ph: [0, 0, -16])},
           "tail": {"rotation": cycle(rp, 12, lambda ph: [-12 * wave(ph, 0.5), 0, 0])}}
    _plant(run, times=[i * rp / 24 for i in range(25)], targets=_gait(rp, rduty, rstride, 3.2, rph, heel=-6.0, toe=16.0))

    # ---- sit (4 s loop): sits up on its rump like a panda eating bamboo, forepaws raised to the
    # mouth, the jaw chews twice a second, the head bobs with the bites. Hind paws stay planted.
    sp = 4.0
    sit = {"body": {"rotation": cycle(sp, 16, lambda ph: [-58 + 1.5 * wave(2 * ph), 0, 1.5 * wave(ph)]),
                    "position": cycle(sp, 16, lambda ph: [0, -2.0 + 0.2 * wave(2 * ph), 0])},
           "hips": {"rotation": cycle(sp, 16, lambda ph: [52, 0, 0])},
           "head": {"rotation": cycle(sp, 32, lambda ph: [46 + 4 * wave(8 * ph), 6 * wave(ph), 0])},
           "jaw": {"rotation": cycle(sp, 32, lambda ph: [6 + 6 * wave(8 * ph), 0, 0])},
           "ear_left": {"rotation": cycle(sp, 16, lambda ph: [0, 0, -4 * wave(2 * ph)])},
           "ear_right": {"rotation": cycle(sp, 16, lambda ph: [0, 0, 4 * wave(2 * ph)])}}
    for side, s in (("left", 1), ("right", -1)):
        sit[f"leg_front_{side}"] = {"rotation": cycle(sp, 32, lambda ph, s=s: [-14 + 6 * wave(8 * ph), 0, s * 12])}
        sit[f"leg_front_{side}_lower"] = {"rotation": cycle(sp, 16, lambda ph: [-55, 0, 0])}
        sit[f"paw_front_{side}"] = {"rotation": cycle(sp, 16, lambda ph: [-20, 0, 0])}
    _plant(sit, legs=("leg_back_left", "leg_back_right"), times=[i * sp / 16 for i in range(17)])

    # ---- lie (3 s loop): lazy, on its back, paws in the air paddling slowly, head rolled aside
    lp = 3.0
    lie = {"root": {"rotation": cycle(lp, 12, lambda ph: [0, 0, 180 + 4 * wave(ph)]),
                    "position": cycle(lp, 12, lambda ph: [0, 0.5, 0])},
           "head": {"rotation": cycle(lp, 12, lambda ph: [-14, 0, 18 + 5 * wave(ph, 0.2)])},
           "jaw": {"rotation": cycle(lp, 12, lambda ph: [4 + 4 * wave(ph, 0.4), 0, 0])},
           "tail": {"rotation": cycle(lp, 12, lambda ph: [10 * wave(ph), 0, 0])}}
    for i, leg in enumerate(LEGS):
        lie[leg] = {"rotation": cycle(lp, 12, lambda ph, i=i: [14 * wave(ph, i * 0.25), 0, 0])}
        lie[f"{leg}_lower"] = {"rotation": cycle(lp, 12, lambda ph, i=i: [-20 + 8 * wave(ph, i * 0.25 + 0.1), 0, 0])}

    # ---- roll (1.0 s loop): the playful forward somersault, curled into a ball
    rl = 1.0
    roll = {"root": {"rotation": cycle(rl, 24, lambda ph: [-360 * ph, 0, 0]),
                     "position": cycle(rl, 24, lambda ph: [0, 0, 0])},
            "head": {"rotation": cycle(rl, 12, lambda ph: [40, 0, 0])},
            "hips": {"rotation": cycle(rl, 12, lambda ph: [-18, 0, 0])}}
    for leg in LEGS:
        roll[leg] = {"rotation": cycle(rl, 12, lambda ph, f="front" in leg: [50 if f else -50, 0, 0])}
        roll[f"{leg}_lower"] = {"rotation": cycle(rl, 12, lambda ph, f="front" in leg: [-40 if f else 40, 0, 0])}
    lift_root(_rig(), roll, rl)

    # ---- scared (1 s loop): worried, cowering with the head tucked, ears flat, trembling
    sc = 1.0
    scared = {"body": {"rotation": cycle(sc, 20, lambda ph: [6, 0, 1.2 * wave(5 * ph)]),
                       "position": cycle(sc, 20, lambda ph: [0.15 * wave(5 * ph), -2.4, 0])},
              "head": {"rotation": cycle(sc, 20, lambda ph: [26, 0, 2 * wave(5 * ph, 0.2)])},
              "ear_left": {"rotation": cycle(sc, 10, lambda ph: [-10, 0, 30])},
              "ear_right": {"rotation": cycle(sc, 10, lambda ph: [-10, 0, -30])},
              "tail": {"rotation": cycle(sc, 10, lambda ph: [24, 0, 0])}}
    _plant(scared, times=[i * sc / 20 for i in range(21)])

    # ---- sneeze (1.2 s; the gift): the head draws back and up with the breath, the jaw opens,
    # then the whole body jerks forward at 0.75 s, ears flap
    sn = 1.2
    sneeze = {"body": {"rotation": eased({0: [0, 0, 0], 0.6: [-6, 0, 0], 0.75: [7, 0, 0], 0.95: [-1, 0, 0], sn: [0, 0, 0]}),
                       "position": eased({0: [0, -1.0, 0], 0.6: [0, -1.4, 0.6], 0.75: [0, -1.8, -0.8], 0.95: [0, -1.1, 0], sn: [0, -1.0, 0]})},
              "head": {"rotation": eased({0: [0, 0, 0], 0.3: [-10, 0, 0], 0.62: [-24, 0, 0], 0.75: [22, 0, 0], 0.9: [6, 0, 0], sn: [0, 0, 0]})},
              "jaw": {"rotation": eased({0: [0, 0, 0], 0.55: [16, 0, 0], 0.72: [24, 0, 0], 0.8: [2, 0, 0], sn: [0, 0, 0]})},
              "snout": {"rotation": eased({0: [0, 0, 0], 0.5: [-5, 0, 0], 0.62: [-7, 0, 0], 0.75: [3, 0, 0], sn: [0, 0, 0]})},
              "ear_left": {"rotation": eased({0: [0, 0, 0], 0.75: [0, 0, -28], 0.9: [0, 0, 8], sn: [0, 0, 0]})},
              "ear_right": {"rotation": eased({0: [0, 0, 0], 0.75: [0, 0, 28], 0.9: [0, 0, -8], sn: [0, 0, 0]})}}
    _plant(sneeze)

    # ---- attack (0.8 s; at the hit): rears up and boxes twice, the left forepaw across the target,
    # then the right one from the other side, the head follows each blow with an open jaw
    at = 0.8
    attack = {"body": {"rotation": eased({0: [0, 0, 0], 0.12: [-14, 9, 0], 0.22: [-3, -10, 0], 0.34: [-12, -10, 0], 0.46: [5, 9, 0], 0.62: [1, 0, 0], at: [0, 0, 0]}),
                       "position": eased({0: [0, -1.0, 0], 0.12: [0, -0.8, 0], 0.22: [0, -1.4, -1.6], 0.34: [0, -0.8, -0.8], 0.46: [0, -2.2, -2.2], 0.62: [0, -1.3, -0.4], at: [0, -1.0, 0]})},
              "head": {"rotation": eased({0: [0, 0, 0], 0.12: [-14, 8, 0], 0.22: [10, -12, 4], 0.34: [-10, -10, 0], 0.46: [14, 12, -4], 0.62: [0, 0, 0], at: [0, 0, 0]})},
              "jaw": {"rotation": eased({0: [0, 0, 0], 0.12: [20, 0, 0], 0.22: [28, 0, 0], 0.34: [18, 0, 0], 0.46: [28, 0, 0], 0.62: [4, 0, 0], at: [0, 0, 0]})},
              "leg_front_left": {"rotation": eased({0: [0, 0, 0], 0.12: [-98, 0, -26], 0.22: [-30, 0, 20], 0.34: [-20, 0, 6], 0.46: [0, 0, 0]})},
              "leg_front_left_lower": {"rotation": eased({0: [0, 0, 0], 0.12: [34, 0, 0], 0.22: [-8, 0, 0], 0.34: [10, 0, 0], 0.46: [0, 0, 0]})},
              "leg_front_right": {"rotation": eased({0: [0, 0, 0], 0.12: [-24, 0, 0], 0.22: [-60, 0, 14], 0.34: [-98, 0, 26], 0.46: [-26, 0, -20], 0.62: [0, 0, 0]})},
              "leg_front_right_lower": {"rotation": eased({0: [0, 0, 0], 0.12: [20, 0, 0], 0.22: [30, 0, 0], 0.34: [34, 0, 0], 0.46: [-8, 0, 0], 0.62: [0, 0, 0]})}}
    _plant(attack, legs=("leg_back_left", "leg_back_right"))
    _plant(attack, legs=("leg_front_left",), times=[t for t in key_times(attack) if t == 0 or t >= 0.46])
    _plant(attack, legs=("leg_front_right",), times=[t for t in key_times(attack) if t == 0 or t >= 0.62])
    lift_clear(_rig(), attack, ["leg_front_left", "leg_front_right"], at, step=1 / 60)

    # ---- hurt (0.4 s)
    hurt = {"body": {"rotation": eased({0: [0, 0, 0], 0.07: [-3, 5, 1], 0.2: [1.5, -2, -0.5], 0.4: [0, 0, 0]}),
                     "position": eased({0: [0, -1.0, 0], 0.07: [0, -1.6, 0.6], 0.2: [0, -1.3, -0.2], 0.4: [0, -1.0, 0]})},
            "head": {"rotation": eased({0: [0, 0, 0], 0.08: [-14, -8, -4], 0.22: [4, 3, 2], 0.4: [0, 0, 0]})},
            "jaw": {"rotation": eased({0: [0, 0, 0], 0.07: [18, 0, 0], 0.24: [4, 0, 0], 0.4: [0, 0, 0]})},
            "ear_left": {"rotation": eased({0: [0, 0, 0], 0.07: [0, 0, 22], 0.3: [0, 0, 0], 0.4: [0, 0, 0]})},
            "ear_right": {"rotation": eased({0: [0, 0, 0], 0.07: [0, 0, -22], 0.3: [0, 0, 0], 0.4: [0, 0, 0]})}}
    _plant(hurt)

    # ---- death (1.0 s, hold): the forelegs give way, rolls onto its side, settles
    # the entity is removed after 20 ticks, so it lands at 0.55 s
    d = {0: 0, 0.12: -5, 0.32: 40, 0.55: 92, 0.64: 86, 0.74: 90, 1.0: 90}
    death = {"root": {"rotation": eased({t: [0, 0, r] for t, r in d.items()}, 1),
                      "position": eased({0: [0, 0, 0], 0.55: [0, -3, 0], 1.0: [0, -3, 0]}, 1)},
             "body": {"rotation": eased({0: [0, 0, 0], 0.2: [8, 0, 0], 0.65: [2, 0, 0], 1.0: [2, 0, 0]})},
             "head": {"rotation": eased({0: [0, 0, 0], 0.15: [-10, 0, 0], 0.7: [16, 0, 6], 1.0: [14, 0, 8]})},
             "jaw": {"rotation": eased({0: [0, 0, 0], 0.15: [16, 0, 0], 1.0: [6, 0, 0]})}}
    for side, s in (("left", 1), ("right", -1)):
        death[f"leg_front_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.2: [10, 0, 0], 0.5: [-10, 0, s * 4], 1.0: [-18, 0, s * 6]})}
        death[f"leg_front_{side}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.2: [24, 0, 0], 1.0: [14, 0, 0]})}
        death[f"leg_back_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.5: [10, 0, s * 3], 1.0: [16, 0, s * 5]})}
    lift_root(_rig(), death, 1.0)
    death = {**clip(1.0, death), "loop": "hold_on_last_frame"}

    return close_ends({"idle": clip(ip, idle, loop=True), "walk": clip(wp, walk, loop=True), "run": clip(rp, run, loop=True),
                       "sit": clip(sp, sit, loop=True), "lie": clip(lp, lie, loop=True), "roll": clip(rl, roll, loop=True),
                       "scared": clip(sc, scared, loop=True), "sneeze": clip(sn, sneeze), "attack": clip(at, attack),
                       "hurt": clip(0.4, hurt), "death": death})


SPEC = {
    "name": "Living Panda", "name_de": "Lebendiger Panda", "faction": "Living",
    "summary": "Runder Bambusbär mit echtem Pandagesicht. Wird mit Bambus zum Freund, niest Geschenke "
               "und hilft dir je nach Persönlichkeit: wacht, warnt, heilt, findet Schätze oder kämpft.",
    "abilities": ["Bambusfreund: niest Geschenke", "Persönlichkeiten mit Wirkung (7 Gene)",
                  "Sitzt und kaut, rollt, liegt auf dem Rücken, zittert bei Gewitter"],
    "sounds": ["panda/ambient", "panda/sneeze", "panda/hurt", "panda/death"], "triggers": ["sneeze"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2.5),
    "density": D,
    "materials": material("normal"),
    "texture_variants": {f"_{g}": material(g) for g in GENES if g != "normal"},
    "post_geo": finish, "details": light(folds=True, rims=(("hips", "north"), ("body", "south"))),
    # tools/blockbench/form_check.py: the old crate build fails these (counter-test 2026-12-15)
    "form_check": {"trunk": ["body", "hips"], "paws": "paw_",
                   "joints": {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"paw_{k}_{s}")
                              for k in ("front", "back") for s in ("left", "right")}},
}
