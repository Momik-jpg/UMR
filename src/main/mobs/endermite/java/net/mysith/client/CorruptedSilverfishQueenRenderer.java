package net.mysith.client;

import com.Momik.usless_mobs.client.BossDeathRays;
import net.minecraft.client.renderer.MultiBufferSource;
import com.mojang.blaze3d.vertex.PoseStack;
import com.Momik.usless_mobs.client.UmrEyesGlowLayer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.resources.ResourceLocation;
import net.mysith.silverfish.CorruptedSilverfishEntity;
import net.mysith.silverfish.CorruptedSilverfishQueenEntity;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

/** The queen: her own body with crown, collar and brood sac (tools/silverfish/build_queen_model.py) on the skeleton of the
 * corrupted silverfish, with her own attack clips (tools/silverfish/build_queen_animation.py). */
public final class CorruptedSilverfishQueenRenderer extends GeoEntityRenderer<CorruptedSilverfishQueenEntity> {
    public CorruptedSilverfishQueenRenderer(EntityRendererProvider.Context context) {
        super(context, new Model());
        this.withScale(CorruptedSilverfishEntity.MODEL_SCALE * CorruptedSilverfishQueenEntity.SCALE);
        this.addRenderLayer(new UmrEyesGlowLayer<>(this)); // eyes, jewels and the eggs under the skin glow
        this.shadowRadius = 0.43F * CorruptedSilverfishQueenEntity.SCALE;
    }

    @Override
    public void render(CorruptedSilverfishQueenEntity boss, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        super.render(boss, yaw, partialTick, pose, buffers, light);
        BossDeathRays.render(boss, partialTick, pose, buffers);
    }

    @Override
    public int getPackedOverlay(CorruptedSilverfishQueenEntity boss, float whiten, float partialTick) {
        int usual = super.getPackedOverlay(boss, whiten, partialTick);
        return BossDeathRays.overlay(boss, partialTick, usual);
    }

    @Override
    protected float getDeathMaxRotation(CorruptedSilverfishQueenEntity entity) {
        return 0;
    }

    private static final class Model extends GeoModel<CorruptedSilverfishQueenEntity> {
        private static final ResourceLocation GEO = ResourceLocation.tryBuild("usless_mobs", "geo/silverfish_queen.geo.json");
        private static final ResourceLocation TEXTURE = ResourceLocation.tryBuild("usless_mobs", "textures/entity/silverfish_queen.png");
        private static final ResourceLocation ANIMATION = ResourceLocation.tryBuild("usless_mobs", "animations/silverfish_queen.animation.json");

        @Override public ResourceLocation getModelResource(CorruptedSilverfishQueenEntity entity) { return GEO; }
        @Override public ResourceLocation getTextureResource(CorruptedSilverfishQueenEntity entity) { return TEXTURE; }
        @Override public ResourceLocation getAnimationResource(CorruptedSilverfishQueenEntity entity) { return ANIMATION; }
    }
}
