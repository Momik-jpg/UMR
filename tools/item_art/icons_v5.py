"""Icon pass 2026-12 (px2 engine): redrawn icons that read better in the inventory.

shadowtooth: a real curved fang with a dark root and shadow wisps (was a white funnel);
bat_wing: membrane between finger bones with a thumb claw (was a shapeless dark blob).
"""
from __future__ import annotations

from px2 import render

ICONS = {}

ICONS["shadowtooth"] = render([
    "................",
    "..........oo....",
    "........oorrro..",
    ".......orrRRro..",
    "......oRrRrrow..",
    "......oIIIIo....",
    ".....oIiiijo.w..",
    ".....oIiijjo....",
    "....oIiijjo..w..",
    "....oIijjo......",
    "...oIijjo..w....",
    "...oIjjo........",
    "..oIjo..........",
    "..ojo...........",
    "..oo............",
    "................"], {}, {"o": "1e1426", "r": "3a1a4a", "R": "6a3a86", "I": "f4ecdc", "i": "d8ccb4",
                             "j": "a89a7c", "w": "9a5ad0"})

ICONS["bat_wing"] = render([
    "................",
    "...........ooo..",
    ".........oobbbo.",
    ".oo....oobblllo.",
    "ocboooobblllllo.",
    ".obbbbbblllllmbo",
    "..oblllllllmmmbo",
    "..obllllmlbmmmbo",
    "...oblmmbmmbmmmo",
    "...oblmbmmmbnnbo",
    "....obbmmnnbnnbo",
    "....obmnnnobnnbo",
    ".....obnnoobnno.",
    ".....obno..obo..",
    "......oo....o...",
    "................"], {}, {"o": "1e1218", "b": "3a2430", "l": "86647a", "m": "6a4a5e", "n": "523a4a",
                             "c": "e0d6cc"})
