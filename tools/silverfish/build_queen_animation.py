"""Writes silverfish_queen.animation.json: the clips of the corrupted silverfish plus the queen's own attacks.

The shared clips (idle, walk, attack, hurt) are copied unchanged from silverfish_v08; run this again whenever that file changes.
    python tools/silverfish/build_queen_animation.py
"""
import copy
import json
from pathlib import Path

ANIMATIONS = Path(__file__).resolve().parents[2] / "src/main/mobs/endermite/resources/assets/usless_mobs/animations"
SOURCE = ANIMATIONS / "silverfish_v08.animation.json"
TARGET = ANIMATIONS / "silverfish_queen.animation.json"
PREFIX = "animation.corrupted_silverfish."
LEGS = [(pair, side) for pair in range(3) for side in (-1, 1)]
STEP = 0.05


def smooth(keys):
    """Cosine-eased samples every 0.05 s between the given poses {second: [x, y, z]}."""
    import math
    times = sorted(keys)
    samples = {}
    for start, end in zip(times, times[1:]):
        steps = max(1, round((end - start) / STEP))
        for i in range(steps):
            blend = (1 - math.cos(math.pi * i / steps)) / 2
            samples[round(start + (end - start) * i / steps, 4)] = [
                round(a + (b - a) * blend, 3) for a, b in zip(keys[start], keys[end])]
    samples[times[-1]] = list(keys[times[-1]])
    return {str(float(t)): {"vector": v, "easing": "linear"} for t, v in samples.items()}


def clip(length, tracks, hold=False):
    bones = {}
    for (bone, channel), keys in tracks.items():
        bones.setdefault(bone, {})[channel] = smooth(keys)
    return {"loop": "hold_on_last_frame" if hold else False, "animation_length": length, "bones": bones}


def legs(poses):
    """poses {second: [sweep, lift]}: every leg does the same, mirrored, the middle pair half as far."""
    tracks = {}
    for pair, side in LEGS:
        share = 0.6 if pair == 1 else 1.0
        tracks[(f"leg_{pair}_{side}", "rotation")] = {t: [0, side * sweep * share, side * lift * share]
                                                      for t, (sweep, lift) in poses.items()}
    return tracks


def mandibles(poses):
    return {(f"mandible_{side}", "rotation"): {t: [0, -side * angle, 0] for t, angle in poses.items()} for side in (-1, 1)}


def scramble(start, end, beat, sweep):
    """Digging legs: quick alternating strokes that begin and end at rest."""
    poses, t, sign = {start: (0, 0)}, start + beat, 1
    while t < end - beat / 2:
        poses[round(t, 4)] = (sign * sweep, 8)
        t, sign = t + beat, -sign
    poses[end] = (0, 0)
    return poses


def death():
    """4 s (BossDeath.TICKS): lifted off the ground nose up, legs hanging, she trembles harder until she bursts."""
    body, head, jaws, limbs = {0: [0, 0, 0]}, {0: [0, 0, 0]}, {0: 0}, {0: (0, 0)}
    for i in range(5, 41):
        t, sign = round(i * 0.1, 2), 1 if i % 2 else -1
        force = (t / 4) ** 1.5 * sign
        body[t], head[t] = [-22, 0, 9 * force], [-20, 10 * force, 0]
        jaws[t], limbs[t] = 34 + 6 * force, (16 * force, 24)
    return clip(4.0, {("root", "rotation"): body, ("head", "rotation"): head, **mandibles(jaws), **legs(limbs)}, hold=True)


def queen_clips():
    down = [0, -17, 0]
    clips = {
        "death": death(),
        # 1 s: she rears, then drills head first into the ground and stays below
        "burrow": clip(1.0, {
            ("root", "rotation"): {0: [0, 0, 0], 0.25: [-10, 0, 0], 0.6: [30, 0, 0], 1.0: [38, 0, 0]},
            ("root", "position"): {0: [0, 0, 0], 0.25: [0, 1, 0], 0.6: [0, -5, 0], 1.0: down},
            ("head", "rotation"): {0: [0, 0, 0], 0.25: [-16, 0, 0], 0.6: [18, 0, 0], 1.0: [18, 0, 0]},
            ("tail_tip", "rotation"): {0: [0, 0, 0], 0.4: [-12, 0, 0], 0.7: [12, 0, 0], 1.0: [0, 0, 0]},
            **mandibles({0: 0, 0.25: 24, 0.6: 0, 1.0: 0}), **legs(scramble(0, 1.0, 0.1, 24))}, hold=True),
        # 0.8 s: she shoots out of the ground nose up, hangs for a moment and lands heavily
        "emerge": clip(0.8, {
            ("root", "rotation"): {0: [-55, 0, 0], 0.15: [-48, 0, 0], 0.3: [-20, 0, 0], 0.45: [5, 0, 0], 0.8: [0, 0, 0]},
            ("root", "position"): {0: down, 0.15: [0, 7, 0], 0.3: [0, 6, 0], 0.45: [0, -0.5, 0], 0.8: [0, 0, 0]},
            ("head", "rotation"): {0: [-10, 0, 0], 0.2: [-18, 0, 0], 0.45: [14, 0, 0], 0.8: [0, 0, 0]},
            **mandibles({0: 0, 0.15: 34, 0.45: 0, 0.8: 0}),
            **legs({0: (0, -20), 0.2: (12, -26), 0.45: (0, 14), 0.8: (0, 0)})}),
        # 1.6 s: the forebody rises slowly and slams down at 0.95 s; the crystals run from there
        "volley": clip(1.6, {
            ("root", "rotation"): {0: [0, 0, 0], 0.7: [-26, 0, 0], 0.85: [-28, 0, 0], 0.95: [7, 0, 0], 1.6: [0, 0, 0]},
            ("root", "position"): {0: [0, 0, 0], 0.7: [0, 2.5, 1.5], 0.85: [0, 3, 1.5], 0.95: [0, -0.4, -1], 1.6: [0, 0, 0]},
            ("head", "rotation"): {0: [0, 0, 0], 0.7: [-20, 0, 0], 0.95: [18, 0, 0], 1.6: [0, 0, 0]},
            **mandibles({0: 0, 0.7: 30, 0.95: 0, 1.6: 0})}),
        # 4 s: she rears and spits crystals upwards, one jerk of head and forebody per crystal (every 5 ticks from
        # 0.6 s on, up to nine), then sinks back while they come down
        "rain": clip(4.0, {
            ("root", "rotation"): {0: [0, 0, 0], 0.45: [-24, 0, 0],
                                   **{round(0.6 + 0.25 * i + d, 3): [a, 0, (1 if i % 2 else -1) * b] for i in range(9)
                                      for d, a, b in ((0, -38, 3), (0.13, -28, 0))},
                                   3.0: [-24, 0, 0], 3.5: [4, 0, 0], 4.0: [0, 0, 0]},
            ("root", "position"): {0: [0, 0, 0], 0.45: [0, 2.6, 1.5], 2.9: [0, 2.6, 1.5], 3.5: [0, -0.5, 0], 4.0: [0, 0, 0]},
            ("head", "rotation"): {0: [0, 0, 0], 0.45: [-14, 0, 0],
                                   **{round(0.6 + 0.25 * i + d, 3): [a, 0, 0] for i in range(9) for d, a in ((0, -36), (0.13, -16))},
                                   3.0: [-14, 0, 0], 3.5: [12, 0, 0], 4.0: [0, 0, 0]},
            **mandibles({0: 0, 0.45: 12, **{round(0.6 + 0.25 * i + d, 3): a for i in range(9) for d, a in ((0, 36), (0.13, 14))},
                         3.2: 0, 4.0: 0}),
            ("tail_tip", "rotation"): {0: [0, 0, 0], 0.45: [16, 0, 0], 2.9: [16, 0, 0], 3.5: [-6, 0, 0], 4.0: [0, 0, 0]}}),
        # 1.2 s: her rear rises off the ground, shakes, swells twice and lets the brood out at 0.6 s
        "brood": clip(1.2, {
            ("root", "rotation"): {0: [0, 0, 0], 0.3: [15, 0, 4], 0.45: [15, 0, -4], 0.55: [18, 0, 0], 0.66: [-7, 0, 0], 0.9: [-3, 0, 0], 1.2: [0, 0, 0]},
            ("root", "position"): {0: [0, 0, 0], 0.3: [0, 1.6, 0], 0.55: [0, 2.0, 0], 0.66: [0, -0.4, -1], 1.2: [0, 0, 0]},
            ("segment_3", "rotation"): {0: [0, 0, 0], 0.35: [-14, 0, 0], 0.55: [-18, 0, 0], 0.66: [8, 0, 0], 1.2: [0, 0, 0]},
            ("segment_4", "scale"): {0: [1, 1, 1], 0.25: [1.3, 1.3, 1.1], 0.4: [1.05, 1.05, 1], 0.6: [1.55, 1.55, 1.15], 0.85: [1, 1, 1], 1.2: [1, 1, 1]},
            ("head", "rotation"): {0: [0, 0, 0], 0.4: [12, 0, 0], 1.2: [0, 0, 0]}}),
        # 1.8 s: at half health her shell bursts at 1.0 s; she rears up, shrieks and shakes
        "frenzy": clip(1.8, {
            ("root", "rotation"): {0: [0, 0, 0], 0.4: [12, 0, 0], 0.7: [6, 0, 5], 0.85: [6, 0, -5], 1.0: [-34, 0, 0],
                                   1.1: [-34, 0, 6], 1.2: [-34, 0, -6], 1.3: [-32, 0, 6], 1.4: [-30, 0, -4], 1.8: [0, 0, 0]},
            ("root", "position"): {0: [0, 0, 0], 0.4: [0, -1, 0], 0.85: [0, -1, 0], 1.0: [0, 4, 2], 1.4: [0, 3.5, 2], 1.8: [0, 0, 0]},
            ("head", "rotation"): {0: [0, 0, 0], 0.4: [20, 0, 0], 1.0: [-22, 0, 0], 1.4: [-20, 0, 0], 1.8: [0, 0, 0]},
            **mandibles({0: 0, 0.85: 0, 1.0: 38, 1.4: 34, 1.8: 0})}),
        # 1.7 s: she came up under nothing: dazed, flat on the ground, legs spread
        "stagger": clip(1.7, {
            ("root", "rotation"): {0: [0, 0, 0], 0.2: [6, 0, 6], 0.6: [4, 0, -5], 1.0: [4, 0, 4], 1.35: [2, 0, 0], 1.7: [0, 0, 0]},
            ("root", "position"): {0: [0, 0, 0], 0.2: [0, -1.4, 0], 1.35: [0, -1.4, 0], 1.7: [0, 0, 0]},
            ("head", "rotation"): {0: [0, 0, 0], 0.2: [16, 0, 0], 0.6: [18, 12, 0], 1.0: [18, -12, 0], 1.35: [8, 0, 0], 1.7: [0, 0, 0]},
            **mandibles({0: 0, 0.2: 18, 1.35: 14, 1.7: 0}),
            **legs({0: (0, 0), 0.2: (0, 16), 1.35: (0, 14), 1.7: (0, 0)})})}
    return {PREFIX + name: value for name, value in clips.items()}


def build():
    animation = copy.deepcopy(json.loads(SOURCE.read_text(encoding="utf-8")))
    animation["animations"].update(queen_clips())
    return json.dumps(animation, separators=(",", ":")) + "\n"


if __name__ == "__main__":
    TARGET.write_text(build(), encoding="utf-8")
    print(TARGET)
