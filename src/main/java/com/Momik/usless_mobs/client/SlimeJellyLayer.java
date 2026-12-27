package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.SlimeModel;
import net.minecraft.client.model.geom.EntityModelSet;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.SlimeOuterLayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.monster.Slime;

/** The vanilla outer shell, but clearer while something swallowed floats behind it. */
public class SlimeJellyLayer extends SlimeOuterLayer<Slime> {

    private static final float CLEAR = 0.62F;
    private static final float CLEAR_GOLD = 0.56F; // its far walls already give the colour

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
        int overlay = LivingEntityRenderer.getOverlayCoords(slime, 0.0F);
        this.shell.renderToBuffer(pose, buffers.getBuffer(RenderType.entityTranslucent(this.getTextureLocation(slime))), light,
                overlay, 1.0F, 1.0F, 1.0F, slime instanceof BlueSlimeEntity blue && blue.isGolden() ? CLEAR_GOLD : CLEAR);
    }

    /**
     * The far walls of a golden slime, solid and drawn before what it has swallowed: seen against them the jelly stays
     * golden instead of taking on the colour of the world behind it. The core is blown up to the size of the shell and
     * turned inside out, so only the faces away from the viewer are drawn.
     */
    static void farWalls(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, SlimeModel<Slime> model, ResourceLocation texture) {
        ModelPart core = model.root().getChild("cube");
        pose.pushPose();
        pose.translate(0.0F, 20.0F / 16.0F, 0.0F);
        pose.scale(-1.32F, 1.32F, 1.32F);
        pose.translate(0.0F, -20.0F / 16.0F, 0.0F);
        core.visible = true;
        core.render(pose, buffers.getBuffer(RenderType.entityCutout(texture)), light, LivingEntityRenderer.getOverlayCoords(slime, 0.0F));
        core.visible = false;
        pose.popPose();
    }
}
