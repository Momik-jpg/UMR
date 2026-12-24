package net.mysith.mixin;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.world.entity.monster.Endermite;
import net.minecraft.world.level.Level;
import net.mysith.entity.SoulEndermite;
import org.joml.Vector3f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(Endermite.class)
public class EndermiteMixin {

    /**
     * Suppress vanilla portal particle spawning for SoulEndermite instances.
     * Vanilla Endermite.tick() emits PORTAL particles client-side; we replace them
     * with our own crimson dust for SoulEndermite.
     */
    @Redirect(
            method = "aiStep",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/level/Level;addParticle(Lnet/minecraft/core/particles/ParticleOptions;DDDDDD)V")
    )
    private void mysith$replacePortalParticles(Level level, ParticleOptions options, double x, double y, double z, double vx, double vy, double vz) {
        Endermite self = (Endermite) (Object) this;
        if (self instanceof SoulEndermite) {
            if (self.getRandom().nextInt(8) != 0) {
                return; // vanilla spawns two portal particles every tick; the soul endermite keeps one in eight
            }
            DustParticleOptions crimson =
                    new DustParticleOptions(
                            new Vector3f(0.55F, 0.0F, 0.05F), 1.0F);
            level.addParticle(crimson, x, y, z, vx * 0.3, vy * 0.3, vz * 0.3);
            return;
        }
        level.addParticle(options, x, y, z, vx, vy, vz);
    }
}
