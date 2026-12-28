"""The walk speed written in the entity must match what the planted feet of its clip really cover (no sliding)."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/blockbench"))

from audit_ground_speed import WALKERS, clip_speeds  # noqa: E402

ENTITIES = ROOT / "src/main/java/com/Momik/usless_mobs/entity"
SPEEDS = {
    "rooted_husk": {"walk": 1.98},
    "frost_stray": {"walk": 2.03},
    "coral_drowned": {"walk": 1.98},
    "living_strider": {"walk": 1.99},
    "living_llama": {"walk": 1.157, "run": 4.51},
    "living_ocelot": {"walk": 3.04, "sneak": 1.61, "run": 8.48},
    "living_panda": {"walk": 0.86, "run": 5.0},
    "witch_hound": {"walk": 1.278, "run": 5.081},
    "living_pig": {"walk": 0.792, "run": 2.834},
    "living_cow": {"walk": 0.799, "run": 3.906},
    "living_sheep": {"walk": 0.849, "run": 3.581},
    "living_chicken": {"walk": 0.776, "run": 2.222},
    "caravan_trader": {"walk": 1.232, "run": 3.790},
    "storm_steed": {"walk": 1.110, "run": 6.080},
    "living_wolf": {"walk": 1.210, "run": 4.890},
    "living_mooshroom": {"walk": 0.799, "run": 3.906},
    "grave_steed": {"walk": 0.990, "run": 5.480},
    "mirror_mage": {"walk": 1.140, "run": 3.690},
}


@pytest.mark.parametrize("mob", SPEEDS)
def test_clip_and_entity_agree(mob):
    source = (ENTITIES / ("".join(part.title() for part in mob.split("_")) + "Entity.java")).read_text(encoding="utf-8")
    measured = clip_speeds(mob, WALKERS[mob])
    for clip, speed in SPEEDS[mob].items():
        assert re.search(rf"\b{speed}\d*D\b", source), f"{mob}: {clip} speed {speed} is missing in the entity"
        assert measured[clip] == pytest.approx(speed, rel=0.05), f"{mob}: {clip} covers {measured[clip]:.2f} blocks/s"
