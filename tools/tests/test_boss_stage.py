"""The boss stage: every announced line is translated, and the drums loop without a seam."""
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]
JAVA = [ROOT / "src/main/java/com/Momik/usless_mobs/entity" / f"{name}.java" for name in ("LivingBossEntity", "WitchBossEntity", "KingSlimeEntity")]
JAVA += [ROOT / "src/main/mobs/endermite/java/net/mysith" / name for name in ("entity/VoidReaperEntity.java", "silverfish/CorruptedSilverfishQueenEntity.java")]
ASSETS = ROOT / "src/main/resources/assets/usless_mobs"


@pytest.mark.parametrize("language", ["de_de", "en_us"])
@pytest.mark.parametrize("path", JAVA, ids=lambda p: p.stem)
def test_every_line_of_the_stage_is_translated(path, language):
    lines = json.loads((ASSETS / f"lang/{language}.json").read_text(encoding="utf-8"))
    source = path.read_text(encoding="utf-8")
    boss = re.search(r'new BossStage\(this, [\w.]+, "(\w+)"(?:, false)?\)', source).group(1)
    wanted = {"title", "phase.2"} | set(re.findall(r'stage\.announce\("([\w.]+)"\)', source))
    if "stage.finale()" in source:
        wanted |= {"finale", "phase.3"}
    for line in wanted:
        assert f"boss.usless_mobs.{boss}.{line}" in lines
    assert lines["boss.usless_mobs.victory"].count("%") == 2


def test_the_drums_loop_without_a_seam():
    soundfile = pytest.importorskip("soundfile")
    np = pytest.importorskip("numpy")
    samples, rate = soundfile.read(ASSETS / "sounds/music/boss_drums.ogg")
    assert samples.ndim == 1 and 8 < len(samples) / rate < 12
    step = np.abs(np.diff(samples)).max()
    assert abs(samples[0] - samples[-1]) <= step, "the jump from the end to the start is no larger than inside the loop"
    sounds = json.loads((ASSETS / "sounds.json").read_text(encoding="utf-8"))
    assert sounds["boss_drums"]["category"] == "music"
