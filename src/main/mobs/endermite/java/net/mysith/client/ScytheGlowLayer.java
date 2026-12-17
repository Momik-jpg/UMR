package net.mysith.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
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
        if (!(getRenderer() instanceof ScytheRenderer sr) || bakedModel.getBone("eye").isEmpty()) {
            getRenderer().reRender(bakedModel, poseStack, bufferSource, animatable, eyes, bufferSource.getBuffer(eyes),
                    partialTick, 0xF000F0, OverlayTexture.NO_OVERLAY, 1.0F, 1.0F, 1.0F, 1.0F);
            return;
        }
        // Sith: the red eye in the socket glows in its own pass and blinks
        float b = blink(partialTick);
        try {
            sr.eyePass = 1;
            getRenderer().reRender(bakedModel, poseStack, bufferSource, animatable, eyes, bufferSource.getBuffer(eyes),
                    partialTick, 0xF000F0, OverlayTexture.NO_OVERLAY, 1.0F, 1.0F, 1.0F, 1.0F);
            sr.eyePass = 2;
            getRenderer().reRender(bakedModel, poseStack, bufferSource, animatable, eyes, bufferSource.getBuffer(eyes),
                    partialTick, 0xF000F0, OverlayTexture.NO_OVERLAY, b, b, b, 1.0F);
        } finally {
            sr.eyePass = 0;
        }
    }

    /**
     * Eye glow 0..1: a slow pulse like a heartbeat, and every 3.5 s a short blink (dark for ~0.15 s, with a
     * quick close and open). Additive glow, so 0 leaves only the painted, unlit eye.
     */
    static float blink(float partialTick) {
        Minecraft mc = Minecraft.getInstance();
        float t = (mc.level != null ? mc.level.getGameTime() : System.currentTimeMillis() / 50L) + partialTick;
        float pulse = 0.78F + 0.22F * Mth.sin(t * 0.21F);
        float p = t % 70F;                     // ticks into the blink cycle
        float lid;
        if (p < 2F) {
            lid = 1F - p / 2F;                 // closing
        } else if (p < 5F) {
            lid = 0F;                          // closed
        } else if (p < 8F) {
            lid = (p - 5F) / 3F;               // opening
        } else {
            lid = 1F;
        }
        return Math.max(0.04F, pulse * lid);
    }
}
