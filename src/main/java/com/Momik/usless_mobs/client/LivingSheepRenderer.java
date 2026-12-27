package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.LivingSheepEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/** Mountain Sheep: the {@code *_fleece} bones are painted in greys and drawn in a second pass in the wool colour. */
public final class LivingSheepRenderer extends BlockbenchMobRenderer<LivingSheepEntity> {
    public LivingSheepRenderer(EntityRendererProvider.Context context) {
        super(context, "living_sheep", 1.0F, 0.7F);
        this.addRenderLayer(new FleeceLayer(this));
    }

    private static final class FleeceLayer extends GeoRenderLayer<LivingSheepEntity> {
        FleeceLayer(GeoRenderer<LivingSheepEntity> renderer) {
            super(renderer);
        }

        @Override
        public void render(PoseStack poseStack, LivingSheepEntity sheep, BakedGeoModel model, RenderType renderType,
                           MultiBufferSource bufferSource, VertexConsumer buffer, float partialTick, int packedLight, int packedOverlay) {
            if (sheep.isSheared() || sheep.isInvisible()) {
                return;
            }
            showBones(model.topLevelBones(), sheep::umrShowFleece);
            float[] rgb = sheep.umrFleeceColour(partialTick);
            RenderType type = RenderType.entityCutoutNoCull(this.getTextureResource(sheep));
            this.getRenderer().reRender(model, poseStack, bufferSource, sheep, type, bufferSource.getBuffer(type), partialTick,
                    packedLight, packedOverlay, rgb[0], rgb[1], rgb[2], 1.0F);
            showBones(model.topLevelBones(), sheep::umrShowBone);
        }
    }
}
