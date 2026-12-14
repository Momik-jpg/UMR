package net.mysith.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.mysith.item.ScytheItem;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * Draws the scythe's "frame" bone (only the Voidbound scythe has one: its blade body, written by
 * tools/item_art/build_reaper_scythes.py) with the vanilla end portal frame texture, so the blade shows exactly the
 * End portal frame block's pattern. The texture is the game's own (minecraft:textures/block/end_portal_frame_top.png),
 * nothing of it is copied into the mod; the bone's UVs tile it every 16 texels.
 */
public class ScytheFrameLayer extends GeoRenderLayer<ScytheItem> {
    private static final ResourceLocation FRAME = new ResourceLocation("minecraft", "textures/block/end_portal_frame_top.png");

    public ScytheFrameLayer(ScytheRenderer renderer) {
        super(renderer);
    }

    @Override
    public void render(PoseStack poseStack, ScytheItem animatable, BakedGeoModel bakedModel, RenderType renderType,
                       MultiBufferSource bufferSource, VertexConsumer buffer, float partialTick, int packedLight,
                       int packedOverlay) {
        if (bakedModel.getBone(ScytheRenderer.FRAME_BONE).isEmpty() || !(getRenderer() instanceof ScytheRenderer renderer)) {
            return;
        }
        RenderType frame = RenderType.entityCutoutNoCull(FRAME);
        renderer.framePass = true;
        try {
            getRenderer().reRender(bakedModel, poseStack, bufferSource, animatable, frame,
                    bufferSource.getBuffer(frame), partialTick, packedLight, packedOverlay, 1.0F, 1.0F, 1.0F, 1.0F);
        } finally {
            renderer.framePass = false;
        }
    }
}
