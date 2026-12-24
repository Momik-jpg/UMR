package com.Momik.usless_mobs.registry;

import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.common.crafting.StrictNBTIngredient;

/**
 * Bat wings brew Night Vision: the cave player's way to it, without a golden carrot. Lives in UMR Core and Complete,
 * so the wing has a use besides its one-shot relic power.
 */
public final class LivingBatBrewing {
    private LivingBatBrewing() {
    }

    public static void register() {
        BrewingRecipeRegistry.addRecipe(
                StrictNBTIngredient.of(potion(Potions.AWKWARD)),
                Ingredient.of(ModItems.BAT_WING.get()),
                potion(Potions.NIGHT_VISION));
    }

    public static ItemStack potion(Potion potion) {
        return PotionUtils.setPotion(new ItemStack(Items.POTION), potion);
    }
}
