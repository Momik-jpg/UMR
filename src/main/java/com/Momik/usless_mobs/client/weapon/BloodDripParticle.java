package com.Momik.usless_mobs.client.weapon;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;

/**
 * A drop of blood (Sith scythe): opaque, in its own sprite colours (not tinted, not additive, so it stays dark red
 * in daylight), falls with gravity, lands and lies as a small round splat for a moment before it fades.
 */
public class BloodDripParticle extends TextureSheetParticle {
    private final SpriteSet sprites;
    private int landedFor = -1;

    protected BloodDripParticle(ClientLevel level, double x, double y, double z, double vx, double vy, double vz,
                                SpriteSet sprites) {
        super(level, x, y, z, 0, 0, 0);
        this.sprites = sprites;
        this.xd = vx;
        this.yd = vy;
        this.zd = vz;
        this.gravity = 0.75F;
        this.friction = 0.98F;
        this.hasPhysics = true;
        this.lifetime = 40 + random.nextInt(20);
        this.quadSize = 0.035F + random.nextFloat() * 0.025F;
        float shade = 0.85F + random.nextFloat() * 0.15F;
        this.rCol = shade;
        this.gCol = shade;
        this.bCol = shade;
        setSprite(sprites.get(0, 1));
    }

    @Override
    public void tick() {
        super.tick();
        if (removed) return;
        if (onGround && landedFor < 0) {
            landedFor = 0;
            setSprite(sprites.get(1, 1));
            quadSize *= 1.4F;
            age = Math.max(age, lifetime - 20);
        }
        if (landedFor >= 0) {
            landedFor++;
            xd = zd = 0;
        }
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_OPAQUE;
    }

    public static class Provider implements ParticleProvider<SimpleParticleType> {
        private final SpriteSet sprites;

        public Provider(SpriteSet sprites) {
            this.sprites = sprites;
        }

        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z,
                                       double vx, double vy, double vz) {
            return new BloodDripParticle(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
