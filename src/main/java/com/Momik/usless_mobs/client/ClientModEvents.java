package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.client.weapon.WeaponArmPoses;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModCreativeTabs;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.List;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.NoopRenderer;
import net.minecraft.client.renderer.entity.ThrownItemRenderer;
import net.minecraft.client.renderer.item.ItemProperties;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.FishingRodItem;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RegisterClientReloadListenersEvent;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import net.minecraftforge.registries.ForgeRegistries;
import net.mysith.client.CorruptedSilverfishQueenRenderer;
import net.mysith.client.CorruptedSilverfishRenderer;
import org.jetbrains.annotations.Nullable;

@Mod.EventBusSubscriber(
        modid = Usless_mobs.MODID,
        bus = Mod.EventBusSubscriber.Bus.MOD,
        value = Dist.CLIENT)
public final class ClientModEvents {
    private ClientModEvents() {
    }

    @SubscribeEvent
    public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        if (EditionRegister.has(ModEntities.BLAUER_SCHLEIM)) {
            event.registerEntityRenderer(ModEntities.BLAUER_SCHLEIM.get(), BlueSlimeRenderer::createRenderer);
        }
        if (EditionRegister.has(ModEntities.KING_SCHLEIM)) {
            event.registerEntityRenderer(ModEntities.KING_SCHLEIM.get(), KingSlimeRenderer::createRenderer);
        }
        if (EditionRegister.has(ModEntities.ENDER_SCHLEIM)) {
            event.registerEntityRenderer(ModEntities.ENDER_SCHLEIM.get(), EnderSlimeRenderer::createRenderer);
        }
        if (EditionRegister.has(ModEntities.CELESTIAL_SLIME)) {
            event.registerEntityRenderer(ModEntities.CELESTIAL_SLIME.get(), CelestialSlimeRenderer::createRenderer);
        }
        event.registerEntityRenderer(ModEntities.CORRUPTED_SILVERFISH.get(), CorruptedSilverfishRenderer::createRenderer);
        if (EditionRegister.has(ModEntities.CORRUPTED_SILVERFISH_QUEEN)) {
            event.registerEntityRenderer(ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), CorruptedSilverfishQueenRenderer::new);
        }
        if (EditionRegister.has(ModEntities.LIVING_BOSS)) {
            event.registerEntityRenderer(ModEntities.LIVING_BOSS.get(),
                    context -> new BlockbenchMobRenderer<>(context, "living_boss", 2.0F, 2.2F));
        }
        event.registerEntityRenderer(ModEntities.FROST_STRAY.get(),
                context -> new BlockbenchMobRenderer<>(context, "frost_stray", 1.0F, 0.5F));
        event.registerEntityRenderer(ModEntities.WEB_CAVE_SPIDER.get(), WebCaveSpiderRenderer::new);
        event.registerEntityRenderer(ModEntities.CORAL_DROWNED.get(),
                context -> new BlockbenchMobRenderer<>(context, "coral_drowned", 1.0F, 0.5F));
        event.registerEntityRenderer(ModEntities.OCTOPUS.get(),
                context -> new BlockbenchMobRenderer<>(context, "octopus", 1.0F, 0.8F));
        if (EditionRegister.has(ModEntities.WITCH_BOSS)) {
            event.registerEntityRenderer(ModEntities.WITCH_BOSS.get(),
                    context -> new BlockbenchMobRenderer<>(context, "witch_boss", 1.0F, 0.6F));
        }
        event.registerEntityRenderer(ModEntities.HELPING_ALLAY.get(),
                context -> new BlockbenchMobRenderer<>(context, "helping_allay", 1.0F, 0.3F));
        event.registerEntityRenderer(ModEntities.LIVING_SQUID.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_squid", UmrEdition.COMPLETE ? 0.7F : 1.0F, 0.8F));
        event.registerEntityRenderer(ModEntities.GIANT_SQUID.get(),
                context -> new BlockbenchMobRenderer<>(context, "giant_squid", 1.6F, 2.6F));
        event.registerEntityRenderer(ModEntities.GIANT_GLOW_SQUID.get(),
                context -> new BlockbenchMobRenderer<>(context, "giant_glow_squid", 1.6F, 2.6F));
        event.registerEntityRenderer(ModEntities.LIVING_GLOW_SQUID.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_glow_squid", UmrEdition.COMPLETE ? 0.55F : 1.0F, 0.6F));
        event.registerEntityRenderer(ModEntities.LIVING_POLAR_BEAR.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_polar_bear", 1.0F, 1.0F));
        event.registerEntityRenderer(ModEntities.LIVING_AXOLOTL.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_axolotl", 1.0F, 0.5F));
        event.registerEntityRenderer(ModEntities.LIVING_OCELOT.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_ocelot", 1.2F, 0.5F));
        event.registerEntityRenderer(ModEntities.ROOT_SPIRIT.get(),
                context -> new BlockbenchMobRenderer<>(context, "root_spirit", 0.9F, 0.3F));
        event.registerEntityRenderer(ModEntities.WITCH_HOUND.get(),
                context -> new BlockbenchMobRenderer<>(context, "witch_hound", 1.0F, 0.5F));
        event.registerEntityRenderer(ModEntities.WITCH_DECOY.get(), WitchDecoyRenderer::new);
        event.registerEntityRenderer(ModEntities.LIVING_BAT.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_bat", 1.0F, 0.3F));
        event.registerEntityRenderer(ModEntities.ROOTED_HUSK.get(),
                context -> new BlockbenchMobRenderer<>(context, "rooted_husk", 1.0F, 0.5F));
        if (EditionRegister.has(ModEntities.SLIME_SPIKE)) {
            event.registerEntityRenderer(ModEntities.SLIME_SPIKE.get(), ThrownItemRenderer::new);
        }
        event.registerEntityRenderer(ModEntities.LIVING_LLAMA.get(), LivingLlamaRenderer::new);
        event.registerEntityRenderer(ModEntities.LIVING_PIG.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_pig", 1.0F, 0.7F));
        event.registerEntityRenderer(ModEntities.LIVING_COW.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_cow", 1.0F, 0.7F));
        event.registerEntityRenderer(ModEntities.LIVING_SHEEP.get(), LivingSheepRenderer::new);
        event.registerEntityRenderer(ModEntities.LIVING_CHICKEN.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_chicken", 0.8F, 0.25F));
        event.registerEntityRenderer(ModEntities.LIVING_RABBIT.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_rabbit", UmrEdition.COMPLETE ? 0.7F : 0.6F, 0.3F));
        event.registerEntityRenderer(ModEntities.CARAVAN_TRADER.get(),
                context -> new BlockbenchMobRenderer<>(context, "caravan_trader", 0.94F, 0.5F));
        event.registerEntityRenderer(ModEntities.SNOW_GUARD.get(),
                context -> new BlockbenchMobRenderer<>(context, "snow_guard", 1.0F, 0.5F));
        event.registerEntityRenderer(ModEntities.STORM_STEED.get(),
                context -> new BlockbenchMobRenderer<>(context, "storm_steed", 1.0F, 0.75F));
        event.registerEntityRenderer(ModEntities.LIVING_WOLF.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_wolf", 1.0F, 0.5F));
        event.registerEntityRenderer(ModEntities.LIVING_MOOSHROOM.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_mooshroom", 1.0F, 0.7F));
        event.registerEntityRenderer(ModEntities.LIVING_PARROT.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_parrot", 1.0F, 0.3F));
        event.registerEntityRenderer(ModEntities.GRAVE_STEED.get(),
                context -> new BlockbenchMobRenderer<>(context, "grave_steed", 1.0F, 0.75F));
        if (EditionRegister.has(ModEntities.MIRROR_MAGE)) {
            event.registerEntityRenderer(ModEntities.MIRROR_MAGE.get(),
                    MirrorMageRenderer::new);
            event.registerEntityRenderer(ModEntities.MIRROR_DECOY.get(), MirrorDecoyRenderer::new);
        }
        event.registerEntityRenderer(ModEntities.LIVING_COD.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_cod", 0.62F, 0.35F));
        event.registerEntityRenderer(ModEntities.LIVING_SALMON.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_salmon", 0.68F, 0.4F));
        event.registerEntityRenderer(ModEntities.LIVING_PUFFERFISH.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_pufferfish", 0.6F, 0.25F));
        event.registerEntityRenderer(ModEntities.LIVING_TROPICAL_FISH.get(), LivingTropicalFishRenderer::new);
        event.registerEntityRenderer(ModEntities.PUFFER_SPINE.get(), ThrownItemRenderer::new);
        event.registerEntityRenderer(ModEntities.LIVING_STRIDER.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_strider", 1.0F, 0.5F));
        event.registerEntityRenderer(ModEntities.LIVING_PANDA.get(),
                context -> new BlockbenchMobRenderer<>(context, "living_panda", 1.0F, 0.9F));
        event.registerEntityRenderer(ModEntities.WATER_SHOT.get(), NoopRenderer::new);
    }

    /**
     * Emissive pass of the worn True Path / Balance armour (see {@link WornArmorGlowLayer}) on every renderer that
     * draws humanoid armour: both player skins, armour stands and humanoid mobs (zombies, skeletons, piglins ...).
     */
    @SubscribeEvent
    @SuppressWarnings({"rawtypes", "unchecked"})
    public static void addArmorGlowLayers(EntityRenderersEvent.AddLayers event) {
        for (String skin : event.getSkins()) {
            if (event.getPlayerSkin(skin) instanceof LivingEntityRenderer renderer
                    && renderer.getModel() instanceof HumanoidModel) {
                renderer.addLayer(new WornArmorGlowLayer(renderer));
                renderer.addLayer(new LookoutParrotShoulderLayer(renderer));
            }
        }
        for (EntityType<?> type : ForgeRegistries.ENTITY_TYPES.getValues()) {
            // endermen use a humanoid model but never draw armour
            if (event.getEntityRenderer(type) instanceof LivingEntityRenderer renderer
                    && renderer.getModel() instanceof HumanoidModel && type != EntityType.ENDERMAN) {
                renderer.addLayer(new WornArmorGlowLayer(renderer));
            }
        }
    }

    @SubscribeEvent
    public static void registerReloadListeners(RegisterClientReloadListenersEvent event) {
        event.registerReloadListener((ResourceManagerReloadListener) manager -> WornArmorGlowLayer.clearCache());
    }

    // No named "end_portal" render type for item models: Forge requires the NEW_ENTITY vertex format for the
    // entity slot of a named render type and RenderType.endPortal() is POSITION only (client crashed at start,
    // found by the Alpha 1 client QA). The void swords paint a starfield instead; the Voidbound scythe draws the
    // real end portal shader in ScythePortalLayer (GeckoLib layer, no item-model render type involved).

    @SubscribeEvent
    public static void registerKeyMappings(RegisterKeyMappingsEvent event) {
        event.register(ModKeyMappings.TOGGLE_SLIME_EFFECTS);
    }

    /** Needle angle of the slime compass and the Ortskompass towards TargetX/TargetZ. */
    private static float targetAngle(ItemStack stack, @Nullable ClientLevel level,
                                     @Nullable LivingEntity livingEntity, int seed) {
        if (livingEntity == null || stack.getTag() == null
                || !stack.getTag().contains("TargetX") || !stack.getTag().contains("TargetZ")) {
            return 0.0F;
        }
        double dx = stack.getTag().getInt("TargetX") + 0.5D - livingEntity.getX();
        double dz = stack.getTag().getInt("TargetZ") + 0.5D - livingEntity.getZ();
        if (dx * dx + dz * dz < 0.0001D) {
            return 0.0F;
        }
        double targetYaw = Math.toDegrees(Math.atan2(dz, dx)) - 90.0D;
        double relativeAngle = Mth.wrapDegrees(targetYaw - livingEntity.getYRot()) / 360.0D;
        return (float) (relativeAngle < 0.0D ? relativeAngle + 1.0D : relativeAngle);
    }

    @SubscribeEvent
    public static void onClientSetup(FMLClientSetupEvent event) {
        ModCreativeTabs.repathVisible = ClientRepathState::isEnabled;
        // custom arm poses extend an enum: create them before HumanoidModel first switches over it
        event.enqueueWork(WeaponArmPoses::init);
        event.enqueueWork(() -> {
            if (EditionRegister.has(ModItems.SLIME_KOMPASS)) {
                ItemProperties.register(ModItems.SLIME_KOMPASS.get(),
                        ResourceLocation.tryBuild(Usless_mobs.MODID, "slime_kompass_angle"), ClientModEvents::targetAngle);
                ItemProperties.register(ModItems.SITE_COMPASS.get(),
                        ResourceLocation.tryBuild(Usless_mobs.MODID, "site_compass_angle"), ClientModEvents::targetAngle);
            }
        });
        // Glowbait fishing rod: vanilla "cast" property, so the glowbait_fishing_rod_cast model shows while fishing.
        event.enqueueWork(() -> ItemProperties.register(ModItems.GLOWBAIT_FISHING_ROD.get(),
                ResourceLocation.withDefaultNamespace("cast"), (stack, level, entity, seed) -> {
                    if (!(entity instanceof Player player)
                            || player.fishing == null) {
                        return 0.0F;
                    }
                    boolean main = entity.getMainHandItem() == stack;
                    boolean off = entity.getOffhandItem() == stack;
                    if (entity.getMainHandItem().getItem() instanceof FishingRodItem) {
                        off = false;
                    }
                    return (main || off) ? 1.0F : 0.0F;
                }));
        // UMR shields (living, voidbound, balance, celestial): same "blocking" property as the vanilla shield, so the
        // *_blocking item model override raises the shield while blocking.
        event.enqueueWork(() -> {
            for (var shieldObject : List.of(ModItems.LIVING_SHIELD, ModItems.VOIDBOUND_SHIELD,
                    ModItems.BALANCE_SHIELD, ModItems.CELESTIAL_SHIELD)) {
                if (!EditionRegister.has(shieldObject)) {
                    continue; // Repath shields are not registered in the core edition.
                }
                ItemProperties.register(shieldObject.get(), ResourceLocation.withDefaultNamespace("blocking"),
                        (stack, level, entity, seed) ->
                                entity != null && entity.isUsingItem() && entity.getUseItem() == stack ? 1.0F : 0.0F);
            }
        });
    }
}
