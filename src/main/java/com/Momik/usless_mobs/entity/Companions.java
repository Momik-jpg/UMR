package com.Momik.usless_mobs.entity;

import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.level.pathfinder.WalkNodeEvaluator;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * Shared rules for tamed mobs: who belongs to whom, and how a companion that fell behind gets back to its owner.
 * Like a vanilla wolf it only lands where its own body fits; copying the owner's position put a wide bear or
 * ocelot into the wall of a tunnel, where it suffocated.
 */
public final class Companions {
    private static final int TRIES = 10;

    private Companions() {
    }

    /** A walker lands on safe ground two or three blocks beside its owner, or on the owner's spot if it fits there. */
    public static boolean toOwner(Mob companion, LivingEntity owner) {
        if (!canTravel(companion, owner)) {
            return false;
        }
        RandomSource random = companion.getRandom();
        BlockPos center = owner.blockPosition();
        for (int i = 0; i < TRIES; i++) {
            int dx = random.nextIntBetweenInclusive(-3, 3);
            int dz = random.nextIntBetweenInclusive(-3, 3);
            if (Math.abs(dx) < 2 && Math.abs(dz) < 2) {
                continue;
            }
            BlockPos spot = center.offset(dx, random.nextIntBetweenInclusive(-1, 1), dz);
            if (isSafeGround(companion.level(), spot) && place(companion, Vec3.atBottomCenterOf(spot))) {
                return true;
            }
        }
        return owner.onGround() && isSafeGround(companion.level(), center) && place(companion, owner.position());
    }

    /** A flier arrives {@code height} blocks above its owner's feet, or beside them under a low ceiling. */
    public static boolean aboveOwner(Mob companion, LivingEntity owner, double height) {
        if (!canTravel(companion, owner)) {
            return false;
        }
        for (double y = height; y >= 0.0D; y -= 0.5D) {
            if (place(companion, owner.position().add(0.0D, y, 0.0D))) {
                return true;
            }
        }
        return false;
    }

    /** Whether {@code entity} is a tamed pet or a UMR companion that belongs to {@code owner}. */
    public static boolean belongsTo(Entity entity, @Nullable UUID owner) {
        if (owner == null) {
            return false;
        }
        return entity instanceof OwnableEntity pet && owner.equals(pet.getOwnerUUID())
                || entity instanceof LivingOcelotEntity ocelot && owner.equals(ocelot.getOwnerId())
                || entity instanceof LivingBatEntity bat && owner.equals(bat.getOwnerId())
                || entity instanceof LivingSquidEntity squid && owner.equals(squid.getOwnerId())
                || entity instanceof LivingGlowSquidEntity glowSquid && owner.equals(glowSquid.getOwnerId())
                || entity instanceof LivingPolarBearEntity bear && owner.equals(bear.getOwnerId())
                || entity instanceof HelpingAllayEntity allay && allay.ownerId().filter(owner::equals).isPresent();
    }

    private static boolean canTravel(Mob companion, LivingEntity owner) {
        return companion.level() == owner.level() && !companion.isLeashed() && !companion.isPassenger();
    }

    private static boolean isSafeGround(Level level, BlockPos spot) {
        return WalkNodeEvaluator.getBlockPathTypeStatic(level, spot.mutable()) == BlockPathTypes.WALKABLE;
    }

    private static boolean place(Mob companion, Vec3 spot) {
        if (!companion.level().noCollision(companion, companion.getBoundingBox().move(spot.subtract(companion.position())))) {
            return false;
        }
        companion.moveTo(spot.x, spot.y, spot.z, companion.getYRot(), companion.getXRot());
        companion.setDeltaMovement(Vec3.ZERO);
        companion.fallDistance = 0.0F;
        companion.getNavigation().stop();
        return true;
    }
}
