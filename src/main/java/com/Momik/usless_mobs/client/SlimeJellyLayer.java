package com.Momik.usless_mobs.client;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.SlimeModel;
import net.minecraft.client.model.geom.EntityModelSet;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.SlimeOuterLayer;
import net.minecraft.world.entity.monster.Slime;

/** The vanilla outer shell, but clearer while something swallowed floats behind it. */
public class SlimeJellyLayer extends SlimeOuterLayer<Slime> {

    private static final float CLEAR = 0.62F;

    private final SlimeModel<Slime> shell;

    public SlimeJellyLayer(RenderLayerParent<Slime, SlimeModel<Slime>> parent, EntityModelSet models) {
        super(parent, models);
        this.shell = new SlimeModel<>(models.bakeLayer(ModelLayers.SLIME_OUTER));
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, float limbSwing, float limbSwingAmount, float partialTicks, float ageInTicks, float netHeadYaw, float headPitch) {
        if (!SlimeEquipmentLayer.hasSwallowed(slime)) {
            super.render(pose, buffers, light, slime, limbSwing, limbSwingAmount, partialTicks, ageInTicks, netHeadYaw, headPitch);
            return;
        }
        this.shell.renderToBuffer(pose, buffers.getBuffer(RenderType.entityTranslucent(this.getTextureLocation(slime))), light,
                LivingEntityRenderer.getOverlayCoords(slime, 0.0F), 1.0F, 1.0F, 1.0F, CLEAR);
    }
}
