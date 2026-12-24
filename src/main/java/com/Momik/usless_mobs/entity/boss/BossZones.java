package com.Momik.usless_mobs.entity.boss;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.List;
import java.util.function.Predicate;

/**
 * Ground shapes of boss attacks (ring, sector, lane): the same numbers draw the warning and decide who is hit, so
 * what the player sees is what the attack does.
 */
public final class BossZones {
    private BossZones() {
    }

    /** Horizontal unit vector from one point to another; {@code fallback} when they stand on top of each other. */
    public static Vec3 direction(Vec3 from, Vec3 to, Vec3 fallback) {
        Vec3 flat = to.subtract(from).multiply(1.0D, 0.0D, 1.0D);
        if (flat.lengthSqr() < 1.0E-4D) {
            flat = fallback.multiply(1.0D, 0.0D, 1.0D);
        }
        return flat.lengthSqr() < 1.0E-4D ? new Vec3(0.0D, 0.0D, 1.0D) : flat.normalize();
    }

    /** Horizontal unit vector turned by {@code degrees}. */
    public static Vec3 turn(Vec3 direction, double degrees) {
        double a = Math.toRadians(degrees);
        return new Vec3(direction.x * Math.cos(a) - direction.z * Math.sin(a), 0.0D,
                direction.x * Math.sin(a) + direction.z * Math.cos(a));
    }

    public static double flatDistance(Entity entity, Vec3 centre) {
        return Math.hypot(entity.getX() - centre.x, entity.getZ() - centre.z);
    }

    /** Living entities within {@code radius} (flat) and {@code height} above or below {@code centre}. */
    public static List<LivingEntity> inRing(ServerLevel level, Vec3 centre, double radius, double height,
                                            Predicate<LivingEntity> victim) {
        AABB box = new AABB(centre, centre).inflate(radius + 1.0D, height, radius + 1.0D);
        return level.getEntitiesOfClass(LivingEntity.class, box,
                e -> victim.test(e) && flatDistance(e, centre) <= radius + e.getBbWidth() * 0.5D);
    }

    /** True inside the sector of {@code halfAngle} degrees round {@code direction}; always true right at the centre. */
    public static boolean inSector(Entity entity, Vec3 centre, Vec3 direction, double halfAngle) {
        Vec3 offset = entity.position().subtract(centre).multiply(1.0D, 0.0D, 1.0D);
        return offset.lengthSqr() < 1.0D || offset.normalize().dot(direction) >= Math.cos(Math.toRadians(halfAngle));
    }

    /** True on the lane that starts at {@code origin} and runs {@code length} blocks along {@code direction}. */
    public static boolean inLane(Entity entity, Vec3 origin, Vec3 direction, double length, double halfWidth) {
        Vec3 offset = entity.position().subtract(origin);
        double along = offset.x * direction.x + offset.z * direction.z;
        double aside = Math.abs(offset.x * -direction.z + offset.z * direction.x);
        return along >= 0.0D && along <= length && aside <= halfWidth + entity.getBbWidth() * 0.5D;
    }

    public static void drawRing(ServerLevel level, ParticleOptions particle, Vec3 centre, double radius) {
        int points = Math.max(12, (int) (radius * 7.0D));
        for (int i = 0; i < points; i++) {
            double a = Math.PI * 2.0D * i / points;
            dot(level, particle, centre.x + Math.cos(a) * radius, centre.y + 0.1D, centre.z + Math.sin(a) * radius);
        }
    }

    /** Outer arc and both edges of a sector. */
    public static void drawSector(ServerLevel level, ParticleOptions particle, Vec3 centre, Vec3 direction,
                                  double halfAngle, double radius) {
        int points = Math.max(6, (int) (radius * halfAngle / 9.0D));
        for (int i = 0; i <= points; i++) {
            Vec3 ray = turn(direction, -halfAngle + 2.0D * halfAngle * i / points);
            dot(level, particle, centre.x + ray.x * radius, centre.y + 0.1D, centre.z + ray.z * radius);
        }
        for (double step = 1.0D; step < radius; step += 0.8D) {
            for (int side = -1; side <= 1; side += 2) {
                Vec3 ray = turn(direction, side * halfAngle);
                dot(level, particle, centre.x + ray.x * step, centre.y + 0.1D, centre.z + ray.z * step);
            }
        }
    }

    /** Both edges of a lane. */
    public static void drawLane(ServerLevel level, ParticleOptions particle, Vec3 origin, Vec3 direction,
                                double length, double halfWidth) {
        for (double step = 0.0D; step <= length; step += 0.7D) {
            for (int side = -1; side <= 1; side += 2) {
                dot(level, particle, origin.x + direction.x * step - direction.z * halfWidth * side, origin.y + 0.1D,
                        origin.z + direction.z * step + direction.x * halfWidth * side);
            }
        }
    }

    private static void dot(ServerLevel level, ParticleOptions particle, double x, double y, double z) {
        level.sendParticles(particle, x, y, z, 1, 0.02D, 0.02D, 0.02D, 0.0D);
    }

    /** Throws an entity away from {@code centre} (towards it with a negative {@code strength}). */
    public static void push(LivingEntity entity, Vec3 centre, double strength, double lift) {
        Vec3 away = direction(centre, entity.position(), entity.getLookAngle().scale(-1.0D));
        entity.push(away.x * strength, lift, away.z * strength);
        entity.hurtMarked = true;
    }
}
