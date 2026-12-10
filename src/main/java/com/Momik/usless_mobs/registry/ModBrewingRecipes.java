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
        // Bear claw: an overworld way to Strength (the Nether's blaze powder still works), so the claw is worth keeping.
        BrewingRecipeRegistry.addRecipe(
                Ingredient.of(potionStack(Potions.AWKWARD)),
                Ingredient.of(ModItems.BEAR_CLAW.get()),
                potionStack(Potions.STRENGTH));
    }

    private static ItemStack potionStack(Potion potion) {
        return PotionUtils.setPotion(new ItemStack(Items.POTION), potion);
    }
}
