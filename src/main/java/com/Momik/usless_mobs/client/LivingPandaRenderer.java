package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.LivingPandaEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.cache.object.BakedGeoModel;

/** Blockbench panda (one texture per gene); cubs are drawn at half size like vanilla's. */
public class LivingPandaRenderer extends BlockbenchMobRenderer<LivingPandaEntity> {
    public LivingPandaRenderer(EntityRendererProvider.Context context) {
        super(context, "living_panda", 1.0F, 0.9F);
    }

    @Override
    public void scaleModelForRender(float widthScale, float heightScale, PoseStack poseStack, LivingPandaEntity animatable,
                                    BakedGeoModel model, boolean isReRender, float partialTick, int packedLight, int packedOverlay) {
        float baby = animatable.isBaby() ? 0.5F : 1.0F;
        super.scaleModelForRender(widthScale * baby, heightScale * baby, poseStack, animatable, model, isReRender,
                partialTick, packedLight, packedOverlay);
        this.shadowRadius = 0.9F * baby;
    }
}
