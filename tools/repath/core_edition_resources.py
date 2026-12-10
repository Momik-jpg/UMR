"""Resources of the UMR core edition (./gradlew build -Pumr_edition=core).

The core edition registers no Repath content (see RepathContent / EditionRegister), so its jar must not ship data
that names Repath ids: Minecraft rejects a whole loot table or tag for one unknown item.

- src/core/excluded-resources.txt: data files left out of the core jar (only used by Repath blocks and features).
- src/core/resources/: core-only replacements, generated here from the main files with every Repath entry removed.

Usage: python tools/repath/core_edition_resources.py [--write]   (check only without --write)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import split_repath_data as split  # noqa: E402

MAIN_RESOURCE_DIRS = [
    ROOT / "src/main/resources",
    ROOT / "src/main/common/resources",
    ROOT / "src/main/mobs/endermite/resources",
    ROOT / "src/main/mobs/slime/resources",
    ROOT / "src/generated/resources",
]
OVERLAY = ROOT / "src/core/resources"
EXCLUDED_LIST = ROOT / "src/core/excluded-resources.txt"

# Main loot tables and tags that also name Repath items: the core edition gets a stripped copy.
STRIPPED = [
    "data/usless_mobs/loot_tables/chests/slime_cave.json",
    "data/curios/tags/items/bearclaw_necklace.json",
]


def excluded() -> list[str]:
    lines = EXCLUDED_LIST.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def find_main(rel: str) -> Path:
    for base in MAIN_RESOURCE_DIRS:
        if (base / rel).is_file():
            return base / rel
    raise FileNotFoundError(rel)


def strip_loot_table(table: dict) -> dict:
    """Drop every item entry naming a Repath item; a pool left with no item entries is dropped as well."""
    pools = []
    for pool in table.get("pools", []):
        entries = [e for e in pool.get("entries", []) if not split.is_repath(e.get("name", ""))]
        if any(e.get("type") != "minecraft:empty" for e in entries):
            pools.append({**pool, "entries": entries})
    return {**table, "pools": pools}


def strip_tag(tag: dict) -> dict:
    values = [v for v in tag.get("values", []) if not split.is_repath(v if isinstance(v, str) else v.get("id", ""))]
    return {**tag, "values": values}


def expected_overlay() -> dict[str, str]:
    out = {}
    for rel in STRIPPED:
        data = json.loads(find_main(rel).read_text(encoding="utf-8"))
        stripped = strip_tag(data) if "/tags/" in rel else strip_loot_table(data)
        out[rel] = json.dumps(stripped, indent=2, ensure_ascii=False) + "\n"
    return out


def main(argv: list[str]) -> int:
    write = "--write" in argv
    stale = []
    for rel, text in expected_overlay().items():
        target = OVERLAY / rel
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            stale.append(rel)
            if write:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
    if stale and not write:
        print("core overlay out of date (run with --write):", *stale, sep="\n  ")
        return 1
    print("core overlay written:" if write else "core overlay up to date", *stale, sep="\n  ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
