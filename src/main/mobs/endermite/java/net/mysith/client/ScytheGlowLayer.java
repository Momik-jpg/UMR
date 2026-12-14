package net.mysith.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.mysith.item.ScytheItem;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * Emissive glow of the scythes (glowmasks from tools/item_art/build_reaper_scythes.py): every scythe has a
 * glowing crystal in its round socket, plus its own blade glow (Sith edge, Celestial stars and sun rays, Living
 * crystal facets). Balance glows only in its crystal.
 *
 * Drawn additively with RenderType.eyes(glowmask), full bright: GeckoLib's AutoGlowingGeoLayer drew the glowing
 * pixels black in the client (the socket crystals showed as black holes), the same bug the mob glow layers had.
 */
public class ScytheGlowLayer extends GeoRenderLayer<ScytheItem> {
    public ScytheGlowLayer(GeoRenderer<ScytheItem> renderer) {
        super(renderer);
    }

    @Override
    public void render(PoseStack poseStack, ScytheItem animatable, BakedGeoModel bakedModel,
                       RenderType renderType, MultiBufferSource bufferSource, VertexConsumer buffer,
                       float partialTick, int packedLight, int packedOverlay) {
        if (getRenderer() instanceof ScytheRenderer sr && sr.isGuiContext()) {
            return; // no glow overlay on the inventory icon
        }
        ResourceLocation tex = getTextureResource(animatable);
        ResourceLocation glow = new ResourceLocation(tex.getNamespace(), tex.getPath().replace(".png", "_glowmask.png"));
        RenderType eyes = RenderType.eyes(glow);
        getRenderer().reRender(bakedModel, poseStack, bufferSource, animatable, eyes, bufferSource.getBuffer(eyes),
                partialTick, 0xF000F0, OverlayTexture.NO_OVERLAY, 1.0F, 1.0F, 1.0F, 1.0F);
    }
}
