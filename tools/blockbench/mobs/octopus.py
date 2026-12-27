"""Octopus (V3 rework), after the common octopus (Octopus vulgaris).

Build (faces -Z, left = +X, ground y = 0): a round head with two eye domes that grow out of it (golden
eye with a bar pupil, painted flat), behind it the soft bulbous mantle that lies back over the body, six
papillae that rise when it camouflages. Eight muscular arms with rounded corners radiate from under the
head, joined at the base by a scalloped web; each arm has five segments that taper to a thin tip which
curls up at rest. A siphon on the right flank. Round forms from mobs/_form.py.
Skin (2 texels per model pixel): warm rust red, a few soft darker patches with pale dots, a paler flank,
cream underside with two staggered rows of round suckers under each arm; the light of the round body is
baked in. Camouflage: a near-white "_camo" texture variant with
the same UV layout that the renderer tints towards the colour of the ground (see OctopusEntity)
while the papillae rise and the body flattens.
Motion: every arm moves as a wave that runs from the base to the tip (each segment lags the one
before it). Crawl: metachronal arm wave, front arms reach and pull, rear arms push. Swim: mantle
first, jet pulses, arms trailing. Grab with the front arm pair, squeeze, ink with a mantle
contraction. The held item anchors on "body" (OctopusEntity.umrHeldItemAnchor).
Hitbox 1.50 x 1.40.
"""
from __future__ import annotations

import math

from mobs._form import blob, egg, finish, light, loft
from surface import cell_spots, hash01, hexc, surface_material
from umr_mob import Bone, box, clip, cycle, hurt_flinch, mirror, wave

ARMS = 8
# suffix, width, height, length (model px); the arm starts 2 px from the centre under the head
SEGMENTS = (("", 3.5, 3, 5), ("_mid", 3, 2.5, 4), ("_end", 2.5, 2, 4), ("_tip", 2, 1.5, 3), ("_curl", 1, 1, 2))
SUFFIXES = tuple(s for s, *_ in SEGMENTS)
ARM_START = 2.0
REST_CURL = {"": 0, "_mid": 0, "_end": -4, "_tip": -16, "_curl": -42}  # tips curl up off the ground
REST_SWAY = (7, -9, 6, -7, 8, -6, 9, -8)  # each arm bends a little to one side, never in step
SWAY_SHARE = {"": 0, "_mid": 0.5, "_end": 1.0, "_tip": 1.6, "_curl": 2.6}
MANTLE = dict(cy=9.0, cz=6.5, rx=6.0, ry=4.8, rz=5.6, p=2.3)
PAPILLAE = ((-2, 3.5), (2, 3.5), (0, 5), (-2, 6.5), (2, 6.5), (0, 7.5))  # (x, z) on the mantle crown
EYE = (4.0, 7.5, -1.8)                # centre of the left eye dome

NORMAL = dict(dark="#7c2c20", base="#a8452d", light="#c05c3a", dot="#eba878", side="#cd7a55", belly="#f3d0b2",
              sucker="#fff1e0", groove="#d99a78", web="#b9563a", web_edge="#7c2c20", beak="#2a120c")
CAMO = dict(dark="#b6b6b0", base="#d0d0ca", light="#deded8", dot="#f8f8f2", side="#e2e2dc", belly="#eeeee8",
            sucker="#fafaf6", groove="#d8d8d2", web="#d4d4ce", web_edge="#b4b4ae",
            beak="#8c8c86")  # near white: the renderer multiplies in the ground colour
IRIS, PUPIL, GLINT = "#f0bf4a", "#160c08", "#fffaea"


def arm_yaw(i: int) -> float:
    return 22.5 + i * 45


def front_factor(i: int) -> float:
    """+1 for the arms pointing forward (-Z), -1 for the rear arms (arms 0 and 7 lead)."""
    return math.cos(math.radians(arm_yaw(i)))


def _rod(w: float, h: float, z0: float, z1: float) -> list:
    """Piece of an arm that lies on the ground: flat below, rounded above."""
    if w < 2:
        return [box(-w / 2, 0, z0, w, h, z1 - z0)]
    return [box(-w / 2, 0, z0, w, h - 0.5, z1 - z0), box(-w / 2 + 0.5, h - 1, z0, w - 1, 1, z1 - z0)]


def bones() -> list[Bone]:
    mantle = egg(**MANTLE)
    b = [Bone("root", None, (0, 0, 0)),
         Bone("body", "root", (0, 4, 0), cubes=loft(egg(4.5, -0.5, 5.2, 3.6, 4.6, 2.5), 1, 8, -5, 4)),
         Bone("web", "body", (0, 1, 0), cubes=[box(-7.5, 1.25, -7.5, 15, 0, 15)]),
         # one soft mantle sac that lies back over the body
         Bone("mantle", "body", (0, 6, 2), rotation=(-7, 0, 0), cubes=loft(mantle, 4, 14, 1, 12.5)),
         Bone("siphon", "body", (-4, 4, 1), rotation=(0, 0, 18), cubes=[box(-6, 3, 0, 1.5, 2, 2.5)])]
    for k, (px, pz) in enumerate(PAPILLAE):
        # half sunk at rest (a low wart); camouflage raises them to 2.5 px horns
        top = next(y / 2 for y in range(28, 10, -1) if mantle(y / 2 - 0.25, pz) >= abs(px) + 0.5)
        b.append(Bone(f"papilla_{k}", "mantle", (px, top - 0.5, pz), cubes=[box(px - 0.5, top - 0.5, pz - 0.5, 1, 1, 1)]))
    x, y, z = EYE
    left = [Bone("eye_left", "body", EYE, cubes=blob(x, y, z, 2.0, 2.0, 2.2, 3.0)),
            Bone("eye_horn_left", "eye_left", (x, y + 1.5, z), cubes=[box(x - 0.5, y + 1.25, z, 1, 1, 1)])]
    for i in range(ARMS):
        z, parent = -ARM_START, "body"
        for k, (suffix, w, h, length) in enumerate(SEGMENTS):
            name = f"arm_{i}{suffix}"
            yaw = arm_yaw(i) if not suffix else REST_SWAY[i] * SWAY_SHARE[suffix]
            curl = REST_CURL[suffix] - (5 if not suffix and i in (0, 7) else 0)  # front pair a little raised
            tip_w, tip_h = SEGMENTS[min(k + 1, 4)][1:3]
            mid = z - length // 2 if k < 4 else z - 1
            b.append(Bone(name, parent, (0, h / 2, z), rotation=(curl, yaw, 0), cubes=[
                *_rod(w, h, mid, z + 0.5), *_rod((w + tip_w) / 2 if k < 3 else tip_w, tip_h, z - length, mid)]))
            parent, z = name, z - length
    return b + left + mirror(left)


# ---------------------------------------------------------------- texture
def _patch(p, cell: float, salt: int) -> str | None:
    """Soft round darker patches a few pixels across, some with a pale dot in the middle."""
    d, cid = cell_spots(p, cell, 0.3, salt)
    r = 0.24 + 0.14 * ((cid & 255) / 255)
    if cid % 3 == 0 or d > r:
        return None
    return "dot" if cid % 3 == 1 and d < 0.11 else "dark"


def _skin(p, n, low: float, high: float):
    v = (p[1] - low) / (high - low) + 0.05 * math.sin(p[2] * 1.1 + p[0] * 0.7)
    if v < 0.16:
        return "belly"
    if v < 0.36:
        return "side"
    return _patch(p, 4.2, 21) or ("light" if v > 0.82 else "base")


def _arm(bone: str, p, n):
    i = int(bone.split("_")[1])
    k = max(range(5), key=lambda j: bone.endswith(SUFFIXES[j]) * (len(SUFFIXES[j]) + 1))
    w, h = SEGMENTS[k][1:3]
    x, y, t = p[0], p[1], -p[2]  # t: distance from the centre along the arm
    if n[1] < 0:  # underside: cream, two staggered rows of round suckers
        row = 1 if x > 0 else -1
        off = w * 0.24 if w > 1.5 else 0
        a = (t + (0.75 if row > 0 and off else 0)) % 1.5 - 0.75
        return "sucker" if math.hypot(a, x - row * off) < (0.55 if w > 2 else 0.4) else "groove"
    if y < h * 0.4:
        return "side"
    if t > 14:
        return "light"
    return _patch((x + 13 * i, y, t), 3.4, 41) or ("light" if y > h - 0.6 else "base")


def _eye(p, n):
    x, y, z = p
    ax, dy = abs(x), y - EYE[1]
    # one band of gold wraps round the outer front corner of the dome, the pupil is a bar in it
    if -1.0 < dy < 1.0 and (n[2] < 0 or n[0] * x > 0) and z < -0.6 and ax > 2.6 and (ax > 3.5 or z < -2.4):
        if (dy > 0.5 or dy < -0.5) and (z > -1.1 or ax < 3.1):
            return "dark"
        if -0.5 < dy < 0.5:
            return GLINT if 0 < dy and n[2] < 0 and 4.0 < ax < 4.5 else PUPIL if z < -2.1 and 3.5 < ax else IRIS
        return IRIS
    return "light" if dy > 0.9 else "base"


def _web(p):
    x, _, z = p
    r, edge = math.hypot(x, z), 5.8 + 1.3 * math.cos(math.atan2(x, z) * 8 + math.pi)  # furthest along the arms
    return None if r > edge else "web_edge" if r > edge - 0.75 else "web"


def _paint(bone: str, p, n):
    if bone.startswith("arm_"):
        return _arm(bone, p, n)
    if bone.startswith("eye_horn"):
        return "side"
    if bone.startswith("eye_"):
        return _eye(p, n)
    if bone.startswith("papilla"):
        return "dot" if n[1] > 0 else "light"
    if bone == "web":
        return _web(p)
    if bone == "siphon":
        return "dark" if n[0] < 0 or n[2] < 0 else "side"
    if bone == "mantle":
        return _skin(p, n, 4.2, 13.8)
    if n[1] < 0 and math.hypot(p[0], p[2]) < 1.2:
        return "beak"
    return _skin(p, n, 0.9, 8.1)


def painter(c: dict):
    def paint(bone, p, n):
        tone = _paint(bone, p, n)
        return None if tone is None else hexc(tone if tone.startswith("#") else c[tone])

    return surface_material(paint)


# ---------------------------------------------------------------- animation
def _travel(out: dict, i: int, period: float, steps: int, fn, lag: float = 0.09):
    """Give every segment of arm i a rotation from fn(phase, k) where segment k lags k * lag behind
    the one before it: a wave that runs from the arm base to the tip."""
    for k, suffix in enumerate(SUFFIXES):
        out.setdefault(f"arm_{i}{suffix}", {})["rotation"] = cycle(period, steps, lambda ph, k=k: fn(ph - k * lag, k))


def clips() -> dict:
    idle = {"mantle": {"scale": cycle(3.0, 12, lambda ph: [1 + 0.05 * wave(ph), 1 + 0.06 * wave(ph), 1 + 0.03 * wave(ph)])},
            "siphon": {"rotation": cycle(3.0, 12, lambda ph: [0, 0, 6 * wave(ph, 0.4)])}}
    amp_x = (1.5, 3, 5, 8, 12)
    amp_y = (2, 3, 4, 6, 8)
    for i in range(ARMS):
        o = i / ARMS + 0.07 * hash01(i, 2)
        _travel(idle, i, 6.0, 24, lambda ph, k, o=o: [amp_x[k] * wave(ph, o), amp_y[k] * wave(ph, o + 0.25), 0], lag=0.07)

    # Crawl like the real animal (Huffard 2006, Levy et al. 2015): the arms lie on the ground and
    # stick with their suckers; the body glides forward at an even speed, low, without bobbing.
    # A planted arm keeps its tip still, so relative to the body the tip slides backwards: front
    # arms shorten (pull), rear arms lengthen (push), side arms sweep back. Then the arm lifts,
    # a curl wave runs out to its tip and it reaches out again. Neighbours alternate.
    period, duty = 2.2, 0.68

    def stance(ph: float):
        """Returns (s, lift): s runs -1 -> +1 while planted (even speed) and back while lifted."""
        ph %= 1.0
        if ph < duty:
            return -1 + 2 * ph / duty, 0.0
        u = (ph - duty) / (1 - duty)
        return 1 - 2 * (u * u * (3 - 2 * u)), math.sin(math.pi * u)

    walk = {"body": {"position": cycle(period, 24, lambda ph: [0.15 * wave(ph), 0.4 + 0.06 * wave(2 * ph), 0]),
                     "rotation": cycle(period, 24, lambda ph: [-1.5, 2.5 * wave(ph, 0.1), 1.2 * wave(ph, 0.35)])},
            "mantle": {"rotation": cycle(period, 24, lambda ph: [-4 + 2 * wave(2 * ph, 0.2), -4 * wave(ph, 0.3), 0]),
                       "scale": cycle(period, 24, lambda ph: [1, 1 + 0.03 * wave(ph, 0.5), 1 - 0.02 * wave(ph, 0.5)])},
            "web": {"scale": cycle(period, 24, lambda ph: [1 + 0.03 * wave(2 * ph), 1, 1 + 0.03 * wave(2 * ph)])}}
    lift_x = (-10, -6, -10, -18, -26)   # how far each segment rises while the arm reaches (wave base -> tip)
    plant_x = (1, 1, 2, 12, 34)         # planted: the arm presses flat, the curled tip unrolls on the ground
    for i in range(ARMS):
        f, yaw = front_factor(i), math.radians(arm_yaw(i))
        o = 0.5 * (i % 2) + 0.06 * hash01(i, 7, 3)  # alternate neighbours, a little irregular
        sweep = 11 * math.sin(yaw)  # side arms sweep backwards while planted

        def seg(ph, k, o=o, sw=sweep):
            s, lift = stance(ph + o)
            return [plant_x[k] * (1 - lift) + lift_x[k] * lift, (sw * s if k == 0 else 3 * lift * (1 if sw > 0 else -1)), 0]

        _travel(walk, i, period, 24, seg, lag=0.06)
        walk[f"arm_{i}"]["scale"] = cycle(period, 24, lambda ph, o=o, f=f: [1, 1, 1 - f * 0.16 * stance(ph + o)[0]])

    # Swim: jet propulsion, mantle first. The mantle slowly fills (arms and web open a little), then
    # contracts hard: the jet pushes it forward and the arms snap together; a wave runs down the
    # trailing arms.
    sp = 1.5
    fill = 0.62

    def pulse(ph: float) -> float:
        ph %= 1.0
        if ph < fill:
            u = ph / fill
            return u * u * (3 - 2 * u)
        u = (ph - fill) / (1 - fill)
        return (1 - u) ** 3

    def jet(ph: float) -> float:
        u = (ph % 1.0 - fill) % 1.0
        return math.exp(-5 * u)

    # No 180 degree turn on root (polish 30.11.2026): the walk <-> swim blend (3 ticks) used to spin
    # the whole animal. It now swims head first and streamlined: the mantle lies flat and streams
    # back over the trailing arms, the jet surges it forward (-Z), the head leads a little raised.
    swim = {"body": {"position": cycle(sp, 24, lambda ph: [0, 4.0, -0.8 * jet(ph)]),
                     "rotation": cycle(sp, 24, lambda ph: [-(4 - 3 * pulse(ph)), 0, 0])},
            "mantle": {"rotation": cycle(sp, 24, lambda ph: [7, 0, 0]),  # the sac streams straight out behind
                       "scale": cycle(sp, 24, lambda ph: [0.86 + 0.24 * pulse(ph), 0.88 + 0.22 * pulse(ph), 1.0 + 0.06 * pulse(ph)])},
            "siphon": {"rotation": cycle(sp, 24, lambda ph: [0, 0, 32 - 22 * pulse(ph)])},
            "web": {"scale": cycle(sp, 24, lambda ph: [0.5 + 0.15 * pulse(ph), 1, 0.5 + 0.15 * pulse(ph)])}}  # folded with the arms
    trail = (0, 4, 8, 18, 36)  # trailing arms lie straight: the rest curl is undone
    swave = (0, 5, 7, 9, 12)
    for i in range(ARMS):
        rest = arm_yaw(i) % 360           # 0..360, 180 = straight back (+Z)
        cone = 7 if i % 2 else -7  # alternate arms above and below: a trailing cone, not a flat fan
        o = i / ARMS

        def sseg(ph, k, rest=rest, cone=cone, o=o):
            if k == 0:
                # the arms sweep round to trail behind the body: yaw = 180 + (rest - 180) * spread
                spread = 0.14 + 0.16 * pulse(ph)
                return [cone * (0.6 + pulse(ph)), (180 - rest) * (1 - spread), 0]
            return [trail[k] + swave[k] * (0.4 + pulse(ph)) * wave(ph, o), -REST_SWAY[i] * SWAY_SHARE[SUFFIXES[k]] * 0.7, 0]

        _travel(swim, i, sp, 24, sseg, lag=0.1)
        swim[f"arm_{i}"]["scale"] = cycle(sp, 24, lambda ph: [1, 1, 1.08 - 0.06 * pulse(ph)])

    # Camouflage: flatten onto the ground, spread and unroll the arms, raise papillae and eye horns.
    camo = {"body": {"scale": cycle(4.0, 8, lambda ph: [1.08, 0.82, 1.08]),
                     "position": cycle(4.0, 8, lambda ph: [0, -0.6, 0])},
            "mantle": {"rotation": cycle(4.0, 8, lambda ph: [2, 0, 0]),
                       "scale": cycle(4.0, 8, lambda ph: [1.05, 0.85 + 0.02 * wave(ph), 1])}}
    for k in range(len(PAPILLAE)):
        camo[f"papilla_{k}"] = {"scale": cycle(4.0, 8, lambda ph, k=k: [1.2, 2.6 + 0.3 * wave(ph, k / 6), 1.2])}
    for side in ("left", "right"):
        camo[f"eye_horn_{side}"] = {"scale": cycle(4.0, 8, lambda ph: [1.3, 2.4, 1.3])}
    flat = (3, 3, 5, 14, 30)
    for i in range(ARMS):
        _travel(camo, i, 4.0, 8, lambda ph, k, o=i / ARMS: [flat[k] + (3 * wave(ph, o) if k == 4 else 0), 0, 0])

    # ---- actions, timed to OctopusEntity: "grab" starts a 22 tick (1.1 s) warm-up, then the pull
    # fires "squeeze"; a bite fires "attack" (bite + ink squirt in one, the ink sound bursts at once);
    # "ink" bursts with its sound at the trigger; death lasts the vanilla 20 ticks.
    from mobs._marine_motion import damped, env, track, venv

    front = sorted(range(ARMS), key=lambda i: -front_factor(i))
    strong, support = front[:2], front[2:4]

    def arm_track(out, length, fn):
        for i in range(ARMS):
            for k, suffix in enumerate(SUFFIXES):
                v = fn(i, k)
                if v is not None:
                    out.setdefault(f"arm_{i}{suffix}", {})["rotation"] = track(length, v)

    # Grab (1.4 s): rear up and coil the front pair (anticipation) -> shoot it out flat towards the
    # prey (0.36 s) -> hold the reach while the tips quest -> the pull at 1.1 s plays "squeeze";
    # without a pull the arms draw back in.
    GL = 1.4
    COIL = (-30, -20, -25, -30, -20)
    REACH = (-14, 2, 4, 16, 40)

    def grab_arm(i, k):
        if i not in strong and i not in support:
            return None
        f = 1.0 if i in strong else 0.6
        d = 0.02 * k + (0 if i in strong else 0.05)
        coil = [COIL[k] * f, 0, 0]
        reach = [REACH[k] * (f if k == 0 else 1), 0, 0]
        base = venv([(0, [0, 0, 0]), (0.22 + d, coil), (0.38 + d, reach, "out"), (1.15, reach), (GL, [0, 0, 0])])
        quest = env([(0, 0), (0.45, 0), (0.6, 1), (1.1, 1), (1.25, 0), (GL, 0)])
        return lambda t: [base(t)[0] + quest(t) * (0, 0, 3, 6, 9)[k] * math.sin(2 * math.pi * (2.5 * t - 0.15 * k)),
                          quest(t) * (0, 1, 2, 3, 4)[k] * math.sin(2 * math.pi * (1.5 * t - 0.2 * k + i * 0.3)), 0]

    grab: dict = {}
    arm_track(grab, GL, grab_arm)
    grab["body"] = {"rotation": track(GL, venv([(0, [0, 0, 0]), (0.22, [-8, 0, 0]), (0.36, [4, 0, 0], "snap"), (1.15, [2, 0, 0]), (GL, [0, 0, 0])])),
                    "position": track(GL, venv([(0, [0, 0, 0]), (0.22, [0, 0.4, 1]), (0.36, [0, 0, -1.5], "snap"), (1.15, [0, 0, -1.2]), (GL, [0, 0, 0])]))}
    grab["mantle"] = {"scale": track(GL, venv([(0, [1, 1, 1]), (0.22, [1.06, 1.06, 1.04]), (0.36, [0.96, 0.97, 0.98], "snap"), (1.15, [1, 1, 1]), (GL, [1, 1, 1])])),
                      "rotation": track(GL, venv([(0, [0, 0, 0]), (0.25, [-6, 0, 0]), (0.42, [5, 0, 0], "snap"), (0.8, [0, 0, 0]), (GL, [0, 0, 0])]))}

    # Squeeze (1.2 s, the pull): the front arms slam round the prey from base to tip, the others curl
    # up around the body, the mantle pumps twice while it squeezes, then it lets go.
    SL = 1.2
    WRAP = (20, 30, 38, 46, 52)
    CURL = (0, -30, -45, -45, -35)

    def squeeze_arm(i, k):
        d = 0.03 * k
        if i in strong or i in support:
            w = [WRAP[k] * (1 if i in strong else 0.8), 0, 0]
            return venv([(0, [0, 0, 0]), (0.1 + d, w, "snap"), (0.9, [w[0] + 4, 0, 0]), (SL, [0, 0, 0])])
        c = [CURL[k], 0, 0]
        return venv([(0, [0, 0, 0]), (0.2 + d, c), (0.9, [c[0] - 5, 0, 0]), (SL, [0, 0, 0])])

    squeeze: dict = {}
    arm_track(squeeze, SL, squeeze_arm)
    squeeze["mantle"] = {"scale": track(SL, venv([(0, [1, 1, 1]), (0.12, [0.9, 1.1, 0.9], "snap"), (0.42, [0.95, 1.05, 0.95]),
                                                  (0.65, [0.9, 1.1, 0.9]), (0.9, [0.93, 1.07, 0.93]), (SL, [1, 1, 1])]))}
    squeeze["body"] = {"position": track(SL, venv([(0, [0, 0, 0]), (0.12, [0, 0, -1], "snap"), (0.6, [0, 0, -1.5]), (SL, [0, 0, 0])])),
                       "rotation": track(SL, venv([(0, [0, 0, 0]), (0.12, [5, 0, 0], "snap"), (0.9, [3, 0, 0]), (SL, [0, 0, 0])]))}

    # Attack (0.9 s, bite + ink): lunge and slam the front arms down on the prey, the mantle jets
    # the ink at 0.16 s, the body recoils back and the arms flick, then it settles.
    AL = 0.9

    def attack_arm(i, k):
        d = 0.015 * k
        flick = [(-10, -4, -6, -8, -12)[k], 0, 0]
        if i in strong or i in support:
            slam = [(14, 26, 34, 40, 46)[k] * (1 if i in strong else 0.75), 0, 0]
            return venv([(0, [0, 0, 0]), (0.09 + d, slam, "out"), (0.18 + d, slam), (0.34 + d, flick), (0.6, [flick[0] * 0.3, 0, 0]), (AL, [0, 0, 0])])
        return venv([(0, [0, 0, 0]), (0.12 + d, [4, 0, 0]), (0.3 + d, flick, "snap"), (0.6, [flick[0] * 0.3, 0, 0]), (AL, [0, 0, 0])])

    attack: dict = {}
    arm_track(attack, AL, attack_arm)
    attack["body"] = {"position": track(AL, venv([(0, [0, 0, 0]), (0.08, [0, -0.3, -2.5], "snap"), (0.18, [0, 0, -2]), (0.32, [0, 0.4, 1.5], "out"),
                                                  (0.6, [0, 0.1, 0.4]), (AL, [0, 0, 0])])),
                      "rotation": track(AL, venv([(0, [0, 0, 0]), (0.08, [8, 0, 0], "snap"), (0.3, [-4, 0, 0]), (0.6, [1, 0, 0]), (AL, [0, 0, 0])]))}
    attack["mantle"] = {"scale": track(AL, venv([(0, [1, 1, 1]), (0.08, [1.08, 1.08, 1.05]), (0.16, [0.82, 0.85, 0.9], "snap"),
                                                 (0.45, [1.02, 1.02, 1.01]), (AL, [1, 1, 1])])),
                        "rotation": track(AL, venv([(0, [0, 0, 0]), (0.1, [8, 0, 0]), (0.3, [-5, 0, 0]), (0.6, [1, 0, 0]), (AL, [0, 0, 0])]))}
    attack["siphon"] = {"rotation": track(AL, venv([(0, [0, 0, 0]), (0.12, [0, 0, 35], "snap"), (0.45, [0, 0, 28]), (AL, [0, 0, 0])]))}

    # Ink (0.7 s): the sound bursts at the trigger, so the mantle fills for one tick and jets at
    # 0.12 s; the arms flick up then whip down, the snap travelling to the tips.
    IL = 0.7

    def ink_arm(i, k):
        d = 0.02 * k
        up = [(-14, -6, -8, -12, -16)[k], 0, 0]
        down = [(18, 6, 8, 12, 18)[k], 0, 0]
        return lambda t, i=i, k=k: [venv([(0, [0, 0, 0]), (0.07 + d, up, "out"), (0.2 + d, down, "snap"), (IL, [0, 0, 0])])(t)[0]
                                    + (2 + 2 * k) * damped(t - 0.2 - d, 2.2, 6.0) * fade(t), 0, 0]

    fade = env([(0, 1), (0.5, 1), (IL, 0)])
    ink: dict = {}
    arm_track(ink, IL, ink_arm)
    ink["mantle"] = {"scale": track(IL, venv([(0, [1, 1, 1]), (0.05, [1.12, 1.1, 1.08]), (0.12, [0.82, 0.85, 0.9], "snap"),
                                              (0.45, [0.98, 0.98, 0.99]), (IL, [1, 1, 1])])),
                     "rotation": track(IL, venv([(0, [0, 0, 0]), (0.05, [8, 0, 0]), (0.14, [-4, 0, 0], "snap"), (0.45, [1, 0, 0]), (IL, [0, 0, 0])]))}
    ink["siphon"] = {"rotation": track(IL, venv([(0, [0, 0, 0]), (0.06, [0, 0, 35], "snap"), (0.4, [0, 0, 30]), (IL, [0, 0, 0])]))}
    ink["body"] = {"position": track(IL, venv([(0, [0, 0, 0]), (0.14, [0, 0.6, 0.5], "snap"), (0.45, [0, 0.2, 0.2]), (IL, [0, 0, 0])]))}

    hurt = hurt_flinch("body", 10)
    for i in range(ARMS):
        for k, suffix in enumerate(SUFFIXES[1:], 1):
            hurt["bones"][f"arm_{i}{suffix}"] = {"rotation": track(0.3, venv([(0, [0, 0, 0]), (0.06 + 0.02 * k, [-6 * k, 0, 0], "snap"),
                                                                              (0.18 + 0.02 * k, [1.5 * k, 0, 0]), (0.3, [0, 0, 0])]))}

    # Death (1.0 s = 20 ticks): a last spasm curls every arm, then it collapses: the body flattens,
    # the mantle sags back and the arms fall flat from base to tip, the curled tips unrolling.
    DL = 1.0
    death = {"body": {"scale": track(DL, venv([(0, [1, 1, 1]), (0.1, [0.95, 1.08, 0.95], "snap"), (0.6, [1.12, 0.75, 1.12]), (DL, [1.2, 0.6, 1.2])])),
                      "position": track(DL, venv([(0, [0, 0, 0]), (0.1, [0, 0.3, 0], "snap"), (DL, [0, -0.5, 0])]))},
             "mantle": {"rotation": track(DL, venv([(0, [0, 0, 0]), (0.1, [6, 0, 0], "snap"), (0.85, [-25, 0, 0]), (DL, [-25, 0, 0])])),
                        "scale": track(DL, venv([(0, [1, 1, 1]), (0.1, [0.92, 0.95, 0.95], "snap"), (DL, [1.1, 0.75, 1.05])]))}}
    limp = (6, 2, 4, 16, 42)  # every arm falls flat, the curled tips unroll
    for i in range(ARMS):
        for k, suffix in enumerate(SUFFIXES):
            death[f"arm_{i}{suffix}"] = {"rotation": track(DL, venv([(0, [0, 0, 0]), (0.1 + 0.02 * k, [-8 - 4 * k, 0, 0], "snap"),
                                                                     (0.55 + 0.06 * k, [limp[k] * 0.8, 0, 0]), (DL, [limp[k], 0, 0])]))}
    return {"idle": clip(6.0, idle, loop=True), "walk": clip(period, walk, loop=True), "swim": clip(sp, swim, loop=True),
            "camo": clip(4.0, camo, loop=True), "attack": clip(AL, attack), "grab": clip(GL, grab),
            "squeeze": clip(SL, squeeze), "ink": clip(IL, ink), "hurt": hurt,
            "death": clip(DL, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Octopus", "name_de": "Oktopus", "faction": "Living",
    "summary": "Gemeiner Krake im Minecraft-Stil: kriecht mit einer Wellenbewegung über die Arme, schwimmt mit Schirmstössen und tarnt sich wie in echt, die Haut nimmt die Farbe des Untergrunds an und Hautwarzen richten sich auf.",
    "abilities": ["Echte Tarnung: Farbe des Untergrunds, aufgerichtete Papillen, flach angelegt", "Tentakelgriff mit Würgen",
                  "Tintenwolke", "Hinterhalt aus der Tarnung"],
    "sounds": ["octopus/ambient", "octopus/grab", "octopus/squeeze", "octopus/ink", "octopus/camouflage"],
    "triggers": ["grab", "squeeze", "ink"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2), "density": 2, "post_geo": finish,
    "materials": [("*", painter(NORMAL))],
    "texture_variants": {"_camo": [("*", painter(CAMO))]},
    "details": light(1.3, 0.95, shadow=False, skip=("web",), folds=True, warm=0.2),
    "min_contrast": (75, "the light of the round body is baked softly instead of hard dark steps"),
}
