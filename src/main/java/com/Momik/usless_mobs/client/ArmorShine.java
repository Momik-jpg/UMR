package com.Momik.usless_mobs.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * The living light on worn armour and crowns: stones and crystals breathe slowly, and every six seconds a band of light
 * runs up the figure once. Both follow the world's clock, so armour and crown always keep the same beat.
 */
public final class ArmorShine {
    /** Ticks from one band of light to the next, and how long it is on the armour. */
    private static final int EVERY = 120;
    private static final float RUNS = 34.0F;
    /** Development only: holds the band at this tick for screenshots. */
    private static final int HELD = Integer.getInteger("umr.qa.shine", -1);
    /** Below the soles and above the horns, in blocks with y pointing down from the neck. */
    private static final float START = 1.75F;
    private static final float END = -1.15F;
    private static final float WIDTH = 0.2F;
    /** Bright enough to run over dark plates, weak enough that white ones keep their drawing. */
    private static final float STRENGTH = 0.5F;

    private ArmorShine() {
    }

    private static float clock(LivingEntity wearer, float partialTick) {
        return HELD >= 0 ? HELD : wearer.level().getGameTime() % (EVERY * 2L) + partialTick;
    }

    /** Strength of everything that glows, 0.6 to 1. */
    public static float pulse(LivingEntity wearer, float partialTick) {
        return 0.8F + 0.2F * Mth.sin(clock(wearer, partialTick) * Mth.TWO_PI / 80.0F);
    }

    /** Is the band of light on the figure right now? */
    public static boolean isRunning(LivingEntity wearer, float partialTick) {
        return clock(wearer, partialTick) % EVERY < RUNS;
    }

    /**
     * Lights each corner by how close the band is to it. Draw the same model again with this and
     * {@link ArmorGlowRenderType#armorShine}. {@code pose} is the pose the model is drawn with.
     */
    public static VertexConsumer band(VertexConsumer out, PoseStack pose, LivingEntity wearer, float partialTick) {
        float middle = Mth.lerp(clock(wearer, partialTick) % EVERY / RUNS, START, END);
        return new Band(out, new Matrix4f(pose.last().pose()).invert(), middle);
    }

    private record Band(VertexConsumer out, Matrix4f toModel, float middle) implements VertexConsumer {
        @Override
        public void vertex(float x, float y, float z, float red, float green, float blue, float alpha, float u, float v,
                           int overlay, int light, float normalX, float normalY, float normalZ) {
            Vector3f at = toModel.transformPosition(x, y, z, new Vector3f());
            float off = (at.y + at.x * 0.45F - middle) / WIDTH;
            float lit = STRENGTH * (float) Math.exp(-off * off);
            out.vertex(x, y, z, red * lit, green * lit, blue * lit, alpha, u, v, overlay, light, normalX, normalY, normalZ);
        }

        @Override
        public VertexConsumer vertex(double x, double y, double z) {
            return out.vertex(x, y, z);
        }

        @Override
        public VertexConsumer color(int red, int green, int blue, int alpha) {
            return out.color(red, green, blue, alpha);
        }

        @Override
        public VertexConsumer uv(float u, float v) {
            return out.uv(u, v);
        }

        @Override
        public VertexConsumer overlayCoords(int u, int v) {
            return out.overlayCoords(u, v);
        }

        @Override
        public VertexConsumer uv2(int u, int v) {
            return out.uv2(u, v);
        }

        @Override
        public VertexConsumer normal(float x, float y, float z) {
            return out.normal(x, y, z);
        }

        @Override
        public void endVertex() {
            out.endVertex();
        }

        @Override
        public void defaultColor(int red, int green, int blue, int alpha) {
            out.defaultColor(red, green, blue, alpha);
        }

        @Override
        public void unsetDefaultColor() {
            out.unsetDefaultColor();
        }
    }
}
