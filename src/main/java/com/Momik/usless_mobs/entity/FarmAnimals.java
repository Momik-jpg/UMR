package com.Momik.usless_mobs.entity;

import java.util.function.Predicate;
import java.util.function.Supplier;
import javax.annotation.Nullable;
import net.minecraft.advancements.Advancement;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;

/** Shared rules of the reworked farm animals (pig, cow, sheep, chicken, rabbit). */
public final class FarmAnimals {
    /** Coats by climate; the ids are saved with the animal. */
    public static final int UNSET = -1;
    public static final int TEMPERATE = 0;
    public static final int WARM = 1;
    public static final int COLD = 2;
    private static final ResourceLocation BRED_ALL_ANIMALS = ResourceLocation.tryBuild("minecraft", "husbandry/bred_all_animals");

    private FarmAnimals() {}

    /** Vanilla's rule for animals: their kind of ground, and light. */
    public static boolean canSpawnOn(TagKey<Block> ground, LevelAccessor level, BlockPos pos) {
        return level.getBlockState(pos.below()).is(ground) && level.getRawBrightness(pos, 0) > 8;
    }

    /** The coat animals wear where they first appear: warm in savanna, jungle and desert, cold in snow and taiga. */
    public static int climateAt(Level level, BlockPos pos) {
        float temperature = level.getBiome(pos).value().getBaseTemperature();
        return temperature >= 0.95F ? WARM : temperature <= 0.3F ? COLD : TEMPERATE;
    }

    public static String climateSuffix(int climate) {
        return climate == WARM ? "_warm" : climate == COLD ? "_cold" : "";
    }

    /** A quarter of a kind is marked by its UUID (roosters, rams): the same on both sides, for life, without extra data. */
    public static boolean oneInFour(Entity entity, int salt) {
        return Math.floorMod(entity.getUUID().getLeastSignificantBits() >> salt, 4) == 0;
    }

    /** The young of our animals are ours too, and count for vanilla's "Two by Two" under the vanilla name. */
    public static <T extends Animal> T young(Supplier<EntityType<T>> type, ServerLevel level) {
        return type.get().create(level);
    }

    @Nullable
    static ServerPlayer breeder(Animal one, @Nullable Animal other) {
        ServerPlayer player = one.getLoveCause();
        return player != null || other == null ? player : other.getLoveCause();
    }

    static void countForTwoByTwo(@Nullable ServerPlayer breeder, String vanillaId) {
        if (breeder == null) {
            return;
        }
        Advancement twoByTwo = breeder.server.getAdvancements().getAdvancement(BRED_ALL_ANIMALS);
        if (twoByTwo != null) {
            breeder.getAdvancements().award(twoByTwo, vanillaId);
        }
    }

    /** The nearest living mob of a class that passes the test, or null. */
    @Nullable
    static <T extends Mob> T nearest(Mob self, Class<T> kind, double range, Predicate<T> test) {
        T best = null;
        double closest = range * range;
        for (T other : self.level().getEntitiesOfClass(kind, self.getBoundingBox().inflate(range, range * 0.5D, range),
                o -> o != self && o.isAlive() && test.test(o))) {
            double distance = other.distanceToSqr(self);
            if (distance <= closest) {
                best = other;
                closest = distance;
            }
        }
        return best;
    }
}
