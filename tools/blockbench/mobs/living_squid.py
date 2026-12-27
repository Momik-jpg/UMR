"""Living Squid: European common squid (Loligo) in deep blue, on the realistic Architeuthis
skeleton of giant_squid at 0.7x (body 2.6 blocks = hitbox 2.60 x 1.30), but
like the vanilla squid with eight equal, evenly fanned arms and no long feeding tentacles
(giant_squid.common_bones / common_clips). Texture: the shared squid skin
(_squid_paint.py) at 2 texels per model pixel, vanilla squid blues.
Passive; swims with a mantle pulse, fin beat and arm wave.
"""
from __future__ import annotations

from mobs import giant_squid as base

SPEC = {
    "name": "Living Squid", "name_de": "Lebendiger Tintenfisch", "faction": "Living", "density": 2, "post_geo": base.finish,
    "summary": "Friedlicher Kalmar nach dem Vorbild des Gemeinen Kalmars: schlanker Mantel mit Rautenflossen, helle Rückenzeichnung, flieht bei Gefahr mit Rückstoss.",
    "abilities": ["Friedlich", "Rückstoss-Schwimmen mit Mantelpuls", "Flossenschlag beim Gleiten", "Flieht bei Treffern"],
    "sounds": [],
    "bones": base.common_bones, "clips": base.common_clips, "scale": 0.7, "bounds": (5, 2),
    "materials": base.squid_materials("living_squid", common=True),
    "details": base.SQUID_LIGHT, "min_contrast": base.CONTRAST,
}
