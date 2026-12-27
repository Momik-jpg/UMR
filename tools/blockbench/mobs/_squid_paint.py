"""Skin of all squids on the giant_squid skeleton (rebuilt 27.12.2026).

Every texel is coloured by its place on the animal, so markings flow over the cubes of the round body:
* skin: dark back, red (or blue, teal) flanks and a pale belly with soft wavy borders,
* chromatophores: a few round spots, dense on the back, none on the belly,
* fins: a rounded lobe with a pale margin and faint muscle lines,
* eye: a thin silver ring around a big round pupil with one glint,
* arms: skin outside, pale inside with two staggered rows of round suckers.
Glow palettes turn spots, suckers and a dotted line along the flank into light organs.
"""
from __future__ import annotations

import math

from surface import hash01, hexc, surface_material

EYE = (10.0, -1.0, 2.5)  # y, z, radius of the eye on both sides
AXIS_Y = 10.0

PALETTES = {
    # Architeuthis dux: maroon back, red flanks, pink-cream belly
    "giant_squid": dict(
        back="#7c2a30", flank="#a8443f", side="#cf7a69", belly="#f3d6c8", spot="#5a1b23", inner="#eab9aa",
        sucker="#fbeee4", cup="#a8443f", fin="#b95249", fin_edge="#eab09f", beak="#4a2e1c",
        ring="#d9dfdf", iris="#5b2a2a", pupil="#0a0608", glint="#ffffff"),
    # glowing deep-sea variant of the giant squid (25 % of spawns): navy skin, cyan light organs
    "giant_squid_glow": dict(
        back="#132650", flank="#1f3f74", side="#3a6a9e", belly="#9cc4de", spot="#7af8ff", inner="#4a7eb0",
        sucker="#b8fff2", cup="#1f3f74", fin="#28508a", fin_edge="#7af8ff", beak="#0b1630",
        ring="#7af8ff", iris="#123a5a", pupil="#020409", glint="#ffffff", glow=True),
    # common squid (Loligo) in the vanilla squid blues
    "living_squid": dict(
        back="#2f4f68", flank="#47708b", side="#7ba0b5", belly="#d3e2e8", spot="#213c52", inner="#a9c3d0",
        sucker="#eef6f8", cup="#5d7f95", fin="#5a8199", fin_edge="#b4ced9", beak="#5a3a30",
        ring="#e3ebee", iris="#2b4b61", pupil="#070b10", glint="#ffffff"),
    # vanilla glow squid teals with bright cyan light organs
    "living_glow_squid": dict(
        back="#0d6362", flank="#1a8784", side="#46b3a9", belly="#b2ece0", spot="#8ffff0", inner="#5cc7ba",
        sucker="#d6fff4", cup="#1a8784", fin="#23938e", fin_edge="#8ffff0", beak="#074746",
        ring="#9ffff0", iris="#0c5e5e", pupil="#021514", glint="#ffffff", glow=True),
    # giant glow squid (Taningia, Watasenia): abyssal blue-green with lure lights on the arm tips
    "giant_glow_squid": dict(
        back="#0a2c40", flank="#134a5e", side="#2a7c86", belly="#86c4c0", spot="#3df2e2", inner="#2f8088",
        sucker="#9ffcef", cup="#0c3046", fin="#17566a", fin_edge="#3df2e2", beak="#051624",
        ring="#62fff0", iris="#0c3046", pupil="#010409", glint="#ffffff", glow=True, lure=True),
}


def _spots(a: float, z: float, cell: float, keep: float, r: float, salt: int) -> bool:
    """Round spots on the unrolled skin (a = way round the body, z = along it)."""
    i0, j0 = math.floor(a / cell), math.floor(z / cell)
    for i in (i0 - 1, i0, i0 + 1):
        for j in (j0 - 1, j0, j0 + 1):
            if hash01(i + 90, j + 90, salt) < keep:
                ca = (i + 0.25 + 0.5 * hash01(i + 90, j + 90, salt, 1)) * cell
                cz = (j + 0.25 + 0.5 * hash01(i + 90, j + 90, salt, 2)) * cell
                if math.hypot(a - ca, z - cz) < r * (0.75 + 0.5 * hash01(i + 90, j + 90, salt, 3)):
                    return True
    return False


def painter(mob_id: str, half_height, half_width, fin_edge, arm_axes):
    """``half_height(z)``/``half_width(z)``: body outline, ``fin_edge(z)``: outer edge of the fin,
    ``arm_axes``: bone name -> (x, y, inward unit vector, first z, last z of the whole arm)."""
    c = {k: hexc(v) if isinstance(v, str) else v for k, v in PALETTES[mob_id].items()}
    glow = c.get("glow", False)

    def skin(x, y, z):
        h = max(1.0, half_height(z))
        v = (y - AXIS_Y) / h
        wob = 0.10 * math.sin(z * 0.55) + 0.05 * math.sin(z * 1.3 + 1)
        a = math.atan2(y - AXIS_Y, abs(x)) * max(2.0, half_width(z)) + (40 if x < 0 else 0)
        if glow:
            if abs(v - 0.02) < 0.5 / h and 5 < z and math.floor(z / 1.5) % 2 == 0:
                return c["spot"], True                 # a dotted line of light organs along the flank
            if v > 0.3 and _spots(a, z, 3.6, 0.6, 0.6, 7):
                return c["spot"], True
        elif v > 0.05 + wob and _spots(a, z, 2.6 if v > 0.5 else 3.2, 0.62, 0.62, 7):
            return c["spot"]
        return c["back"] if v > 0.52 + wob else c["flank"] if v > 0.0 + wob else c["side"] if v > -0.42 + wob else c["belly"]

    def fin(x, z):
        ax, e = abs(x), fin_edge(z)
        if ax > e:
            return None
        if ax > e - 1.0 or ax > fin_edge(z - 0.75) - 0.25 or ax > fin_edge(z + 0.75) - 0.25:
            return c["fin_edge"], glow
        return c["flank"] if (z - 0.35 * ax) % 3 < 0.5 else c["fin"]

    def limb(name, x, y, z, n):
        if n[2] > 0.5:
            return c["flank"]
        cx, cy, (ix, iy), z0, z1 = arm_axes[name]
        club = name.endswith("_club")
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy) or 1.0
        inward = (dx * ix + dy * iy) / d
        across = -dx * iy + dy * ix
        s = z0 - z                                     # way along the arm from the crown
        if c.get("lure") and (name.endswith("_d") or club) and z < z1 + 2:
            return (c["glint"] if n[2] < -0.5 else c["spot"]), True
        if n[0] * ix + n[1] * iy > 0.5 and inward > 0.45:
            pitch, r = (2.0, 0.8) if club else (2.0, 0.62) if d > 1 or not name.startswith("tentacle") else (5.0, 0.5)
            row = 1 if across > 0 else -1
            off = 0.75 if d > 0.9 else 0.0
            t = (s + (pitch / 2 if row > 0 and off else 0)) % pitch - pitch / 2
            q = math.hypot(t, across - row * off)
            if club and q < 0.3:
                return c["cup"]
            return (c["sucker"], glow) if q < r else c["inner"]
        if inward > 0.2:
            return c["side"]
        if glow and inward < -0.85 and math.floor(s / 1.5) % 4 == 0:
            return c["spot"], True
        return c["back"] if inward < -0.75 and not glow else c["flank"]

    def eye(y, z):
        r = math.hypot(y - EYE[0], z - EYE[1])
        return (c["ring"], glow) if r > EYE[2] - 0.75 else c["iris"]

    def paint(name, p, n):
        x, y, z = p
        if name.startswith("pupil_"):
            return c["pupil"] if math.hypot(y - EYE[0], z - EYE[1]) < 1.6 else None
        if name.startswith("glint_"):
            return c["glint"], True
        if name.startswith("eye_"):
            return eye(y, z) if abs(n[0]) > 0.5 else c["back"]
        if name.startswith("eyelid_"):
            return c["back"] if "upper" in name else c["side"]
        if name == "beak":
            return c["beak"]
        if name == "siphon":
            return c["cup"] if n[2] > 0.5 else c["side"]
        if name.startswith("fin_"):
            return fin(x, z)
        if name.startswith(("arm_", "tentacle_")):
            return limb(name, x, y, z, n)
        if name == "body" and n[2] < -0.5 and math.hypot(x, y - AXIS_Y) < 3:
            return c["inner"]
        return skin(x, y, z)

    return surface_material(paint)
