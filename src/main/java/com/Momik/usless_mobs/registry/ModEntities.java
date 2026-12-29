package com.Momik.usless_mobs.registry;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.Momik.usless_mobs.entity.CelestialSlimeEntity;
import com.Momik.usless_mobs.entity.CoralDrownedEntity;
import com.Momik.usless_mobs.entity.EnderSlimeEntity;
import com.Momik.usless_mobs.entity.FrostStrayEntity;
import com.Momik.usless_mobs.entity.GiantGlowSquidEntity;
import com.Momik.usless_mobs.entity.GiantSquidEntity;
import com.Momik.usless_mobs.entity.HelpingAllayEntity;
import com.Momik.usless_mobs.entity.KingSlimeEntity;
import com.Momik.usless_mobs.entity.LivingAxolotlEntity;
import com.Momik.usless_mobs.entity.LivingBatEntity;
import com.Momik.usless_mobs.entity.LivingBossEntity;
import com.Momik.usless_mobs.entity.LivingCodEntity;
import com.Momik.usless_mobs.entity.LivingGlowSquidEntity;
import com.Momik.usless_mobs.entity.LivingLlamaEntity;
import com.Momik.usless_mobs.entity.LivingPigEntity;
import com.Momik.usless_mobs.entity.LivingCowEntity;
import com.Momik.usless_mobs.entity.LivingSheepEntity;
import com.Momik.usless_mobs.entity.LivingChickenEntity;
import com.Momik.usless_mobs.entity.LivingRabbitEntity;
import com.Momik.usless_mobs.entity.CaravanTraderEntity;
import com.Momik.usless_mobs.entity.MirrorDecoyEntity;
import com.Momik.usless_mobs.entity.MirrorMageEntity;
import com.Momik.usless_mobs.entity.SnowGuardEntity;
import com.Momik.usless_mobs.entity.StormSteedEntity;
import com.Momik.usless_mobs.entity.LivingWolfEntity;
import com.Momik.usless_mobs.entity.LivingMooshroomEntity;
import com.Momik.usless_mobs.entity.LivingParrotEntity;
import com.Momik.usless_mobs.entity.GraveSteedEntity;
import com.Momik.usless_mobs.entity.LivingOcelotEntity;
import com.Momik.usless_mobs.entity.LivingPandaEntity;
import com.Momik.usless_mobs.entity.LivingPolarBearEntity;
import com.Momik.usless_mobs.entity.LivingPufferfishEntity;
import com.Momik.usless_mobs.entity.LivingSalmonEntity;
import com.Momik.usless_mobs.entity.LivingSquidEntity;
import com.Momik.usless_mobs.entity.LivingStriderEntity;
import com.Momik.usless_mobs.entity.LivingTropicalFishEntity;
import com.Momik.usless_mobs.entity.OctopusEntity;
import com.Momik.usless_mobs.entity.PufferSpineProjectile;
import com.Momik.usless_mobs.entity.RootSpiritEntity;
import com.Momik.usless_mobs.entity.RootedHuskEntity;
import com.Momik.usless_mobs.entity.SlimeSpikeProjectile;
import com.Momik.usless_mobs.entity.WaterShotProjectile;
import com.Momik.usless_mobs.entity.WebCaveSpiderEntity;
import com.Momik.usless_mobs.entity.WitchBossEntity;
import com.Momik.usless_mobs.entity.WitchDecoyEntity;
import com.Momik.usless_mobs.entity.WitchHoundEntity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.block.Blocks;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;
import net.mysith.silverfish.CorruptedSilverfishEntity;
import net.mysith.silverfish.CorruptedSilverfishQueenEntity;

public final class ModEntities {
    private ModEntities() {}

    /** Size of a mob whose Core model has the body of its vanilla original (tools/blockbench/core_mobs). */
    private static float coreOr(float core, float complete) {
        return UmrEdition.COMPLETE ? complete : core;
    }

    public static final EditionDeferredRegister<EntityType<?>> ENTITY_TYPES = EditionDeferredRegister.of(DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, Usless_mobs.MODID));

    public static final RegistryObject<EntityType<BlueSlimeEntity>> BLAUER_SCHLEIM = ENTITY_TYPES.register("blauer_schleim",
            () -> EntityType.Builder.of(BlueSlimeEntity::new, MobCategory.MONSTER)
                    .sized(2.04F, 2.04F)
                    .clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":blauer_schleim"));

    public static final RegistryObject<EntityType<KingSlimeEntity>> KING_SCHLEIM = ENTITY_TYPES.register("king_schleim",
            () -> EntityType.Builder.of(KingSlimeEntity::new, MobCategory.MONSTER)
                    .sized(2.04F, 2.04F)
                    .clientTrackingRange(10)
                    .fireImmune()
                    .build(Usless_mobs.MODID + ":king_schleim"));

    /** Water bolt of the axolotl "Blasenstoss" and the coral drowned "Wasserbändigen". */
    public static final RegistryObject<EntityType<WaterShotProjectile>> WATER_SHOT = ENTITY_TYPES.register("water_shot",
            () -> EntityType.Builder.<WaterShotProjectile>of(WaterShotProjectile::new, MobCategory.MISC)
                    .sized(0.25F, 0.25F)
                    .clientTrackingRange(4)
                    .updateInterval(10)
                    .build(Usless_mobs.MODID + ":water_shot"));

    public static final RegistryObject<EntityType<SlimeSpikeProjectile>> SLIME_SPIKE = ENTITY_TYPES.register("slime_spike",
            () -> EntityType.Builder.<SlimeSpikeProjectile>of(SlimeSpikeProjectile::new, MobCategory.MISC)
                    .sized(0.3F, 0.3F)
                    .clientTrackingRange(4)
                    .updateInterval(10)
                    .build(Usless_mobs.MODID + ":slime_spike"));

    public static final RegistryObject<EntityType<EnderSlimeEntity>> ENDER_SCHLEIM = ENTITY_TYPES.register("ender_schleim",
            () -> EntityType.Builder.of(EnderSlimeEntity::new, MobCategory.MONSTER)
                    .sized(2.04F, 2.04F)
                    .clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":ender_schleim"));

    public static final RegistryObject<EntityType<CelestialSlimeEntity>> CELESTIAL_SLIME = ENTITY_TYPES.register("celestial_slime",
            () -> EntityType.Builder.of(CelestialSlimeEntity::new, MobCategory.MONSTER)
                    .sized(2.04F, 2.04F)
                    .clientTrackingRange(10)
                    .fireImmune()
                    .build(Usless_mobs.MODID + ":celestial_slime"));

    public static final RegistryObject<EntityType<CorruptedSilverfishEntity>> CORRUPTED_SILVERFISH = ENTITY_TYPES.register("corrupted_silverfish",
            () -> EntityType.Builder.of(CorruptedSilverfishEntity::new, MobCategory.MONSTER)
                    .sized(CorruptedSilverfishEntity.BODY_WIDTH, CorruptedSilverfishEntity.BODY_HEIGHT)
                    .clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":corrupted_silverfish"));

    public static final RegistryObject<EntityType<CorruptedSilverfishQueenEntity>> CORRUPTED_SILVERFISH_QUEEN = ENTITY_TYPES.register("corrupted_silverfish_queen",
            () -> EntityType.Builder.of(CorruptedSilverfishQueenEntity::new, MobCategory.MONSTER)
                    .sized(1.728F, 1.2F)   // the corrupted silverfish body (0.72 x 0.50) times CorruptedSilverfishQueenEntity.SCALE
                    .clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":corrupted_silverfish_queen"));

    public static final RegistryObject<EntityType<LivingBossEntity>> LIVING_BOSS = ENTITY_TYPES.register("living_boss",
            () -> EntityType.Builder.of(LivingBossEntity::new, MobCategory.MONSTER)
                    .sized(3.70F, 3.50F)
                    .clientTrackingRange(12)
                    .build(Usless_mobs.MODID + ":living_boss"));

    public static final RegistryObject<EntityType<FrostStrayEntity>> FROST_STRAY = ENTITY_TYPES.register("frost_stray",
            () -> EntityType.Builder.of(FrostStrayEntity::new, MobCategory.MONSTER)
                    .sized(coreOr(0.60F, 0.70F), 1.99F)
                    .clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":frost_stray"));

    public static final RegistryObject<EntityType<WebCaveSpiderEntity>> WEB_CAVE_SPIDER = ENTITY_TYPES.register("web_cave_spider",
            () -> EntityType.Builder.of(WebCaveSpiderEntity::new, MobCategory.MONSTER)
                    .sized(coreOr(0.70F, 0.95F), coreOr(0.50F, 0.56F))
                    .clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":web_cave_spider"));

    public static final RegistryObject<EntityType<CoralDrownedEntity>> CORAL_DROWNED = ENTITY_TYPES.register("coral_drowned",
            () -> EntityType.Builder.of(CoralDrownedEntity::new, MobCategory.MONSTER)
                    .sized(coreOr(0.60F, 0.70F), coreOr(1.95F, 1.99F))
                    .clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":coral_drowned"));

    public static final RegistryObject<EntityType<OctopusEntity>> OCTOPUS = ENTITY_TYPES.register("octopus",
            () -> EntityType.Builder.of(OctopusEntity::new, MobCategory.WATER_CREATURE)
                    .sized(1.30F, 0.85F)
                    .clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":octopus"));

    public static final RegistryObject<EntityType<WitchBossEntity>> WITCH_BOSS = ENTITY_TYPES.register("witch_boss",
            () -> EntityType.Builder.of(WitchBossEntity::new, MobCategory.MONSTER)
                    .sized(0.80F, 2.30F)
                    .clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":witch_boss"));

    public static final RegistryObject<EntityType<HelpingAllayEntity>> HELPING_ALLAY = ENTITY_TYPES.register("helping_allay",
            () -> EntityType.Builder.of(HelpingAllayEntity::new, MobCategory.CREATURE)
                    .sized(0.60F, 0.95F)
                    .clientTrackingRange(10)
                    .updateInterval(2)
                    .build(Usless_mobs.MODID + ":helping_allay"));

    public static final RegistryObject<EntityType<LivingSquidEntity>> LIVING_SQUID = ENTITY_TYPES.register("living_squid",
            () -> EntityType.Builder.of(LivingSquidEntity::new, MobCategory.WATER_CREATURE)
                    .sized(coreOr(0.80F, 1.20F), coreOr(0.80F, 0.75F))
                    .clientTrackingRange(10)
                    .updateInterval(2)
                    .build(Usless_mobs.MODID + ":living_squid"));

    public static final RegistryObject<EntityType<GiantSquidEntity>> GIANT_SQUID = ENTITY_TYPES.register("giant_squid",
            () -> EntityType.Builder.of(GiantSquidEntity::new, MobCategory.MONSTER)
                    .sized(4.60F, 1.80F)
                    .clientTrackingRange(16)
                    .updateInterval(1)
                    .build(Usless_mobs.MODID + ":giant_squid"));

    /** Riesen-Leuchtkalmar: bioluminescent giant squid of the deep oceans and the big underwater cave (UMR core). */
    public static final RegistryObject<EntityType<GiantGlowSquidEntity>> GIANT_GLOW_SQUID = ENTITY_TYPES.register("giant_glow_squid",
            () -> EntityType.Builder.of(GiantGlowSquidEntity::new, MobCategory.MONSTER)
                    .sized(4.60F, 1.80F)
                    .clientTrackingRange(16)
                    .updateInterval(1)
                    .build(Usless_mobs.MODID + ":giant_glow_squid"));

    public static final RegistryObject<EntityType<LivingGlowSquidEntity>> LIVING_GLOW_SQUID = ENTITY_TYPES.register("living_glow_squid",
            () -> EntityType.Builder.of(LivingGlowSquidEntity::new, MobCategory.UNDERGROUND_WATER_CREATURE)
                    .sized(coreOr(0.80F, 0.90F), coreOr(0.80F, 0.62F))
                    .clientTrackingRange(10)
                    .updateInterval(2)
                    .build(Usless_mobs.MODID + ":living_glow_squid"));

    public static final RegistryObject<EntityType<LivingPolarBearEntity>> LIVING_POLAR_BEAR = ENTITY_TYPES.register("living_polar_bear",
            () -> EntityType.Builder.of(LivingPolarBearEntity::new, MobCategory.CREATURE)
                    .sized(1.50F, 1.40F)
                    .clientTrackingRange(10)
                    .updateInterval(2)
                    .build(Usless_mobs.MODID + ":living_polar_bear"));

    public static final RegistryObject<EntityType<LivingAxolotlEntity>> LIVING_AXOLOTL = ENTITY_TYPES.register("living_axolotl",
            () -> EntityType.Builder.of(LivingAxolotlEntity::new, MobCategory.AXOLOTLS)
                    .sized(0.70F, 0.45F)
                    .clientTrackingRange(10)
                    .updateInterval(2)
                    .build(Usless_mobs.MODID + ":living_axolotl"));

    public static final RegistryObject<EntityType<LivingOcelotEntity>> LIVING_OCELOT = ENTITY_TYPES.register("living_ocelot",
            () -> EntityType.Builder.of(LivingOcelotEntity::new, MobCategory.CREATURE)
                    // Body and shoulders; head and tail reach out of the box like on vanilla cats.
                    .sized(0.70F, 0.95F)
                    .clientTrackingRange(10)
                    .updateInterval(2)
                    .build(Usless_mobs.MODID + ":living_ocelot"));

    // own behaviour; in UMR Core they replace the vanilla animal (CoreMobReplacement). Caravan Llama: own model
    public static final RegistryObject<EntityType<LivingLlamaEntity>> LIVING_LLAMA = ENTITY_TYPES.register("living_llama",
            () -> EntityType.Builder.of(LivingLlamaEntity::new, MobCategory.CREATURE)
                    .sized(0.9F, 1.87F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_llama"));
    public static final RegistryObject<EntityType<LivingPandaEntity>> LIVING_PANDA = ENTITY_TYPES.register("living_panda",
            () -> EntityType.Builder.of(LivingPandaEntity::new, MobCategory.CREATURE)
                    .sized(1.30F, 1.35F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_panda"));
    public static final RegistryObject<EntityType<LivingStriderEntity>> LIVING_STRIDER = ENTITY_TYPES.register("living_strider",
            () -> EntityType.Builder.of(LivingStriderEntity::new, MobCategory.CREATURE)
                    .fireImmune().sized(1.00F, 1.80F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_strider"));

    // Farm animals and the wandering trader (Dec. 2026): own models and use; in UMR Core they replace the vanilla mob
    public static final RegistryObject<EntityType<LivingPigEntity>> LIVING_PIG = ENTITY_TYPES.register("living_pig",
            () -> EntityType.Builder.of(LivingPigEntity::new, MobCategory.CREATURE)
                    .sized(0.90F, 0.90F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_pig"));
    public static final RegistryObject<EntityType<LivingCowEntity>> LIVING_COW = ENTITY_TYPES.register("living_cow",
            () -> EntityType.Builder.of(LivingCowEntity::new, MobCategory.CREATURE)
                    .sized(0.90F, 1.50F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_cow"));
    public static final RegistryObject<EntityType<LivingSheepEntity>> LIVING_SHEEP = ENTITY_TYPES.register("living_sheep",
            () -> EntityType.Builder.of(LivingSheepEntity::new, MobCategory.CREATURE)
                    .sized(0.90F, 1.30F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_sheep"));
    public static final RegistryObject<EntityType<LivingChickenEntity>> LIVING_CHICKEN = ENTITY_TYPES.register("living_chicken",
            () -> EntityType.Builder.of(LivingChickenEntity::new, MobCategory.CREATURE)
                    .sized(0.40F, 0.76F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_chicken"));
    public static final RegistryObject<EntityType<LivingRabbitEntity>> LIVING_RABBIT = ENTITY_TYPES.register("living_rabbit",
            () -> EntityType.Builder.of(LivingRabbitEntity::new, MobCategory.CREATURE)
                    .sized(0.40F, 0.50F).clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":living_rabbit"));
    public static final RegistryObject<EntityType<CaravanTraderEntity>> CARAVAN_TRADER = ENTITY_TYPES.register("caravan_trader",
            () -> EntityType.Builder.of(CaravanTraderEntity::new, MobCategory.CREATURE)
                    .sized(0.60F, 1.95F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":caravan_trader"));
    public static final RegistryObject<EntityType<SnowGuardEntity>> SNOW_GUARD = ENTITY_TYPES.register("snow_guard",
            () -> EntityType.Builder.of(SnowGuardEntity::new, MobCategory.MISC)
                    .sized(0.80F, 1.90F).clientTrackingRange(8).immuneTo(Blocks.POWDER_SNOW)
                    .build(Usless_mobs.MODID + ":snow_guard"));
    public static final RegistryObject<EntityType<StormSteedEntity>> STORM_STEED = ENTITY_TYPES.register("storm_steed",
            () -> EntityType.Builder.of(StormSteedEntity::new, MobCategory.CREATURE)
                    .sized(1.3964844F, 1.60F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":storm_steed"));
    public static final RegistryObject<EntityType<LivingWolfEntity>> LIVING_WOLF = ENTITY_TYPES.register("living_wolf",
            () -> EntityType.Builder.of(LivingWolfEntity::new, MobCategory.CREATURE)
                    .sized(0.60F, 0.85F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_wolf"));
    public static final RegistryObject<EntityType<LivingMooshroomEntity>> LIVING_MOOSHROOM = ENTITY_TYPES.register("living_mooshroom",
            () -> EntityType.Builder.of(LivingMooshroomEntity::new, MobCategory.CREATURE)
                    .sized(0.90F, 1.40F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":living_mooshroom"));
    public static final RegistryObject<EntityType<LivingParrotEntity>> LIVING_PARROT = ENTITY_TYPES.register("living_parrot",
            () -> EntityType.Builder.of(LivingParrotEntity::new, MobCategory.CREATURE)
                    .sized(0.50F, 0.90F).clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":living_parrot"));
    public static final RegistryObject<EntityType<GraveSteedEntity>> GRAVE_STEED = ENTITY_TYPES.register("grave_steed",
            () -> EntityType.Builder.of(GraveSteedEntity::new, MobCategory.CREATURE)
                    .sized(1.3964844F, 1.60F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":grave_steed"));
    /** Only UMR Complete: vanilla never spawns its illusioner, so there is nothing to replace in Core. */
    public static final RegistryObject<EntityType<MirrorMageEntity>> MIRROR_MAGE = ENTITY_TYPES.register("mirror_mage",
            () -> EntityType.Builder.of(MirrorMageEntity::new, MobCategory.MONSTER)
                    .sized(0.60F, 1.95F).clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":mirror_mage"));
    public static final RegistryObject<EntityType<MirrorDecoyEntity>> MIRROR_DECOY = ENTITY_TYPES.register("mirror_decoy",
            () -> EntityType.Builder.of(MirrorDecoyEntity::new, MobCategory.MISC)
                    .sized(0.60F, 1.80F).clientTrackingRange(8).noSave()
                    .build(Usless_mobs.MODID + ":mirror_decoy"));

    // UMR fish: own Blockbench models; in UMR Core they replace cod, salmon and pufferfish (CoreMobReplacement)
    public static final RegistryObject<EntityType<LivingCodEntity>> LIVING_COD = ENTITY_TYPES.register("living_cod",
            () -> EntityType.Builder.of(LivingCodEntity::new, MobCategory.WATER_AMBIENT)
                    .sized(0.50F, 0.35F).clientTrackingRange(4)
                    .build(Usless_mobs.MODID + ":living_cod"));
    public static final RegistryObject<EntityType<LivingSalmonEntity>> LIVING_SALMON = ENTITY_TYPES.register("living_salmon",
            () -> EntityType.Builder.of(LivingSalmonEntity::new, MobCategory.WATER_AMBIENT)
                    .sized(0.60F, 0.38F).clientTrackingRange(4)
                    .build(Usless_mobs.MODID + ":living_salmon"));
    public static final RegistryObject<EntityType<LivingPufferfishEntity>> LIVING_PUFFERFISH = ENTITY_TYPES.register("living_pufferfish",
            () -> EntityType.Builder.of(LivingPufferfishEntity::new, MobCategory.WATER_AMBIENT)
                    .sized(0.7F, 0.7F).clientTrackingRange(4)
                    .build(Usless_mobs.MODID + ":living_pufferfish"));
    public static final RegistryObject<EntityType<LivingTropicalFishEntity>> LIVING_TROPICAL_FISH = ENTITY_TYPES.register("living_tropical_fish",
            () -> EntityType.Builder.of(LivingTropicalFishEntity::new, MobCategory.WATER_AMBIENT)
                    .sized(0.50F, 0.50F).clientTrackingRange(4)
                    .build(Usless_mobs.MODID + ":living_tropical_fish"));
    public static final RegistryObject<EntityType<PufferSpineProjectile>> PUFFER_SPINE = ENTITY_TYPES.register("puffer_spine",
            () -> EntityType.Builder.<PufferSpineProjectile>of(PufferSpineProjectile::new, MobCategory.MISC)
                    .sized(0.25F, 0.25F).clientTrackingRange(4).updateInterval(10)
                    .build(Usless_mobs.MODID + ":puffer_spine"));

    // summons and decoys: vanilla behaviour, own models, own entity types for their own look and voice
    public static final RegistryObject<EntityType<RootSpiritEntity>> ROOT_SPIRIT = ENTITY_TYPES.register("root_spirit",
            () -> EntityType.Builder.of(RootSpiritEntity::new, MobCategory.MONSTER)
                    .sized(0.50F, 1.00F).fireImmune().clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":root_spirit"));
    public static final RegistryObject<EntityType<WitchHoundEntity>> WITCH_HOUND = ENTITY_TYPES.register("witch_hound",
            () -> EntityType.Builder.of(WitchHoundEntity::new, MobCategory.MONSTER)
                    .sized(0.70F, 0.95F).clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":witch_hound"));
    public static final RegistryObject<EntityType<WitchDecoyEntity>> WITCH_DECOY = ENTITY_TYPES.register("witch_decoy",
            () -> EntityType.Builder.of(WitchDecoyEntity::new, MobCategory.MISC)
                    .sized(0.4F, 0.5F).clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":witch_decoy"));

    public static final RegistryObject<EntityType<LivingBatEntity>> LIVING_BAT = ENTITY_TYPES.register("living_bat",
            () -> EntityType.Builder.of(LivingBatEntity::new, MobCategory.AMBIENT)
                    .sized(0.70F, 0.95F)
                    .clientTrackingRange(8)
                    .build(Usless_mobs.MODID + ":living_bat"));

    public static final RegistryObject<EntityType<RootedHuskEntity>> ROOTED_HUSK = ENTITY_TYPES.register("rooted_husk",
            () -> EntityType.Builder.of(RootedHuskEntity::new, MobCategory.MONSTER)
                    .sized(coreOr(0.60F, 0.70F), coreOr(1.95F, 1.99F))
                    .clientTrackingRange(10)
                    .build(Usless_mobs.MODID + ":rooted_husk"));
}
