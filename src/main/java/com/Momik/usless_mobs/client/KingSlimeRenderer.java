package com.Momik.usless_mobs.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.Momik.usless_mobs.entity.KingSlimeEntity;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.renderer.DynamicGeoEntityRenderer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;
import net.minecraft.resources.ResourceLocation;
import com.Momik.usless_mobs.Usless_mobs;

public class KingSlimeRenderer extends DynamicGeoEntityRenderer<KingSlimeEntity> {
    /**
     * The crown bone has its own texture with real per-face UVs (tools/blockbench/king_slime_crown.py);
     * GeckoLib reads that bone's UVs in this texture's pixels, the approved body atlas stays as it is.
     */
    private static final ResourceLocation CROWN_TEXTURE = ResourceLocation.tryBuild(
            Usless_mobs.MODID, "textures/entity/king_slime_crown.png");
    private static final ResourceLocation CROWN_GLOW = ResourceLocation.tryBuild(
            Usless_mobs.MODID, "textures/entity/king_slime_crown_glow.png");
    /** Where the foot of the crown sits in the model (king_slime_crown.py, SIT), in blocks. */
    private static final float CROWN_FOOT = 13.75F / 16.0F;

    public KingSlimeRenderer(EntityRendererProvider.Context context) {
        super(context, new KingSlimeModel());
        this.shadowRadius = 1.8F;
        this.addRenderLayer(new CrownLayer(this));
    }

    public static EntityRenderer<KingSlimeEntity> createRenderer(EntityRendererProvider.Context context) {
        return new KingSlimeRenderer(context);
    }

    @Override
    protected ResourceLocation getTextureOverrideForBone(GeoBone bone, KingSlimeEntity entity, float partialTick) {
        if (!"crown".equals(bone.getName())) {
            return null;
        }
        WornArmorTexture.register(CROWN_TEXTURE, false);
        return CROWN_TEXTURE;
    }

    @Override
    public void preRender(PoseStack poseStack, KingSlimeEntity entity, BakedGeoModel model, MultiBufferSource bufferSource,
                          VertexConsumer buffer, boolean isReRender, float partialTick, int packedLight, int packedOverlay,
                          float red, float green, float blue, float alpha) {
        // Vanilla Slime hitbox = base 2.04 * 0.255 * size = ~4.16 blocks at size 8.
        // Our bbmodel cube is 16 model-units = 1 block at unit scale, so scale up by ~4.
        // entity.getSize() ranges 5-8 -> 2.5 to 4.0 scale matches the hitbox.
        float scale = entity.getSize() * 0.5F;
        poseStack.scale(scale, scale, scale);
        super.preRender(poseStack, entity, model, bufferSource, buffer, isReRender, partialTick, packedLight, packedOverlay, red, green, blue, alpha);
    }

    @Override
    protected float getDeathMaxRotation(KingSlimeEntity entity) {
        return 0; // The Blockbench death clip animates the fall; no vanilla side flop.
    }

    /** Stones that glow and the band of light, as on a worn crown ({@link CrownLight}). */
    private static final class CrownLayer extends GeoRenderLayer<KingSlimeEntity> {
        private CrownLayer(KingSlimeRenderer renderer) {
            super(renderer);
        }

        @Override
        public void renderForBone(PoseStack pose, KingSlimeEntity king, GeoBone bone, RenderType renderType,
                                  MultiBufferSource buffers, VertexConsumer buffer, float partialTick, int light, int overlay) {
            if (!"crown".equals(bone.getName()) || king.isInvisible()) {
                return;
            }
            WornArmorTexture.register(CROWN_GLOW, true);
            pose.pushPose();
            pose.translate(0.0F, CROWN_FOOT, 0.0F);
            PoseStack foot = new PoseStack();
            foot.last().pose().set(pose.last().pose());
            pose.popPose();
            CrownLight.onKingSlime(CROWN_TEXTURE, CROWN_GLOW, foot, king, buffers, partialTick,
                    (out, k) -> getRenderer().renderCubesOfBone(pose, bone, out, LightTexture.FULL_BRIGHT,
                            OverlayTexture.NO_OVERLAY, k, k, k, 1.0F));
            buffers.getBuffer(renderType);              // the rest of the slime goes on in its own buffer
        }
    }
}
