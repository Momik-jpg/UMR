package net.mysith.silverfish;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.common.crafting.StrictNBTIngredient;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegisterEvent;
import net.minecraftforge.registries.RegistryObject;

/**
 * Core use for the corrupted silverfish drops: the burrowing insect's dust brews Haste
 * (vanilla has no Haste potion), its chitin brews short Resistance. Kept beside the mob so
 * the shared brewing registry stays untouched.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, bus = Mod.EventBusSubscriber.Bus.MOD)
public final class SilverfishBrewing {
    private SilverfishBrewing() {}

    public static final int HASTE_TICKS = 3_600;
    public static final int LONG_HASTE_TICKS = 9_600;
    public static final int STRONG_HASTE_TICKS = 1_800;
    public static final int CHITIN_GUARD_TICKS = 1_800;
    public static final int LONG_CHITIN_GUARD_TICKS = 3_600;

    public static final RegistryObject<Potion> HASTE = potion("silver_haste");
    public static final RegistryObject<Potion> LONG_HASTE = potion("long_silver_haste");
    public static final RegistryObject<Potion> STRONG_HASTE = potion("strong_silver_haste");
    public static final RegistryObject<Potion> CHITIN_GUARD = potion("chitin_guard");
    public static final RegistryObject<Potion> LONG_CHITIN_GUARD = potion("long_chitin_guard");

    private static RegistryObject<Potion> potion(String name) {
        return RegistryObject.create(ResourceLocation.tryBuild(Usless_mobs.MODID, name), ForgeRegistries.POTIONS);
    }

    @SubscribeEvent
    public static void registerPotions(RegisterEvent event) {
        event.register(ForgeRegistries.Keys.POTIONS, helper -> {
            helper.register(HASTE.getId(), new Potion("silver_haste",
                    new MobEffectInstance(MobEffects.DIG_SPEED, HASTE_TICKS)));
            helper.register(LONG_HASTE.getId(), new Potion("silver_haste",
                    new MobEffectInstance(MobEffects.DIG_SPEED, LONG_HASTE_TICKS)));
            helper.register(STRONG_HASTE.getId(), new Potion("silver_haste",
                    new MobEffectInstance(MobEffects.DIG_SPEED, STRONG_HASTE_TICKS, 1)));
            helper.register(CHITIN_GUARD.getId(), new Potion("chitin_guard",
                    new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, CHITIN_GUARD_TICKS)));
            helper.register(LONG_CHITIN_GUARD.getId(), new Potion("chitin_guard",
                    new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, LONG_CHITIN_GUARD_TICKS)));
        });
    }

    @SubscribeEvent
    public static void commonSetup(FMLCommonSetupEvent event) {
        event.enqueueWork(SilverfishBrewing::registerRecipes);
    }

    static void registerRecipes() {
        add(Potions.AWKWARD, Ingredient.of(ModItems.SILVER_DUST.get()), HASTE.get());
        add(HASTE.get(), Ingredient.of(Items.REDSTONE), LONG_HASTE.get());
        add(HASTE.get(), Ingredient.of(Items.GLOWSTONE_DUST), STRONG_HASTE.get());
        add(Potions.AWKWARD, Ingredient.of(ModItems.CORRUPTED_CHITIN.get()), CHITIN_GUARD.get());
        add(CHITIN_GUARD.get(), Ingredient.of(Items.REDSTONE), LONG_CHITIN_GUARD.get());
    }

    private static void add(Potion input, Ingredient ingredient, Potion output) {
        for (var bottle : new net.minecraft.world.item.Item[]{Items.POTION, Items.SPLASH_POTION, Items.LINGERING_POTION}) {
            BrewingRecipeRegistry.addRecipe(StrictNBTIngredient.of(stack(bottle, input)), ingredient, stack(bottle, output));
        }
    }

    private static ItemStack stack(net.minecraft.world.item.Item bottle, Potion potion) {
        return PotionUtils.setPotion(new ItemStack(bottle), potion);
    }
}
