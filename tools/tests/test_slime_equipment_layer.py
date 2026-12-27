from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLIENT = ROOT / "src/main/java/com/Momik/usless_mobs/client"
LAYER = CLIENT / "SlimeEquipmentLayer.java"


def test_equipment_does_not_orbit_or_use_time_based_rotation():
    source = LAYER.read_text(encoding="utf-8")
    body = source[source.index("public void render("):]
    assert "ageInTicks" not in body[body.index("{"):]
    assert "netHeadYaw" not in body[body.index("{"):]


def test_swallowed_gear_is_the_real_armour_and_a_solid_weapon():
    source = LAYER.read_text(encoding="utf-8")
    assert "ItemDisplayContext.FIXED" not in source  # no flat item icons stuck on the jelly
    assert "ItemDisplayContext.THIRD_PERSON_RIGHT_HAND" in source
    assert "ForgeHooksClient.getArmorTexture" in source  # every material, not a fixed list
    assert "getArmorFoilBuffer" in source


def test_gear_is_drawn_before_the_jelly_shell():
    """The shell writes depth: gear drawn after it would be hidden."""
    renderer = (CLIENT / "BlueSlimeRenderer.java").read_text(encoding="utf-8")
    assert renderer.index("new SlimeEquipmentLayer(") < renderer.index("new SlimeJellyLayer(")
    assert "endBatch(Sheets.translucentCullBlockSheet())" in LAYER.read_text(encoding="utf-8")
