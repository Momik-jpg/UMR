package com.Momik.usless_mobs.compat.jei;

import com.Momik.usless_mobs.registry.EditionRegister;

import com.Momik.usless_mobs.recipe.NetherOnlyShapedRecipe;
import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.client.ClientRepathState;
import com.Momik.usless_mobs.client.ItemHintTooltips;
import com.Momik.usless_mobs.repath.RepathContent;
import java.util.List;
import java.util.Set;
import net.minecraft.world.item.Item;
import net.minecraftforge.registries.ForgeRegistries;
import mezz.jei.api.constants.RecipeTypes;
import mezz.jei.api.constants.VanillaTypes;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.registration.IRecipeRegistration;
import mezz.jei.api.runtime.IIngredientManager;
import mezz.jei.api.runtime.IJeiRuntime;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.crafting.CraftingRecipe;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.ItemStack;

@JeiPlugin
public class UslessMobsJeiPlugin implements IModPlugin {
    private static final ResourceLocation UID = ResourceLocation.tryBuild(Usless_mobs.MODID, "jei_plugin");

    @Override
    public ResourceLocation getPluginUid() {
        return UID;
    }

    @Override
    public void registerRecipes(IRecipeRegistration registration) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.level == null) {
            return;
        }

        List<CraftingRecipe> netherOnlyRecipes = minecraft.level.getRecipeManager()
                .getAllRecipesFor(RecipeType.CRAFTING)
                .stream()
                .filter(recipe -> recipe instanceof NetherOnlyShapedRecipe)
                .map(recipe -> (CraftingRecipe) recipe)
                .toList();

        registration.addRecipes(RecipeTypes.CRAFTING, netherOnlyRecipes);
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.SCHLEIMKERN,
                Component.translatable("jei.usless_mobs.slime_core_drop"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.KING_SLIME_KRONE,
                Component.translatable("jei.usless_mobs.king_slime_crown_drop"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.KING_SLIME_SPAWNER,
                Component.translatable("jei.usless_mobs.nether_only"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.KING_SLIME_TROPHY,
                Component.translatable("jei.usless_mobs.king_slime_trophy"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.CORRUPTED_SHARD,
                Component.translatable("jei.usless_mobs.corrupted_shard_drop"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.BLAUER_SCHLEIMBALL,
                Component.translatable("jei.usless_mobs.blue_slime_lore"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.GOLDENER_SCHLEIMBALL,
                Component.translatable("jei.usless_mobs.golden_slime_lore"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.VOID_SCHLEIMBALL,
                Component.translatable("jei.usless_mobs.void_slime_lore"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.ENDER_SCHLEIM_SPAWN_EGG,
                Component.translatable("jei.usless_mobs.ender_slime_lore"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.CELESTIAL_SLIME_SPAWN_EGG,
                Component.translatable("jei.usless_mobs.celestial_slime_lore"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.SCHLEIMREAKTOR_BRUSTPANZER,
                Component.translatable("jei.usless_mobs.slime_reactor_lore"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.NETHERITE_KINGS_KRONE,
                Component.translatable("jei.usless_mobs.netherite_crown_lore"));
        addInfo(registration, com.Momik.usless_mobs.registry.ModItems.LORE_TOME,
                Component.translatable("jei.usless_mobs.lore_tome.info"));

        // Source-and-use hints (also shown in the tooltip with Shift); items above keep their own info page.
        Set<Item> ownInfo = java.util.stream.Stream.of(com.Momik.usless_mobs.registry.ModItems.SCHLEIMKERN,
                        com.Momik.usless_mobs.registry.ModItems.BLAUER_SCHLEIMBALL,
                        com.Momik.usless_mobs.registry.ModItems.GOLDENER_SCHLEIMBALL,
                        com.Momik.usless_mobs.registry.ModItems.CORRUPTED_SHARD)
                .filter(EditionRegister::has).map(net.minecraftforge.registries.RegistryObject::get)
                .collect(java.util.stream.Collectors.toSet());
        for (Item item : ForgeRegistries.ITEMS.getValues()) {
            ItemStack stack = new ItemStack(item);
            if (!ownInfo.contains(item) && ItemHintTooltips.hasHint(stack)) {
                registration.addItemStackInfo(stack, Component.translatable(ItemHintTooltips.hintKey(stack)));
            }
        }
    }

    /** Worlds without the Repath data pack have no recipes for these items. JEI restarts after every data pack change. */
    @Override
    public void onRuntimeAvailable(IJeiRuntime runtime) {
        if (ClientRepathState.isEnabled()) {
            return;
        }
        IIngredientManager ingredients = runtime.getIngredientManager();
        List<ItemStack> repathStacks = ingredients.getAllIngredients(VanillaTypes.ITEM_STACK).stream()
                .filter(stack -> RepathContent.isRepath(ForgeRegistries.ITEMS.getKey(stack.getItem())))
                .toList();
        if (!repathStacks.isEmpty()) {
            ingredients.removeIngredientsAtRuntime(VanillaTypes.ITEM_STACK, repathStacks);
        }
    }

    /** Info page for an item, skipped for Repath items that the core edition does not register. */
    private static void addInfo(IRecipeRegistration registration,
                                net.minecraftforge.registries.RegistryObject<? extends Item> item, Component... text) {
        if (EditionRegister.has(item)) {
            registration.addItemStackInfo(new ItemStack(item.get()), text);
        }
    }
}
