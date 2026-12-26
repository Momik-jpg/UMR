"""Living Bat (rebuilt body, head, ears and coat, 26.12.2026): a small fluffy microbat (brown
long-eared look) in warm browns. One texel size (density 2) on the whole animal.

Build (faces -Z, left = +X): a round furred ball of a body that tapers into the rump, a big round
head with a short snout (jaw opens), tall wide ears that splay outwards in a V (owner-approved rest
rotation (0, 0, 18)) with a rosy inner side. The wing has the real skeleton: upper arm stepping into
the forearm at the elbow, the thumb claw at the wrist, the third finger along the leading edge and
the fourth and fifth finger radiating from the wrist across the membrane, whose trailing edge hangs
in clean arcs between the finger tips and runs back to the ankle. A tail membrane spans the legs.
Motion after real bats: the downstroke sweeps the fully spread wing down and forward; on the
upstroke the hand wing flexes at the wrist and trails, so the wing rises half folded. The head is
kept steady (echolocation). Hover: body tilted up, stroke flatter. Roost: hanging head down by the
feet with both wings wrapped round the body, head raised to look out. Bite: brake with the wings,
lunge, jaw snaps.
Hitbox 0.90 x 0.65.
"""
from __future__ import annotations

import copy
import math

from mobs._slime import track as _track
from mobs._soft import lock, pad_rects, soft, soft_shadow, tuft, tx
from surface import hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror

# ---------------------------------------------------------------- model
MEMBRANE_Y = 10.25  # the wing plane runs through the arm bones, just above the legs (no z-fight)


def bones() -> list[Bone]:
    b = [Bone("root", None, (0, 9, 0)),
         Bone("body", "root", (0, 9, 0), cubes=[*soft(-2.5, 6.5, -3.5, 5, 5, 5, r=2),       # fluffy chest
                                                *soft(-2, 7, -1, 4, 4, 4.5)]),              # rump
         Bone("head", "body", (0, 10, -3), cubes=soft(-2.5, 8, -7.5, 5, 5, 4.5)),
         Bone("snout", "head", (0, 9.5, -7), cubes=[box(-1, 8.5, -8.5, 2, 1.5, 1.5)]),
         Bone("jaw", "head", (0, 9, -7), cubes=[box(-1, 8, -8.5, 2, 1, 1.5)]),
         Bone("tail", "body", (0, 9.5, 3), cubes=[box(-2.5, 9.75, 3, 5, 0, 4)])]
    left = [Bone("ear_left", "head", (1.5, 12, -4.5), rotation=(0, 0, 18),                  # splayed outwards in a V
                 cubes=[box(0, 11.5, -5.5, 3, 4, 1), box(0.5, 15, -5.5, 2, 1, 1)]),
            Bone("wing_left", "body", (2, 10.5, -2),
                 cubes=[box(2, 10, -2, 2.5, 1, 1),                     # upper arm, set back from ...
                        box(4, 10, -2.5, 4, 1, 1),                     # ... the forearm (elbow step)
                        box(7, 10, -3.5, 1, 1, 1),                     # thumb claw at the wrist
                        box(2, MEMBRANE_Y, -1.5, 6, 0, 8)]),           # arm membrane, body side to ankle
            Bone("wing_left_outer", "wing_left", (8, 10.5, -2),
                 cubes=[box(8, 10, -2.5, 8, 1, 1),                     # third finger (leading edge)
                        box(8, MEMBRANE_Y, -1.5, 8, 0, 7)]),           # hand membrane between the fingers
            Bone("leg_left", "body", (2, 9.5, 2),
                 cubes=[box(1.5, 9, 2, 1, 1, 4), box(1.5, 8.5, 6, 1, 1, 1)])]  # leg trailing back, clawed foot
    return b + left + mirror(left)


# ---------------------------------------------------------------- texture
FUR = ["#4e3524", "#654630", "#7d593d", "#98704d", "#b68f67", "#d6b68c", "#ead2ac"]   # back -> belly
SKIN_TOP = ["#6b4a3a", "#5a3d30", "#4a3127"]      # membrane near the body, middle, rim
SKIN_UNDER = ["#8c6552", "#785343", "#5d3f32"]
BONE_TOP, BONE_UNDER = "#85604a", "#a67d64"
EAR_IN, EAR_DEEP = "#dd9d8b", "#c07c6e"
EYE, GLINT, NOSE, MOUTH, TOOTH = "#17100d", "#ffffff", "#a8584f", "#8e4540", "#f6eee0"
CLAW = "#d9c6a4"

# half of the face from the outer edge to the centre line, rows from y = 13 down (one letter = one texel)
FACE = ["22222", "33333", "3EW43", "3EE44", "3EE44", "44455", "45555", "55555", "55666", "55666"]
WRIST = (8.0, -2.0)
TIPS = [(16.0, -1.0), (14.5, 4.0), (10.0, 5.5), (2.0, 6.5)]     # third, fourth, fifth finger, ankle


def _edge() -> list[tuple[float, float]]:
    """Outline of the membrane: straight along the arm, arcs drawn in towards the wrist between the
    finger tips."""
    out = [(2.0, -2.0), (16.0, -2.0)]
    for (ax, az), (bx, bz) in zip(TIPS, TIPS[1:]):
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        cx, cz = mx + (WRIST[0] - mx) * 0.55, mz + (WRIST[1] - mz) * 0.55
        for k in range(9):
            t = k / 8
            out.append(((1 - t) ** 2 * ax + 2 * t * (1 - t) * cx + t * t * bx,
                        (1 - t) ** 2 * az + 2 * t * (1 - t) * cz + t * t * bz))
    return out


OUTLINE = _edge()


def _inside(x: float, z: float) -> bool:
    hit = False
    for (ax, az), (bx, bz) in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
        if (az > z) != (bz > z) and x < ax + (z - az) * (bx - ax) / (bz - az):
            hit = not hit
    return hit


def _finger(x: float, z: float) -> bool:
    for bx, bz in TIPS[1:3]:
        ax, az = WRIST
        t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)))
        if math.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az)) < 0.28:
            return True
    return False


def _membrane(p, n):
    x, z = (tx(abs(p[0])) + 0.5) / 2, (tx(p[2]) + 0.5) / 2     # texel centre
    if not _inside(x, z):
        return None
    ramp = SKIN_UNDER if n[1] < 0 else SKIN_TOP
    if _finger(x, z):
        return hexc(BONE_UNDER if n[1] < 0 else BONE_TOP)
    if not (_inside(x, z + 0.5) and _inside(x + 0.5, z)):
        return hexc(ramp[2])
    return hexc(ramp[0] if x < 5 + 0.5 * tuft(z, 3) else ramp[1])


def _fur(t: int) -> tuple:
    return hexc(FUR[max(0, min(len(FUR) - 1, t))])


def _coat(p, n, salt: int) -> tuple:
    """Dark back, sandy belly; tufted borders and a few locks."""
    x, y, z = p
    if n[1] > 0.5 and y > 9:
        return _fur(1 if lock(z, x + 20, salt, 7, 5) else 2)
    if n[1] < -0.5:
        return _fur(6 if abs(x) < 1.5 else 5)
    a = z if abs(n[0]) > 0.5 else x
    v = y + 0.5 * tuft(a, salt)
    return _fur(2 + sum(v < b for b in (10.5, 9.5, 8.5, 7.5)) - (1 if lock(a, y, salt + 1, 7, 6) else 0))


def _head(p, n) -> tuple:
    x, y, z = p
    if n[2] < -0.5:
        c = FACE[min(9, tx(13 - y))][4 - min(4, tx(abs(x)))]
        if c in "EW":
            return hexc(EYE if c == "E" or z > -7.4 else GLINT)
        return _fur(int(c))
    if n[1] > 0.5:
        return _fur(1 if lock(z, x + 20, 5, 7, 5) else 2)
    return _coat((x, y - 1.5, z), n, 21)


def _snout(p, n) -> tuple:
    x, y, z = p
    if n[2] < -0.5:
        r, a = tx(10 - y), tx(abs(x))
        return hexc(NOSE) if r == 0 and a == 0 else _fur(6)
    if n[1] > 0.5:
        return _fur(5)
    if n[1] < -0.5:
        return hexc(TOOTH if z < -8 and abs(x) > 0.5 else MOUTH)     # two tiny fangs, seen when it bites
    return _fur(6)


def _ear(p, n) -> tuple:
    x, y, z = p
    a = tx(abs(x))                                                   # 0 .. 5 from the head outwards
    if y < 12:
        return _fur(3)
    if n[2] < -0.5:
        if a in (0, 5) or y >= 15.5 or (y >= 15 and a in (1, 4)):
            return _fur(2)
        return hexc(EAR_DEEP if y < 12.5 or (a == 1 and y < 14) else EAR_IN)
    return _fur(2 if y > 13.5 else 3)


def _arm(bone, p, n) -> tuple:
    x, y, z = p
    ax = abs(x)
    if not bone.endswith("_outer"):
        if z < -2.5:
            return hexc(CLAW)                                        # thumb
        if ax < 3.5:
            return _fur(3 if n[1] > -0.5 else 5)                     # furred shoulder
    return hexc(BONE_UNDER if n[1] < -0.5 else BONE_TOP)


def _tail(p, n):
    c, r = tx(abs(p[0])), tx(p[2] - 3)
    if c > [4, 4, 4, 3, 3, 2, 1, 0][min(7, r)]:
        return None                                                  # rounded V between the legs
    if c == 0:
        return hexc(BONE_UNDER if n[1] < 0 else BONE_TOP)
    return hexc((SKIN_UNDER if n[1] < 0 else SKIN_TOP)[0])


def _paint(bone, p, n):
    if bone == "body":
        return _coat(p, n, 11)
    if bone == "head":
        return _head(p, n)
    if bone == "snout":
        return _snout(p, n)
    if bone == "jaw":
        return hexc(MOUTH) if n[1] > 0.5 else _fur(5)
    if bone.startswith("ear_"):
        return _ear(p, n)
    if bone.startswith("wing_"):
        if abs(p[1] - MEMBRANE_Y) < 1e-3 and n[1] != 0:
            return _membrane(p, n)
        return _arm(bone, p, n)
    if bone == "tail":
        return _tail(p, n)
    z = p[2]                                                         # legs
    return hexc(CLAW) if z > 6.4 else _fur(3) if z < 3.5 else hexc(BONE_TOP)


# ---------------------------------------------------------------- animation
def _eased(points: list) -> dict:
    """Eased key poses (t, value, ease) -> dense linear keys (see mobs/_slime.track)."""
    return kf(_track(points, 0.02))


def _stroke(ph: float, down: float) -> tuple[float, float]:
    """Wingbeat phase -> (c, v). c: +1 top of the stroke .. -1 bottom, eased at both turns (the wing
    decelerates into each reversal); the downstroke takes ``down`` of the beat (power stroke faster).
    v: signed speed-like term, + on the downstroke, - on the upstroke (0 at the turns)."""
    ph %= 1.0
    if ph < down:
        a = ph / down
        return math.cos(math.pi * a), math.sin(math.pi * a)
    a = (ph - down) / (1 - down)
    return -math.cos(math.pi * a), -math.sin(math.pi * a)


def _flap(period: float, amp: float, sweep: float, steps: int = 16, down: float = 0.45, lag: float = 0.07) -> dict:
    """Real wingbeat. ph 0 = top of the stroke. Downstroke (``down`` of the beat): the spread wing sweeps
    down and forward, the hand wing trails up a little; upstroke: the hand wing flexes down and back at
    the wrist and trails behind the arm (overlap ``lag`` of a beat), so the wing rises half folded and
    every wingtip traces an arc instead of a straight line."""
    out: dict = {}
    for side, s in (("left", 1), ("right", -1)):
        # GeckoLib (X mirrored at bake): a positive Z lowers a +X (left) wing, a positive Y swings it forward
        out[f"wing_{side}"] = {"rotation": cycle(period, steps, lambda ph, s=s: [
            0, s * sweep * _stroke(ph, down)[1], s * (5 - amp * _stroke(ph, down)[0])])}
        out[f"wing_{side}_outer"] = {"rotation": cycle(period, steps, lambda ph, s=s: [
            0, -s * 28 * max(0.0, -_stroke(ph - lag, down)[1]),
            s * (34 * max(0.0, -_stroke(ph - lag, down)[1]) - 16 * max(0.0, _stroke(ph - lag, down)[1]))])}
    # the downstroke lifts the body (peak just after it), it sinks on the upstroke; legs and tail drag
    # behind the body motion; the head counters the bob so it stays steady (echolocation)
    out["body"] = {"position": cycle(period, steps, lambda ph: [0, 0.7 * _stroke(ph - 0.12, down)[1], 0])}
    for side in ("left", "right"):
        out[f"leg_{side}"] = {"rotation": cycle(period, steps, lambda ph: [-5 * _stroke(ph - 0.3, down)[1], 0, 0])}
    out["tail"] = {"rotation": cycle(period, steps, lambda ph: [-7 * _stroke(ph - 0.35, down)[1], 0, 0])}
    return out


def _repeat(keys: dict, period: float, n: int) -> dict:
    """Repeat a one-period keyframe loop n times back to back."""
    out: dict = {}
    for i in range(n):
        for t, v in keys.items():
            out[round(float(t) + i * period, 4)] = v
    return kf(out)


def clips() -> dict:
    tau = 2 * math.pi
    fly_p = 0.32
    fly = _flap(fly_p, 48, 12)
    # nose slightly down in level flight; it pitches a touch with each stroke, the head counters it
    fly["root"] = {"rotation": cycle(fly_p, 16, lambda ph: [4 + 1.5 * _stroke(ph - 0.1, 0.45)[1], 0, 0])}
    fly["head"] = {"rotation": cycle(fly_p, 16, lambda ph: [-4 - 1.5 * _stroke(ph - 0.1, 0.45)[1], 0, 0])}

    # Idle = hover. The wingbeat loops 8 times per clip so the clip is long enough for the curious
    # head tilts and ear twitches laid over it. Hover strokes are flatter, slower and more symmetric.
    hover_p, beats = 0.38, 8
    idle_len = hover_p * beats
    hover = _flap(hover_p, 40, 22, down=0.5, lag=0.08)
    hover["root"] = {"rotation": cycle(hover_p, 16, lambda ph: [-28 + 2 * _stroke(ph - 0.1, 0.5)[1], 0, 0])}  # body tilted up
    for side in ("left", "right"):
        hover[f"leg_{side}"] = {"rotation": cycle(hover_p, 16, lambda ph: [16 - 5 * _stroke(ph - 0.3, 0.5)[1], 0, 0])}
    hover = {bone: {ch: _repeat(keys, hover_p, beats) for ch, keys in chans.items()} for bone, chans in hover.items()}
    # slow hover drift laid over the beat bob: the bat rises and sinks a little over the whole clip
    bob = hover["body"]["position"]
    hover["body"]["position"] = {t: [v[0], round(v[1] + 0.8 * math.sin(tau * float(t) / idle_len), 3), v[2]]
                                 for t, v in bob.items()}
    # head raised a little above level (alert), with quick curious tilts: look, cock the head, hold, back
    hover["head"] = {"rotation": _eased([(0, [20, 0, 0]), (0.45, [20, 0, 0]), (0.58, [16, 7, 12], "out"),
                                         (0.64, [17, 6, 11], "io"), (1.25, [17, 6, 11]), (1.4, [20, 0, 0]),
                                         (1.85, [20, 0, 0]), (1.98, [17, -9, -10], "out"), (2.04, [18, -8, -9]),
                                         (2.5, [18, -8, -9]), (2.65, [20, 0, 0]), (idle_len, [20, 0, 0])])}
    # ears perked upright (tips a little forward against the raised head; the 18 deg V stays from the
    # rest pose) with quick twitches: the ear flicks up and in, then back
    for side, s, t0 in (("left", 1, 0.95), ("right", -1, 2.25)):
        pts = {0: [8, 0, 0], t0: [8, 0, 0], t0 + 0.06: [14, 0, -s * 8], t0 + 0.12: [5, 0, s * 2],
               t0 + 0.2: [8, 0, 0], idle_len: [8, 0, 0]}
        if side == "left":  # small sympathetic flick while the other ear twitches
            pts.update({2.3: [8, 0, 0], 2.36: [12, 0, -5], 2.44: [8, 0, 0]})
        hover[f"ear_{side}"] = {"rotation": kf(pts)}

    # Roost: hanging head down from the feet, belly towards the front, wings folded along the
    # flanks like a cloak (membrane folded narrow), head bent up to look out.
    # GeckoLib applies X, then Y, then Z: X rolls the wing round its arm (membrane down the flank),
    # Y swings the arm back along the body, Z tips the fold slightly outwards over the fur.
    # A slow pendulum sway from the feet, breathing, one look round and an ear flick.
    roost_p = 4.0
    roost = {"root": {"rotation": cycle(roost_p, 16, lambda ph: [90, 180, 1.5 * math.sin(tau * ph)]),
                      "position": cycle(roost_p, 8, lambda ph: [0, -5.6, 0])},
             "body": {"scale": cycle(roost_p, 16, lambda ph: [1 + 0.025 * math.sin(2 * tau * ph), 1 + 0.025 * math.sin(2 * tau * ph), 1])},
             "head": {"rotation": _eased([(0, [75, 0, 0]), (1.2, [75, 0, 0]), (1.5, [72, 14, 0], "out"),
                                          (2.3, [72, 14, 0]), (2.6, [75, -6, 0], "io"), (3.2, [75, -6, 0]),
                                          (3.6, [75, 0, 0]), (roost_p, [75, 0, 0])])},
             "tail": {"rotation": cycle(roost_p, 8, lambda ph: [25, 0, 0])}}
    for side, s in (("left", 1), ("right", -1)):
        roost[f"wing_{side}"] = {"rotation": cycle(roost_p, 8, lambda ph, s=s: [-90, s * 90, s * 12]),
                                 "position": cycle(roost_p, 8, lambda ph, s=s: [s * 1.5, 0, 0]),
                                 "scale": cycle(roost_p, 8, lambda ph: [1, 1, 0.45])}
        roost[f"wing_{side}_outer"] = {"rotation": cycle(roost_p, 8, lambda ph, s=s: [0, 0, s * 172])}
        roost[f"leg_{side}"] = {"rotation": cycle(roost_p, 8, lambda ph: [-6, 0, 0])}
    roost["ear_left"] = {"rotation": kf({0: [0, 0, 0], 2.7: [0, 0, 0], 2.75: [6, 0, -8], 2.82: [-2, 0, 2],
                                         2.9: [0, 0, 0], roost_p: [0, 0, 0]})}
    roost["ear_right"] = {"rotation": kf({0: [0, 0, 0], roost_p: [0, 0, 0]})}

    # Bite (0.5 s; LivingBatEntity hurts the player and plays the bite at the trigger tick - its snap
    # transient sits at ~0.24-0.28 s at pitch 0.9): brake with the wings flared forward and the jaw
    # open (anticipation), lunge, the jaw snaps shut at 0.24 on the biggest reach (impact), the head
    # and wings follow through, then a strong stroke carries it back to the flight pose.
    bite = {"root": {"rotation": _eased([(0, [0, 0, 0]), (0.1, [-24, 0, 0], "out"), (0.2, [16, 0, 0], "in"),
                                         (0.24, [22, 0, 0], "out"), (0.32, [14, 0, 0]), (0.5, [0, 0, 0])]),
                     "position": _eased([(0, [0, 0, 0]), (0.1, [0, 0.5, 1], "out"), (0.2, [0, -0.8, -2.2], "in"),
                                         (0.24, [0, -1, -2.8], "out"), (0.32, [0, -0.6, -2], "io"), (0.5, [0, 0, 0])])},
            "head": {"rotation": _eased([(0, [0, 0, 0]), (0.1, [-18, 0, 0], "out"), (0.2, [6, 0, 0], "in"),
                                         (0.24, [14, 0, 0], "out"), (0.3, [8, 0, 0]), (0.5, [0, 0, 0])])},
            "jaw": {"rotation": _eased([(0, [0, 0, 0]), (0.1, [38, 0, 0], "out"), (0.19, [42, 0, 0]),
                                        (0.24, [0, 0, 0], "in"), (0.27, [3, 0, 0], "out"), (0.32, [0, 0, 0]),
                                        (0.5, [0, 0, 0])])}}
    for side, s in (("left", 1), ("right", -1)):
        bite[f"wing_{side}"] = {"rotation": _eased([(0, [0, 0, 0]), (0.1, [0, -s * 25, -s * 55], "out"),
                                                    (0.24, [0, s * 8, s * 32], "in"), (0.32, [0, s * 12, s * 42], "out"),
                                                    (0.5, [0, 0, 0])])}
        # the hand wing lags the arm by a frame or two at each turn
        bite[f"wing_{side}_outer"] = {"rotation": _eased([(0, [0, 0, 0]), (0.06, [0, 0, s * 12]),
                                                          (0.14, [0, 0, -s * 14], "out"), (0.26, [0, -s * 20, -s * 8]),
                                                          (0.34, [0, -s * 30, s * 28], "out"), (0.5, [0, 0, 0])])}
        bite[f"leg_{side}"] = {"rotation": _eased([(0, [0, 0, 0]), (0.1, [-12, 0, 0], "out"),
                                                   (0.28, [25, 0, 0], "io"), (0.5, [0, 0, 0])])}
        bite[f"ear_{side}"] = {"rotation": _eased([(0, [0, 0, 0]), (0.1, [-12, 0, 0], "out"),
                                                   (0.26, [16, 0, 0], "in"), (0.36, [4, 0, 0], "out"), (0.5, [0, 0, 0])])}

    # Hurt: a sharp jolt (body recoils, wings snap up, ears pin back), the hand wings flick a frame
    # later, then it eases back into flight.
    hurt = {"body": {"rotation": _eased([(0, [0, 0, 0]), (0.06, [-12, 10, 6], "out"), (0.15, [4, -6, -3]),
                                         (0.3, [0, 0, 0], "out")])},
            "head": {"rotation": _eased([(0, [0, 0, 0]), (0.07, [-14, 0, 0], "out"), (0.16, [5, 0, 0]),
                                         (0.3, [0, 0, 0], "out")])}}
    for side, s in (("left", 1), ("right", -1)):
        hurt[f"wing_{side}"] = {"rotation": _eased([(0, [0, 0, 0]), (0.07, [0, 0, -s * 42], "out"),
                                                    (0.17, [0, 0, s * 10]), (0.3, [0, 0, 0], "out")])}
        hurt[f"wing_{side}_outer"] = {"rotation": _eased([(0, [0, 0, 0]), (0.04, [0, 0, s * 20]),
                                                          (0.12, [0, 0, -s * 22], "out"), (0.22, [0, 0, s * 6]),
                                                          (0.3, [0, 0, 0], "out")])}
        hurt[f"ear_{side}"] = {"rotation": _eased([(0, [0, 0, 0]), (0.06, [-25, 0, 0], "out"), (0.3, [0, 0, 0], "io")])}
    hurt = clip(0.3, hurt)

    # Death (20 ticks): a jolt, then the wings go limp and are blown up by the fall while the bat rolls
    # over (gravity: ease in), it lands on its back with a small bounce and the wings flop open.
    death = {"root": {"rotation": _eased([(0, [0, 0, 0]), (0.08, [-14, 0, -6], "out"), (0.3, [6, 0, 40], "io"),
                                          (0.72, [10, 0, 180], "in"), (0.82, [4, 0, 172], "out"),
                                          (1.0, [6, 0, 178], "io")]),
                      "position": _eased([(0, [0, 0, 0]), (0.08, [0, 0.6, 0], "out"), (0.5, [0, 0.2, 0]), (0.72, [0, -3.6, 0], "in"),
                                          (0.8, [0, -2.8, 0], "out"), (0.88, [0, -3.4, 0], "in"), (1.0, [0, -4.0, 0])])},
             "head": {"rotation": _eased([(0, [0, 0, 0]), (0.08, [-20, 0, 0], "out"), (0.6, [0, 0, 0]),
                                          (0.82, [34, 0, 0], "in"), (0.9, [26, 0, 0], "out"), (1.0, [30, 0, 0])])},
             "jaw": {"rotation": _eased([(0, [0, 0, 0]), (0.08, [30, 0, 0], "out"), (0.4, [22, 0, 0])])}}
    for side, s in (("left", 1), ("right", -1)):
        death[f"wing_{side}"] = {"rotation": _eased([(0, [0, 0, 0]), (0.08, [0, 0, -s * 45], "out"),
                                                     (0.3, [0, -s * 25, s * 20], "io"), (0.6, [0, -s * 60, s * 5]),
                                                     (0.74, [0, -s * 20, s * 20], "in"), (0.84, [0, -s * 15, -s * 10], "out"),
                                                     (1.0, [0, -s * 15, -s * 6])])}  # on its back: open on the ground
        death[f"wing_{side}_outer"] = {"rotation": _eased([(0, [0, 0, 0]), (0.12, [0, 0, s * 20], "out"),
                                                           (0.4, [0, -s * 30, s * 10]), (0.66, [0, -s * 40, s * 22]),
                                                           (0.78, [0, -s * 35, s * 10], "in"), (0.88, [0, -s * 30, -s * 6], "out"),
                                                           (1.0, [0, -s * 30, -s * 4])])}
        death[f"leg_{side}"] = {"rotation": _eased([(0, [0, 0, 0]), (0.1, [20, 0, 0], "out"), (0.7, [-10, 0, 0]),
                                                    (1.0, [-20, 0, 0], "out")])}
    out = {"idle": clip(idle_len, hover, loop=True), "walk": clip(fly_p, fly, loop=True),
           "roost": clip(roost_p, roost, loop=True), "attack": clip(0.5, bite), "hurt": hurt,
           "death": clip(1.0, death, loop="hold_on_last_frame")}
    # LivingBatEntity plays bite and hurt on the wingbeat controller (umrActionsBlendIntoLoop): both
    # end on the flight loop's first frame, so the wings flow back into the beat without a pop
    from mobs._ease import settle_into_loop
    for name in ("attack", "hurt"):
        out[name] = copy.deepcopy(out[name])
        settle_into_loop(out[name], out["walk"])
    return out


SPEC = {
    "name": "Living Bat", "name_de": "Lebendige Fledermaus", "faction": "Living",
    "summary": "Neu aufgebaut nach einer echten Fledermaus in Vanilla-Brauntönen: runder flauschiger Körper, grosse Ohren mit rosigem Innenohr, Arm- und Fingerknochen spannen die Flughaut. Schlägt mit echtem Flügelschlag, schwebt, hängt kopfüber mit eingewickelten Flügeln und beisst mit Giftbiss.",
    "abilities": ["Echter Flügelschlag und Schwebeflug", "Hängt kopfüber an der Decke", "Giftbiss (nachts Blindheit)"],
    "sounds": ["living_bat/ambient", "living_bat/hurt", "living_bat/death"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 1),
    "density": 2,
    "materials": [("*", surface_material(_paint))],
    "post_geo": pad_rects, "details": soft_shadow,
}
