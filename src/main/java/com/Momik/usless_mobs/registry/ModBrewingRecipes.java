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
        // Axolotl gills (shed after Living Axolotls breed): a potion of Dolphin's Grace. Strict NBT input:
        // Ingredient.of(potion) matches every potion, so "any potion + redstone" would take this recipe.
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potionStack(Potions.AWKWARD)),
                Ingredient.of(ModItems.AXOLOTL_GILLS.get()),
                potionStack(ModPotions.DOLPHINS_GRACE_POTION.get()));
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potionStack(ModPotions.DOLPHINS_GRACE_POTION.get())),
                Ingredient.of(Items.REDSTONE),
                potionStack(ModPotions.LONG_DOLPHINS_GRACE_POTION.get()));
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

    private static ItemStack potionStack(Potion potion) {
        return PotionUtils.setPotion(new ItemStack(Items.POTION), potion);
    }
}
