"""Living Polar Bear (rebuilt body, head and coat, 26.12.2026).

Natural reference (Ursus maritimus): a long strong neck carrying a smallish head low in front of the
shoulders, a straight muzzle with hardly any stop, small round ears on the sides of the head, a back
that rises to the rump, columnar legs on big furred paws. Coat: warm white, cream towards the belly
and the legs; black nose, dark eyes.

Model (faces -Z, model left = +X): every part is a rounded block (mobs/_soft.py) whose edges step by
one texel. Chest and rump share one width and one gently rising back line, the neck grows out of the
shoulders in two steps, the legs are straight columns that reach into the trunk and into the paws, so
nothing opens when a joint bends.
Texture at 2 texels per model pixel: one warm coat from the back down to the belly with tufted
borders and a few fur locks, dark eyes with a glint, a black nose, small dark claws. Hitbox 1.90 x 1.40.
"""
from __future__ import annotations

import math

from mobs._fk_gait import Rig, Sampler, close_ends, eased, key_times, lift_clear, lift_root, plant_chain, smooth
from mobs._soft import lock, pad_rects, soft, soft_shadow, tuft, tx
from surface import hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

D = 2  # texels per model pixel


# ---------------------------------------------------------------- model
def _paw(z0: float) -> list:
    """Broad furred paw (left side, toes at ``z0``): palm and a rounded toe front, a step lower."""
    return [*soft(0.5, 0, z0 + 0.5, 6.5, 2.5, 6.5, keep=""), box(1, 0, z0, 5.5, 1.5, 1)]


def bones() -> list[Bone]:
    core = [
        Bone("root", None, (0, 0, 0)),
        # rears around the hind legs: body and hips share the pivot over the hip joint
        Bone("body", "root", (0, 14, 6), cubes=soft(-7, 9, -14, 14, 11, 16, r=3)),
        Bone("hips", "body", (0, 14, 6), cubes=[*soft(-7, 9.5, -2, 14, 11, 15, r=3), *soft(-6.5, 10, 1, 13, 11.5, 11.5, r=3)]),
        # the neck grows out of the shoulders and slims down towards the head
        Bone("neck", "body", (0, 17, -12), rotation=(12, 0, 0),
             cubes=[*soft(-5, 11, -17, 10, 9, 7, r=2), *soft(-4, 12, -21, 8, 7.5, 7, r=1)]),
        Bone("head", "neck", (0, 16.5, -20), rotation=(-10, 0, 0),
             cubes=[*soft(-4, 12.5, -26, 8, 7, 7, r=2), *soft(-4.5, 12.5, -24.5, 9, 4, 4, r=1)]),   # skull, cheeks
        # straight muzzle, bending down a little from the brow
        Bone("snout", "head", (0, 15, -26), rotation=(4, 0, 0), cubes=soft(-2.5, 13, -30.5, 5, 3.5, 6)),
        Bone("jaw", "head", (0, 13.5, -25), cubes=[box(-2, 12, -30, 4, 1.5, 6)]),
        Bone("tail", "hips", (0, 19, 12), rotation=(-25, 0, 0), cubes=soft(-1.5, 16.5, 11.5, 3, 3, 2.5)),
    ]
    left = [Bone("ear_left", "head", (3, 19, -22), cubes=[box(2.25, 18, -23, 2.5, 2.5, 1), box(2.75, 20, -23, 1.5, 1, 1)])]
    for label, parent, zc in (("front", "body", -8), ("back", "hips", 7)):
        upper = f"leg_{label}_left"
        d = 6 if label == "front" else 7
        left += [Bone(upper, parent, (3.8, 15, zc), cubes=soft(0.75, 5.5, zc - 3, 6, 10, d, keep="y")),
                 # same column down to the paw; it reaches 2 px up into the upper leg
                 Bone(f"{upper}_lower", upper, (3.8, 6.5, zc), cubes=soft(0.75, 1.5, zc - 3, 6, 6.5, 6, keep="y", inflate=-0.05)),
                 Bone(f"paw_{label}_left", f"{upper}_lower", (3.8, 2, zc), cubes=_paw(zc - 4))]
    return core + left + mirror(left)


# ---------------------------------------------------------------- texture
SNOW, COAT, FLANK, CREAM, BELLY, DEEP = "#fffdf6", "#f8f3e6", "#efe7d4", "#e4d8bd", "#d6c7a6", "#c4b390"
NOSE, NOSE_HI, MOUTH = "#26252a", "#6d6d78", "#8d7f74"
EYE, GLINT, LID, EAR_IN, CLAW, PAD, GUM = "#1a1718", "#ffffff", "#dccfb2", "#d9bfb0", "#4a443f", "#4b4446", "#a8605f"
RAMP = [SNOW, COAT, FLANK, CREAM, BELLY, DEEP]

# half of the face from the outer edge to the centre line, top to bottom from y = 18.5
FACE = {18.0: "..lll...", 17.5: "..lEW...", 17.0: "..lEE...", 16.5: "..lEE..."}
SNOUT = ["cNN", "NNN", "cNN", "ccM", "cMM", "ccc", "ccc"]


def _coat(a, y, bands, salt):
    """Tone by height: ``bands`` are the heights where the next darker tone starts, tufted."""
    v = y + 0.5 * tuft(a, salt)
    return sum(v < b for b in bands)


def _fur(p, n, bands, salt, base=0):
    x, y, z = p
    if n[1] > 0.5:
        i = base + (1 if lock(z, x + 20, salt) else 0)
    elif n[1] < -0.5 and y < bands[-1] + 1:
        i = 4
    else:
        a = z if abs(n[0]) > 0.5 else x
        i = base + _coat(a, y, bands, salt)
        if lock(a, y, salt + 1):
            i += 1
    return hexc(RAMP[max(0, min(5, i))])


def _head(x, y, z, n):
    ax = abs(x)
    if n[2] < -0.5 and z < -25.9:
        row = FACE.get(math.floor(y * 2) / 2)
        if row:
            c = row[7 - min(7, tx(ax))]
            if c != ".":
                return hexc({"l": LID, "E": EYE, "W": GLINT}[c])
        return hexc(COAT if y > 14.5 else FLANK)
    return _fur((x, y, z), n, (16.5, 13.5), 51)


def _snout(x, y, z, n):
    ax = abs(x)
    if n[2] < -0.5 and z < -29.9:
        r = min(6, tx(16.5 - y))
        c = SNOUT[r][2 - min(2, tx(ax))] if ax < 1.5 else "c"
        return hexc({"N": NOSE, "M": MOUTH, "c": COAT if r < 4 else FLANK}[c] if not (r == 0 and 0 < x < 0.5) else NOSE_HI)
    if n[1] > 0.5:
        if z < -29.5 and ax < 1:
            return hexc(NOSE)
        return hexc(SNOW)
    if n[1] < -0.5:
        return hexc(CREAM)
    return hexc(COAT if y > 14.5 else FLANK)


def _paint(bone: str, p, n):
    x, y, z = p
    if bone in ("body", "hips"):
        return _fur(p, n, (18.5, 14.5, 11.5, 10.0), 11)
    if bone == "neck":
        return _fur(p, n, (18.0, 14.5, 12.5), 31)
    if bone == "head":
        return _head(x, y, z, n)
    if bone == "snout":
        return _snout(x, y, z, n)
    if bone == "jaw":
        return hexc(GUM if n[1] > 0.5 else CREAM if n[1] > -0.5 else BELLY)
    if bone.startswith("ear_"):
        if n[2] < -0.5 and 18.5 < y < 20 and abs(abs(x) - 3.5) < 0.76:
            return hexc(EAR_IN)
        return hexc(COAT if y > 19.5 else FLANK)
    if bone == "tail":
        return hexc(COAT if n[1] > -0.5 and y > 17.5 else FLANK)
    if bone.startswith("paw_"):
        front = z < (-11.4 if "front" in bone else 3.6)
        c = tx(abs(x) - 1)                              # 0 .. 10 across the toes
        if n[1] < -0.5:
            zc = z - (-12 if "front" in bone else 3)
            heel = 2.5 <= zc <= 5 and 2.2 < abs(x) < 5.3
            return hexc(PAD if heel or (0.5 <= zc < 1.5 and c % 3 != 2 and 0 <= c < 11) else BELLY)
        if front and n[2] < -0.5 and y < 1.5:
            if c in (2, 5, 8):
                return hexc(BELLY if y < 1 else CREAM)  # toe gaps
            return hexc(CLAW if y < 0.5 and c in (0, 3, 7, 10) else COAT if y > 1 else FLANK)
        return hexc(COAT if n[1] > 0.5 else FLANK if y > 1 else CREAM)
    if bone.startswith("leg_"):
        inner = n[0] * x < -0.5
        if n[1] < -0.5:
            return hexc(BELLY)
        return _fur(p, n, (8.5, 4.5) if not inner else (12, 8.5, 4.5), 41, base=1)
    return hexc(COAT)


# ---------------------------------------------------------------- animation
# Animation polish 29.11.2026: every weight-bearing paw is solved with forward kinematics
# (mobs/_fk_gait.py, GeckoLib maths): upper leg and lower leg place the paw, the paw keeps its sole
# flat on the ground and rolls heel-to-toe (plantigrade), so planted paws neither slide nor sink.
# Timing follows LivingPolarBearEntity: "attack" starts when the bear rears up for its warning
# (PolarBear.setStanding, ~10 ticks before the swing lands), "charge" at the impact of the gallop,
# hurt at the hit, death 20 ticks.
def _sole(side: str, kind: str):
    x = 3.8 if side == "left" else -3.8
    z0 = -12 if kind == "front" else 3
    return (x, 0, z0), (x, 0, z0 + 7)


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


def _gait(period, duty, stride, lift, phases, heel=-6.0, toe=18.0, shift=0.0):
    """Paw targets of a walk/gallop: stance sweeps the sole back on the ground (heel strike ->
    flat -> heel lifts at toe-off), swing lifts the paw with the toes hanging, reaches forward and
    sets it down heel first."""
    def target(leg, t):
        ph = (t / period - phases[leg]) % 1.0
        if ph < duty:
            u = ph / duty
            dz = -stride / 2 + stride * u + shift
            pitch = heel * (1 - smooth(u / 0.18)) if u < 0.18 else toe * smooth((u - 0.7) / 0.3) if u > 0.7 else 0.0
            return dz, 0.0, pitch
        u = (ph - duty) / (1 - duty)
        dz = stride / 2 - stride * smooth(u) + shift
        dy = lift[leg] * math.sin(math.pi * u) ** 0.8
        pitch = toe + (heel - toe) * smooth(u)
        return dz, dy, pitch
    return target


def _vault(c: dict, period: float, gait, phases, duty: float, steps: int = 24, reach: float = 12.97) -> None:
    """Body height and pitch of a walk from its stance legs (inverted pendulum): the shoulders and
    hips ride as high as the planted legs allow nearly straight, so the trunk rises over each
    supporting leg and dips between steps instead of crouching on bent legs. Adds to the authored
    body keys, in place."""
    rot = Sampler({"bones": {"b": c["body"]}})
    pos_k, rot_k, raw = {}, {}, []
    for i in range(steps + 1):
        t = period * i / steps
        need = {}
        for pair in ("front", "back"):
            vals = []
            for leg, ph0 in phases.items():
                if pair in leg and (t / period - ph0) % 1.0 < duty:
                    dz, dy, pitch = gait(leg, t)
                    vals.append(math.sqrt(max(0.0, reach ** 2 - dz ** 2)) - 13.0 + dy)
            need[pair] = min(vals) if vals else 0.0
        raw.append((t, need["back"], need["front"]))
    n = len(raw) - 1                                     # cyclic smoothing: no jolt when a paw lands
    sm = [(raw[i][0], *[sum(raw[(i + k) % n][j] * w for k, w in ((-2, 1), (-1, 2), (0, 3), (1, 2), (2, 1))) / 9
                         for j in (1, 2)]) for i in range(n)]
    sm.append((raw[-1][0], sm[0][1], sm[0][2]))
    for t, back, front in sm:
        base = rot(t)["b"]
        pitch = math.degrees(math.asin(max(-0.3, min(0.3, (back - front) / 14.0))))
        pos_k[t] = [base["position"][0], round(back - 0.04, 3), base["position"][2]]
        rot_k[t] = [base["rotation"][0] + pitch, base["rotation"][1], base["rotation"][2]]
    c["body"]["position"] = kf(pos_k)
    c["body"]["rotation"] = kf(rot_k)


def clips() -> dict:
    # ---- idle (8 s): breathing, the weight shifts slowly from side to side (paws planted), the long
    # neck swings low, the snout sniffs twice, an ear flicks, the stub tail twitches
    ip = 8.0
    idle = {"body": {"scale": cycle(4.0, 12, lambda ph: [1 + 0.012 * wave(ph), 1, 1 + 0.004 * wave(ph)]),
                     "rotation": cycle(ip, 8, lambda ph: [0.5 * wave(2 * ph, 0.25), 0, 1.2 * wave(ph)]),
                     # sinks only 0.05-0.15 px: near a straight leg every 0.1 px of drop costs ~5 degrees
                     # of knee bend, and the old -0.45 left the bear standing on bent knees (31 degrees)
                     "position": cycle(ip, 8, lambda ph: [0.3 * wave(ph), -0.1 + 0.05 * wave(2 * ph), 0])},
            "hips": {"rotation": cycle(ip, 8, lambda ph: [0, 0, -0.8 * wave(ph, 0.05)])},
            "neck": {"rotation": cycle(ip, 12, lambda ph: [4 * wave(ph, 0.3), 10 * wave(ph), 0])},
            "head": {"rotation": cycle(ip, 12, lambda ph: [3 * wave(2 * ph), 6 * wave(ph, 0.2), 0])},
            "snout": {"rotation": kf({0: [0, 0, 0], 2.0: [0, 0, 0], 2.12: [-4, 0, 0], 2.24: [0, 0, 0],
                                      2.36: [-4, 0, 0], 2.5: [0, 0, 0], 8.0: [0, 0, 0]})},
            "ear_left": {"rotation": kf({0: [0, 0, 0], 5.0: [0, 0, 0], 5.08: [0, 0, -25], 5.2: [0, 0, 6], 5.32: [0, 0, 0], 8.0: [0, 0, 0]})},
            "tail": {"rotation": kf({0: [0, 0, 0], 3.2: [0, 0, 0], 3.3: [0, 12, 0], 3.42: [0, -9, 0], 3.56: [0, 4, 0], 3.7: [0, 0, 0], 8.0: [0, 0, 0]})}}
    _plant(idle, times=[i * ip / 16 for i in range(17)])

    # ---- walk (0.44 s at playback rate 1.0): the bear's lateral four-beat walk (hind left,
    # fore left, hind right, fore right), 60 % stance, plantigrade heel-to-toe roll; the heavy trunk
    # rolls onto the supporting side, the hips waddle against it, the low head swings with the steps.
    # Stride 10 px in 0.264 s of stance: the planted soles sweep back at 37.9 px/s = 2.37 blocks/s.
    # LivingPolarBearEntity plays it at ground speed / 2.37 (wander 3.15 b/s -> 1.33, melee chase
    # 4.92 b/s -> 2.08), so the soles stay planted at every speed.
    # 2026-12-14: shorter, quicker steps (was 0.55 s, stride 12.5, lift 2.6/2.2, toe 26): the long
    # stride folded the legs into a zigzag and flipped the soles up. Same sole speed (2.37 b/s).
    wp, duty, stride = 0.44, 0.6, 10.0
    phases = {"leg_back_left": 0.0, "leg_front_left": 0.25, "leg_back_right": 0.5, "leg_front_right": 0.75}
    lift = {"leg_front_left": 1.9, "leg_front_right": 1.9, "leg_back_left": 1.6, "leg_back_right": 1.6}
    walk = {"body": {"rotation": cycle(wp, 24, lambda ph: [0.8 * wave(2 * ph, 0.2), 1.5 * wave(ph, 0.1), 2.4 * wave(ph, 0.125)]),
                     "position": cycle(wp, 24, lambda ph: [0.3 * wave(ph, 0.125), -0.5 + 0.25 * wave(2 * ph, 0.0), 0])},
            "hips": {"rotation": cycle(wp, 24, lambda ph: [0, -2.5 * wave(ph, 0.05), -2.5 * wave(ph, 0.375)])},
            "neck": {"rotation": cycle(wp, 24, lambda ph: [3 * wave(2 * ph, 0.15), 7 * wave(ph, 0.2), 0])},
            "head": {"rotation": cycle(wp, 24, lambda ph: [-2.5 * wave(2 * ph, 0.25), -3 * wave(ph, 0.3), 0])},
            "snout": {"rotation": cycle(wp, 12, lambda ph: [0, 0, 0])},
            "ear_left": {"rotation": cycle(wp, 12, lambda ph: [0, 0, -4 * wave(2 * ph, 0.4)])},
            "ear_right": {"rotation": cycle(wp, 12, lambda ph: [0, 0, 4 * wave(2 * ph, 0.4)])},
            "tail": {"rotation": cycle(wp, 12, lambda ph: [0, 8 * wave(ph, 0.35), 0])}}
    gait = _gait(wp, duty, stride, lift, phases, heel=-5.0, toe=14.0, shift=1.0)
    _vault(walk, wp, gait, phases, duty)
    _plant(walk, times=[i * wp / 24 for i in range(25)], targets=gait)

    # ---- run (0.4 s at playback rate 1.0): rotary gallop for the charge (hind left, hind right, fore
    # left, fore right), 20 % stance per paw (a sprinting gallop), two flight phases; the spine bunches
    # and stretches, the head is low and driving. Stride 16 px in 0.08 s of stance: 200 px/s =
    # 12.5 blocks/s at rate 1.0; the sprinting charge (~23.4 b/s) plays it at the entity's clamp.
    rp, rduty, rstride = 0.36, 0.18, 13.0
    rph = {"leg_back_left": 0.0, "leg_back_right": 0.12, "leg_front_left": 0.42, "leg_front_right": 0.54}
    rlift = {k: (4.2 if "front" in k else 3.6) for k in rph}
    run = {"body": {"rotation": cycle(rp, 24, lambda ph: [5 * wave(ph, 0.3), 0, 1.2 * wave(ph, 0.1)]),
                    "position": cycle(rp, 24, lambda ph: [0, -2.6 + 1.0 * max(0.0, wave(2 * ph, -0.47)), 0])},  # rises in both flight phases
           "hips": {"rotation": cycle(rp, 24, lambda ph: [-7 * wave(ph, 0.3), 0, 0])},
           "neck": {"rotation": cycle(rp, 24, lambda ph: [-8 + 5 * wave(ph, 0.55), 0, 0])},
           "head": {"rotation": cycle(rp, 24, lambda ph: [6 - 3 * wave(ph, 0.65), 0, 0])},
           "jaw": {"rotation": cycle(rp, 12, lambda ph: [6 + 4 * wave(ph, 0.6), 0, 0])},
           "ear_left": {"rotation": cycle(rp, 12, lambda ph: [0, 0, 18])},
           "ear_right": {"rotation": cycle(rp, 12, lambda ph: [0, 0, -18])},
           "tail": {"rotation": cycle(rp, 12, lambda ph: [-10 * wave(ph, 0.5), 0, 0])}}
    _plant(run, times=[i * rp / 24 for i in range(25)], targets=_gait(rp, rduty, rstride, rlift, rph, heel=-6.0, toe=16.0))

    # ---- attack (1.0 s; triggered when the bear stands up for its warning, the swing lands ~0.5 s
    # later): rears up on the hind legs (body pivots over the hips, hind paws planted), forepaws
    # raised and spread, jaw wide; then slams both forepaws down at 0.5 s and the head snaps forward
    at = 1.0
    rear = {"body": {"rotation": eased({0: [0, 0, 0], 0.08: [4, 0, 0], 0.3: [-50, 0, 0], 0.4: [-54, 0, 0], 0.5: [3, 0, 0],
                                        0.58: [2, 0, 0], 0.75: [0, 0, 0], at: [0, 0, 0]}),
                     "position": eased({0: [0, 0, 0], 0.08: [0, -0.6, 0], 0.3: [0, -0.6, 0], 0.4: [0, -0.5, 0], 0.5: [0, -0.35, -1.5],
                                        0.62: [0, -0.4, -0.6], 0.8: [0, -0.2, -0.1], at: [0, 0, 0]})},
            "hips": {"rotation": eased({0: [0, 0, 0], 0.08: [-2, 0, 0], 0.3: [42, 0, 0], 0.4: [45, 0, 0], 0.5: [-5, 0, 0],
                                        0.62: [-1, 0, 0], at: [0, 0, 0]})},
            "neck": {"rotation": eased({0: [0, 0, 0], 0.08: [4, 0, 0], 0.3: [12, 0, 0], 0.4: [10, 0, 0], 0.5: [-10, 0, 0],
                                        0.62: [-4, 0, 0], 0.8: [2, 0, 0], at: [0, 0, 0]})},
            "head": {"rotation": eased({0: [0, 0, 0], 0.3: [22, 0, 0], 0.42: [20, 0, 0], 0.52: [-6, 0, 0], 0.7: [2, 0, 0], at: [0, 0, 0]})},
            "jaw": {"rotation": eased({0: [0, 0, 0], 0.12: [10, 0, 0], 0.3: [30, 0, 0], 0.44: [32, 0, 0], 0.52: [14, 0, 0],
                                       0.7: [4, 0, 0], at: [0, 0, 0]})},
            "tail": {"rotation": eased({0: [0, 0, 0], 0.3: [-12, 0, 0], 0.5: [8, 0, 0], 0.7: [-3, 0, 0], at: [0, 0, 0]})}}
    for side, s in (("left", 1), ("right", -1)):
        rear[f"leg_front_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.08: [0, 0, 0], 0.3: [-20, 0, s * -10], 0.42: [-58, 0, s * -16],
                                                        0.5: [14, 0, 0]})}
        rear[f"leg_front_{side}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.08: [0, 0, 0], 0.3: [35, 0, 0], 0.42: [24, 0, 0], 0.5: [20, 0, 0]})}
        rear[f"paw_front_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.08: [0, 0, 0], 0.3: [30, 0, 0], 0.42: [-22, 0, 0], 0.5: [0, 0, 0]})}
    fore = ("leg_front_left", "leg_front_right")
    _plant(rear, legs=("leg_back_left", "leg_back_right"))
    _plant(rear, legs=fore, times=[t for t in key_times(rear) if t <= 0.08 or t >= 0.5])
    lift_clear(_rig(), rear, [LEGS[k][1] for k in fore], at, step=1 / 60)

    # ---- charge (0.7 s; triggered at the impact of the gallop, POLAR_BEAR_CHARGE roars with it):
    # the forepaws fly up (0.05 s) and slam into the target with the head at 0.13 s, the body
    # rebounds and settles; hind paws stay planted
    ch = 0.7
    charge = {"body": {"rotation": eased({0: [0, 0, 0], 0.05: [-7, 0, 0], 0.13: [5, 0, 0], 0.26: [-1.5, 0, 0], 0.42: [1.5, 0, 0], ch: [0, 0, 0]}),
                       "position": eased({0: [0, 0, 0], 0.05: [0, -0.3, -0.8], 0.13: [0, -0.45, -2.0], 0.26: [0, -0.3, 0.3], 0.42: [0, -0.2, 0], ch: [0, 0, 0]})},
              "hips": {"rotation": eased({0: [0, 0, 0], 0.05: [5, 0, 0], 0.13: [-6, 0, 0], 0.26: [3, 0, 0], ch: [0, 0, 0]})},
              "neck": {"rotation": eased({0: [0, 0, 0], 0.05: [-8, 0, 0], 0.13: [6, 0, 0], 0.26: [-10, 0, 0], 0.42: [-2, 0, 0], ch: [0, 0, 0]})},
              "head": {"rotation": eased({0: [0, 0, 0], 0.13: [3, 0, 0], 0.28: [-8, 0, 0], 0.46: [0, 0, 0], ch: [0, 0, 0]})},
              "jaw": {"rotation": eased({0: [0, 0, 0], 0.05: [20, 0, 0], 0.13: [30, 0, 0], 0.32: [26, 0, 0], 0.52: [6, 0, 0], ch: [0, 0, 0]})},
              "tail": {"rotation": eased({0: [0, 0, 0], 0.05: [-8, 0, 0], 0.17: [10, 0, 0], 0.32: [-4, 0, 0], ch: [0, 0, 0]})}}
    for side, s in (("left", 1), ("right", -1)):
        charge[f"leg_front_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.05: [-52, 0, s * -6], 0.13: [8, 0, 0]})}
        charge[f"leg_front_{side}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.05: [40, 0, 0], 0.13: [25, 0, 0]})}
        charge[f"paw_front_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.05: [-14, 0, 0], 0.13: [0, 0, 0]})}
    _plant(charge, legs=("leg_back_left", "leg_back_right"))
    _plant(charge, legs=fore, times=[t for t in key_times(charge) if t >= 0.13 or t == 0])
    lift_clear(_rig(), charge, [LEGS[k][1] for k in fore], ch, step=1 / 60)

    # ---- hurt (0.4 s): recoils from the blow, head jerks up and away, jaw opens with the hurt growl
    hurt = {"body": {"rotation": eased({0: [0, 0, 0], 0.07: [-3, 4, 1], 0.2: [1.5, -2, -0.5], 0.4: [0, 0, 0]}),
                     "position": eased({0: [0, 0, 0], 0.07: [0, -0.6, 0.6], 0.2: [0, -0.4, -0.2], 0.4: [0, 0, 0]})},
            "neck": {"rotation": eased({0: [0, 0, 0], 0.07: [-12, -8, 0], 0.2: [4, 4, 0], 0.4: [0, 0, 0]})},
            "head": {"rotation": eased({0: [0, 0, 0], 0.09: [-6, 0, -5], 0.22: [2, 0, 2], 0.4: [0, 0, 0]})},
            "jaw": {"rotation": eased({0: [0, 0, 0], 0.07: [22, 0, 0], 0.24: [6, 0, 0], 0.4: [0, 0, 0]})},
            "ear_left": {"rotation": eased({0: [0, 0, 0], 0.07: [0, 0, 20], 0.3: [0, 0, 0], 0.4: [0, 0, 0]})},
            "ear_right": {"rotation": eased({0: [0, 0, 0], 0.07: [0, 0, -20], 0.3: [0, 0, 0], 0.4: [0, 0, 0]})}}
    _plant(hurt)

    # ---- death (1.0 s, removed at 20 ticks; hold): staggers, the forelegs give way, rolls onto its
    # side, hits the ground at 0.65 s, a small bounce, lies still with the head down
    d = {0: 0, 0.2: -5, 0.42: 40, 0.65: 92, 0.76: 86, 0.88: 90, 1.0: 90}
    death = {"root": {"rotation": eased({t: [0, 0, r] for t, r in d.items()}, 1),
                      "position": kf({0: [0, 0, 0], 1.0: [0, 0, 0]})},   # fitted to the ground by lift_root
             "body": {"rotation": eased({0: [0, 0, 0], 0.2: [8, 0, 0], 0.65: [2, 0, 0], 1.0: [2, 0, 0]})},
             "neck": {"rotation": eased({0: [0, 0, 0], 0.15: [-14, 0, 0], 0.45: [6, 0, 0], 0.7: [22, 0, 0], 0.8: [16, 0, 0], 1.0: [20, 0, 0]})},
             "head": {"rotation": eased({0: [0, 0, 0], 0.15: [-8, 0, 0], 0.7: [10, 0, 0], 1.0: [8, 0, 0]})},
             "jaw": {"rotation": eased({0: [0, 0, 0], 0.15: [24, 0, 0], 0.6: [10, 0, 0], 1.0: [8, 0, 0]})}}
    for side, s in (("left", 1), ("right", -1)):
        death[f"leg_front_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.2: [10, 0, 0], 0.5: [-10, 0, s * 4], 1.0: [-18, 0, s * 6]})}
        death[f"leg_front_{side}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.2: [30, 0, 0], 0.6: [14, 0, 0], 1.0: [18, 0, 0]})}
        death[f"leg_back_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.2: [-4, 0, 0], 0.5: [10, 0, s * 3], 1.0: [16, 0, s * 5]})}
        death[f"leg_back_{side}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.5: [-10, 0, 0], 1.0: [-14, 0, 0]})}
    lift_root(_rig(), death, 1.0)
    death = {**clip(1.0, death), "loop": "hold_on_last_frame"}

    return close_ends({"idle": clip(ip, idle, loop=True), "walk": clip(wp, walk, loop=True), "run": clip(rp, run, loop=True),
            "attack": clip(at, rear), "charge": clip(ch, charge), "hurt": clip(0.4, hurt), "death": death})


SPEC = {
    "name": "Living Polar Bear", "name_de": "Lebendiger Eisbär", "faction": "Living",
    "summary": "Vanilla-Eisbär im echten Körperbau: langer Hals, hohe Hüfte, Schneeschuh-Pfoten. Stürmt im Galopp heran (Sprintangriff) und richtet sich zum Prankenhieb auf.",
    "abilities": ["Sprintangriff: Galopp, Aufprall mit 1,5-fachem Schaden und Rückstoss", "Aufrichten und Prankenhieb",
                  "Ruhiges Fell mit einzelnen Zotteln"],
    "sounds": ["polar_bear/ambient", "polar_bear/hurt", "polar_bear/death"], "triggers": ["charge"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2.5),
    "density": D,  # 2 texels per model pixel: room for fur locks, eye rim and nose shape
    "min_contrast": (55, "white fur: vanilla polarbear.png itself measures p5-p95 = 32.9"),
    "materials": [("*", surface_material(_paint))],
    # contact shadows from the cubes themselves: neck root, under the head, leg roots, between the legs
    "post_geo": pad_rects, "details": soft_shadow,
    # tools/blockbench/form_check.py: the old crate build fails these (counter-test 2026-12-14)
    "form_check": {"trunk": ["body", "hips"], "neck": "neck", "paws": "paw_",
                   "joints": {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"paw_{k}_{s}")
                              for k in ("front", "back") for s in ("left", "right")},
                   "masses": {"leg_front_left": "body", "leg_front_right": "body",
                              "leg_back_left": "hips", "leg_back_right": "hips"}},
}
