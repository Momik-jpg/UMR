import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
LIVING = ROOT / "src/main/java/com/Momik/usless_mobs/entity/LivingBossEntity.java"
WITCH = ROOT / "src/main/java/com/Momik/usless_mobs/entity/WitchBossEntity.java"


class BossExpansionContractTests(unittest.TestCase):
    def test_every_attack_has_a_warning_before_its_hit(self):
        source = LIVING.read_text(encoding="utf-8")
        moves = {name: int(length) for name, length in re.findall(r"^ {8}([A-Z_]+)\((\d+), \d+, \"", source, re.M)}
        warnings = {"ROOT_WAVE": "ROOT_WAVE_WARMUP_TICKS", "RUPTURE": "GROUND_RUPTURE_WARMUP_TICKS",
                    "ROOT_CAGE": "ROOT_CAGE_WARMUP_TICKS", "PULSE": "PULSE_WARMUP_TICKS", "CHARGE": "CHARGE_WARMUP_TICKS",
                    "SWEEP": "SWEEP_WARMUP_TICKS", "TRAMPLE": "TRAMPLE_WARMUP_TICKS", "WRATH": "WRATH_WARMUP_TICKS"}

        for move, constant in warnings.items():
            ticks = int(re.search(rf"{constant} = (\d+);", source).group(1))
            self.assertGreaterEqual(ticks, 20, f"{move} hits before a player can react")
            self.assertLess(ticks, moves[move], f"{move} ends before it hits")

    def test_root_wave_rupture_and_wrath_leave_a_visible_safe_corridor(self):
        source = LIVING.read_text(encoding="utf-8")

        self.assertIn("SAFE_CORRIDOR_HALF_ANGLE", source)
        self.assertEqual(3, source.count("if (isInsideSafeCorridor(living, this.mark))"))
        self.assertEqual(3, source.count("BossMark.discWithCorridor("))

    def test_every_attack_clip_exists(self):
        source = LIVING.read_text(encoding="utf-8")
        clips = json.loads((ROOT / "src/main/resources/assets/usless_mobs/animations/living_boss.animation.json")
                           .read_text(encoding="utf-8"))["animations"]
        registered = re.search(r"umrAbilityClips\(\) \{\s+return new String\[\] \{(.*?)\}", source, re.S).group(1)

        for clip in re.findall(r"^ {8}[A-Z_]+\(\d+, \d+, \"(\w+)\"", source, re.M):
            self.assertIn(f"animation.living_boss.{clip}", clips)
            self.assertIn(f'"{clip}"', registered)
        self.assertIn("animation.living_boss.charge_intro", clips)

    def test_root_telegraphs_do_not_reuse_vanilla_entity_event_ids(self):
        source = LIVING.read_text(encoding="utf-8")

        self.assertNotIn("broadcastEntityEvent(this", source)
        self.assertNotIn("handleEntityEvent(byte event)", source)

    def test_boss_rewards_are_explicitly_difficulty_tiered(self):
        living = LIVING.read_text(encoding="utf-8")
        witch = WITCH.read_text(encoding="utf-8")

        for source in (living, witch):
            self.assertIn("BossDifficultyProfile", source)
            self.assertIn("difficultyProfile().rewardTier()", source)


if __name__ == "__main__":
    unittest.main()
