package com.Momik.usless_mobs.item.weapon;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.mysith.registry.ModParticles;

/** Server side of the weapon effects: the hit flash every client in range sees. */
public final class WeaponFxServer {
    private WeaponFxServer() {
    }

    /**
     * Hit flash on the target: one large crescent across the body in the swing direction, a ring of glints flying
     * out, and a few dark sparks. Sent once per particle (count 0) so every glint keeps its own drift.
     */
    public static void impact(LivingEntity attacker, LivingEntity target, WeaponKind kind, WeaponFx fx) {
        if (!(attacker.level() instanceof ServerLevel level)) return;
        RandomSource random = level.getRandom();
        double x = target.getX(), y = target.getY(0.6D), z = target.getZ();
        boolean left = attacker.getMainArm() == HumanoidArm.LEFT;
        float roll = kind.trailRoll + (random.nextFloat() - 0.5F) * 16F;
        // half-extent of the quad: about the target's width
        float size = (float) Mth.clamp(target.getBbWidth() * 0.8F + 0.3F, 0.45F, 1.3F) * (kind.twoHanded ? 1.2F : 1.0F);
        // face the attacker a little so the crescent is not hidden inside the target
        double dx = attacker.getX() - x, dz = attacker.getZ() - z, len = Math.max(0.001D, Math.sqrt(dx * dx + dz * dz));
        double ox = dx / len * target.getBbWidth() * 0.55D, oz = dz / len * target.getBbWidth() * 0.55D;
        level.sendParticles(new WeaponFxOptions(ModParticles.WEAPON_SLASH.get(), fx.light, left ? -roll : roll, size, !left),
                x + ox, y, z + oz, 0, 0, 0, 0, 1);
        int glints = kind.twoHanded ? 10 : 7;
        for (int i = 0; i < glints; i++) {
            double a = (i + random.nextDouble() * 0.6D) * Math.PI * 2D / glints;
            double sp = 0.08D + random.nextDouble() * 0.08D;
            int color = i % 3 == 2 ? fx.dark : fx.light;
            level.sendParticles(new WeaponFxOptions(ModParticles.WEAPON_GLINT.get(), color, 0F, 0.11F + random.nextFloat() * 0.07F, false),
                    x + ox, y, z + oz, 0, Math.cos(a) * sp, (random.nextDouble() - 0.3D) * 0.12D, Math.sin(a) * sp, 1);
        }
        if (kind == WeaponKind.SCYTHE) {
            scytheSignature(level, random, attacker, fx, x + ox, y, z + oz, size, left ? -roll : roll, !left);
        }
    }

    /**
     * Every scythe hits with its own character (Momik 2026-12-15: better, cleaner hit effects): a second crescent
     * crossing the first, plus one signature per set. Few, large, clear particles instead of a cloud of pixels.
     */
    private static void scytheSignature(ServerLevel level, RandomSource random, LivingEntity attacker, WeaponFx fx,
                                        double x, double y, double z, float size, float roll, boolean mirror) {
        glint(level, fx.dark, x, y, z, 0, 0, 0, size * 0.32F);                  // flash in the wound
        switch (fx) {
            case SITH -> {
                // blood sprays out of the wound and rains down
                for (int i = 0; i < 18; i++) {
                    double a = random.nextDouble() * Math.PI * 2D, sp = 0.06D + random.nextDouble() * 0.16D;
                    level.sendParticles(ModParticles.WEAPON_BLOOD.get(), x, y + random.nextGaussian() * 0.15D, z,
                            0, Math.cos(a) * sp, 0.12D + random.nextDouble() * 0.18D, Math.sin(a) * sp, 1);
                }
                slash(level, fx.dark, x, y + 0.05D, z, roll + 25F, size * 0.8F, mirror);
            }
            case VOID -> {
                // a small rift: glints are pulled into the wound from a ring around it
                for (int i = 0; i < 10; i++) {
                    double a = i * Math.PI * 2D / 10D, r = 0.75D;
                    double px = x + Math.cos(a) * r, py = y + Math.sin(a) * r * 0.8D;
                    glint(level, i % 2 == 0 ? fx.light : fx.dark, px, py, z, (x - px) * 0.12D, (y - py) * 0.12D, 0, 0.12F);
                }
                level.sendParticles(ParticleTypes.REVERSE_PORTAL, x, y, z, 6, 0.2D, 0.2D, 0.2D, 0.05D);
            }
            case BALANCE, BALANCE_SHADOW -> {
                // light and dark: a second crescent crosses the first in the other colour
                slash(level, WeaponFx.BALANCE_SHADOW.light, x, y, z, -roll, size * 0.95F, !mirror);
            }
            case CELESTIAL -> {
                // a star bursts: four long glints in a cross, then motes rising like sparks of light
                for (int i = 0; i < 4; i++) {
                    double a = i * Math.PI / 2D;
                    glint(level, fx.light, x, y, z, Math.cos(a) * 0.22D, Math.sin(a) * 0.22D, 0, 0.16F);
                }
                for (int i = 0; i < 6; i++) {
                    glint(level, fx.dark, x + random.nextGaussian() * 0.3D, y, z + random.nextGaussian() * 0.3D,
                            0, 0.05D + random.nextDouble() * 0.05D, 0, 0.09F);
                }
            }
            case LIVING -> {
                // petals and leaves scatter, green glints rise
                level.sendParticles(ParticleTypes.CHERRY_LEAVES, x, y + 0.2D, z, 6, 0.35D, 0.25D, 0.35D, 0.02D);
                for (int i = 0; i < 5; i++) {
                    glint(level, i % 2 == 0 ? fx.light : fx.dark, x + random.nextGaussian() * 0.3D, y - 0.2D,
                            z + random.nextGaussian() * 0.3D, 0, 0.06D + random.nextDouble() * 0.04D, 0, 0.1F);
                }
            }
            default -> {
            }
        }
    }

    private static void glint(ServerLevel level, int rgb, double x, double y, double z, double vx, double vy, double vz, float size) {
        level.sendParticles(new WeaponFxOptions(ModParticles.WEAPON_GLINT.get(), rgb, 0F, size, false), x, y, z, 0, vx, vy, vz, 1);
    }

    private static void slash(ServerLevel level, int rgb, double x, double y, double z, float roll, float size, boolean mirror) {
        level.sendParticles(new WeaponFxOptions(ModParticles.WEAPON_SLASH.get(), rgb, roll, size, mirror), x, y, z, 0, 0, 0, 0, 1);
    }
}
