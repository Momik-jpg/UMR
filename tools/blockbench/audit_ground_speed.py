"""Ground speed of the planted feet in every walk/run/sneak clip (blocks per second at playback rate 1.0).

The value belongs into the entity's ``umrClipGroundSpeed``: the renderer then plays the clip at
``real speed / clip speed`` and the feet stay where they touch the ground (see UmrGait). For every foot (a bone
whose cubes reach the ground in the rest pose) the clip is sampled; while the sole is within ``STANCE`` pixels of its
lowest point it counts as planted and its backward speed is measured.

Usage: python tools/blockbench/audit_ground_speed.py [mob_id[:render_scale] ...]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "src/main/resources/assets/usless_mobs"
SAMPLES = 240
STANCE = 0.2
WALKERS = {"living_llama": 1.0, "living_strider": 1.0, "rooted_husk": 1.0, "frost_stray": 1.0, "coral_drowned": 1.0,
           "living_axolotl": 1.0, "living_ocelot": 1.2, "living_panda": 1.0, "living_polar_bear": 1.0,
           "web_cave_spider": 0.7, "witch_hound": 1.0, "living_pig": 1.0,
           "living_cow": 1.0, "living_sheep": 1.0, "living_chicken": 0.8, "caravan_trader": 0.94,
           "storm_steed": 1.0, "living_wolf": 1.0, "living_mooshroom": 1.0, "grave_steed": 1.0, "mirror_mage": 0.94}


def rotation(degrees) -> np.ndarray:
    """Bedrock rotation (x, z negated, order Z * Y * X) in the coordinates of the geo file."""
    x, y, z = np.radians([-degrees[0], degrees[1], -degrees[2]])
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rz @ ry @ rx


def channel(keys, time: float, default) -> np.ndarray:
    if keys is None:
        return np.array(default, float)
    if not isinstance(keys, dict):
        return np.array(keys if isinstance(keys, list) else [keys] * 3, float)
    if "vector" in keys:
        return np.array(keys["vector"], float)
    frames = sorted((float(t), v.get("vector", v.get("post")) if isinstance(v, dict) else v) for t, v in keys.items())
    times = [t for t, _ in frames]
    values = np.array([v for _, v in frames], float)
    return np.array([np.interp(time, times, values[:, i]) for i in range(3)])


def pose(bones: dict, clip: dict, time: float) -> dict:
    """World matrix (3x4) per bone at ``time``."""
    out: dict = {}

    def matrix(name: str):
        if name in out:
            return out[name]
        bone = bones[name]
        keys = clip.get("bones", {}).get(name, {})
        pivot = np.array(bone.get("pivot", [0, 0, 0]), float)
        turn = rotation(np.array(bone.get("rotation", [0, 0, 0]), float) + channel(keys.get("rotation"), time, [0, 0, 0]))
        move = channel(keys.get("position"), time, [0, 0, 0])
        offset = pivot + move - turn @ pivot
        if bone.get("parent") in bones:
            parent_turn, parent_offset = matrix(bone["parent"])
            turn, offset = parent_turn @ turn, parent_turn @ offset + parent_offset
        out[name] = (turn, offset)
        return out[name]

    for name in bones:
        matrix(name)
    return out


def feet(bones: dict) -> dict[str, np.ndarray]:
    """Bottom corners of the lowest cube of every bone that touches the ground at rest."""
    rest = pose(bones, {}, 0.0)
    found = {}
    for name, bone in bones.items():
        if re.search(r"tail|root|body|head|frill|gill|jaw|beard|robe|cloth|kelp|vine", name):
            continue
        corners = []
        for cube in bone.get("cubes", []):
            origin, size = np.array(cube["origin"], float), np.array(cube["size"], float)
            corners += [origin + size * [i & 1, i >> 1 & 1, i >> 2 & 1] for i in range(8)]
        if not corners:
            continue
        turn, offset = rest[name]
        world = np.array(corners) @ turn.T + offset
        low = world[:, 1].min()
        if low < 0.75:
            found[name] = np.array(corners)[world[:, 1] < low + 0.05]
    return found


def clip_speeds(mob: str, scale: float) -> dict[str, float]:
    """Blocks per second for every walk/run/sneak clip of a mob."""
    return {name: speed for name, speed, _ in _measure(mob, scale)}


def measure(mob: str, scale: float) -> list[str]:
    return [f"{mob:18} {name:6} {speed:6.2f} blocks/s  ({details})" for name, speed, details in _measure(mob, scale)]


def _measure(mob: str, scale: float) -> list[tuple[str, float, str]]:
    geometry = json.loads((ASSETS / f"geo/{mob}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"][0]
    bones = {bone["name"]: bone for bone in geometry["bones"]}
    clips = json.loads((ASSETS / f"animations/{mob}.animation.json").read_text(encoding="utf-8"))["animations"]
    soles = feet(bones)
    lines = []
    for full_name, clip in clips.items():
        name = full_name.rsplit(".", 1)[1]
        if name not in ("walk", "run", "sneak"):
            continue
        length = float(clip["animation_length"])
        times = np.linspace(0.0, length, SAMPLES, endpoint=False)
        poses = [pose(bones, clip, t) for t in times]
        speeds, spreads, lows = [], [], []
        for foot, corners in soles.items():
            path = np.array([(corners @ p[foot][0].T + p[foot][1]) for p in poses])
            height, along = path[:, :, 1].min(axis=1), path[:, :, 2].mean(axis=1)
            planted = height <= height.min() + STANCE
            speed = ((np.roll(along, -1) - along) / (length / SAMPLES))[planted]
            lows.append(height.min())
            speeds.append(np.median(speed))
            spreads.append(np.median(np.abs(speed - np.median(speed))))
        lines.append((name, float(np.median(speeds)) * scale / 16.0,
                     f"per foot {np.round(np.array(speeds) * scale / 16.0, 2).tolist()}, "
                     f"uneven {np.mean(spreads) * scale / 16.0:.2f}, lowest sole {min(lows):.2f} px, highest low {max(lows):.2f}"))
    return lines


def main() -> int:
    asked = dict((a.split(":")[0], float(a.split(":")[1]) if ":" in a else WALKERS.get(a, 1.0)) for a in sys.argv[1:])
    for mob, scale in (asked or WALKERS).items():
        print("\n".join(measure(mob, scale)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
