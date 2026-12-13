package com.Momik.usless_mobs.client.weapon;

import com.Momik.usless_mobs.item.weapon.WeaponFxOptions;
import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureManager;

/**
 * Weapon effect particle: a slash crescent (8 frames, plays once) or a glint (4 frames, twinkles while drifting).
 * Drawn additively at full brightness so it reads as light, tinted with the weapon colour from
 * {@link WeaponFxOptions}. The roll turns the crescent to the swing direction; mirror flips it for left-to-right.
 */
public class WeaponFxParticle extends TextureSheetParticle {
    /** Additive, no depth write: overlapping crescents and glints brighten instead of hiding each other. */
    public static final ParticleRenderType ADDITIVE = new ParticleRenderType() {
        @Override
        public void begin(BufferBuilder builder, TextureManager textures) {
            RenderSystem.depthMask(false);
            RenderSystem.setShader(GameRenderer::getParticleShader);
            RenderSystem.setShaderTexture(0, TextureAtlas.LOCATION_PARTICLES);
            RenderSystem.enableBlend();
            RenderSystem.blendFunc(GlStateManager.SourceFactor.SRC_ALPHA, GlStateManager.DestFactor.ONE);
            builder.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.PARTICLE);
        }

        @Override
        public void end(Tesselator tesselator) {
            tesselator.end();
            RenderSystem.defaultBlendFunc();
            RenderSystem.depthMask(true);
        }

        @Override
        public String toString() {
            return "UMR_WEAPON_FX_ADDITIVE";
        }
    };

    private final SpriteSet sprites;
    private final boolean slash;
    private final boolean mirror;
    private final float baseAlpha;

    protected WeaponFxParticle(ClientLevel level, double x, double y, double z, double vx, double vy, double vz,
                               WeaponFxOptions options, SpriteSet sprites, boolean slash) {
        super(level, x, y, z, 0, 0, 0);
        this.sprites = sprites;
        this.slash = slash;
        this.mirror = options.mirror();
        this.hasPhysics = false;
        this.gravity = slash ? 0F : -0.01F;   // glints float up a little
        this.friction = slash ? 0.6F : 0.86F;
        this.xd = vx;
        this.yd = vy;
        this.zd = vz;
        this.lifetime = slash ? 8 : 10 + random.nextInt(7);
        this.quadSize = options.size() * (slash ? 1.0F : 1.0F);
        this.roll = this.oRoll = (float) Math.toRadians(options.roll());
        int c = options.color();
        this.rCol = ((c >> 16) & 0xFF) / 255F;
        this.gCol = ((c >> 8) & 0xFF) / 255F;
        this.bCol = (c & 0xFF) / 255F;
        this.baseAlpha = slash ? 0.8F : 0.9F;
        this.alpha = baseAlpha;
        setSpriteFromAge(sprites);
    }

    @Override
    public void tick() {
        super.tick();
        if (!removed) setSpriteFromAge(sprites);
        if (!slash) {
            float life = (float) age / lifetime;
            alpha = baseAlpha * (life < 0.7F ? 1F : (1F - life) / 0.3F);
        }
    }

    @Override
    protected float getU0() {
        return mirror ? super.getU1() : super.getU0();
    }

    @Override
    protected float getU1() {
        return mirror ? super.getU0() : super.getU1();
    }

    @Override
    protected int getLightColor(float partialTick) {
        return LightTexture.FULL_BRIGHT;
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ADDITIVE;
    }

    public static ParticleProvider<WeaponFxOptions> slash(SpriteSet sprites) {
        return (o, level, x, y, z, vx, vy, vz) -> new WeaponFxParticle(level, x, y, z, vx, vy, vz, o, sprites, true);
    }

    public static ParticleProvider<WeaponFxOptions> glint(SpriteSet sprites) {
        return (o, level, x, y, z, vx, vy, vz) -> new WeaponFxParticle(level, x, y, z, vx, vy, vz, o, sprites, false);
    }
}
