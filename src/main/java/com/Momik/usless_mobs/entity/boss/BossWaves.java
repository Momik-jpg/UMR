package com.Momik.usless_mobs.entity.boss;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.function.Consumer;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/** Shock waves that throw the ground up as they run outwards. Whoever is in the air when one passes has jumped over it. */
public final class BossWaves {
    /** Height above the ring's ground from which on it passes below somebody. */
    private static final double JUMP_HEIGHT = 0.45D;

    private static final class Wave {
        private final Vec3 centre;
        private final double from;
        private final double reach;
        private final int ticks;
        private final Set<UUID> passed = new HashSet<>();
        private int age;

        private Wave(Vec3 centre, double from, double reach, int ticks) {
            this.centre = centre;
            this.from = from;
            this.reach = reach;
            this.ticks = ticks;
        }
    }

    private final List<Wave> waves = new ArrayList<>();

    /** Sends a ring from {@code from} out to {@code reach} blocks within {@code ticks}. */
    public void send(Vec3 centre, double from, double reach, int ticks) {
        this.waves.add(new Wave(centre, from, reach, ticks));
    }

    /** Call once per server tick; {@code hit} gets everybody a ring just caught (each ring catches somebody once). */
    public void tick(ServerLevel level, Predicate<LivingEntity> victim, Consumer<Caught> hit) {
        this.waves.removeIf(wave -> wave.age > wave.ticks);
        for (Wave wave : List.copyOf(this.waves)) {
            double front = Mth.lerp(wave.age / (double) wave.ticks, wave.from, wave.reach);
            double back = wave.age == 0 ? 0.0D : front - (wave.reach - wave.from) / wave.ticks;
            wave.age++;
            throwUp(level, wave.centre, front);
            for (LivingEntity living : BossZones.inRing(level, wave.centre, front, 3.0D, victim)) {
                if (BossZones.flatDistance(living, wave.centre) < back || !wave.passed.add(living.getUUID())) {
                    continue;
                }
                if (living.onGround() || living.getY() - wave.centre.y <= JUMP_HEIGHT) {
                    hit.accept(new Caught(living, wave.centre));
                }
            }
        }
    }

    /** Pieces of the ground jump up where the wave passes. */
    private static void throwUp(ServerLevel level, Vec3 centre, double radius) {
        int points = Math.max(10, (int) (radius * 5.0D));
        for (int i = 0; i < points; i++) {
            double angle = Math.PI * 2.0D * i / points;
            Vec3 at = centre.add(Math.cos(angle) * radius, 0.0D, Math.sin(angle) * radius);
            BlockState ground = level.getBlockState(BlockPos.containing(at.x, at.y - 0.2D, at.z));
            if (!ground.isAir()) {
                level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), at.x, at.y + 0.15D, at.z, 3, 0.15D, 0.2D, 0.15D, 0.15D);
            }
        }
    }

    public void clear() {
        this.waves.clear();
    }

    public record Caught(LivingEntity living, Vec3 centre) {
    }
}
