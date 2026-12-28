"""Celestial Slime: violet night-sky jelly with star sparkles and glowing eyes.

Locked art: only the clips are installed. They are authored for the runtime geometry (body pivot on the
bottom face, pivot=0), not for the toolkit preview cube from _slime.bones."""
from __future__ import annotations

from umr_mob import SHEET_TWEAKS, clip, sheet_mat

SHEET_TWEAKS["celestial_slime"] = {"autocontrast": 5.0}  # jelly study is soft; spread it

from mobs import _slime

NIGHT = ["#0b0418", "#25104a", "#47208a", "#7a45d1", "#c7a6ff"]



def clips() -> dict:
    out = _slime.clips(1.0, pivot=0)
    # 4 s (BossDeath.TICKS): weightless, it breathes in and out, bigger every time, and turns slowly while it rises
    size = [(0, _slime.vol(1)), (0.3, _slime.vol(0.8)), (0.8, _slime.vol(1.15))]
    size += [(round(0.8 + 0.4 * i, 2), [1.05 + 0.04 * i + (0.06 if i % 2 else -0.06)] * 3) for i in range(1, 8)]
    out["death"] = clip(4.0, {"body": _slime.body_channels([*size, (4.0, [1.5, 1.5, 1.5])],
                                                           [(0, [0, 0, 0]), (0.8, [0, 0, 0]), (4.0, [0, 200, 0], "in")], pivot=0)},
                        loop="hold_on_last_frame")
    return out


SPEC = {
    "locked": "Andrins freigegebene Schleim-Kunst (Grafiken/entity) ist die Laufzeit; nur auf ausdrücklichen Wunsch ersetzen",
    "name": "Celestial Slime", "name_de": "Himmelsschleim", "faction": "Celestial",
    "summary": "Violetter Sternenschleim: Glitzersterne im Gelee und leuchtende Augen; Ender-Teleport wie der Enderschleim.",
    "abilities": ["Teleportiert wie ein Enderschleim", "Sternenglitzer", "Leuchtende Augen"],
    "sounds": [],
    "density": 2, "game_uv": False, "bones": _slime.bones, "clips": clips, "install_animation_when_locked": True, "scale": 1.0, "bounds": (4, 4),
    "materials": [("*", sheet_mat("celestial_slime", {"up": 0, "down": 2, "north": 3, "*": 1}, fit=(3,), glow=(3,), fit_faces=("north",)))],
}
