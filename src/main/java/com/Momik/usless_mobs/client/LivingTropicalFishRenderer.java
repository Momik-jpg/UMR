package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.LivingTropicalFishEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.animal.TropicalFish;
import net.minecraft.world.item.DyeColor;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.core.object.Color;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * Riff-Fisch renderer. The 22 named vanilla looks (Clownfish, Blue Tang, ...) use their own species model
 * ({@code reef_<species>}) with its true colours, untinted. Every other look is tinted like vanilla: the
 * greyscale body with the base colour, the pattern mask ({@code <shape>_<pattern>.png}) with the pattern
 * colour; the face layer (eyes) stays untinted. All models share the bone and clip names.
 */
public class LivingTropicalFishRenderer extends GeoEntityRenderer<LivingTropicalFishEntity>
        implements BakedLightRenderer<LivingTropicalFishEntity> {
    private static final Map<String, ResourceLocation> CACHE = new HashMap<>();

    static ResourceLocation rl(String path) {
        return CACHE.computeIfAbsent(path, p -> ResourceLocation.tryBuild("usless_mobs", p));
    }

    public LivingTropicalFishRenderer(EntityRendererProvider.Context context) {
        super(context, new Model());
        this.withScale(0.45F);
        this.shadowRadius = 0.15F;
        this.addRenderLayer(new TintedLayer(this, true));
        this.addRenderLayer(new TintedLayer(this, false));
    }

    static Color tint(DyeColor dye) {
        float[] c = dye.getTextureDiffuseColors();
        return Color.ofRGBA(c[0], c[1], c[2], 1.0F);
    }

    @Override
    public Color getRenderColor(LivingTropicalFishEntity fish, float partialTick, int packedLight) {
        return fish.umrSpecies() != null ? Color.WHITE : tint(fish.getBaseColor());
    }

    @Override
    protected float getDeathMaxRotation(LivingTropicalFishEntity entity) {
        return 0;  // the death clip rolls the fish belly up itself
    }

    /** The pattern (tinted) or the face (untinted) drawn again over the same, already posed model. */
    private static final class TintedLayer extends GeoRenderLayer<LivingTropicalFishEntity> {
        private final boolean pattern;

        TintedLayer(GeoRenderer<LivingTropicalFishEntity> renderer, boolean pattern) {
            super(renderer);
            this.pattern = pattern;
        }

        @Override
        public void render(PoseStack poseStack, LivingTropicalFishEntity fish, BakedGeoModel bakedModel, RenderType renderType,
                           MultiBufferSource bufferSource, VertexConsumer buffer, float partialTick, int packedLight, int packedOverlay) {
            if (fish.umrSpecies() != null) {
                return;  // species models carry their colours and eyes in the main texture
            }
            String asset = fish.umrShapeAsset();
            TropicalFish.Pattern variant = fish.getVariant();
            ResourceLocation texture = rl("textures/entity/" + asset + (this.pattern ? "_" + variant.getSerializedName() : "_face") + ".png");
            RenderType type = RenderType.entityCutoutNoCull(texture);
            float r = 1.0F, g = 1.0F, b = 1.0F;
            if (this.pattern) {
                float[] c = fish.getPatternColor().getTextureDiffuseColors();
                r = c[0];
                g = c[1];
                b = c[2];
            }
            getRenderer().reRender(bakedModel, poseStack, bufferSource, fish, type, bufferSource.getBuffer(type), partialTick,
                    packedLight, packedOverlay, r, g, b, 1.0F);
        }
    }

    private static final class Model extends GeoModel<LivingTropicalFishEntity> {
        @Override
        public ResourceLocation getModelResource(LivingTropicalFishEntity fish) {
            return rl("geo/" + fish.umrShapeAsset() + ".geo.json");
        }

        @Override
        public ResourceLocation getTextureResource(LivingTropicalFishEntity fish) {
            return rl("textures/entity/" + fish.umrShapeAsset() + ".png");
        }

        @Override
        public ResourceLocation getAnimationResource(LivingTropicalFishEntity fish) {
            return rl("animations/" + fish.umrShapeAsset() + ".animation.json");
        }
    }
}
