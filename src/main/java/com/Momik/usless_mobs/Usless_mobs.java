package com.Momik.usless_mobs;

import com.Momik.usless_mobs.command.UmrCommand;
import com.Momik.usless_mobs.compat.curios.CuriosCompat;
import com.Momik.usless_mobs.network.ModNetwork;
import com.Momik.usless_mobs.registry.LivingBatBrewing;
import com.Momik.usless_mobs.registry.ModBlockEntities;
import com.Momik.usless_mobs.registry.ModBlocks;
import com.Momik.usless_mobs.registry.ModBrewingRecipes;
import com.Momik.usless_mobs.registry.ModCreativeTabs;
import com.Momik.usless_mobs.registry.ModEffects;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModFeatures;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModPotions;
import com.Momik.usless_mobs.registry.ModRecipeSerializers;
import com.Momik.usless_mobs.registry.ModSounds;
import com.Momik.usless_mobs.repath.RepathGateEvents;
import com.Momik.usless_mobs.worldgen.ModStructures;
import com.Momik.usless_mobs.worldgen.UmrOceanRegion;
import com.mojang.logging.LogUtils;
import net.minecraft.world.entity.raid.Raid;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.ComposterBlock;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.mysith.MySithMod;
import org.slf4j.Logger;
import software.bernie.geckolib.GeckoLib;
import terrablender.api.Regions;

@Mod(Usless_mobs.MODID)
public class Usless_mobs {

    public static final String MODID = "usless_mobs";
    private static final Logger LOGGER = LogUtils.getLogger();

    public Usless_mobs(FMLJavaModLoadingContext context) {
        IEventBus modEventBus = context.getModEventBus();

        modEventBus.addListener(this::commonSetup);
        ModEntities.ENTITY_TYPES.register(modEventBus);
        ModBlocks.BLOCKS.register(modEventBus);
        ModBlockEntities.BLOCK_ENTITY_TYPES.register(modEventBus);
        ModItems.ITEMS.register(modEventBus);
        ModEffects.MOB_EFFECTS.register(modEventBus);
        ModPotions.POTIONS.register(modEventBus);
        ModRecipeSerializers.RECIPE_SERIALIZERS.register(modEventBus);
        ModSounds.SOUND_EVENTS.register(modEventBus);
        ModFeatures.FEATURES.register(modEventBus);
        ModStructures.STRUCTURE_TYPES.register(modEventBus);
        ModStructures.STRUCTURE_PIECE_TYPES.register(modEventBus);
        ModCreativeTabs.CREATIVE_TABS.register(modEventBus);
        RepathGateEvents.LOOT_MODIFIERS.register(modEventBus);
        MinecraftForge.EVENT_BUS.register(this);
        context.registerConfig(ModConfig.Type.COMMON, Config.SPEC);
        MySithMod.bootstrap(modEventBus);

        if (ModList.get().isLoaded("curios")) {
            CuriosCompat.init(modEventBus);
            LOGGER.info("Curios detected — King Slime Crown registered as trinket");
        }

        GeckoLib.initialize();
    }

    private void commonSetup(final FMLCommonSetupEvent event) {
        event.enqueueWork(() -> {
            ModNetwork.register();
            ModBrewingRecipes.register();
            // living tissue rots down like other flesh-and-plant matter (same chance as kelp or saplings)
            ComposterBlock.COMPOSTABLES.put(ModItems.LIVING_TISSUE.get(), 0.3F);
            LivingBatBrewing.register();
            if (UmrEdition.COMPLETE) { // in Core the Mirror Mage only comes disguised as a trader
                // one in the later waves, next to vanilla's raiders
                Raid.RaiderType.create("USLESS_MOBS_MIRROR_MAGE", ModEntities.MIRROR_MAGE.get(), new int[] {0, 0, 0, 0, 1, 0, 1, 1});
            }
            if (Config.oceanBiomeRegionWeight > 0) {
                Regions.register(new UmrOceanRegion(
                        ResourceLocation.tryBuild(MODID, "ocean_region"),
                        Config.oceanBiomeRegionWeight));
            }
        });
        LOGGER.info("UMR edition: {}", UmrEdition.COMPLETE ? "Complete" : "Core");
    }

    @SubscribeEvent
    public void onRegisterCommands(RegisterCommandsEvent event) {
        UmrCommand.register(event.getDispatcher());
    }

}
