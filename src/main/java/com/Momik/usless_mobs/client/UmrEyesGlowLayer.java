package com.Momik.usless_mobs.client;

import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.core.animatable.GeoAnimatable;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;

/**
 * Glowmask layer that draws {@code <texture>_glowmask.png} with vanilla's additive eyes render type
 * (the one spiders and endermen use) instead of GeckoLib's emissive translucent type. In the client
 * the GeckoLib type left the glowing pixels black (eyes, photophores, glowing veins), while vanilla
 * eyes in the same scene glowed. The glowmask files carry black, fully transparent pixels everywhere
 * else, so the additive blend only lights the marked pixels.
 */
public class UmrEyesGlowLayer<T extends GeoAnimatable> extends AutoGlowingGeoLayer<T> {
    public UmrEyesGlowLayer(GeoRenderer<T> renderer) {
        super(renderer);
    }

    @Override
    protected RenderType getRenderType(T animatable) {
        return RenderType.eyes(glowmask(getTextureResource(animatable)));
    }

    static ResourceLocation glowmask(ResourceLocation texture) {
        String path = texture.getPath();
        int dot = path.lastIndexOf('.');
        String glow = dot < 0 ? path + "_glowmask" : path.substring(0, dot) + "_glowmask" + path.substring(dot);
        return ResourceLocation.tryBuild(texture.getNamespace(), glow);
    }
}
