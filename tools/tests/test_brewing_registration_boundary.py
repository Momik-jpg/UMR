from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
JAVA = ROOT / "src/main/java/com/Momik/usless_mobs"
MAIN = JAVA / "Usless_mobs.java"
BREWING = JAVA / "registry/ModBrewingRecipes.java"


def test_entrypoint_delegates_brewing_without_owning_recipe_details():
    source = MAIN.read_text(encoding="utf-8")

    assert "ModBrewingRecipes.register();" in source
    assert "BrewingRecipeRegistry" not in source
    assert "PotionUtils" not in source
    assert "potionStack(" not in source


def test_brewing_registry_owns_all_recipe_contracts():
    source = BREWING.read_text(encoding="utf-8")

    assert source.count("BrewingRecipeRegistry.addRecipe(") == 11
    assert "Ingredient.of(potionStack(" not in source.replace("StrictNBTIngredient.of(potionStack(", "")
    assert "ModItems.FROST_CORE" in source and "Potions.FIRE_RESISTANCE" in source
    assert "ModItems.BEAR_CLAW" in source and "Potions.STRENGTH" in source
    assert "ModPotions.ELASTICITY_POTION" in source
    assert "ModPotions.LONG_ELASTICITY_POTION" in source
    assert "ModPotions.GOLDEN_FLOW_POTION" in source
    assert "ModPotions.STRONG_GOLDEN_FLOW_POTION" in source
    assert "ModItems.LIVING_TISSUE" in source and "Potions.REGENERATION" in source
    assert "ModPotions.DOLPHINS_GRACE_POTION" in source
    assert "ModPotions.LONG_DOLPHINS_GRACE_POTION" in source


def test_coral_scale_brews_water_breathing():
    source = BREWING.read_text(encoding="utf-8")

    assert "ModItems.CORAL_SCALE" in source
    assert "Potions.WATER_BREATHING" in source
