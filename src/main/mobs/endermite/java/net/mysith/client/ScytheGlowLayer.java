package net.mysith.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.mysith.item.ScytheItem;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;

/**
 * Emissive glow of the scythes (glowmasks from tools/item_art/build_reaper_scythes.py): every scythe has a
 * glowing crystal in its round socket, plus its own blade glow (Sith edge, Voidbound edge, Celestial stars and
 * sun rays, Living crystal facets). Balance glows only in its crystal.
 */
public class ScytheGlowLayer extends AutoGlowingGeoLayer<ScytheItem> {
    public ScytheGlowLayer(GeoRenderer<ScytheItem> renderer) {
        super(renderer);
    }

    @Override
    public void render(PoseStack poseStack, ScytheItem animatable, BakedGeoModel bakedModel,
                       RenderType renderType, MultiBufferSource bufferSource, VertexConsumer buffer,
                       float partialTick, int packedLight, int packedOverlay) {
        if (getRenderer() instanceof ScytheRenderer sr && sr.isGuiContext()) {
            return; // im Inventar-Icon kein Glow-Overlay
        }
        super.render(poseStack, animatable, bakedModel, renderType, bufferSource, buffer,
                partialTick, packedLight, packedOverlay);
    }
}
