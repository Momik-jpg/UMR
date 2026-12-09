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
        if split.is_repath(value.lstrip("#")):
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


def test_stripped_slime_cave_loot_keeps_core_items():
    table = json.loads((core.OVERLAY / "data/usless_mobs/loot_tables/chests/slime_cave.json").read_text("utf-8"))
    names = {e.get("name") for pool in table["pools"] for e in pool["entries"]}
    assert "usless_mobs:blauer_schleimball" in names
    assert not any(split.is_repath(n or "") for n in names)


def test_build_offers_both_editions():
    gradle = (ROOT / "build.gradle").read_text(encoding="utf-8")
    assert "umr_edition" in gradle and "src/core/resources" in gradle and "src/gametest-complete/java" in gradle
    assert "excluded-resources.txt" in gradle
