"""Living Bat (new bat shape, 27.12.2026): a brown long-eared bat with wings four times as wide as its body.
One texel size (density 2) on the whole animal.

Build (faces -Z, left = +X): a small furred body with a deep chest and narrow hips, a small head with a
short snout (jaw opens), beady eyes and tall ears that splay outwards in a V (owner-approved rest rotation
(0, 0, 18)) with a rosy inner side. The wing has the real skeleton as solid bones: a furred arm that rises to
the wrist, a hooked thumb there and three long fingers that spread from it. The membrane hangs between
them in deep arcs and is lighter where the skin is thin. Both sides show the same face, so nothing flickers.
A tail membrane spans the legs.
Motion after real bats: the downstroke sweeps the fully spread wing down and forward; on the
upstroke the hand wing flexes at the wrist and trails, so the wing rises half folded. The head is
kept steady (echolocation). Hover: body upright, so the spread wings show from the front. Roost: hanging
head down by the feet, wrapped in both wings, head raised to look out. Bite: brake with the wings,
lunge, jaw snaps.
Hitbox 0.90 x 0.65.
"""
from __future__ import annotations

import copy
import math

from mobs._slime import track as _track
from mobs._form import finish, light
from mobs._soft import lock, tuft, tx
from surface import hexc, surface_material
from umr_mob import Bone, box, clip, cycle, kf, mirror

# ---------------------------------------------------------------- model
WING_Y = 10.5  # the wing plane runs through the middle of the arm bones and through both joints
SHOULDER, WRIST = (1.5, -1.5), (9.0, -4.0)
TIPS = [(21.0, -0.5), (18.0, 6.5), (11.5, 9.5), (1.0, 6.0)]        # third, fourth, fifth finger, flank


def _rod(name: str, parent: str, a: tuple, b: tuple, thick: float) -> Bone:
    """A straight wing bone from ``a`` to ``b`` in the wing plane, slimmer than one pixel by ``thick``."""
    length = round(math.hypot(b[0] - a[0], b[1] - a[1]) * 2) / 2
    return Bone(name, parent, (a[0], WING_Y, a[1]), rotation=(0, -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 0),
                cubes=[box(a[0], WING_Y - 0.5, a[1] - 0.5, length, 1, 1, inflate=thick)])


def bones() -> list[Bone]:
    b = [Bone("root", None, (0, 9, 0)),
         Bone("body", "root", (0, 9, 0), cubes=[box(-2.5, 7.5, -3, 5, 4, 4.5),            # deep chest with the flight muscles
                                                box(-1.5, 8, 1, 3, 3, 3)]),              # narrow hips
         Bone("head", "body", (0, 10, -3), cubes=[box(-2, 8.5, -6.5, 4, 3.5, 4)]),
         Bone("snout", "head", (0, 9.5, -6), cubes=[box(-1, 9, -8, 2, 1.5, 2)]),
         Bone("jaw", "head", (0, 9, -5.5), cubes=[box(-1, 8.25, -7.5, 2, 1, 2.5)]),
         Bone("tail", "body", (0, 9.5, 3), cubes=[box(-2.5, 9.5, 3, 5, 0, 4.5)])]
    left = [Bone("ear_left", "head", (1.25, 11.5, -4.5), rotation=(0, 0, 18),            # splayed outwards in a V
                 cubes=[box(0, 11, -5, 2.5, 4, 1), box(0.5, 14.5, -5, 1.5, 1.5, 1), box(0.75, 15.5, -5, 1, 1.5, 1, inflate=-0.1)]),
            Bone("wing_left", "body", (*SHOULDER[:1], WING_Y, SHOULDER[1]),
                 cubes=[box(1, WING_Y, -5, 8.5, 0, 15)]),                                # arm membrane, starts inside the body
            _rod("wing_arm_left", "wing_left", SHOULDER, WRIST, 0.0),
            Bone("wing_left_outer", "wing_left", (WRIST[0], WING_Y, WRIST[1]),
                 cubes=[box(8.5, WING_Y - 0.05, -5, 13, 0, 15)]),                        # hand membrane, a hair below the other
            Bone("wing_thumb_left", "wing_left", (WRIST[0], WING_Y, WRIST[1]), rotation=(0, 0, 20),
                 cubes=[box(8.5, 10, -6, 1, 1, 2, inflate=-0.1)]),                       # hooked thumb at the wrist
            *[_rod(f"wing_finger_{k}_left", "wing_left_outer", WRIST, tip, thick)
              for k, (tip, thick) in enumerate(zip(TIPS, (-0.1, -0.2, -0.2)))],
            Bone("leg_left", "body", (1, 9, 3),
                 cubes=[box(0.5, 8.5, 2.5, 1, 1, 3), box(0.5, 8, 5, 1, 1, 1.5)])]        # leg trailing back, clawed foot
    return b + left + mirror(left)


# ---------------------------------------------------------------- texture
FUR = ["#3f291c", "#533726", "#694731", "#83593d", "#a1754f", "#c29a6c", "#e2c69a"]   # back -> belly
SKIN = ["#2e1d1d", "#452a28", "#5c3733", "#754740"]                # rim .. thin skin that lets light through
FINGER, KNUCKLE = "#6b4a3a", "#9a7560"
EAR_IN, EAR_DEEP = "#d9988a", "#b06c62"
EYE, GLINT, NOSE, MOUTH, TOOTH = "#0d0806", "#f6f2e8", "#2a1814", "#8e4540", "#f6eee0"
CLAW = "#e2d0b0"


def _edge() -> list[tuple[float, float]]:
    """Outline of the membrane: along the arm and the leading finger, then deep arcs between the finger tips."""
    out = [(1.0, -1.5), WRIST, (15.0, -3.0)]
    for (ax, az), (bx, bz) in zip(TIPS, TIPS[1:]):
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        cx, cz = mx + (WRIST[0] - mx) * 0.55, mz + (WRIST[1] - mz) * 0.55
        for k in range(13):
            t = k / 12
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


def _ray(x: float, z: float) -> float:
    """Distance to the nearest wing bone."""
    best = 9.0
    for (ax, az), (bx, bz) in ((SHOULDER, WRIST), *((WRIST, t) for t in TIPS[:3])):
        t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)))
        best = min(best, math.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az)))
    return best


def _membrane(p, n):
    x, z = (tx(abs(p[0])) + 0.5) / 2, (tx(p[2]) + 0.5) / 2     # texel centre
    d = _ray(x, z)
    if not _inside(x, z):
        return hexc(SKIN[0]) if d < 0.35 and x < 20.5 else None
    if not all(_inside(x + a, z + b) for a, b in ((0, 0.5), (0.5, 0))) and z > 0:
        return hexc(SKIN[0])                                         # darker hem
    if x < 3 + 0.5 * tuft(z, 3) and z < 5:
        return _fur(1)                                               # the coat runs out onto the skin
    return hexc(SKIN[1 + (d > 1.0) + (d > 2.3)])                     # thinnest between the bones


def _fur(t: int) -> tuple:
    return hexc(FUR[max(0, min(len(FUR) - 1, t))])


def _coat(p, n, salt: int) -> tuple:
    """Dark back, sandy belly: soft tufted borders, a few locks."""
    x, y, z = p
    a = z if abs(n[0]) > 0.5 else x
    v = y + 0.5 * tuft(a, salt) + 0.25 * abs(x)
    t = 1 + sum(v < b for b in (11.2, 10.2, 9.3, 8.4))
    if n[1] < -0.5:
        t = 5 if abs(x) < 1.5 + 0.5 * tuft(z, salt + 2) else 4
    elif z < -2 + 0.5 * tuft(a, 9) and t < 5:
        t += 1                                                       # paler ruff round the neck
    return _fur(t - (1 if 1 < t and lock(a + (x if abs(n[1]) > 0.5 else 0), y + z, salt + 1, 7, 6) else 0))


EYES = {(2, 0): "G", (3, 0): "E", (2, 1): "E", (3, 1): "E"}           # small round beads, the glint towards the snout


def _head(p, n) -> tuple:
    x, y, z = p
    ax = abs(x)
    if n[2] < -0.5 and z < -6:
        e = EYES.get((tx(ax), tx(11.5 - y)))
        if e:
            return hexc({"E": EYE, "G": GLINT}[e])
        if y > 11.5:
            return _fur(2)
        return _fur(4 if ax < 1 or y < 10 else 3)
    v = y + 0.25 * tuft(z if abs(n[0]) > 0.5 else x, 21)
    t = 2 + sum(v < b for b in (11.4, 10.2, 9.3))
    return _fur(t - (1 if lock(z if abs(n[0]) > 0.5 else x, y, 5, 7, 6) else 0))


def _snout(p, n) -> tuple:
    x, y, z = p
    if n[2] < -0.5:
        r, a = tx(10.5 - y), tx(abs(x))
        if r == 0 and a == 0:
            return hexc(NOSE)
        return hexc(TOOTH) if r == 2 and a == 1 else _fur(5)          # the tips of two small fangs
    if n[1] > 0.5:
        return hexc(NOSE) if z < -7.5 else _fur(3)
    if n[1] < -0.5:
        return hexc(MOUTH)
    return _fur(4)


def _ear(p, n) -> tuple:
    x, y, z = p
    a = tx(abs(x))                                                   # 0 .. 4 from the head outwards
    if n[2] < -0.5 and y < 15.5 and 1 <= a <= 3 and not (y >= 15 and a != 2):
        return hexc(EAR_DEEP if y < 12.5 or a == 1 else EAR_IN)
    return _fur(1 if y > 14 else 2)


def _tail(p, n):
    c, r = tx(abs(p[0])), tx(p[2] - 3)
    if c > [4, 4, 4, 3, 3, 2, 2, 1, 0][min(8, r)]:
        return None                                                  # V between the legs
    return hexc(FINGER if c == 0 else SKIN[2])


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
    if bone.startswith("wing_thumb"):
        return hexc(CLAW) if p[2] < -5 else hexc(KNUCKLE)
    if bone.startswith("wing_arm"):
        x = abs(p[0])
        return _fur(2 if x < 4 + 0.5 * tuft(p[2], 8) else 1) if x < 5.5 else hexc(KNUCKLE if x > 8 else FINGER)
    if bone.startswith("wing_finger"):
        d = abs(p[0]) - WRIST[0]
        return hexc(KNUCKLE if d < 0.5 or 5 <= d < 5.5 else FINGER)
    if bone.startswith("wing_"):
        return _membrane(p, n)
    if bone == "tail":
        return _tail(p, n)
    z = p[2]                                                         # legs
    return hexc(CLAW) if z > 5.9 else _fur(2) if z < 4 else hexc(FINGER)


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


FLIGHT, UPRIGHT = 24, 62      # how far the body stands up in flight and in the hover (degrees)


def clips() -> dict:
    tau = 2 * math.pi
    fly_p = 0.32
    fly = _flap(fly_p, 48, 12)
    # the body hangs a little below the wings; it pitches a touch with each stroke, the head counters it
    fly["root"] = {"rotation": cycle(fly_p, 16, lambda ph: [-FLIGHT + 1.5 * _stroke(ph - 0.1, 0.45)[1], 0, 0])}
    fly["head"] = {"rotation": cycle(fly_p, 16, lambda ph: [FLIGHT - 1.5 * _stroke(ph - 0.1, 0.45)[1], 0, 0])}

    # Idle = hover. The wingbeat loops 8 times per clip so the clip is long enough for the curious
    # head tilts and ear twitches laid over it. Hover strokes are flatter, slower and more symmetric.
    hover_p, beats = 0.38, 8
    idle_len = hover_p * beats
    hover = _flap(hover_p, 40, 22, down=0.5, lag=0.08)
    hover["root"] = {"rotation": cycle(hover_p, 16, lambda ph: [-UPRIGHT + 2 * _stroke(ph - 0.1, 0.5)[1], 0, 0])}  # body upright, wings spread wide
    for side in ("left", "right"):
        hover[f"leg_{side}"] = {"rotation": cycle(hover_p, 16, lambda ph: [16 - 5 * _stroke(ph - 0.3, 0.5)[1], 0, 0])}
    hover = {bone: {ch: _repeat(keys, hover_p, beats) for ch, keys in chans.items()} for bone, chans in hover.items()}
    # slow hover drift laid over the beat bob: the bat rises and sinks a little over the whole clip
    bob = hover["body"]["position"]
    hover["body"]["position"] = {t: [v[0], round(v[1] + 0.8 * math.sin(tau * float(t) / idle_len), 3), v[2]]
                                 for t, v in bob.items()}
    # head raised a little above level (alert), with quick curious tilts: look, cock the head, hold, back
    hover["head"] = {"rotation": _eased([(0, [54, 0, 0]), (0.45, [54, 0, 0]), (0.58, [50, 7, 12], "out"),
                                         (0.64, [51, 6, 11], "io"), (1.25, [51, 6, 11]), (1.4, [54, 0, 0]),
                                         (1.85, [54, 0, 0]), (1.98, [51, -9, -10], "out"), (2.04, [52, -8, -9]),
                                         (2.5, [52, -8, -9]), (2.65, [54, 0, 0]), (idle_len, [54, 0, 0])])}
    # ears perked upright (tips a little forward against the raised head; the 18 deg V stays from the
    # rest pose) with quick twitches: the ear flicks up and in, then back
    for side, s, t0 in (("left", 1, 0.95), ("right", -1, 2.25)):
        pts = {0: [8, 0, 0], t0: [8, 0, 0], t0 + 0.06: [14, 0, -s * 8], t0 + 0.12: [5, 0, s * 2],
               t0 + 0.2: [8, 0, 0], idle_len: [8, 0, 0]}
        if side == "left":  # small sympathetic flick while the other ear twitches
            pts.update({2.3: [8, 0, 0], 2.36: [12, 0, -5], 2.44: [8, 0, 0]})
        hover[f"ear_{side}"] = {"rotation": kf(pts)}

    # Roost: hanging head down from the feet, belly towards the front, wrapped in both wings like a cloak,
    # head bent up to look out. A slow pendulum sway from the feet, breathing, one look round and an ear flick.
    roost_p = 4.0
    roost = {"root": {"rotation": cycle(roost_p, 16, lambda ph: [90, 180, 1.5 * math.sin(tau * ph)]),
                      "position": cycle(roost_p, 8, lambda ph: [0, -5.6, 0])},
             "body": {"scale": cycle(roost_p, 16, lambda ph: [1 + 0.025 * math.sin(2 * tau * ph), 1 + 0.025 * math.sin(2 * tau * ph), 1])},
             "head": {"rotation": _eased([(0, [75, 0, 0]), (1.2, [75, 0, 0]), (1.5, [72, 14, 0], "out"),
                                          (2.3, [72, 14, 0]), (2.6, [75, -6, 0], "io"), (3.2, [75, -6, 0]),
                                          (3.6, [75, 0, 0]), (roost_p, [75, 0, 0])])},
             "tail": {"rotation": cycle(roost_p, 8, lambda ph: [25, 0, 0])}}
    for side, s in (("left", 1), ("right", -1)):
        # the arm folds forward along the flank, the hand wing closes across the belly (left over right)
        roost[f"wing_{side}"] = {"rotation": cycle(roost_p, 8, lambda ph, s=s: [0, 0, s * (88 + 1.5 * math.sin(2 * tau * ph))]),
                                 "position": cycle(roost_p, 8, lambda ph, s=s: [s * 1.6, 0, 2.0]),
                                 "scale": cycle(roost_p, 8, lambda ph: [0.62, 1, 0.75])}
        roost[f"wing_{side}_outer"] = {"rotation": cycle(roost_p, 8, lambda ph, s=s: [0, -s * 24, s * (80 if s > 0 else 94)]),
                                       "scale": cycle(roost_p, 8, lambda ph: [0.72, 1, 1])}
        roost[f"leg_{side}"] = {"rotation": cycle(roost_p, 8, lambda ph: [-6, 0, 0])}
    roost["ear_left"] = {"rotation": kf({0: [0, 0, 0], 2.7: [0, 0, 0], 2.75: [6, 0, -8], 2.82: [-2, 0, 2],
                                         2.9: [0, 0, 0], roost_p: [0, 0, 0]})}
    roost["ear_right"] = {"rotation": kf({0: [0, 0, 0], roost_p: [0, 0, 0]})}

    # Bite (0.5 s; LivingBatEntity hurts the player and plays the bite at the trigger tick - its snap
    # transient sits at ~0.24-0.28 s at pitch 0.9): brake with the wings flared forward and the jaw
    # open (anticipation), lunge, the jaw snaps shut at 0.24 on the biggest reach (impact), the head
    # and wings follow through, then a strong stroke carries it back to the flight pose.
    bite = {"root": {"rotation": _eased([(0, [-FLIGHT, 0, 0]), (0.1, [-62, 0, 0], "out"), (0.2, [10, 0, 0], "in"),
                                         (0.24, [18, 0, 0], "out"), (0.32, [8, 0, 0]), (0.5, [-FLIGHT, 0, 0])]),
                     "position": _eased([(0, [0, 0, 0]), (0.1, [0, 0.5, 1], "out"), (0.2, [0, -0.8, -3.6], "in"),
                                         (0.24, [0, -1, -4.5], "out"), (0.32, [0, -0.6, -3], "io"), (0.5, [0, 0, 0])])},
            "head": {"rotation": _eased([(0, [FLIGHT, 0, 0]), (0.1, [30, 0, 0], "out"), (0.2, [4, 0, 0], "in"),
                                         (0.24, [14, 0, 0], "out"), (0.3, [8, 0, 0]), (0.5, [FLIGHT, 0, 0])])},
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
    "summary": "Neu aufgebaut nach einer echten Fledermaus in Vanilla-Brauntönen: kleiner Körper, grosse Ohren mit rosigem Innenohr, weite Flügel mit Arm- und Fingerknochen und bogenförmiger Flughaut. Schlägt mit echtem Flügelschlag, schwebt, hängt kopfüber mit eingewickelten Flügeln und beisst mit Giftbiss.",
    "abilities": ["Echter Flügelschlag und Schwebeflug", "Hängt kopfüber an der Decke", "Giftbiss (nachts Blindheit)"],
    "sounds": ["living_bat/ambient", "living_bat/hurt", "living_bat/death"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 1),
    "density": 2,
    "min_contrast": (60, "brown coat and brown wings"),
    "materials": [("*", surface_material(_paint))],
    "post_geo": finish, "details": light(skip=("wing_", "tail")),
}
