package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.boss.BossDeath;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LivingEntity;
import org.joml.Matrix4f;

/** Light that breaks out of a dying boss, more and longer beams the closer it is to bursting (see {@link BossDeath}). */
public final class BossDeathRays {
    private static final int MOST_BEAMS = 36;
    private static final int LAST_BLOW_TICKS = 8;

    private BossDeathRays() {
    }

    private static float progress(LivingEntity boss, float partialTick) {
        return Mth.clamp((boss.deathTime + partialTick) / BossDeath.TICKS, 0.0F, 1.0F);
    }

    /** Call after the model is drawn, with the pose at the feet of the boss. */
    public static void render(LivingEntity boss, float partialTick, PoseStack pose, MultiBufferSource buffers) {
        if (boss.deathTime <= 0 || !(boss instanceof BossDeath.Light light)) {
            return;
        }
        float progress = progress(boss, partialTick);
        int colour = light.deathLight();
        int red = colour >> 16 & 255;
        int green = colour >> 8 & 255;
        int blue = colour & 255;
        int glow = (int) (255.0F * (1.0F - Math.max(0.0F, progress - 0.85F) / 0.15F));
        RandomSource random = RandomSource.create(boss.getId() * 31L);
        VertexConsumer beams = buffers.getBuffer(RenderType.lightning());
        pose.pushPose();
        pose.translate(0.0F, boss.getBbHeight() * 0.5F, 0.0F);
        int count = (int) (progress * (0.4F + 0.6F * progress) * MOST_BEAMS);
        for (int i = 0; i < count; i++) {
            pose.mulPose(Axis.XP.rotationDegrees(random.nextFloat() * 360.0F));
            pose.mulPose(Axis.YP.rotationDegrees(random.nextFloat() * 360.0F + progress * 120.0F));
            pose.mulPose(Axis.ZP.rotationDegrees(random.nextFloat() * 360.0F));
            float length = boss.getBbHeight() * (0.6F + random.nextFloat() * 0.9F) * (0.5F + progress);
            float half = length * (0.05F + random.nextFloat() * 0.06F);
            Matrix4f at = pose.last().pose();
            float[][] corners = {{-half, -half}, {half, -half}, {half, half}, {-half, half}};
            for (int side = 0; side < 4; side++) {
                float[] a = corners[side];
                float[] b = corners[(side + 1) % 4];
                beams.vertex(at, 0.0F, 0.0F, 0.0F).color(255, 255, 255, glow).endVertex();
                beams.vertex(at, a[0], length, a[1]).color(red, green, blue, 0).endVertex();
                beams.vertex(at, b[0], length, b[1]).color(red, green, blue, 0).endVertex();
                beams.vertex(at, 0.0F, 0.0F, 0.0F).color(255, 255, 255, glow).endVertex();
            }
        }
        pose.popPose();
    }

    /** A dying boss is red only after the last blow; one that ends in light then flashes white, faster and faster. */
    public static int overlay(LivingEntity boss, float partialTick, int usual) {
        if (boss.deathTime <= LAST_BLOW_TICKS) {
            return usual;
        }
        if (!(boss instanceof BossDeath.Light)) {
            return OverlayTexture.NO_OVERLAY;
        }
        float progress = progress(boss, partialTick);
        float flash = Mth.sin(progress * progress * 60.0F) > 0.0F ? 0.15F + 0.6F * progress : 0.0F;
        return OverlayTexture.pack(OverlayTexture.u(flash), OverlayTexture.v(false));
    }
}
