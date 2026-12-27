from pathlib import Path
import re

from tools.umr_core.slime_equipment_sim import (
    BASE_SET_CHANCE,
    BASE_WEAPON_CHANCE,
    CHAINMAIL_SHARE,
    DIAMOND_SHARE,
    ENCHANTED_DIAMOND_SHARE,
    EQUIPMENT_DROP_CHANCE,
    SLIPPERY_CHANCE,
    simulate,
)


ROOT = Path(__file__).resolve().parents[3]
JAVA_RULES = ROOT / "src/main/java/com/Momik/usless_mobs/entity/SlimeEquipmentRules.java"


def test_simulator_constants_match_java_rules():
    source = JAVA_RULES.read_text(encoding="utf-8")
    for name, expected in (
        ("BASE_WEAPON_CHANCE", BASE_WEAPON_CHANCE),
        ("BASE_SET_CHANCE", BASE_SET_CHANCE),
        ("EQUIPMENT_DROP_CHANCE", EQUIPMENT_DROP_CHANCE),
        ("CHAINMAIL_SHARE", CHAINMAIL_SHARE),
        ("DIAMOND_SHARE", DIAMOND_SHARE),
        ("ENCHANTED_DIAMOND_SHARE", ENCHANTED_DIAMOND_SHARE),
        ("SLIPPERY_CHANCE", SLIPPERY_CHANCE),
    ):
        match = re.search(rf"\b{name}\s*=\s*([0-9.]+)F", source)
        assert match, name
        assert float(match.group(1)) == expected


def test_golden_slimes_carry_plain_and_enchanted_diamond():
    report = simulate(seed=90641, spawns_per_case=100_000)
    diamond, gold = report["diamond_weapon"], report["gold_weapon"]
    assert abs(diamond["total"] / (diamond["total"] + gold["total"]) - DIAMOND_SHARE) < 0.01
    assert 0.44 < diamond["enchanted_rate"] < 0.65


def test_no_forbidden_material_or_weapon_is_generated():
    report = simulate(seed=90641, spawns_per_case=100_000)
    assert not ({"netherite", "wood", "stone", "leather"} & set(report["materials"]))
    assert set(report["weapon_types"]) == {"sword", "axe", "hoe"}


def test_equipment_is_special_not_common():
    report = simulate(seed=90641, spawns_per_case=100_000)
    assert report["ordinary_size_3"]["any_equipment_rate"] < 0.30
    assert report["cases"]["ordinary_size_4_normal"]["full_set_rate"] < 0.22
    assert report["golden_max"]["full_set_rate"] < 0.45


def test_small_slimes_carry_a_weapon_and_large_ones_a_full_set():
    report = simulate(seed=90641, spawns_per_case=100_000)
    for key, case in report["cases"].items():
        if int(key.split("_")[2]) < 4:
            assert case["full_set"] == 0 and case["equipped_slots"] == case["any_equipment"]
        else:
            assert case["full_set"] == case["any_equipment"] and case["equipped_slots"] == 5 * case["any_equipment"]
