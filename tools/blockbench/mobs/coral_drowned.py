"""Coral Drowned: a sunken sailor of the deep reef, claimed by the ocean.

A slow, relentless guardian of the reef and its treasures - half man, half reef.
Hitbox 1.40 x 1.95. Melee (trident or fist), a forward coral surge wave and a water-bending bend.

Vanilla drowned proportions and pivots, drawn with round forms on a half-pixel grid (mobs/_form.py,
mobs/_folk.py) at two texels per pixel. Faces -Z, model left = +X:
* a round teal head with softly glowing eyes and a small nose, wet skin with lighter patches;
* the sailor: a red dotted bandana with a knot and two torn tails, a striped Breton shirt with a V neck,
  torn sleeves and a sailor's collar on the back, a twisted rope belt, canvas trousers torn below the knee;
* the reef growing ON him: a branching pink coral crown and a cluster of blue tube corals through the
  bandana, a yellow fan coral on the right shoulder, a brain coral on the lower back, an orange starfish on
  the chest, a kelp strand from the left forearm.
The right arm keeps the hand bone ``hand_right`` (no cube, never rotated or animated: GeckoLib
applies a hand bone's own rotation twice to the held item). It is a child of ``forearm_right`` at
the vanilla grip, 12 px below the shoulder pivot. The trident's shaft is perpendicular to the
forearm, so the arm chain (body + upper arm + forearm) about -84 at rest = trident upright, and
about +4 in the thrust = trident level.

Clips: idle (waterlogged sway: body rocks, head looks round, arms and forearms drift, cloth
floats with lag), walk (heavy shamble: knee folds in the swing, a soft knee on landing, forward lean,
side lurch, cloth trails), attack (draw back with the elbow bent, lunge-thrust with the arm straight
and the trident level), surge (raises the trident to the sky and roars, trembling, then
slams it forward at 22 ticks), bend (arms sweep down, then push the water forward), hurt, death.
"""
from __future__ import annotations

import math
from functools import cache

from surface import cell_spots, hexc as _c
from umr_mob import Bone, clip, cycle, kf, wave

from mobs._ease import ease_clip_bones, lag_bones
from mobs._fk_gait import Rig, plant_walk
from mobs._folk import Kinds, around, folds, limb, pixels, plate, rag, rod, tag
from mobs._form import blob, egg, finish, light, loft

# ------------------------------------------------------------------------------------------ model
REST = {
    "body": (4, 0, 0),                  # a slight waterlogged hunch
    "head": (-4, 0, 0),                 # ... the head stays level, glaring ahead
    "arm_left": (-62, 0, 0),            # zombie reach, elbow a little bent
    "forearm_left": (-22, 0, 0),        # chain -80 like the vanilla drowned arm
    "arm_right": (-60, 0, 0),
    "forearm_right": (-28, 0, 0),       # chain -84: the trident in the fist stands upright
    "leg_left": (-2, 0, 0),
    "shin_left": (4, 0, 0),
    "leg_right": (-2, 0, 0),
    "shin_right": (4, 0, 0),
    "kelp": (80, 0, 0),                 # undoes the arm chain: the kelp hangs straight down
    "collar": (8, 0, 0),
    "shirt_rag_front": (-6, 0, 0),
    "shirt_rag_back": (6, 0, 0),
    "bandana_tail": (8, 0, 0),
    "coral_head": (-6, 0, 6),
    "coral_branch_out": (0, 0, 30),
    "coral_head_tip": (0, 0, -32),
    "coral_branch_in": (4, 0, -34),
    "coral_tube": (4, 0, -8),
    "coral_fan": (-12, -18, -20),
    "rag_leg_left": (-4, 0, 0),
    "rag_leg_right": (-4, 0, 0),
}
KINDS = Kinds()
CREST = egg(30.2, 0, 4.7, 1.2, 4.7, 3.8, up=3)       # the bandana


def _bone(name, parent, pivot, cubes=()):
    return Bone(name, parent, pivot, REST.get(name, (0, 0, 0)), list(cubes))


def _arm(side: int) -> list[Bone]:
    n, x = "left" if side > 0 else "right", 6 * side
    return [
        _bone(f"arm_{n}", "body", (5 * side, 22, 0), [
            *tag("sleeve", loft(limb(0, [(18.5, 2.5), (20.5, 2.2), (22.5, 2.2), (24.3, 1.2)], 1.05), 18.5, 24, -3, 3, x)),
            *tag("skin", loft(limb(0, [(15.5, 1.3), (17, 1.8), (20, 1.7)], 1.05), 15.5, 19.5, -2, 2, x))]),
        _bone(f"forearm_{n}", f"arm_{n}", (6 * side, 17, 0), [
            *tag("skin", loft(limb(0, [(11.6, 1.5), (12.6, 2.0), (14, 1.95), (14.8, 1.55), (17, 1.9), (18.4, 1.3)], 1.05), 11.5, 18, -2.5, 2.5, x)),
            *tag("skin", blob(x - 1.4 * side, 13.6, -1.6, 0.8, 1.3, 0.9, 2.2))]),                  # thumb
    ]


def _leg(side: int) -> list[Bone]:
    n, x = "left" if side > 0 else "right", 2 * side
    return [
        _bone(f"leg_{n}", "root", (2 * side, 12, 0), tag("trousers", loft(limb(0, [(5, 1.9), (9, 2.0), (13, 2.0)], 1.1), 5, 13, -2.5, 2.5, x))),
        _bone(f"shin_{n}", f"leg_{n}", (2 * side, 6, 0), [
            *tag("cuff", loft(limb(0, [(2.5, 2.3), (7, 1.9)], 1.1), 2.5, 7, -3, 3, x)),
            *tag("skin", loft(limb([(0, -0.6), (1.6, -0.2), (3, 0.1)], [(0, 1.7), (1, 1.65), (2, 1.3), (4, 1.4)], 1.5), 0, 4, -3.5, 2.5, x))]),
        # a torn trouser rag hanging from the cuff on the outer front
        _bone(f"rag_leg_{n}", f"shin_{n}", (2.5 * side, 3.5, -2.3), tag("cuff_rag", plate(
            lambda u, v: v > 0.6 + 0.9 * abs(u - 2.5), 1, 4, 0.5, 3.5, -2.75, -1.75)
            if side > 0 else plate(lambda u, v: v > 0.6 + 0.9 * abs(u + 2.5), -4, -1, 0.5, 3.5, -2.75, -1.75))),
    ]


def _star(u: float, v: float) -> bool:
    """A five-armed starfish round (2, 17.5), a little askew."""
    u, v = u - 2, v - 17.6
    a = math.atan2(u, v) + 0.25
    k = abs((a / (2 * math.pi / 5)) % 1 - 0.5) * 2         # 1 on an arm, 0 between
    return math.hypot(u, v) < 0.95 + 1.9 * k ** 1.4


def _fan(u: float, v: float) -> bool:
    """The fan coral: three round lobes on a stalk."""
    if v < 26:
        return abs(u + 4.5 + (v - 24) * 0.5) < 0.75
    return any(math.hypot((u - a) / ra, (v - b) / rb) < 1 for a, b, ra, rb in ((-6.6, 28.6, 2.3, 3.0), (-9, 27.4, 1.9, 2.2), (-4.6, 28.2, 1.4, 1.8)))


@cache
def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        _bone("body", "root", (0, 12, 0), tag("torso", loft(
            limb(0, [(11, 4.0), (14, 3.9), (18, 4.0), (21.5, 4.3), (24.3, 3.0)], 0.6, 3.2), 11, 24, -3, 3))),
        _bone("head", "body", (0, 24, 0), [
            *tag("head", loft(egg(28, 0, 4.1, 4.3, 4.1, 4.2), 24, 32, -4, 4)),
            *tag("head", blob(0, 27, -4, 0.8, 0.9, 1, 2.4))]),                                    # nose
        *_arm(1), *_arm(-1),
        # held-item anchor: vanilla grip, 12 px below the shoulder pivot; never rotated or animated
        Bone("hand_right", "forearm_right", (-5, 10, 0)),
        *_leg(1), *_leg(-1),
        # sailor's bandana: a wrap over the crown and brow, a knot at the back, two torn tails
        _bone("bandana", "head", (0, 30, 0), [
            *tag("wrap", loft(lambda y, z: CREST(y + 0.08 * z, z), 28.5, 34, -5, 5)),
            *tag("knot", blob(0, 29.6, 5, 1.5, 1.1, 1, 2.4))]),
        _bone("bandana_tail", "bandana", (0, 29.5, 5.2), [
            *tag("wrap_tail", plate(lambda u, v: abs(u + 1.6 + (30 - v) * 0.12) < 0.7 + (30 - v) * 0.09 and v > 23.6 + 0.8 * (u + 2.8), -4, 0, 23.5, 30, 4.75, 5.75)),
            *tag("wrap_tail", plate(lambda u, v: abs(u - 1.4 - (30 - v) * 0.12) < 0.7 + (30 - v) * 0.09 and v > 25.4 - 0.6 * (u - 2.4), 0, 4, 25, 30, 5, 6))]),
        # sailor's collar: a square flap hanging down the back
        _bone("collar", "body", (0, 24, 2.3), tag("collar", plate(
            lambda u, v: abs(u) < 3.9 and v > 19.4 + (0.5 if abs(u) > 3.2 else 0), -4, 4, 19, 24.5, 2, 3))),
        # torn shirt tails, hanging from under the belt
        _bone("shirt_rag_front", "body", (-2.5, 12.5, -2.4), tag("shirt_rag", plate(
            lambda u, v: v > 8 + 1.1 * abs(u + 2.8), -4.5, -1, 8, 13, -3.25, -2.25))),
        _bone("shirt_rag_back", "body", (1.5, 12.5, 2.4), tag("shirt_rag", plate(
            lambda u, v: v > 8.4 + 0.9 * abs(u - 1.5), -0.5, 3.5, 8, 13, 2.25, 3.25))),
        # twisted rope belt round the hips, knot on the left hip and a hanging end
        _bone("belt", "body", (0, 13, 0), [
            *tag("rope", loft(limb(0, [(11.8, 4.2), (13, 4.6), (14.2, 4.2)], 0.68, 3.2), 12, 14, -3.5, 3.5)),
            *tag("rope", blob(4.6, 12.7, -0.2, 1.1, 1.3, 1.3, 2.3))]),
        _bone("rope_end", "belt", (5, 11.5, 0), tag("rope", rod([(5, 12, -0.2), (5.2, 9.5, -0.2), (5, 7.4, -0.2)], (0.5, 0.75)))),
        _bone("starfish", "body", (2, 17.5, -2.3), tag("star", plate(_star, -1, 5, 14.5, 21, -3.25, -2.25))),
        _bone("brain_coral", "body", (1.5, 16.5, 2), tag("brain", blob(1.5, 16.6, 2.4, 2.4, 2.1, 1.9, 2.3))),
        # coral crown: the branching pink coral (model left) ...
        _bone("coral_head", "head", (1.5, 32, 0), tag("coral", rod([(1.5, 31.5, 0), (1.5, 36, 0)], (1.15, 0.9)))),
        _bone("coral_branch_out", "coral_head", (2, 35.5, 0), [
            *tag("coral", rod([(2, 35, 0), (2, 39, 0)], (0.9, 0.7))), *tag("coral", rod([(2, 37, 0), (2.6, 38, -1.6)], (0.6, 0.5)))]),
        _bone("coral_head_tip", "coral_branch_out", (2, 38.8, 0), tag("coral", [*rod([(2, 38.3, 0), (2, 41, 0)], (0.7, 0.55)), *blob(2, 41, 0, 0.8, 0.8, 0.8, 2.2)])),
        _bone("coral_branch_in", "coral_head", (1, 34.5, 0), [
            *tag("coral", [*rod([(1, 34, 0), (1, 38.6, 0)], (0.85, 0.55)), *blob(1, 38.6, 0, 0.8, 0.8, 0.8, 2.2)]),
            *tag("coral", rod([(1, 36, 0), (0.6, 37, 1.6)], (0.6, 0.5)))]),
        # ... and a cluster of blue tube corals (model right)
        _bone("coral_tube", "head", (-2, 32, 0), [
            *tag("tube", loft(limb(-1.5, [(32, 0.9), (35, 1.1), (36.5, 1.4)]), 32, 36.5, -3, 0, -2.5)),
            *tag("tube", loft(limb(1.3, [(32, 0.8), (34, 0.95), (35, 1.2)]), 32, 35, -0.5, 3, -1.5)),
            *tag("tube", loft(limb(1.6, [(31.5, 0.7), (33.5, 1.0)]), 31.5, 33.5, 0, 3, -3.5))]),
        _bone("coral_fan", "body", (-4, 24, 2), tag("fan", plate(_fan, -11.5, -2, 23.5, 32, 1.5, 2.5))),
        # a kelp strand dripping from the left forearm (hangs straight down at rest)
        _bone("kelp", "forearm_left", (6, 13, 2.3), tag("kelp", plate(
            lambda u, v: abs(u - 6 - 0.5 * math.sin(v * 1.3)) < (0.55 if v > 12 else 0.8 + 0.65 * math.sin(v * 2.6) ** 2) * min(1, (v - 4.4) * 0.7), 4, 8, 4.5, 13.5, 1.75, 2.75))),
    ]
    return KINDS.strip(out)


# ------------------------------------------------------------------------------------------ clips
def clips() -> dict:
    # ---- idle: waterlogged, as if still under water. The body rocks slowly, the head lags and
    # looks round, the reaching arms drift with the forearms a beat behind, the body bobs a little
    # (buoyancy); cloth, kelp, rope and corals float with growing lag.
    P = 4.0

    def cyc(fn):
        return {"rotation": cycle(P, 8, fn)}
    idle = {
        "root": {"position": cycle(P, 8, lambda ph: [0, 0.25 + 0.25 * wave(2 * ph, 0.25), 0])},
        "body": cyc(lambda ph: [1.5 * wave(ph, 0.1), 2 * wave(ph, 0.6), 3 * wave(ph)]),
        "head": cyc(lambda ph: [2 * wave(ph, 0.35), 12 * wave(ph, 0.1), -2.5 * wave(ph, 0.15)]),
        "arm_left": cyc(lambda ph: [5 * wave(ph, 0.2), 2 * wave(ph, 0.4), -3 * wave(ph, 0.1) - 2]),
        "forearm_left": cyc(lambda ph: [5 * wave(ph, 0.4), 0, 0]),
        "arm_right": cyc(lambda ph: [3 * wave(ph, 0.45), 0, 2 * wave(ph, 0.15) + 1.5]),
        "forearm_right": cyc(lambda ph: [2 * wave(ph, 0.65), 0, 0]),
        "leg_left": cyc(lambda ph: [0, 0, -1.5 * wave(ph)]),
        "leg_right": cyc(lambda ph: [0, 0, -1.5 * wave(ph)]),
        "bandana_tail": cyc(lambda ph: [4 + 6 * wave(ph), 4 * wave(ph, 0.2), 7 * wave(ph, 0.6)]),
        "collar": cyc(lambda ph: [3 + 3 * wave(ph, 0.5), 0, 2 * wave(ph, 0.7)]),
        "shirt_rag_front": cyc(lambda ph: [-3 * wave(ph, 0.55), 0, 4 * wave(ph, 0.7)]),
        "shirt_rag_back": cyc(lambda ph: [4 * wave(ph, 0.6), 0, -4 * wave(ph, 0.75)]),
        "rag_leg_left": cyc(lambda ph: [-4 * wave(ph, 0.6), 0, 3 * wave(ph, 0.8)]),
        "rag_leg_right": cyc(lambda ph: [-4 * wave(ph, 0.7), 0, -3 * wave(ph, 0.9)]),
        "kelp": cyc(lambda ph: [6 * wave(ph, 0.5), 0, 9 * wave(ph, 0.7)]),
        "rope_end": cyc(lambda ph: [4 * wave(ph, 0.5), 0, -3 * wave(ph, 0.3)]),
        "starfish": cyc(lambda ph: [0, 0, 4 * wave(ph, 0.25)]),
        "coral_head": cyc(lambda ph: [2 * wave(ph, 0.2), 0, 3 * wave(ph, 0.45)]),
        "coral_branch_out": cyc(lambda ph: [0, 0, 4 * wave(ph, 0.55)]),
        "coral_head_tip": cyc(lambda ph: [0, 0, 5 * wave(ph, 0.65)]),
        "coral_branch_in": cyc(lambda ph: [0, 0, -4 * wave(ph, 0.6)]),
        "coral_tube": cyc(lambda ph: [2 * wave(ph, 0.3), 0, -2 * wave(ph, 0.55)]),
        "coral_fan": cyc(lambda ph: [4 * wave(ph, 0.15), 0, 3 * wave(ph, 0.4)]),
    }

    # ---- walk: a heavy waterlogged shamble. The knee folds in the swing, the planted sole stays where
    # it touches the ground while the hips ride over it (``plant_walk``); the body leans forward and
    # lurches onto each stance leg, the head keeps its glare on the target,
    # the forearms dangle a beat behind and cloth/kelp trail.
    T = 0.76

    def wc(fn):
        return {"rotation": cycle(T, 12, fn)}

    walk = {
        "leg_left": wc(lambda ph: [0, 0, -1.5]),
        "leg_right": wc(lambda ph: [0, 0, 1.5]),
        "body": wc(lambda ph: [6 + 1.5 * wave(2 * ph, 0.1), 4 * wave(ph, 0.25), 4 * wave(ph)]),
        "head": wc(lambda ph: [-5 + 2 * wave(2 * ph, 0.2), -3 * wave(ph, 0.3), -3 * wave(ph, 0.1)]),
        "arm_left": wc(lambda ph: [-4 + 5 * wave(2 * ph, 0.15), 0, -2 - 2 * wave(ph, 0.1)]),
        "forearm_left": wc(lambda ph: [6 * wave(2 * ph, 0.35), 0, 0]),
        "arm_right": wc(lambda ph: [-4 + 3 * wave(2 * ph, 0.35), 0, 2 + 2 * wave(ph, 0.1)]),
        "forearm_right": wc(lambda ph: [2 * wave(2 * ph, 0.55), 0, 0]),
        "shirt_rag_back": wc(lambda ph: [10 + 5 * wave(2 * ph, 0.4), 0, -4 * wave(ph, 0.35)]),
        "rag_leg_left": wc(lambda ph: [10 + 8 * wave(ph, 0.45), 0, 0]),
        "rag_leg_right": wc(lambda ph: [10 + 8 * wave(ph, 0.95), 0, 0]),
        "collar": wc(lambda ph: [10 + 5 * wave(2 * ph, 0.4), 0, 3 * wave(ph, 0.3)]),
        "bandana_tail": wc(lambda ph: [16 + 6 * wave(2 * ph, 0.4), 0, 8 * wave(ph, 0.35)]),
        "kelp": wc(lambda ph: [8 * wave(2 * ph, 0.45), 0, 10 * wave(ph, 0.4)]),
        "rope_end": wc(lambda ph: [8 * wave(ph, 0.5), 0, -3 * wave(2 * ph, 0.3)]),
        "coral_head": wc(lambda ph: [3 * wave(2 * ph, 0.1), 0, 3 * wave(ph, 0.3)]),
        "coral_branch_out": wc(lambda ph: [0, 0, 4 * wave(ph, 0.4)]),
        "coral_head_tip": wc(lambda ph: [0, 0, 5 * wave(ph, 0.5)]),
        "coral_branch_in": wc(lambda ph: [0, 0, -4 * wave(ph, 0.45)]),
        "coral_tube": wc(lambda ph: [2 * wave(2 * ph, 0.2), 0, -2 * wave(ph, 0.4)]),
        "coral_fan": wc(lambda ph: [5 * wave(2 * ph, 0.2), 0, 3 * wave(ph, 0.35)]),
    }
    plant_walk(Rig(bones()), walk, {"leg_left": "shin_left", "leg_right": "shin_right"}, T, duty=0.54, stride=13.0,
               phases={"leg_left": 0.5, "leg_right": 0.0}, bend={"leg_left": 1, "leg_right": 1}, fold=46)
    # the front shirt tail rides on the right thigh, the trouser rags trail
    walk["shirt_rag_front"] = {"rotation": kf({
        float(t): [min(0.0, turn[0]) * 0.9 + 3 * wave(2 * float(t) / T, 0.4), 0, 4 * wave(float(t) / T, 0.3)]
        for t, turn in walk["leg_right"]["rotation"].items()})}

    # ---- attack: trident lunge. Anticipation: the right shoulder winds back, the elbow bends and
    # draws the trident back with the prongs a little up, weight on the back foot. Thrust: body
    # pitches forward, a big step of the left foot with a bent front knee, the root lunges 3.5 px,
    # the arm drives out straight and the trident comes level (chain about +4). Overshoot, then a slow heavy recovery. Offsets from the rest pose.
    # Timing (Java): the clip is triggered by the landed melee hit (UmrMobAnimationEvents) and the
    # action controller blends 2 ticks in, so the anticipation is short: draw back 0.1, thrust 0.2
    # (game tick 6), hold the extension, then the slow heavy recovery.
    A = 0.65
    t1, t2, t3 = 0.1, 0.2, 0.3

    def k(a, b, c):
        return {"rotation": kf({0: [0, 0, 0], t1: a, t2: b, t3: c, A: [0, 0, 0]})}
    swipe = {
        "arm_right": k([70, 0, 6], [46, 0, -2], [44, 0, 0]),
        "forearm_right": k([10, 0, 0], [28, 0, 0], [28, 0, 0]),
        "arm_left": k([16, 0, -10], [-8, 0, 4], [-6, 0, 2]),
        "forearm_left": k([12, 0, 0], [-8, 0, 0], [-6, 0, 0]),
        "body": k([-6, -18, 0], [14, 14, 0], [12, 10, 0]),
        "head": k([6, 15, 0], [-12, -12, 0], [-10, -8, 0]),
        "leg_left": k([8, 0, 0], [-30, 0, 0], [-26, 0, 0]),
        "shin_left": k([6, 0, 0], [20, 0, 0], [16, 0, 0]),
        "leg_right": k([-6, 0, 0], [18, 0, 0], [16, 0, 0]),
        "shin_right": k([8, 0, 0], [6, 0, 0], [6, 0, 0]),
        "bandana_tail": k([-8, 0, 4], [26, 0, -6], [18, 0, 0]),
        "collar": k([-6, 0, 0], [20, 0, 0], [14, 0, 0]),
        "shirt_rag_front": k([6, 0, 0], [-24, 0, 0], [-16, 0, 0]),
        "shirt_rag_back": k([-4, 0, 0], [18, 0, 0], [12, 0, 0]),
        "rag_leg_left": k([0, 0, 0], [14, 0, 0], [10, 0, 0]),
        "rag_leg_right": k([-6, 0, 0], [10, 0, 0], [6, 0, 0]),
        "kelp": k([-10, 0, 0], [20, 0, 6], [12, 0, 0]),
        "rope_end": k([-6, 0, 0], [16, 0, 0], [10, 0, 0]),
        "coral_fan": k([-6, 0, 4], [10, 0, -4], [6, 0, 0]),
        "coral_head": k([-4, 0, 0], [8, 0, 0], [5, 0, 0]),
        "coral_branch_out": k([0, 0, -4], [0, 0, 6], [0, 0, 3]),
        "coral_tube": k([-3, 0, 0], [6, 0, 0], [4, 0, 0]),
    }
    swipe["root"] = {"position": kf({0: [0, 0, 0], t1: [0, 0, 1.2], t2: [0, -1.0, -3.5], t3: [0, -0.9, -3.2], A: [0, 0, 0]})}
    # the arm comes back first, the trailing cloth a beat later (follow-through), feet re-plant last
    for name in ("bandana_tail", "collar", "shirt_rag_front", "shirt_rag_back", "kelp", "rope_end", "rag_leg_left", "rag_leg_right"):
        keys = {float(t): v for t, v in swipe[name]["rotation"].items()}
        keys[0.42] = [-0.35 * x for x in keys[t3]]
        swipe[name]["rotation"] = kf(keys)

    # ---- surge: raises the trident to the sky and roars to call the sea. Rise (0-0.32), the call
    # held with a tremble (0.32-0.9), a last draw back (0.98), then the trident is slammed forward
    # and down as the wave is released (Java: 22 ticks = 1.1 s), follow-through and settle.
    S = 1.45

    def tremble(base, amp, keys=(0.32, 0.45, 0.58, 0.71, 0.84)):
        return {t: [base[0] + (amp if n % 2 else -amp), base[1], base[2] + (amp * 0.6 if n % 2 else 0)] for n, t in enumerate(keys)}

    def hold(base, keys=(0.32, 0.84)):
        return {t: base for t in keys}
    surge = {
        "arm_right": {"rotation": kf({0: [0, 0, 0], **tremble([-38, 0, 8], 2), 0.98: [-46, 0, 10], 1.1: [30, 0, 0], 1.2: [32, 0, 0], S: [0, 0, 0]})},
        "forearm_right": {"rotation": kf({0: [0, 0, 0], **hold([14, 0, 0]), 0.98: [12, 0, 0], 1.1: [16, 0, 0], 1.2: [18, 0, 0], S: [0, 0, 0]})},
        "arm_left": {"rotation": kf({0: [0, 0, 0], **tremble([-56, 0, -24], 3), 0.98: [-64, 0, -26], 1.1: [36, 0, -6], 1.2: [40, 0, -4], S: [0, 0, 0]})},
        "forearm_left": {"rotation": kf({0: [0, 0, 0], **hold([12, 0, 0]), 0.98: [8, 0, 0], 1.1: [14, 0, 0], 1.2: [12, 0, 0], S: [0, 0, 0]})},
        "body": {"rotation": kf({0: [0, 0, 0], 0.32: [-8, 0, 0], 0.58: [-9, 0, 2], 0.84: [-8, 0, -2], 0.98: [-12, 0, 0], 1.1: [18, 0, 0], 1.2: [16, 0, 0], S: [0, 0, 0]})},
        "head": {"rotation": kf({0: [0, 0, 0], 0.32: [-14, 0, 0], 0.84: [-16, 0, 0], 0.98: [-10, 0, 0], 1.1: [4, 0, 0], S: [0, 0, 0]})},
        "leg_left": {"rotation": kf({0: [0, 0, 0], 0.32: [4, 0, -4], 0.98: [6, 0, -4], 1.1: [-24, 0, 0], 1.2: [-22, 0, 0], S: [0, 0, 0]})},
        "shin_left": {"rotation": kf({0: [0, 0, 0], 0.32: [-2, 0, 0], 0.98: [4, 0, 0], 1.1: [18, 0, 0], 1.2: [16, 0, 0], S: [0, 0, 0]})},
        "leg_right": {"rotation": kf({0: [0, 0, 0], 0.32: [-4, 0, 4], 0.98: [-6, 0, 4], 1.1: [16, 0, 0], 1.2: [14, 0, 0], S: [0, 0, 0]})},
        "shin_right": {"rotation": kf({0: [0, 0, 0], 0.32: [-2, 0, 0], 0.98: [6, 0, 0], 1.1: [6, 0, 0], S: [0, 0, 0]})},
        "root": {"position": kf({0: [0, 0, 0], 0.32: [0, 0.8, 0.5], 0.84: [0, 1.0, 0.5], 0.98: [0, 0.6, 1.0], 1.1: [0, -1.0, -2.5], 1.2: [0, -0.9, -2.3], S: [0, 0, 0]})},
        "bandana_tail": {"rotation": kf({0: [0, 0, 0], 0.32: [-22, 0, 8], 0.58: [-30, 0, -8], 0.84: [-24, 0, 8], 1.1: [30, 0, 0], 1.25: [10, 0, 0], S: [0, 0, 0]})},
        "collar": {"rotation": kf({0: [0, 0, 0], 0.32: [-14, 0, 4], 0.58: [-18, 0, -4], 0.84: [-14, 0, 4], 1.1: [22, 0, 0], 1.25: [8, 0, 0], S: [0, 0, 0]})},
        "shirt_rag_front": {"rotation": kf({0: [0, 0, 0], 0.32: [10, 0, 6], 0.58: [14, 0, -6], 0.84: [10, 0, 6], 1.1: [-20, 0, 0], 1.25: [-6, 0, 0], S: [0, 0, 0]})},
        "shirt_rag_back": {"rotation": kf({0: [0, 0, 0], 0.32: [-12, 0, -6], 0.58: [-16, 0, 6], 0.84: [-12, 0, -6], 1.1: [18, 0, 0], 1.25: [6, 0, 0], S: [0, 0, 0]})},
        "rag_leg_left": {"rotation": kf({0: [0, 0, 0], 0.45: [8, 0, 6], 0.84: [6, 0, -6], 1.1: [14, 0, 0], S: [0, 0, 0]})},
        "rag_leg_right": {"rotation": kf({0: [0, 0, 0], 0.45: [8, 0, -6], 0.84: [6, 0, 6], 1.1: [12, 0, 0], S: [0, 0, 0]})},
        "kelp": {"rotation": kf({0: [0, 0, 0], 0.32: [-20, 0, 10], 0.58: [-26, 0, -10], 0.84: [-20, 0, 10], 1.1: [24, 0, 0], 1.25: [8, 0, 0], S: [0, 0, 0]})},
        "rope_end": {"rotation": kf({0: [0, 0, 0], 0.45: [-10, 0, 6], 0.84: [-8, 0, -6], 1.1: [16, 0, 0], S: [0, 0, 0]})},
        "coral_fan": {"rotation": kf({0: [0, 0, 0], 0.32: [10, 0, 4], 0.98: [8, 0, 4], 1.1: [-12, 0, -4], 1.25: [4, 0, 0], S: [0, 0, 0]})},
        "coral_head": {"rotation": kf({0: [0, 0, 0], 0.32: [8, 0, 0], 0.98: [6, 0, 0], 1.1: [-10, 0, 0], 1.25: [3, 0, 0], S: [0, 0, 0]})},
        "coral_branch_out": {"rotation": kf({0: [0, 0, 0], 0.45: [0, 0, 6], 0.71: [0, 0, -5], 1.1: [0, 0, -7], S: [0, 0, 0]})},
        "coral_head_tip": {"rotation": kf({0: [0, 0, 0], 0.45: [0, 0, 8], 0.71: [0, 0, -6], 1.1: [0, 0, -8], S: [0, 0, 0]})},
        "coral_branch_in": {"rotation": kf({0: [0, 0, 0], 0.45: [0, 0, -6], 0.71: [0, 0, 5], 1.1: [0, 0, 6], S: [0, 0, 0]})},
        "coral_tube": {"rotation": kf({0: [0, 0, 0], 0.32: [6, 0, 0], 1.1: [-8, 0, 0], 1.25: [2, 0, 0], S: [0, 0, 0]})},
        "starfish": {"rotation": kf({0: [0, 0, 0], 0.45: [0, 0, 8], 0.71: [0, 0, -6], 1.1: [0, 0, 4], S: [0, 0, 0]})},
    }

    # Java: the wave is released 22 ticks after the trigger (+2 ticks blend = clip 1.0 s): the call
    # ends a little earlier, the last draw back is at 0.9 and the slam lands on 1.0.
    sw_pts = ((0, 0), (0.84, 0.78), (0.98, 0.9), (1.1, 1.0), (1.2, 1.1), (1.25, 1.16), (S, S))

    def sw(t):
        for (a, wa), (b, wb) in zip(sw_pts, sw_pts[1:]):
            if a <= t <= b:
                return round(wa + (wb - wa) * (t - a) / (b - a), 4)
        return t
    surge = {b: {ch: {f"{sw(float(t)):.4g}": v for t, v in keys.items()} for ch, keys in tr.items()} for b, tr in surge.items()}

    # ---- bend: arms sweep down and out, then push the water forward in a fan (elbows extend)
    bend = {
        "arm_left": {"rotation": kf({0: [0, 0, 0], 0.25: [52, 0, -24], 0.42: [-6, 0, -16], 0.55: [-4, 0, -12], 0.8: [0, 0, 0]})},
        "forearm_left": {"rotation": kf({0: [0, 0, 0], 0.25: [20, 0, 0], 0.42: [12, 0, 0], 0.55: [8, 0, 0], 0.8: [0, 0, 0]})},
        "arm_right": {"rotation": kf({0: [0, 0, 0], 0.25: [50, 0, 24], 0.42: [-2, 0, 16], 0.55: [-2, 0, 12], 0.8: [0, 0, 0]})},
        "forearm_right": {"rotation": kf({0: [0, 0, 0], 0.25: [24, 0, 0], 0.42: [8, 0, 0], 0.55: [6, 0, 0], 0.8: [0, 0, 0]})},
        "body": {"rotation": kf({0: [0, 0, 0], 0.25: [-8, 0, 0], 0.42: [10, 0, 0], 0.8: [0, 0, 0]})},
        "head": {"rotation": kf({0: [0, 0, 0], 0.25: [-6, 0, 0], 0.42: [4, 0, 0], 0.8: [0, 0, 0]})},
        "leg_left": {"rotation": kf({0: [0, 0, 0], 0.25: [-8, 0, -6], 0.42: [-10, 0, -6], 0.8: [0, 0, 0]})},
        "shin_left": {"rotation": kf({0: [0, 0, 0], 0.25: [8, 0, 0], 0.42: [10, 0, 0], 0.8: [0, 0, 0]})},
        "leg_right": {"rotation": kf({0: [0, 0, 0], 0.25: [6, 0, 6], 0.42: [8, 0, 6], 0.8: [0, 0, 0]})},
        "shin_right": {"rotation": kf({0: [0, 0, 0], 0.25: [4, 0, 0], 0.42: [4, 0, 0], 0.8: [0, 0, 0]})},
        "root": {"position": kf({0: [0, 0, 0], 0.25: [0, -0.6, 0], 0.42: [0, -0.6, -0.8], 0.8: [0, 0, 0]})},
        "bandana_tail": {"rotation": kf({0: [0, 0, 0], 0.25: [-10, 0, 0], 0.45: [18, 0, 0], 0.8: [0, 0, 0]})},
        "collar": {"rotation": kf({0: [0, 0, 0], 0.25: [-8, 0, 0], 0.45: [14, 0, 0], 0.8: [0, 0, 0]})},
        "shirt_rag_front": {"rotation": kf({0: [0, 0, 0], 0.25: [8, 0, 0], 0.45: [-12, 0, 0], 0.8: [0, 0, 0]})},
        "shirt_rag_back": {"rotation": kf({0: [0, 0, 0], 0.25: [-6, 0, 0], 0.45: [12, 0, 0], 0.8: [0, 0, 0]})},
        "kelp": {"rotation": kf({0: [0, 0, 0], 0.25: [-14, 0, 0], 0.45: [14, 0, 0], 0.8: [0, 0, 0]})},
        "coral_fan": {"rotation": kf({0: [0, 0, 0], 0.3: [8, 0, 0], 0.5: [-8, 0, 0], 0.8: [0, 0, 0]})},
    }

    # ---- hurt: a jolt back, the loose cloth and kelp flick
    hurt = {
        "body": {"rotation": kf({0: [0, 0, 0], 0.08: [-8, 6, 0], 0.18: [3, -3, 0], 0.3: [0, 0, 0]})},
        "head": {"rotation": kf({0: [0, 0, 0], 0.08: [-10, 4, 0], 0.3: [0, 0, 0]})},
        "arm_left": {"rotation": kf({0: [0, 0, 0], 0.08: [-12, 0, -4], 0.3: [0, 0, 0]})},
        "forearm_left": {"rotation": kf({0: [0, 0, 0], 0.12: [10, 0, 0], 0.3: [0, 0, 0]})},
        "arm_right": {"rotation": kf({0: [0, 0, 0], 0.08: [-8, 0, 4], 0.3: [0, 0, 0]})},
        "forearm_right": {"rotation": kf({0: [0, 0, 0], 0.12: [6, 0, 0], 0.3: [0, 0, 0]})},
        "root": {"position": kf({0: [0, 0, 0], 0.1: [0, 0, 0.8], 0.3: [0, 0, 0]})},
        "bandana_tail": {"rotation": kf({0: [0, 0, 0], 0.1: [-14, 0, 6], 0.2: [8, 0, -4], 0.3: [0, 0, 0]})},
        "collar": {"rotation": kf({0: [0, 0, 0], 0.1: [-10, 0, 0], 0.2: [6, 0, 0], 0.3: [0, 0, 0]})},
        "shirt_rag_front": {"rotation": kf({0: [0, 0, 0], 0.1: [-10, 0, 4], 0.2: [4, 0, 0], 0.3: [0, 0, 0]})},
        "kelp": {"rotation": kf({0: [0, 0, 0], 0.1: [12, 0, 6], 0.2: [-6, 0, 0], 0.3: [0, 0, 0]})},
        "coral_fan": {"rotation": kf({0: [0, 0, 0], 0.1: [8, 0, 0], 0.2: [-4, 0, 0], 0.3: [0, 0, 0]})},
    }

    # ---- death: like a vanilla mob it tips over sideways (90 degrees), the arms sag toward the
    # ground with slack elbows
    Dl = 1.0
    death = {
        "root": {"rotation": kf({0: [0, 0, 0], 0.15: [0, 0, 20], 0.35: [0, 0, 62], 0.55: [0, 0, 94], 0.68: [0, 0, 88], Dl: [0, 0, 90]}),
                 "position": kf({0: [0, 0, 0], 0.35: [0, 1, 0], 0.55: [0, 2, 0], Dl: [0, 2, 0]})},
        "arm_left": {"rotation": kf({0: [0, 0, 0], 0.4: [16, 0, 0], 0.7: [34, 0, 6], Dl: [32, 0, 6]})},
        "forearm_left": {"rotation": kf({0: [0, 0, 0], 0.4: [6, 0, 0], 0.7: [12, 0, 0], Dl: [12, 0, 0]})},
        "arm_right": {"rotation": kf({0: [0, 0, 0], 0.4: [12, 0, 0], 0.7: [26, 0, 0], Dl: [24, 0, 0]})},
        "forearm_right": {"rotation": kf({0: [0, 0, 0], 0.4: [6, 0, 0], 0.7: [12, 0, 0], Dl: [12, 0, 0]})},
        "head": {"rotation": kf({0: [0, 0, 0], 0.4: [10, 0, 0], 0.7: [6, 0, -10], Dl: [6, 0, -8]})},
        "leg_left": {"rotation": kf({0: [0, 0, 0], 0.4: [-10, 0, 0], Dl: [-6, 0, 0]})},
        "shin_left": {"rotation": kf({0: [0, 0, 0], 0.4: [8, 0, 0], Dl: [10, 0, 0]})},
        "leg_right": {"rotation": kf({0: [0, 0, 0], 0.4: [8, 0, 0], Dl: [4, 0, 0]})},
        "shin_right": {"rotation": kf({0: [0, 0, 0], 0.4: [4, 0, 0], Dl: [6, 0, 0]})},
        "bandana_tail": {"rotation": kf({0: [0, 0, 0], 0.4: [-10, 0, -10], 0.7: [0, 0, 30], Dl: [0, 0, 26]})},
        "collar": {"rotation": kf({0: [0, 0, 0], 0.4: [-6, 0, 0], 0.7: [0, 0, 18], Dl: [0, 0, 16]})},
        "kelp": {"rotation": kf({0: [0, 0, 0], 0.4: [-10, 0, 0], 0.7: [0, 0, 24], Dl: [0, 0, 20]})},
        "coral_fan": {"rotation": kf({0: [0, 0, 0], 0.6: [0, 0, 14], 0.75: [0, 0, 8], Dl: [0, 0, 10]})},
    }

    # Java: the three water bolts leave on the trigger tick, so the push comes quickly (0.22 s,
    # game tick ~6) after a short gather; the arms then sink back slowly.
    bw_pts = ((0, 0), (0.25, 0.12), (0.42, 0.22), (0.55, 0.32), (0.8, 0.65))

    def bw(t):
        for (a, wa), (b, wb) in zip(bw_pts, bw_pts[1:]):
            if a <= t <= b:
                return round(wa + (wb - wa) * (t - a) / (b - a), 4)
        return t
    bend = {b: {ch: {f"{bw(float(t)):.4g}": v for t, v in keys.items()} for ch, keys in tr.items()} for b, tr in bend.items()}

    # every hand-keyed action eases in and out of its poses (GeckoLib interpolates linearly)
    # overlapping action: cloth, kelp, rope and corals trail the body by a frame or two
    loose = ("bandana_tail", "collar", "shirt_rag", "rag_leg", "kelp", "rope_end", "coral_", "starfish")
    swipe, surge, bend, hurt = (lag_bones(c, loose, 0.05, n) for c, n in ((swipe, A), (surge, S), (bend, 0.65), (hurt, 0.3)))
    swipe, surge, bend, hurt, death = (ease_clip_bones(c) for c in (swipe, surge, bend, hurt, death))
    return {"idle": clip(P, idle, loop=True), "walk": clip(T, walk, loop=True), "attack": clip(A, swipe),
            "surge": clip(S, surge), "bend": clip(0.65, bend), "hurt": clip(0.3, hurt),
            "death": clip(Dl, death, loop="hold_on_last_frame")}


# ---------------------------------------------------------------------------------------- texture
SKIN = ["#235750", "#33776b", "#469583", "#5fb09a", "#8fd3bb"]              # wet teal, dark -> glint
SHIRT = ["#8f9a93", "#c3cbbd", "#e2e5d6", "#f1f1e6"]                        # faded white
NAVY = ["#1c2a50", "#2a3f72", "#3b5590"]                                    # Breton stripes
TROUS = ["#5d4c34", "#7d6946", "#98835a", "#b09a6e"]                       # sun-faded canvas
RED = ["#7e2028", "#ad3437", "#cc4a46", "#e06a5c"]
DOT = "#f6e9cd"
ROPE = ["#6f5532", "#a1814f", "#c8a86e", "#e3c88e"]
STAR = ["#b4501b", "#e07a2c", "#ffa24a", "#ffd892"]
KELP = ["#33601a", "#4d8526", "#6fae35", "#b9d45a"]
PINK = ["#b03f86", "#dc65a8", "#f48fc4", "#ffc9e4"]
BRAIN = ["#a9447a", "#e07fac", "#f7b0d0"]
FAN = ["#a8872a", "#dcbf3e", "#f6df62", "#fff4a8"]
TUBE = ["#141f5c", "#2c48b4", "#4568de", "#7f9cf6", "#b9ccff"]
SHELL = "#d9d3c0"
EYE = {"E": "#4fd9cf", "e": "#d6fff4"}                                       # full-bright (glowmask)
SOCKET = "#143a38"

# the face, two texels per pixel, from the outer edge to the middle (mirrored); rows 0-4 lie under the bandana
FACE = (
    "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "mmmmmmmm",
    "mddddddm",
    "mdHHHHdm",
    "mHHEEEHl",
    "mHEEeeHl",
    "mdHEEHml",
    "mmdddmll",
    "lmmmmmll",
    "llmmmmdd",
    "mlmmdddd",
    "mmllmmmm",
    "mmmlllll",
)
FACE_TONE = {"d": SKIN[1], "m": SKIN[2], "l": SKIN[3], "H": SOCKET}
BARNACLES = [("forearm_left", 7.6, 15.5, -0.5), ("shin_right", -2.6, 1.4, -2.2), ("arm_right", -7.4, 17, 0.6)]


def _skin(p, bone):
    d, _ = cell_spots(p, 2.6, salt=4)
    for b, *c in BARNACLES:
        r = math.dist(p, c)
        if b == bone and r < 0.8:
            return _c(SKIN[0] if r < 0.4 else SHELL)
    return _c(SKIN[3] if d < 0.27 else SKIN[2] if d < 0.72 else SKIN[1])


def _stripes(y: float, a: float, tone: int):
    """Breton stripes that sag a little round the body."""
    v = (y + 0.25 * math.sin(a * 0.9)) % 2.5
    return _c(NAVY[max(0, min(2, 1 + tone))] if v < 1 else SHIRT[max(0, min(3, 2 + tone))])


def _paint(kind, bone, p, n):
    x, y, z = p
    side = 1 if x > 0 else -1
    if kind == "head":
        if n[2] < -0.5 and -4.6 < z < -3.4:
            ch = pixels(FACE, p, 32, 4)
            if ch in "Ee":
                return _c(EYE[ch]), True
            return _c(FACE_TONE[ch])
        return _c(SKIN[3]) if z < -4.6 else _skin(p, bone)
    if kind == "skin":
        if bone.startswith("shin") and y < 1 and z < -2.4 and abs((x * 2) % 2 - 1) < 0.51 and n[2] < -0.5:
            return _c(SKIN[0] if math.floor(x * 2) % 2 else SKIN[3])
        return _skin(p, bone)
    if kind == "torso":
        a = around(p, 0, 0, 4)
        if z < 0 and y > 19 and abs(x) < (y - 19) * 0.55:                    # V neck
            return _c(SKIN[3] if abs(x) < 0.5 and y < 22 else SKIN[2])
        if z < 0 and y > 18.2 and abs(x) < (y - 18.2) * 0.55 + 0.4:
            return _c(NAVY[1])
        if y < 12.3:
            return _c(TROUS[2])
        if math.hypot(x + 2.2, y - 15.6) < 0.9 and z < 0:                    # a torn hole
            return _c(SKIN[1])
        return _stripes(y, a, folds(a, y, 2, 3.0))
    if kind == "sleeve":
        a = around(p, 6 * side, 0, 2.2)
        end = 18.5 + rag(a, 3 + side, 1.0, 1.2)
        return None if y < end else _stripes(y, a, folds(a, y, 3, 2.6))
    if kind == "collar":
        edge = min(4 - abs(x), y - 19)
        return _c(SHIRT[3] if 0.5 < edge < 1.0 else NAVY[1 + (folds(x, y, 2, 3) > 0)])
    if kind == "shirt_rag":
        return _stripes(y, x, folds(x, y, 5, 2))
    if kind in ("trousers", "cuff", "cuff_rag"):
        a = around(p, 2 * side, 0, 2.1)
        if kind == "cuff" and y < 2.5 + rag(a, 5 + side, 1.5, 1.2):
            return None
        if side < 0 and kind == "trousers" and z < 0 and -3.4 < x < -1.4 and 7.4 < y < 9.4:      # patch with stitches
            edge = min(x + 3.4, -1.4 - x, y - 7.4, 9.4 - y)
            return _c(SHIRT[2] if edge < 0.5 and math.floor(x * 2 + y * 2) % 2 else NAVY[2])
        return _c(TROUS[2 + folds(a, y, 6, 2.4)])
    if kind in ("wrap", "knot", "wrap_tail"):
        if kind == "wrap" and y < 32:
            u, v = around(p, 0, 0, 4.5) + 20, y + 0.08 * z
        else:
            u, v = x + 20, (z if kind == "wrap" else y) + 20
        u += 1.25 * (math.floor(v / 1.6) % 2)
        if abs(u % 2.5 - 1.25) < 0.5 and abs(v % 1.6 - 0.8) < 0.5:
            return _c(DOT)
        rim = kind == "wrap" and y + 0.08 * z < 29.9
        return _c(RED[1] if rim else RED[2 + folds(x if kind != "wrap" else around(p, 0, 0, 4.5), y, 2, 3)])
    if kind == "rope":
        a = around(p, 0, 0, 4.4) if bone == "belt" else (x + z)
        v = (a + y * 0.9) % 1.6
        return _c(ROPE[0] if v < 0.4 else ROPE[3] if 0.8 < v < 1.2 else ROPE[2])
    if kind == "star":
        d = math.hypot(x - 2, y - 17.6)
        a = (math.atan2(x - 2, y - 17.6) + 0.25) / (2 * math.pi / 5)
        k = abs(a % 1 - 0.5) * 2
        if n[2] > -0.5:
            return _c(STAR[1])
        return _c(STAR[3] if k > 0.8 and math.floor(d * 2) % 2 == 0 else STAR[2] if d < 0.95 + 1.9 * k ** 1.4 - 0.6 else STAR[1])
    if kind == "brain":
        v = math.sin(1.9 * x + 1.4 * math.sin(1.7 * y)) + math.sin(1.9 * y + 1.4 * math.sin(1.5 * x + z))
        return _c(BRAIN[0] if abs(v) < 0.28 else BRAIN[2] if abs(v) > 1 else BRAIN[1])
    if kind == "coral":
        d, _ = cell_spots(p, 1.4, salt=8)
        top = {"coral_head": 45, "coral_branch_out": 43, "coral_head_tip": 41.6, "coral_branch_in": 39.2}[bone]
        if y > top - 1.4 or abs(z) > 1.4:
            return _c(PINK[3])
        return _c(PINK[3] if d < 0.2 else PINK[2] if y > top - 5 else PINK[1])
    if kind == "tube":
        cx, cz, top = (-2.5, -1.5, 36.5) if z < 0.1 and x > -3.9 and y > 0 and abs(z + 1.5) < 1.5 else (-1.5, 1.3, 35) if x > -2.6 else (-3.5, 1.6, 33.5)
        if n[1] > 0.5:
            r = math.hypot(x - cx, z - cz)
            return _c(TUBE[0] if r < 0.75 else TUBE[4])
        return _c(TUBE[4] if y > top - 0.5 else TUBE[3] if math.floor(around(p, cx, cz, 1.1)) % 2 and y > top - 2.5 else TUBE[2] if y > top - 2 else TUBE[1])
    if kind == "fan":
        # ribs fan out from the foot, crossed by fine rings
        a, r = math.atan2(x + 5, y - 24), math.hypot(x + 5, y - 24)
        if n[2] and not _fan(x - 0.5, y + 0.5) or n[2] and not _fan(x + 0.5, y + 0.5):
            return _c(FAN[3])
        return _c(FAN[0] if abs((a * r * 0.9 + 0.4) % 1.8 - 0.4) < 0.28 else FAN[1] if r % 1.6 < 0.5 else FAN[2])
    # kelp: a pale midrib and darker edges
    u = abs(x - 6 - 0.5 * math.sin(y * 1.3))
    return _c(KELP[3] if u < 0.3 else KELP[2] if u < 0.9 else KELP[1])


SPEC = {
    "name": "Coral Drowned", "name_de": "Korallen-Ertrunkener", "faction": "Living",
    "summary": "Ein versunkener Matrose des tiefen Riffs, den das Meer sich geholt hat: rotes Seemannstuch, gestreiftes Hemd mit Matrosenkragen, zerrissene Hose und Seilgürtel, aus dem Kopf wächst eine verzweigte Korallenkrone, auf der Schulter ein Hornkorallenfächer, am Rücken eine Hirnkoralle, auf der Brust klebt ein Seestern, vom Arm tropft Seetang. Langsamer, unerbittlicher Wächter des Riffs mit traurig-wütendem Blick; ruft mit erhobenem Dreizack das Meer.",
    "abilities": ["Wasserbändigen: drei Wassergeschosse im Fächer", "Korallenwelle (Surge): hebt den Dreizack und ruft das Meer", "Dreizackstoss mit kräftigem Ausfallschritt", "Leuchtende Augen unter Wasser"],
    "sounds": ["coral_drowned/ambient", "coral_drowned/hurt", "coral_drowned/death", "coral_drowned/surge"],
    "triggers": ["surge", "bend"],
    "density": 2, "post_geo": finish, "details": light(1.1, 0.9, folds=True), "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2, 3),
    "materials": [("*", KINDS.material(_paint))],
}
