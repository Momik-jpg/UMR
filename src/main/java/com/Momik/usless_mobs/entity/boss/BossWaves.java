package com.Momik.usless_mobs.entity.boss;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.function.Consumer;
import java.util.function.Predicate;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/** Rings that run outwards through the ground. Whoever is in the air when one passes has jumped over it. */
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

    /** Sends a ring from {@code from} out to {@code reach} blocks within {@code ticks} and paints it. */
    public void send(Entity boss, Vec3 centre, double from, double reach, int ticks, int colour, int slot) {
        this.waves.add(new Wave(centre, from, reach, ticks));
        BossMark.wave(centre, from, reach, ticks, colour).show(boss, slot);
    }

    /** Call once per server tick; {@code hit} gets everybody a ring just caught (each ring catches somebody once). */
    public void tick(ServerLevel level, Predicate<LivingEntity> victim, Consumer<Caught> hit) {
        this.waves.removeIf(wave -> wave.age > wave.ticks);
        for (Wave wave : List.copyOf(this.waves)) {
            double front = Mth.lerp(wave.age / (double) wave.ticks, wave.from, wave.reach);
            double back = wave.age == 0 ? 0.0D : front - (wave.reach - wave.from) / wave.ticks;
            wave.age++;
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

    public void clear() {
        this.waves.clear();
    }

    public record Caught(LivingEntity living, Vec3 centre) {
    }
}
