"""UMR core edition (./gradlew build -Pumr_edition=core): the lean jar without Repath.

The core edition registers no Repath content, so every data file it ships must be free of Repath ids:
Minecraft drops a whole loot table or tag for a single unknown item.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "repath"))

import core_edition_resources as core  # noqa: E402
import split_repath_data as split  # noqa: E402


def _repath_ids(value, optional_ok: bool = True):
    """Repath ids named in a JSON value; tag entries marked "required": false are allowed to be missing."""
    if isinstance(value, str):
        if split.is_complete_only(value.lstrip("#")):
            yield value
    elif isinstance(value, dict):
        if optional_ok and value.get("required") is False and isinstance(value.get("id"), str):
            return
        for key, nested in value.items():
            yield from _repath_ids(key)
            yield from _repath_ids(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _repath_ids(nested)


def _core_data_files() -> dict[str, Path]:
    excluded = set(core.excluded())
    shipped: dict[str, Path] = {}
    for base in core.MAIN_RESOURCE_DIRS:
        if not (base / "data").is_dir():
            continue
        for f in (base / "data").rglob("*.json"):
            rel = f.relative_to(base).as_posix()
            if rel not in excluded:
                shipped.setdefault(rel, f)
    for f in (core.OVERLAY / "data").rglob("*.json"):
        shipped[f.relative_to(core.OVERLAY).as_posix()] = f  # the overlay wins (listed first in build.gradle)
    return shipped


def test_core_overlay_is_up_to_date():
    assert core.main([]) == 0, "run: python tools/repath/core_edition_resources.py --write"


def test_excluded_resources_exist():
    missing = [rel for rel in core.excluded() if not any((b / rel).is_file() for b in core.MAIN_RESOURCE_DIRS)]
    assert not missing


def test_core_data_names_no_repath_content():
    leaks = {rel: sorted(set(_repath_ids(json.loads(f.read_text(encoding="utf-8")))))
             for rel, f in _core_data_files().items()}
    leaks = {rel: ids for rel, ids in leaks.items() if ids}
    assert not leaks


def test_core_has_no_slimes():
    """UMR Core keeps only improved replacements of vanilla mobs: no slimes, slime items or slime cave."""
    shipped = _core_data_files()
    assert "data/usless_mobs/loot_tables/chests/slime_cave.json" not in shipped
    assert "data/usless_mobs/forge/biome_modifier/blauer_schleim_spawns.json" not in shipped
    for slime in ("blauer_schleim", "ender_schleim", "blauer_schleimball", "goldener_schleimball", "site_compass"):
        assert split.is_complete_only(f"usless_mobs:{slime}")
    assert not split.is_complete_only("usless_mobs:frost_stray")


def test_build_offers_both_editions():
    gradle = (ROOT / "build.gradle").read_text(encoding="utf-8")
    assert "umr_edition" in gradle and "src/core/resources" in gradle and "src/gametest-complete/java" in gradle
    assert "excluded-resources.txt" in gradle
