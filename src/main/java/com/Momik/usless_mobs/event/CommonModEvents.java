package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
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
import com.Momik.usless_mobs.entity.MirrorDecoyEntity;
import com.Momik.usless_mobs.entity.MirrorMageEntity;
import com.Momik.usless_mobs.entity.SnowGuardEntity;
import com.Momik.usless_mobs.entity.StormSteedEntity;
import com.Momik.usless_mobs.entity.FarmAnimals;
import com.Momik.usless_mobs.entity.LivingWolfEntity;
import com.Momik.usless_mobs.entity.LivingParrotEntity;
import com.Momik.usless_mobs.entity.GraveSteedEntity;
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
import com.Momik.usless_mobs.entity.LivingOcelotEntity;
import com.Momik.usless_mobs.entity.LivingPandaEntity;
import com.Momik.usless_mobs.entity.LivingPolarBearEntity;
import com.Momik.usless_mobs.entity.LivingPufferfishEntity;
import com.Momik.usless_mobs.entity.LivingSalmonEntity;
import com.Momik.usless_mobs.entity.LivingSquidEntity;
import com.Momik.usless_mobs.entity.LivingStriderEntity;
import com.Momik.usless_mobs.entity.LivingTropicalFishEntity;
import com.Momik.usless_mobs.entity.OctopusEntity;
import com.Momik.usless_mobs.entity.RootedHuskEntity;
import com.Momik.usless_mobs.entity.WebCaveSpiderEntity;
import com.Momik.usless_mobs.entity.WitchBossEntity;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModEntities;
import java.util.List;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.GlowSquid;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.entity.ambient.Bat;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.PolarBear;
import net.minecraft.world.entity.animal.Rabbit;
import net.minecraft.world.entity.animal.WaterAnimal;
import net.minecraft.world.entity.animal.Wolf;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.Strider;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.event.entity.EntityAttributeCreationEvent;
import net.minecraftforge.event.entity.SpawnPlacementRegisterEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.mysith.silverfish.CorruptedSilverfishEntity;
import net.mysith.silverfish.CorruptedSilverfishQueenEntity;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, bus = Mod.EventBusSubscriber.Bus.MOD)
public final class CommonModEvents {
    private CommonModEvents() {
    }

    @SubscribeEvent
    public static void registerAttributes(EntityAttributeCreationEvent event) {
        if (EditionRegister.has(ModEntities.BLAUER_SCHLEIM)) {
            event.put(ModEntities.BLAUER_SCHLEIM.get(), BlueSlimeEntity.createAttributes().build());
        }
        if (EditionRegister.has(ModEntities.KING_SCHLEIM)) {
            event.put(ModEntities.KING_SCHLEIM.get(), KingSlimeEntity.createAttributes().build());
        }
        if (EditionRegister.has(ModEntities.ENDER_SCHLEIM)) {
            event.put(ModEntities.ENDER_SCHLEIM.get(), EnderSlimeEntity.createAttributes().build());
        }
        if (EditionRegister.has(ModEntities.CELESTIAL_SLIME)) {
            event.put(ModEntities.CELESTIAL_SLIME.get(), CelestialSlimeEntity.createAttributes().build());
        }
        event.put(ModEntities.CORRUPTED_SILVERFISH.get(), CorruptedSilverfishEntity.createAttributes().build());
        if (EditionRegister.has(ModEntities.CORRUPTED_SILVERFISH_QUEEN)) {
            event.put(ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), CorruptedSilverfishQueenEntity.createQueenAttributes().build());
        }
        if (EditionRegister.has(ModEntities.LIVING_BOSS)) {
            event.put(ModEntities.LIVING_BOSS.get(), LivingBossEntity.createAttributes().build());
        }
        event.put(ModEntities.FROST_STRAY.get(), FrostStrayEntity.createAttributes().build());
        event.put(ModEntities.WEB_CAVE_SPIDER.get(), WebCaveSpiderEntity.createAttributes().build());
        event.put(ModEntities.CORAL_DROWNED.get(), CoralDrownedEntity.createAttributes().build());
        event.put(ModEntities.OCTOPUS.get(), OctopusEntity.createAttributes().build());
        if (EditionRegister.has(ModEntities.WITCH_BOSS)) {
            event.put(ModEntities.WITCH_BOSS.get(), WitchBossEntity.createAttributes().build());
        }
        event.put(ModEntities.HELPING_ALLAY.get(), HelpingAllayEntity.createAttributes().build());
        event.put(ModEntities.LIVING_SQUID.get(), LivingSquidEntity.createAttributes().build());
        event.put(ModEntities.GIANT_SQUID.get(), GiantSquidEntity.createAttributes().build());
        event.put(ModEntities.GIANT_GLOW_SQUID.get(), GiantGlowSquidEntity.createAttributes().build());
        event.put(ModEntities.LIVING_GLOW_SQUID.get(), LivingGlowSquidEntity.createAttributes().build());
        event.put(ModEntities.LIVING_POLAR_BEAR.get(), LivingPolarBearEntity.createAttributes().build());
        event.put(ModEntities.LIVING_AXOLOTL.get(), LivingAxolotlEntity.createAttributes().build());
        event.put(ModEntities.LIVING_OCELOT.get(), LivingOcelotEntity.createAttributes().build());
        event.put(ModEntities.LIVING_BAT.get(), LivingBatEntity.createAttributes().build());
        event.put(ModEntities.ROOT_SPIRIT.get(), Vex.createAttributes().build());
        event.put(ModEntities.WITCH_HOUND.get(), Wolf.createAttributes().build());
        event.put(ModEntities.WITCH_DECOY.get(), Rabbit.createAttributes().build());
        event.put(ModEntities.ROOTED_HUSK.get(), RootedHuskEntity.createAttributes().build());
        event.put(ModEntities.LIVING_LLAMA.get(), LivingLlamaEntity.createAttributes().build());
        event.put(ModEntities.LIVING_PANDA.get(), LivingPandaEntity.createAttributes().build());
        event.put(ModEntities.LIVING_STRIDER.get(), LivingStriderEntity.createAttributes().build());
        event.put(ModEntities.LIVING_PIG.get(), LivingPigEntity.createAttributes().build());
        event.put(ModEntities.LIVING_COW.get(), LivingCowEntity.createAttributes().build());
        event.put(ModEntities.LIVING_SHEEP.get(), LivingSheepEntity.createAttributes().build());
        event.put(ModEntities.LIVING_CHICKEN.get(), LivingChickenEntity.createAttributes().build());
        event.put(ModEntities.LIVING_RABBIT.get(), LivingRabbitEntity.createAttributes().build());
        event.put(ModEntities.CARAVAN_TRADER.get(), Mob.createMobAttributes().build()); // like vanilla's
        event.put(ModEntities.SNOW_GUARD.get(), SnowGuardEntity.createAttributes().build());
        event.put(ModEntities.STORM_STEED.get(), StormSteedEntity.createAttributes().build());
        event.put(ModEntities.LIVING_WOLF.get(), LivingWolfEntity.createAttributes().build());
        event.put(ModEntities.LIVING_MOOSHROOM.get(), Cow.createAttributes().build());
        event.put(ModEntities.LIVING_PARROT.get(), LivingParrotEntity.createAttributes().build());
        event.put(ModEntities.GRAVE_STEED.get(), GraveSteedEntity.createAttributes().build());
        if (EditionRegister.has(ModEntities.MIRROR_MAGE)) {
            event.put(ModEntities.MIRROR_MAGE.get(), MirrorMageEntity.createAttributes().build());
            event.put(ModEntities.MIRROR_DECOY.get(), MirrorDecoyEntity.createAttributes().build());
        }
        event.put(ModEntities.LIVING_COD.get(), LivingCodEntity.createAttributes().build());
        event.put(ModEntities.LIVING_SALMON.get(), LivingSalmonEntity.createAttributes().build());
        event.put(ModEntities.LIVING_PUFFERFISH.get(), LivingPufferfishEntity.createAttributes().build());
        event.put(ModEntities.LIVING_TROPICAL_FISH.get(), LivingTropicalFishEntity.createAttributes().build());
    }

    /** The reworked mobs extend their vanilla model; its spawn rule is typed to the vanilla entity type. */
    @SuppressWarnings("unchecked")
    private static <T extends Entity> EntityType<T> castType(
            EntityType<?> type) {
        return (EntityType<T>) type;
    }

    @SubscribeEvent
    public static void registerSpawnPlacements(SpawnPlacementRegisterEvent event) {
        if (EditionRegister.has(ModEntities.BLAUER_SCHLEIM)) {
            event.register(ModEntities.BLAUER_SCHLEIM.get(),
                    SpawnPlacements.Type.ON_GROUND,
                    Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    BlueSlimeEntity::checkBlueSlimeSpawnRules,
                    SpawnPlacementRegisterEvent.Operation.OR);
        }
        if (EditionRegister.has(ModEntities.KING_SCHLEIM)) {
            event.register(ModEntities.KING_SCHLEIM.get(),
                    SpawnPlacements.Type.ON_GROUND,
                    Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    KingSlimeEntity::checkKingSlimeSpawnRules,
                    SpawnPlacementRegisterEvent.Operation.OR);
        }
        if (EditionRegister.has(ModEntities.ENDER_SCHLEIM)) {
            event.register(ModEntities.ENDER_SCHLEIM.get(),
                    SpawnPlacements.Type.ON_GROUND,
                    Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    EnderSlimeEntity::checkEnderSlimeSpawnRules,
                    SpawnPlacementRegisterEvent.Operation.OR);
        }
        if (EditionRegister.has(ModEntities.CELESTIAL_SLIME)) {
            event.register(ModEntities.CELESTIAL_SLIME.get(),
                    SpawnPlacements.Type.ON_GROUND,
                    Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    CelestialSlimeEntity::checkCelestialSlimeSpawnRules,
                    SpawnPlacementRegisterEvent.Operation.OR);
        }
        event.register(ModEntities.CORRUPTED_SILVERFISH.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                CorruptedSilverfishEntity::checkCorruptedSilverfishSpawnRules,
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.FROST_STRAY.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                Monster::checkMonsterSpawnRules,
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.WEB_CAVE_SPIDER.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                Monster::checkMonsterSpawnRules,
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.CORAL_DROWNED.get(),
                SpawnPlacements.Type.IN_WATER,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                CoralDrownedEntity::checkCoralDrownedSpawnRules,
                SpawnPlacementRegisterEvent.Operation.OR);
        // Natural spawns of the reworked list mobs (biomes: data/usless_mobs/forge/biome_modifier/*_spawns.json).
        // Each uses its vanilla model's placement rule; without a placement entry water mobs would be
        // checked as ON_GROUND and never spawn in water.
        event.register(ModEntities.LIVING_SQUID.get(),
                SpawnPlacements.Type.IN_WATER,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> WaterAnimal
                        .checkSurfaceWaterAnimalSpawnRules(type, level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.OCTOPUS.get(),
                SpawnPlacements.Type.IN_WATER,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> WaterAnimal
                        .checkSurfaceWaterAnimalSpawnRules(type, level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_GLOW_SQUID.get(),
                SpawnPlacements.Type.IN_WATER,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> GlowSquid
                        .checkGlowSquideSpawnRules(type, level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_AXOLOTL.get(),
                SpawnPlacements.Type.IN_WATER,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                // vanilla wants clay below; the Big Underwater Cave has none, so any cave water below sea level
                (type, level, reason, pos, random) -> level.getFluidState(pos).is(FluidTags.WATER)
                        && pos.getY() < level.getSeaLevel() - 8,
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_POLAR_BEAR.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> PolarBear.checkPolarBearSpawnRules(
                        castType(type), level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_BAT.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> Bat.checkBatSpawnRules(
                        castType(type), level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.ROOTED_HUSK.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                // the vanilla husk rule: only under open sky (not in the caves below a desert), spawners anywhere
                (type, level, reason, pos, random) ->
                        Monster.checkMonsterSpawnRules(type, level, reason, pos, random)
                                && (reason == MobSpawnType.SPAWNER || level.canSeeSky(pos)),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_LLAMA.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> Animal.checkAnimalSpawnRules(
                        castType(type), level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_PANDA.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> Animal.checkAnimalSpawnRules(
                        castType(type), level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        for (var animal : List.of(ModEntities.LIVING_PIG.get(), ModEntities.LIVING_COW.get(), ModEntities.LIVING_SHEEP.get(),
                ModEntities.LIVING_CHICKEN.get())) {
            event.register(animal,
                    SpawnPlacements.Type.ON_GROUND,
                    Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    (type, level, reason, pos, random) -> Animal.checkAnimalSpawnRules(
                            castType(type), level, reason, pos, random),
                    SpawnPlacementRegisterEvent.Operation.OR);
        }
        event.register(ModEntities.LIVING_WOLF.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> FarmAnimals.canSpawnOn(BlockTags.WOLVES_SPAWNABLE_ON, level, pos),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_MOOSHROOM.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> FarmAnimals.canSpawnOn(BlockTags.MOOSHROOMS_SPAWNABLE_ON, level, pos),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_PARROT.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING,
                (type, level, reason, pos, random) -> FarmAnimals.canSpawnOn(BlockTags.PARROTS_SPAWNABLE_ON, level, pos),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.LIVING_RABBIT.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> Rabbit.checkRabbitSpawnRules(
                        castType(type), level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        event.register(ModEntities.CARAVAN_TRADER.get(),
                SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                Mob::checkMobSpawnRules,
                SpawnPlacementRegisterEvent.Operation.OR);
        if (EditionRegister.has(ModEntities.MIRROR_MAGE)) {
            event.register(ModEntities.MIRROR_MAGE.get(),
                    SpawnPlacements.Type.ON_GROUND,
                    Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    Monster::checkMonsterSpawnRules,
                    SpawnPlacementRegisterEvent.Operation.OR);
        }
        event.register(ModEntities.LIVING_STRIDER.get(),
                SpawnPlacements.Type.IN_LAVA,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                (type, level, reason, pos, random) -> Strider.checkStriderSpawnRules(
                        castType(type), level, reason, pos, random),
                SpawnPlacementRegisterEvent.Operation.OR);
        for (var fish : List.of(ModEntities.LIVING_COD.get(), ModEntities.LIVING_SALMON.get(), ModEntities.LIVING_PUFFERFISH.get(),
                ModEntities.LIVING_TROPICAL_FISH.get())) {
            event.register(fish,
                    SpawnPlacements.Type.IN_WATER,
                    Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    (type, level, reason, pos, random) -> WaterAnimal.checkSurfaceWaterAnimalSpawnRules(
                            castType(type), level, reason, pos, random),
                    SpawnPlacementRegisterEvent.Operation.OR);
        }
        event.register(ModEntities.GIANT_GLOW_SQUID.get(),
                SpawnPlacements.Type.IN_WATER,
                Heightmap.Types.OCEAN_FLOOR,
                GiantGlowSquidEntity::checkGiantGlowSquidSpawnRules,
                SpawnPlacementRegisterEvent.Operation.OR);
    }
}
