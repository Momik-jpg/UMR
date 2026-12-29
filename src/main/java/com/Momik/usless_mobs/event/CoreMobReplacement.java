package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.registry.ModEntities;
import java.util.Map;
import java.util.function.Supplier;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * UMR Core: our mobs replace the vanilla ones (UMR Complete adds them next to vanilla instead). Animals are replaced
 * completely; the stronger monsters make up about two of three, so the early game stays fair.
 * Each vanilla mob is rolled once (also mobs from older worlds and world generation); named, persistent and
 * leashed mobs stay what they are. UMR Complete only replaces mobs that have no natural spawns to add ours next to.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class CoreMobReplacement {
    public static final String ROLLED_KEY = "UmrCoreRolled";
    /** Entity tag (Entity#addTag) for mobs that must stay vanilla, e.g. swarm helpers summoned by our own mobs. */
    public static final String NO_REPLACE_TAG = "usless_mobs.no_replace";
    public static final float ANIMAL_SHARE = 1.0F;
    public static final float MONSTER_SHARE = 0.65F;

    /** Half of the skeleton traps in UMR Complete, like the Caravan Trader. */
    public static final float COMPLETE_STEED_SHARE = 0.5F;

    /** {@code completeShare}: for mobs without spawns of their own, which UMR Complete could not add next to vanilla. */
    private record Replacement(Supplier<? extends EntityType<? extends Mob>> type, float share, boolean animal, float completeShare) {
        Replacement(Supplier<? extends EntityType<? extends Mob>> type, float share, boolean animal) {
            this(type, share, animal, 0.0F);
        }

        float editionShare() {
            return UmrEdition.COMPLETE ? this.completeShare : this.share;
        }
    }

    private static Map<EntityType<?>, Replacement> replacements;

    private CoreMobReplacement() {}

    private static Map<EntityType<?>, Replacement> replacements() {
        if (replacements == null) {
            replacements = Map.ofEntries(
                    Map.entry(EntityType.SQUID, new Replacement(ModEntities.LIVING_SQUID, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.GLOW_SQUID, new Replacement(ModEntities.LIVING_GLOW_SQUID, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.BAT, new Replacement(ModEntities.LIVING_BAT, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.POLAR_BEAR, new Replacement(ModEntities.LIVING_POLAR_BEAR, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.AXOLOTL, new Replacement(ModEntities.LIVING_AXOLOTL, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.OCELOT, new Replacement(ModEntities.LIVING_OCELOT, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.LLAMA, new Replacement(ModEntities.LIVING_LLAMA, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.PANDA, new Replacement(ModEntities.LIVING_PANDA, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.STRIDER, new Replacement(ModEntities.LIVING_STRIDER, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.PIG, new Replacement(ModEntities.LIVING_PIG, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.COW, new Replacement(ModEntities.LIVING_COW, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.SHEEP, new Replacement(ModEntities.LIVING_SHEEP, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.CHICKEN, new Replacement(ModEntities.LIVING_CHICKEN, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.RABBIT, new Replacement(ModEntities.LIVING_RABBIT, ANIMAL_SHARE, true)),
                    // built by players: a snow golem always becomes a guard
                    Map.entry(EntityType.SNOW_GOLEM, new Replacement(ModEntities.SNOW_GUARD, ANIMAL_SHARE, true, ANIMAL_SHARE)),
                    Map.entry(EntityType.SKELETON_HORSE, new Replacement(ModEntities.STORM_STEED, ANIMAL_SHARE, true, COMPLETE_STEED_SHARE)),
                    Map.entry(EntityType.WOLF, new Replacement(ModEntities.LIVING_WOLF, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.MOOSHROOM, new Replacement(ModEntities.LIVING_MOOSHROOM, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.PARROT, new Replacement(ModEntities.LIVING_PARROT, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.ZOMBIE_HORSE, new Replacement(ModEntities.GRAVE_STEED, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.COD, new Replacement(ModEntities.LIVING_COD, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.SALMON, new Replacement(ModEntities.LIVING_SALMON, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.PUFFERFISH, new Replacement(ModEntities.LIVING_PUFFERFISH, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.TROPICAL_FISH, new Replacement(ModEntities.LIVING_TROPICAL_FISH, ANIMAL_SHARE, true)),
                    Map.entry(EntityType.STRAY, new Replacement(ModEntities.FROST_STRAY, MONSTER_SHARE, false)),
                    Map.entry(EntityType.HUSK, new Replacement(ModEntities.ROOTED_HUSK, MONSTER_SHARE, false)),
                    Map.entry(EntityType.DROWNED, new Replacement(ModEntities.CORAL_DROWNED, MONSTER_SHARE, false)),
                    Map.entry(EntityType.CAVE_SPIDER, new Replacement(ModEntities.WEB_CAVE_SPIDER, MONSTER_SHARE, false)),
                    Map.entry(EntityType.SILVERFISH, new Replacement(ModEntities.CORRUPTED_SILVERFISH, MONSTER_SHARE, false)),
                    // the pearl mite: overworld soul mites are the weaker 16/3 form (SoulEndermite#finalizeSpawn)
                    Map.entry(EntityType.ENDERMITE, new Replacement(net.mysith.registry.ModEntities.SOUL_ENDERMITE, MONSTER_SHARE, false)));
        }
        return replacements;
    }

    /** The UMR type that replaces this vanilla type in UMR Core, or null. */
    public static EntityType<? extends Mob> replacementFor(EntityType<?> vanilla) {
        Replacement replacement = replacements().get(vanilla);
        return replacement == null ? null : replacement.type().get();
    }

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onJoinLevel(EntityJoinLevelEvent event) {
        if (!(event.getLevel() instanceof ServerLevel level) || !(event.getEntity() instanceof Mob mob)) {
            return;
        }
        Replacement replacement = replacements().get(mob.getType());
        if (replacement == null || replacement.editionShare() <= 0.0F || mob.getPersistentData().getBoolean(ROLLED_KEY)) {
            return;
        }
        mob.getPersistentData().putBoolean(ROLLED_KEY, true);
        if (mob.getTags().contains(NO_REPLACE_TAG) || mob.hasCustomName() || mob.isPersistenceRequired() || mob.isLeashed() || mob.isPassenger() || mob.isVehicle()
                || level.random.nextFloat() >= replacement.editionShare()) {
            return;
        }
        Mob umr = replacement.type().get().create(level);
        if (umr == null) {
            return;
        }
        if (replacement.animal()) {
            // keep age, variant, air and the like; our own attributes and full health stay
            CompoundTag tag = mob.saveWithoutId(new CompoundTag());
            tag.remove("UUID");
            tag.remove("Attributes");
            tag.remove("Health");
            umr.load(tag);
            umr.setHealth(umr.getMaxHealth());
        } else {
            umr.moveTo(mob.getX(), mob.getY(), mob.getZ(), mob.getYRot(), mob.getXRot());
            umr.finalizeSpawn(level, level.getCurrentDifficultyAt(mob.blockPosition()), MobSpawnType.NATURAL, null, null);
        }
        umr.getPersistentData().putBoolean(ROLLED_KEY, true);
        event.setCanceled(true);
        // not while the level is still adding entities (chunk loading): next tick
        level.getServer().execute(() -> level.addFreshEntity(umr));
    }
}
