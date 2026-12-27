package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import java.util.Map;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * The light of a crown, the same for all six and for the one on the King Slime: stones and crystals breathe, a soft
 * halo stands on every crystal and now and then a star flashes there, the band of light of the worn armour
 * ({@link ArmorShine}) runs on over the metal, and now and then a small spark rises from one of the points. Everything
 * is drawn over the finished crown (additive, full bright).
 */
public final class CrownLight {
    /** Crown space: one unit = one model pixel, y up from the foot of the crown, front -z. The crystals stand here. */
    private static final float[][] CRYSTALS = {
            {0.0F, 6.55F, -4.5F}, {4.25F, 4.9F, -4.25F}, {4.5F, 5.55F, 0.0F}, {4.25F, 4.9F, 4.25F},
            {0.0F, 5.55F, 4.5F}, {-4.25F, 4.9F, 4.25F}, {-4.5F, 5.55F, 0.0F}, {-4.25F, 4.9F, -4.25F}};
    /** Head height of the foot of every worn crown (build_royal_crowns.py, BASE). */
    private static final float WORN_FOOT = -5.0F;
    /** Left half a halo, right half a star. */
    private static final ResourceLocation HALO =
            ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/misc/crown_halo.png");
    private static final float POLISH = 0.24F;
    /** A spark climbs this long, and each point sends one in so many ticks. */
    private static final float SPARK_LIFE = 50.0F;
    private static final float SPARK_EVERY = 160.0F;

    /** Colour of the stones, and of the sparks that rise from the points. */
    private record Look(int colour, int spark) {
    }

    private static final Look GOLD = new Look(0xFF4A3A, 0xFFD35A);
    private static final Map<String, Look> LOOKS = Map.of(
            "royal_void_crown", new Look(0xD848FF, 0xE07CFF),
            "royal_celestial_crown", new Look(0x8FE4FF, 0xFFF3C4),
            "royal_living_crown", new Look(0x58F078, 0xB6F06A),
            "royal_balance_crown", new Look(0x9FDCFF, 0xFFE9A8),
            "king_slime_krone", GOLD,
            "netherite_kings_krone", new Look(0xFF2A38, 0xFF7A3C));

    /** Draws the cubes of the crown once more, {@code strength} is the brightness of all colours. */
    @FunctionalInterface
    public interface Cubes {
        void draw(VertexConsumer out, float strength);
    }

    private CrownLight() {
    }

    /** The worn picture of a crown, {@code null} for items that are no crown of this kind. */
    public static ResourceLocation texture(String id) {
        WornArmorTexture.register(id + "_worn", false);
        WornArmorTexture.register(id + "_worn_glow", true);
        return armour(id + "_worn");
    }

    private static ResourceLocation armour(String file) {
        return ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/models/armor/" + file + ".png");
    }

    /**
     * Light over a crown on somebody's head, right after the crown itself.
     *
     * @param id   item path of the crown, which names its pictures
     * @param lift how far CrownFit moved the crown on the head
     */
    public static void onHead(String id, HumanoidModel<?> model, float lift, LivingEntity wearer, PoseStack pose,
                              MultiBufferSource buffer, float partialTick) {
        pose.pushPose();
        model.head.translateAndRotate(pose);
        Matrix4f space = new Matrix4f(pose.last().pose()).translate(0.0F, (WORN_FOOT + lift) / 16.0F, 0.0F)
                .scale(0.0625F, -0.0625F, 0.0625F);
        pose.popPose();
        Look look = LOOKS.getOrDefault(id, GOLD);
        draw(look, ArmorGlowRenderType.armorGlow(armour(id + "_worn_glow")), ArmorGlowRenderType.armorShine(texture(id)),
                space, pose, wearer, buffer, partialTick, (out, k) -> model.renderToBuffer(pose, out, LightTexture.FULL_BRIGHT,
                        OverlayTexture.NO_OVERLAY, k, k, k, 1.0F));
    }

    /**
     * Light over the crown of the King Slime.
     *
     * @param foot  pose with the foot of the crown at zero, y up, in blocks
     * @param crown draws the crown once more into the consumer it is given
     */
    public static void onKingSlime(ResourceLocation texture, ResourceLocation glow, PoseStack foot, LivingEntity king,
                                   MultiBufferSource buffer, float partialTick, Cubes crown) {
        Matrix4f space = new Matrix4f(foot.last().pose()).scale(0.0625F);
        foot.pushPose();                                // for the band of light the crown sits on a head
        foot.scale(1.0F, -1.0F, 1.0F);
        foot.translate(0.0F, -WORN_FOOT / 16.0F, 0.0F);
        draw(GOLD, ArmorGlowRenderType.armorGlow(glow), ArmorGlowRenderType.armorShine(texture), space, foot, king, buffer,
                partialTick, crown);
        foot.popPose();
    }

    private static void draw(Look look, RenderType glow, RenderType shine, Matrix4f space, PoseStack figure, LivingEntity wearer,
                             MultiBufferSource buffer, float partialTick, Cubes crown) {
        float breath = ArmorShine.pulse(wearer, partialTick);
        float time = wearer.level().getGameTime() % 24000L + partialTick;
        crown.draw(new Breath(buffer.getBuffer(glow), new Matrix4f(space).invert(), breath, time * Mth.TWO_PI / 80.0F), 1.0F);
        // polished metal throws back more light than the shading of a block allows; in the dark it does not shine
        crown.draw(buffer.getBuffer(shine), POLISH * wearer.getLightLevelDependentMagicValue());
        if (ArmorShine.isRunning(wearer, partialTick)) {
            crown.draw(ArmorShine.band(buffer.getBuffer(shine), figure, wearer, partialTick), 1.0F);
        }
        WornArmorTexture.register(HALO, true);
        lights(look, space, time, breath, buffer.getBuffer(RenderType.eyes(HALO)));
    }

    /** Halos, stars and sparks always face the viewer. */
    private static void lights(Look look, Matrix4f space, float time, float breath, VertexConsumer out) {
        float unit = space.getScale(new Vector3f()).x;
        quad(out, space.transformPosition(new Vector3f(0.0F, 1.3F, -6.4F)), 2.6F * unit, unit, 0.0F, look.colour, 0.22F * breath);
        for (int i = 0; i < CRYSTALS.length; i++) {
            Vector3f tip = new Vector3f(CRYSTALS[i]);
            Vector3f at = space.transformPosition(new Vector3f(tip));
            quad(out, at, 1.8F * unit, unit, 0.0F, look.colour, 0.45F * breath);
            // a star flashes on one point after the other, never on all of them
            float flash = Mth.sin(time * Mth.TWO_PI / 160.0F - i * 2.4F);
            if (flash > 0.9F) {
                quad(out, at, 2.4F * unit, unit, 0.5F, 0xFFFFFF, (flash - 0.9F) * 10.0F);
            }
            float age = ((time + i * SPARK_EVERY * 0.375F) % SPARK_EVERY) / SPARK_LIFE;
            if (age < 1.0F) {                           // climbs, sways and drifts outwards while it fades
                float sway = 0.35F * Mth.sin(age * 7.0F + i);
                tip.mul(1.0F + 0.25F * age, 1.0F, 1.0F + 0.25F * age).add(sway, 0.8F + 4.5F * age, sway);
                quad(out, space.transformPosition(tip), (0.9F - 0.5F * age) * unit, unit, 0.5F, look.spark,
                        Mth.sin(age * Mth.PI) * 1.2F);
                quad(out, tip, (0.9F - 0.4F * age) * unit, unit, 0.0F, look.spark, Mth.sin(age * Mth.PI));
            }
        }
    }

    private static void quad(VertexConsumer out, Vector3f at, float size, float unit, float u, int colour, float strength) {
        strength = Math.min(1.0F, strength);
        float r = (colour >> 16 & 255) / 255.0F * strength;
        float g = (colour >> 8 & 255) / 255.0F * strength;
        float b = (colour & 255) / 255.0F * strength;
        float z = at.z + unit * 0.7F;
        for (int k = 0; k < 4; k++) {
            float x = k == 1 || k == 2 ? 1.0F : 0.0F;
            float y = k < 2 ? 0.0F : 1.0F;
            out.vertex(at.x + (x * 2.0F - 1.0F) * size, at.y + (y * 2.0F - 1.0F) * size, z, r, g, b, 1.0F,
                    u + x * 0.5F, 1.0F - y, OverlayTexture.NO_OVERLAY, LightTexture.FULL_BRIGHT, 0.0F, 0.0F, 1.0F);
        }
    }

    /** The glow mask with a breath that goes round the crown, crystal after crystal. */
    private record Breath(VertexConsumer out, Matrix4f toCrown, float breath, float turn) implements VertexConsumer {
        @Override
        public void vertex(float x, float y, float z, float red, float green, float blue, float alpha, float u, float v,
                           int overlay, int light, float normalX, float normalY, float normalZ) {
            Vector3f at = toCrown.transformPosition(x, y, z, new Vector3f());
            float lit = Mth.clamp(breath + 0.3F * Mth.sin(turn - (float) Mth.atan2(at.x, at.z)), 0.0F, 1.0F);
            out.vertex(x, y, z, red * lit, green * lit, blue * lit, alpha, u, v, overlay, light, normalX, normalY, normalZ);
        }

        // models only use the call above
        @Override
        public VertexConsumer vertex(double x, double y, double z) {
            out.vertex(x, y, z);
            return this;
        }

        @Override
        public VertexConsumer color(int r, int g, int b, int a) {
            out.color(r, g, b, a);
            return this;
        }

        @Override
        public VertexConsumer uv(float texU, float texV) {
            out.uv(texU, texV);
            return this;
        }

        @Override
        public VertexConsumer overlayCoords(int texU, int texV) {
            out.overlayCoords(texU, texV);
            return this;
        }

        @Override
        public VertexConsumer uv2(int texU, int texV) {
            out.uv2(texU, texV);
            return this;
        }

        @Override
        public VertexConsumer normal(float x, float y, float z) {
            out.normal(x, y, z);
            return this;
        }

        @Override
        public void endVertex() {
            out.endVertex();
        }

        @Override
        public void defaultColor(int r, int g, int b, int a) {
            out.defaultColor(r, g, b, a);
        }

        @Override
        public void unsetDefaultColor() {
            out.unsetDefaultColor();
        }
    }
}
