package com.Momik.usless_mobs.registry;

import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.common.crafting.StrictNBTIngredient;

public final class ModBrewingRecipes {
    private ModBrewingRecipes() {
    }

    public static void register() {
        WebGlandBrewing.register();
        // the slimeball potions need the slimes, which only UMR Complete has
        if (EditionRegister.has(ModItems.BLAUER_SCHLEIMBALL)) {
            BrewingRecipeRegistry.addRecipe(
                    StrictNBTIngredient.of(potionStack(Potions.AWKWARD)),
                    Ingredient.of(ModItems.BLAUER_SCHLEIMBALL.get()),
                    potionStack(ModPotions.ELASTICITY_POTION.get()));
            BrewingRecipeRegistry.addRecipe(
                    StrictNBTIngredient.of(potionStack(ModPotions.ELASTICITY_POTION.get())),
                    Ingredient.of(Items.REDSTONE),
                    potionStack(ModPotions.LONG_ELASTICITY_POTION.get()));
            BrewingRecipeRegistry.addRecipe(
                    StrictNBTIngredient.of(potionStack(Potions.AWKWARD)),
                    Ingredient.of(ModItems.GOLDENER_SCHLEIMBALL.get()),
                    potionStack(ModPotions.GOLDEN_FLOW_POTION.get()));
            BrewingRecipeRegistry.addRecipe(
                    StrictNBTIngredient.of(potionStack(ModPotions.GOLDEN_FLOW_POTION.get())),
                    Ingredient.of(Items.GLOWSTONE_DUST),
                    potionStack(ModPotions.STRONG_GOLDEN_FLOW_POTION.get()));
        }
        // frost core: the cold that shields from heat, a Fire Resistance brew before the first Nether trip
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potionStack(Potions.AWKWARD)),
                Ingredient.of(ModItems.FROST_CORE.get()),
                potionStack(Potions.FIRE_RESISTANCE));
        // Coral scales from Coral Drowned: a second way to water breathing next to the pufferfish
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potionStack(Potions.AWKWARD)),
                Ingredient.of(ModItems.CORAL_SCALE.get()),
                potionStack(Potions.WATER_BREATHING));
        // Axolotl gills (shed after Living Axolotls breed): a potion of Dolphin's Grace
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potionStack(Potions.AWKWARD)),
                Ingredient.of(ModItems.AXOLOTL_GILLS.get()),
                potionStack(ModPotions.DOLPHINS_GRACE_POTION.get()));
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potionStack(ModPotions.DOLPHINS_GRACE_POTION.get())),
                Ingredient.of(Items.REDSTONE),
                potionStack(ModPotions.LONG_DOLPHINS_GRACE_POTION.get()));
        // Bear claw: an overworld way to Strength (the Nether's blaze powder still works), so the claw is worth keeping.
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potionStack(Potions.AWKWARD)),
                Ingredient.of(ModItems.BEAR_CLAW.get()),
                potionStack(Potions.STRENGTH));
        // Living tissue from husks and spiders: an Overworld way to regeneration (the ghast tear stays the Nether way)
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potionStack(Potions.AWKWARD)),
                Ingredient.of(ModItems.LIVING_TISSUE.get()),
                potionStack(Potions.REGENERATION));
    }

    private static ItemStack potionStack(Potion potion) {
        return PotionUtils.setPotion(new ItemStack(Items.POTION), potion);
    }
}
