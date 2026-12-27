"""The GUI art of the endgame armour is generated: committed images, code and languages must match."""
import json
import re
from pathlib import Path

import pytest
from PIL import Image

from tools.item_art import build_armor_gui

ROOT = Path(__file__).resolve().parents[2]
JAVA = ROOT / "src/main/java/com/Momik/usless_mobs"
LANG = ROOT / "src/main/resources/assets/usless_mobs/lang"


@pytest.mark.parametrize("path,image", list(build_armor_gui.build().items()), ids=lambda v: Path(v).stem if isinstance(v, (str, Path)) else "")
def test_committed_image_matches_the_generator(path, image):
    committed = Image.open(ROOT / path).convert("RGBA")
    assert committed.size == image.size
    assert committed.tobytes() == image.convert("RGBA").tobytes()


def test_sheet_rows_follow_the_heart_themes():
    source = (JAVA / "armor/HeartTheme.java").read_text(encoding="utf-8")
    names = re.findall(r"^    ([A-Z]+)[,;]?\s*(?://.*)?$", source, re.M) or re.findall(r"\b([A-Z]{4,})\b", source.split("{", 1)[1])
    assert [name.lower() for name in names[: len(build_armor_gui.THEMES)]] == list(build_armor_gui.THEMES)


@pytest.mark.parametrize("lang", ["de_de", "en_us"])
def test_abilities_and_guards_are_named_in_both_languages(lang):
    texts = json.loads((LANG / f"{lang}.json").read_text(encoding="utf-8"))
    for name in build_armor_gui.THEMES:
        assert texts[f"ability.usless_mobs.{name}"]
        assert "%s" in texts[f"ability.usless_mobs.{name}.desc"], "the description names the cooldown"
    for guard in ("shadow_form", "star_shield", "bark_skin"):
        assert texts[f"effect.usless_mobs.{guard}"]
    assert texts["key.usless_mobs.armor_ability"]
