import re
from pathlib import Path

from PIL import Image

from tools import slime_armor

ROOT = Path(__file__).resolve().parents[2]
LAYER = ROOT / "src/main/java/com/Momik/usless_mobs/client/SlimeEquipmentLayer.java"


def test_equipment_does_not_orbit_or_use_time_based_rotation():
    source = LAYER.read_text(encoding="utf-8")
    body = source[source.index("public void render("):]
    assert "ageInTicks" not in body[body.index("{"):]
    assert "netHeadYaw" not in body[body.index("{"):]


def test_armor_is_solid_plates_and_the_weapon_a_held_item():
    source = LAYER.read_text(encoding="utf-8")
    assert "ItemDisplayContext.FIXED" not in source  # no flat item icons stuck on the jelly
    assert "ItemDisplayContext.THIRD_PERSON_RIGHT_HAND" in source
    assert "getArmorFoilBuffer" in source


def test_layer_boxes_match_the_painted_sheets():
    source = LAYER.read_text(encoding="utf-8")
    java = {(int(u), int(v), int(w), int(h), int(d)) for u, v, w, h, d in re.findall(
        r"texOffs\((\d+), (\d+)\)\.addBox\([^;]*?, (\d+), (\d+), (\d+)\)", source)}
    assert java == set(slime_armor.BOXES.values())


def test_every_material_the_slimes_can_wear_has_its_sheet():
    for name in slime_armor.METALS:
        with Image.open(slime_armor.OUT / f"{name}.png") as sheet:
            assert sheet.convert("RGBA").tobytes() == slime_armor.build(name).tobytes()
