"""King Slime (king_schleim): royal-blue jelly king; keeps the original crown bone verbatim
(per-face UVs 60..64 used by KingSlimeCrownUv + crown_band.png).
"""
from __future__ import annotations

from umr_mob import SHEET_TWEAKS, sheet_mat

SHEET_TWEAKS["king_slime"] = {"autocontrast": 3.0}  # jelly study is soft; spread it

import json
from pathlib import Path

from umr_mob import clip, kf
from mobs import _slime

ROYAL = ["#050b2e", "#0d1f66", "#1e3fae", "#3a6be0", "#86b4ff"]
CROWN = Path(__file__).resolve().parents[3] / "Modelle" / "Blockbench" / "king_slime" / "crown_bone.json"


WEIGHT = 1.3  # the big king settles slower and overshoots less


def post_geo(geo: dict) -> None:
    """Append the crown (own texture king_slime_crown.png, built by tools/blockbench/king_slime_crown.py)."""
    geo["minecraft:geometry"][0]["bones"].append(json.loads(CROWN.read_text(encoding="utf-8")))


def _sample(keys: dict, t: float) -> list[float]:
    return _slime._at({float(k): v for k, v in keys.items()}, t)


def _crown(body: dict, lag: list | None = None, spin: list | None = None) -> dict:
    """The crown is a child of the jelly body (runtime geometry). Counter-scale it key by key so the gold
    stays rigid while the jelly squashes; it still rides the top face and follows the body's tilt.
    ``lag``: eased world-space offset (overlap: the heavy crown trails the jelly), divided by the body
    scale because a child's translation is scaled by its parent. ``spin``: Y only - a tilt under a
    non-uniform parent scale would shear the crown."""
    lag_k = _slime.track(lag) if lag else {}
    spin_k = _slime.track(spin) if spin else {}
    times = sorted({float(t) for t in body["scale"]} | set(lag_k) | set(spin_k))
    sc, pos, rot = {}, {}, {}
    for t in times:
        s = _sample(body["scale"], t)
        sc[t] = [1 / v for v in s]
        d = _slime._at(lag_k, t) if lag_k else [0, 0, 0]
        pos[t] = [d[i] / s[i] for i in range(3)]
        rot[t] = [0, (_slime._at(spin_k, t)[0] if spin_k else 0), 0]
    out = {"scale": kf(sc)}
    if lag_k:
        out["position"] = kf(pos)
    if spin_k:
        out["rotation"] = kf(rot)
    return out


def clips() -> dict:
    c = _slime.clips(WEIGHT, pivot=7, puddle=1.5)
    b = lambda n: c[n]["bones"]["body"]
    c["idle"]["bones"]["crown"] = _crown(b("idle"))
    # the heavy crown lags behind the launch (sinks into the top), floats a hair at the apex
    c["jump"]["bones"]["crown"] = _crown(b("jump"), lag=[(0, [0, -0.5, 0]), (0.1, [0, -0.9, 0], "out"),
                                                       (0.28, [0, 0.5, 0]), (0.44, [0, 0.1, 0]), (0.6, [0, -0.5, 0])])
    L = c["land"]["animation_length"] / 0.6
    c["land"]["bones"]["crown"] = _crown(b("land"), lag=[(0, [0, 0, 0]), (0.09 * L, [0, 0.8, 0], "out"),
                                                        (0.17 * L, [0, -0.8, 0], "in"), (0.28 * L, [0, 0.4, 0], "out"),
                                                        (0.42 * L, [0, 0, 0]), (0.6 * L, [0, 0, 0])])
    c["death"] = death_clip()
    c.update(attack_clips())
    return c


def death_clip() -> dict:
    """The king melts: every quarter of a second a glob runs off him (KingSlimeEntity.playDeath) and he is smaller, until the
    crown drops into the puddle at 3 s and bounces."""
    scale, tilt, melted = [(0, _slime.vol(1))], [(0, [0, 0, 0])], 2.9
    globs = 11
    for i in range(1, globs + 1):
        done = i / globs
        t = round(melted * done, 3)
        high, wide = 1 - 0.9 * done ** 1.3, 1 - 0.1 * done + 0.32 * done ** 3
        scale += [(round(t - 0.13, 3), [wide * 0.93, high + 0.13, wide * 0.93]), (t, [wide * 1.04, high, wide * 1.04])]
        tilt.append((t, [0, 0, (5 if i % 2 else -5) * (1 - done)]))
    body = _slime.body_channels([*scale, (3.3, [1.27, 0.09, 1.27]), (4.0, [1.3, 0.07, 1.3])], [*tilt, (4.0, [0, 0, 0])])
    lag = [(0, [0, 0, 0]), (2.4, [0, 0, 0]), (2.8, [0, 1.2, 0]), (3.0, [0, -0.3, 0], "in"), (3.12, [0.2, 1.6, 0], "out"), (3.24, [0.4, -0.3, 0], "in"),
           (3.32, [0.5, 0.5, 0], "out"), (3.4, [0.5, -0.3, 0], "in"), (4.0, [0.5, -0.3, 0])]
    return clip(4.0, {"body": body, "crown": _crown(body, lag=lag)}, loop="hold_on_last_frame")


def attack_clips() -> dict:
    """Clips the server triggers (KingSlimeEntity, controller "action"); all begin and end in the rest pose."""
    vol, still = _slime.vol, [(0, [0, 0, 0]), (0.4, [0, 0, 0])]
    # slam: presses itself flat and trembles until the server's leap cuts in (warning 16 to 32 ticks)
    tremble = [(round(0.55 + i * 0.05, 2), vol(0.6 if i % 2 else 0.64), "lin") for i in range(24)]
    slam = _slime.body_channels([(0, vol(1)), (0.12, vol(1.06), "out"), (0.45, vol(0.62)), *tremble, (2.0, vol(1))],
                                [(0, [0, 0, 0]), (0.45, [4, 0, 0]), (1.7, [4, 0, 0]), (2.0, [0, 0, 0])])
    # leap: snaps up into a long stretch
    leap = _slime.body_channels([(0, vol(1)), (0.1, vol(1.42), "out"), (0.45, vol(1))], still)
    # burst: swells for 1 s, then throws everything off (spikes, shockwave)
    burst = _slime.body_channels(
        [(0, vol(1)), (0.3, [1.08, 1.0, 1.08]), (0.45, [1.05, 0.98, 1.05]), (0.7, [1.16, 1.06, 1.16]), (0.8, [1.13, 1.04, 1.13]),
         (0.95, [1.24, 1.12, 1.24]), (1.05, vol(0.74), "in"), (1.2, vol(1.12), "out"), (1.32, vol(0.95)), (1.45, vol(1))],
        [(0, [0, 0, 0]), (0.95, [-3, 0, 0]), (1.05, [3, 0, 0]), (1.45, [0, 0, 0])])
    # roar: rears up and shakes from side to side (new phase, shield, summoned slimes)
    roar = _slime.body_channels([(0, vol(1)), (0.2, vol(0.84)), (0.45, vol(1.2), "out"), (1.05, vol(1.16)), (1.25, vol(0.92)), (1.4, vol(1))],
                                [(0, [0, 0, 0]), (0.2, [5, 0, 0]), (0.45, [-9, 0, 0]), (0.57, [-9, 0, 6]), (0.69, [-9, 0, -6]),
                                 (0.81, [-9, 0, 5]), (0.93, [-9, 0, -4]), (1.05, [-8, 0, 0]), (1.4, [0, 0, 0])])
    lengths = {"slam_charge": (2.0, slam), "leap": (0.45, leap), "burst": (1.45, burst), "roar": (1.4, roar)}
    return {name: clip(length, {"body": body, "crown": _crown(body)}) for name, (length, body) in lengths.items()}


SPEC = {
    "locked": "Andrins freigegebene Schleim-Kunst (Grafiken/entity) ist die Laufzeit; nur auf ausdrücklichen Wunsch ersetzen",
    "name": "King Slime", "name_de": "Königsschleim", "faction": "Slime", "boss": True,
    "summary": "Königsblauer Riesenschleim mit Goldkrone; springt wuchtig und teilt sich in kleinere Schleime.",
    "abilities": ["Wuchtige Sprünge", "Stachelsalve und Schockwelle", "Teilt sich beim Tod", "Krone als Beute (Curios)"],
    "sounds": [], "texture_name": "king_slime_geo",
    "density": 2, "game_uv": False, "bones": _slime.bones, "clips": clips, "post_geo": post_geo, "verbatim_bones": ["crown"], "install_animation_when_locked": True, "scale": 1.0, "bounds": (8, 8),
    "materials": [("*", sheet_mat("king_slime", {"up": 0, "down": 2, "north": 3, "*": 1}, fit=(3,), fit_faces=("north",)))],
}
