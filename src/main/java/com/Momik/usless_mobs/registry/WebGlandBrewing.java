package com.Momik.usless_mobs.registry;

import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.common.crafting.StrictNBTIngredient;

/**
 * Web gland from the Web Cave Spider: a direct Overworld way to slowness (vanilla needs a potion of swiftness or
 * leaping and a fermented spider eye). Strict NBT, so only an awkward potion takes the gland, not any water bottle.
 */
final class WebGlandBrewing {
    private WebGlandBrewing() {
    }

    static void register() {
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.AWKWARD)),
                Ingredient.of(ModItems.WEB_GLAND.get()),
                PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.SLOWNESS));
    }
}
