"""The looks of UMR Core (tools/blockbench/core_mobs): installed as built, and with the clips and bones the Java code asks for."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "src/core/resources/assets/usless_mobs"
MAIN = ROOT / "src/main/resources/assets/usless_mobs"
SILVERFISH = ROOT / "src/main/mobs/endermite/resources/assets/usless_mobs"
BUILT = ROOT / "Modelle/Blockbench"
MOBS = sorted(p.stem for p in (ROOT / "tools/blockbench/core_mobs").glob("*.py") if not p.stem.startswith("_"))
INSTALLED_AS = {"corrupted_silverfish": ("silverfish_v07", "silverfish_v08")}


@pytest.mark.parametrize("mob", MOBS)
def test_core_look_is_installed_as_built(mob):
    geo, animation = INSTALLED_AS.get(mob, (mob, mob))
    assert (CORE / f"geo/{geo}.geo.json").read_bytes() == (BUILT / mob / "core" / f"{mob}.geo.json").read_bytes()
    assert (CORE / f"animations/{animation}.animation.json").read_bytes() == (BUILT / mob / "core" / f"{mob}.animation.json").read_bytes()


@pytest.mark.parametrize("mob", MOBS)
def test_core_look_has_every_clip_of_the_complete_one(mob):
    _, animation = INSTALLED_AS.get(mob, (mob, mob))
    clips = [
        set(json.loads((base / f"animations/{animation}.animation.json").read_text(encoding="utf-8"))["animations"])
        for base in (CORE, SILVERFISH if mob in INSTALLED_AS else MAIN)]
    assert clips[1] <= clips[0], clips[1] - clips[0]


def test_core_looks_ship_no_glowmask_of_the_complete_model():
    excluded = (ROOT / "src/core/excluded-resources.txt").read_text(encoding="utf-8")
    for mob in MOBS:
        rel = f"textures/entity/{mob}_glowmask.png"
        if (MAIN / rel).is_file() and not (CORE / rel).is_file():
            assert f"assets/usless_mobs/{rel}" in excluded, mob
