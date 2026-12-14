package com.Momik.usless_mobs.item.weapon;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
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
        boolean left = attacker.getMainArm() == net.minecraft.world.entity.HumanoidArm.LEFT;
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
        // Sith scythe: blood sprays out of the wound and rains down
        net.minecraft.resources.ResourceLocation key = net.minecraftforge.registries.ForgeRegistries.ITEMS.getKey(attacker.getMainHandItem().getItem());
        if (key != null && "sith_scythe".equals(key.getPath())) {
            for (int i = 0; i < 18; i++) {
                double a = random.nextDouble() * Math.PI * 2D, sp = 0.06D + random.nextDouble() * 0.16D;
                level.sendParticles(ModParticles.WEAPON_BLOOD.get(), x + ox * 0.5D, y + random.nextGaussian() * 0.15D, z + oz * 0.5D,
                        0, Math.cos(a) * sp, 0.12D + random.nextDouble() * 0.18D, Math.sin(a) * sp, 1);
            }
        }
    }
}
