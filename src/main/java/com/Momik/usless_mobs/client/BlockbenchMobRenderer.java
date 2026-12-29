package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.UmrBlockbenchMob;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import java.util.HashMap;
import java.util.Map;
import java.util.function.Predicate;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.constant.DataTickets;
import software.bernie.geckolib.core.animatable.model.CoreGeoBone;
import software.bernie.geckolib.core.animation.AnimationState;
import software.bernie.geckolib.core.object.Color;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.model.data.EntityModelData;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.layer.BlockAndItemGeoLayer;

/**
 * Shared renderer for Blockbench cuboid mobs: {@code geo/<id>.geo.json},
 * {@code textures/entity/<id>.png} (+ optional {@code _glowmask}), {@code animations/<id>.animation.json}.
 */
public class BlockbenchMobRenderer<T extends Mob & UmrBlockbenchMob> extends GeoEntityRenderer<T> {
    private final float adultShadowRadius;

    public BlockbenchMobRenderer(EntityRendererProvider.Context context, String id, float scale, float shadowRadius) {
        super(context, new Model<>(id));
        this.withScale(scale);
        this.shadowRadius = shadowRadius;
        this.adultShadowRadius = shadowRadius;
        // Only mobs whose build produced a glowmask get the emissive layer.
        ResourceLocation glowmask = ResourceLocation.tryBuild("usless_mobs", "textures/entity/" + id + "_glowmask.png");
        if (context.getResourceManager().getResource(glowmask).isPresent()) {
            this.addRenderLayer(new PulsingGlowLayer<>(this));
        }
        this.addRenderLayer(new HeldItemLayer<>(this));
    }

    /** Additive glowmask layer (see {@link UmrEyesGlowLayer}) with the mob's {@link UmrBlockbenchMob#umrGlowAlpha} (default 1). */
    private static final class PulsingGlowLayer<T extends Mob & UmrBlockbenchMob> extends UmrEyesGlowLayer<T> {
        PulsingGlowLayer(GeoEntityRenderer<T> renderer) {
            super(renderer);
        }

        @Override
        public void render(PoseStack poseStack, T animatable, BakedGeoModel bakedModel,
                           RenderType renderType, MultiBufferSource bufferSource, VertexConsumer buffer,
                           float partialTick, int packedLight, int packedOverlay) {
            float alpha = Math.max(0.0F, Math.min(1.0F, animatable.umrGlowAlpha(partialTick)));
            if (alpha >= 1.0F) {
                super.render(poseStack, animatable, bakedModel, renderType, bufferSource, buffer, partialTick, packedLight, packedOverlay);
                return;
            }
            if (alpha <= 0.0F) {
                return;
            }
            RenderType emissive = getRenderType(animatable);
            getRenderer().reRender(bakedModel, poseStack, bufferSource, animatable, emissive,
                    bufferSource.getBuffer(emissive), partialTick, LightTexture.FULL_SKY,
                    OverlayTexture.NO_OVERLAY, alpha, alpha, alpha, 1);
        }
    }

    /**
     * Draws the main-hand item (the witch's potion, a drowned's trident, what the allay carries, the
     * octopus' catch) at the bone the mob names in {@link UmrBlockbenchMob#umrHeldItemAnchor()}.
     */
    private static final class HeldItemLayer<T extends Mob & UmrBlockbenchMob> extends BlockAndItemGeoLayer<T> {
        HeldItemLayer(GeoEntityRenderer<T> renderer) {
            super(renderer);
        }

        @Override
        protected ItemStack getStackForBone(GeoBone bone, T animatable) {
            UmrBlockbenchMob.HeldItemAnchor anchor = animatable.umrHeldItemAnchor();
            if (anchor == null || !anchor.bone().equals(bone.getName())) {
                return null;
            }
            ItemStack stack = animatable.getMainHandItem();
            return stack.isEmpty() ? null : stack;
        }

        @Override
        protected ItemDisplayContext getTransformTypeForStack(GeoBone bone,
                ItemStack stack, T animatable) {
            return animatable.umrHeldItemAnchor().hand()
                    ? ItemDisplayContext.THIRD_PERSON_RIGHT_HAND
                    : ItemDisplayContext.GROUND;
        }

        @Override
        protected void renderStackForBone(PoseStack pose, GeoBone bone,
                ItemStack stack, T animatable, MultiBufferSource buffers, float partialTick, int light, int overlay) {
            UmrBlockbenchMob.HeldItemAnchor a = animatable.umrHeldItemAnchor();
            if (a.hand()) {
                // vanilla renders living models in a space flipped by scale(-1, -1, 1); GeckoLib does not,
                // so first undo that flip (180 deg about Z), then vanilla ItemInHandLayer's own turns
                pose.mulPose(Axis.ZP.rotationDegrees(180.0F));
                pose.mulPose(Axis.XP.rotationDegrees(-90.0F));
                pose.mulPose(Axis.YP.rotationDegrees(180.0F));
            }
            pose.translate(a.x() / 16.0F, a.y() / 16.0F, a.z() / 16.0F);
            pose.scale(a.scale(), a.scale(), a.scale());
            super.renderStackForBone(pose, bone, stack, animatable, buffers, partialTick, light, overlay);
        }
    }

    /** Young animals are drawn at half size, like their hitbox (GeckoLib itself draws them full size). */
    private static final float BABY_SCALE = 0.5F;

    @Override
    public void scaleModelForRender(float widthScale, float heightScale, PoseStack poseStack, T animatable, BakedGeoModel model,
                                    boolean isReRender, float partialTick, int packedLight, int packedOverlay) {
        float age = animatable.isBaby() ? BABY_SCALE : 1.0F;
        this.shadowRadius = animatable.umrCastsShadow() ? this.adultShadowRadius * age : 0.0F;
        super.scaleModelForRender(widthScale * age, heightScale * age, poseStack, animatable, model, isReRender,
                partialTick, packedLight, packedOverlay);
    }

    @Override
    public void preRender(PoseStack poseStack, T animatable, BakedGeoModel model, MultiBufferSource bufferSource, VertexConsumer buffer,
                          boolean isReRender, float partialTick, int packedLight, int packedOverlay,
                          float red, float green, float blue, float alpha) {
        super.preRender(poseStack, animatable, model, bufferSource, buffer, isReRender, partialTick, packedLight, packedOverlay, red, green, blue, alpha);
        if (!isReRender && animatable.umrHasOptionalBones()) {
            showBones(model.topLevelBones(), animatable::umrShowBone);
        }
    }

    /** Young mobs get their own proportions, see {@link BabyBones}. */
    @Override
    public void renderRecursively(PoseStack poseStack, T animatable, GeoBone bone, RenderType renderType, MultiBufferSource bufferSource,
                                  VertexConsumer buffer, boolean isReRender, float partialTick, int packedLight, int packedOverlay,
                                  float red, float green, float blue, float alpha) {
        boolean young = animatable.isBaby();
        if (young) {
            poseStack.pushPose();
            BabyBones.shape(poseStack, bone, animatable.umrBabyShape());
        }
        int tint = isReRender ? -1 : animatable.umrBoneTint(bone.getName());
        if (tint != -1) {
            red *= (tint >> 16 & 255) / 255.0F;
            green *= (tint >> 8 & 255) / 255.0F;
            blue *= (tint & 255) / 255.0F;
        }
        super.renderRecursively(poseStack, animatable, bone, renderType, bufferSource, buffer, isReRender, partialTick,
                packedLight, packedOverlay, red, green, blue, alpha);
        if (young) {
            poseStack.popPose();
        }
    }

    /** GeoBone#setHidden also hides the children, so every bone sets its own cubes and keeps its children drawn. */
    static void showBones(Iterable<GeoBone> bones, Predicate<String> shown) {
        for (GeoBone bone : bones) {
            bone.setHidden(!shown.test(bone.getName()));
            bone.setChildrenHidden(false);
            showBones(bone.getChildBones(), shown);
        }
    }

    @Override
    public Color getRenderColor(T animatable, float partialTick, int packedLight) {
        return new Color(animatable.umrRenderTint(partialTick));
    }

    @Override
    public RenderType getRenderType(T animatable, ResourceLocation texture, MultiBufferSource bufferSource, float partialTick) {
        // Fading mobs (octopus camouflage) and see-through parts need a translucent pass; everything else stays cutout.
        return animatable.umrTranslucent() || (animatable.umrRenderTint(partialTick) >>> 24) < 255
                ? RenderType.entityTranslucent(texture)
                : super.getRenderType(animatable, texture, bufferSource, partialTick);
    }

    @Override
    protected float getDeathMaxRotation(T entity) {
        return 0; // Every Blockbench mob authors its own death clip.
    }

    private static final class Model<T extends Mob & UmrBlockbenchMob> extends GeoModel<T> {
        private static final float MAX_HEAD_YAW = 50.0F;
        private static final float MAX_HEAD_PITCH = 35.0F;
        private final ResourceLocation geo;
        private final String id;
        private final ResourceLocation texture;
        private final Map<String, ResourceLocation> variants = new HashMap<>();
        private final ResourceLocation animation;

        Model(String id) {
            this.id = id;
            this.geo = ResourceLocation.tryBuild("usless_mobs", "geo/" + id + ".geo.json");
            this.texture = ResourceLocation.tryBuild("usless_mobs", "textures/entity/" + id + ".png");
            this.animation = ResourceLocation.tryBuild("usless_mobs", "animations/" + id + ".animation.json");
        }

        @Override public ResourceLocation getModelResource(T entity) { return this.geo; }
        @Override public ResourceLocation getTextureResource(T entity) {
            String variant = entity.umrTextureVariant();
            return variant.isEmpty() ? this.texture : this.variants.computeIfAbsent(variant,
                    v -> ResourceLocation.tryBuild("usless_mobs", "textures/entity/" + this.id + v + ".png"));
        }
        @Override public ResourceLocation getAnimationResource(T entity) { return this.animation; }

        /** Turns the head to what the mob looks at, on top of the clip (every clip keys the head, so nothing adds up). */
        @Override
        public void setCustomAnimations(T entity, long instanceId, AnimationState<T> state) {
            super.setCustomAnimations(entity, instanceId, state);
            float lift = entity.isDeadOrDying() ? 0.0F : entity.umrTailLift();
            CoreGeoBone tail = lift == 0.0F ? null : this.getAnimationProcessor().getBone("tail");
            if (tail != null) { // GeckoLib turns the X axis against the model file
                tail.setRotX(tail.getRotX() - lift * Mth.DEG_TO_RAD);
            }
            float amount = entity.isDeadOrDying() ? 0.0F : entity.umrHeadLook();
            EntityModelData data = state.getData(DataTickets.ENTITY_MODEL_DATA);
            CoreGeoBone head = amount > 0.0F ? this.getAnimationProcessor().getBone("head") : null;
            if (data == null || head == null) {
                return;
            }
            head.setRotZ(head.getRotZ() + entity.umrHeadRoll(state.getPartialTick()) * Mth.DEG_TO_RAD);
            float yaw = Mth.clamp(data.netHeadYaw(), -MAX_HEAD_YAW, MAX_HEAD_YAW) * amount * Mth.DEG_TO_RAD;
            float pitch = Mth.clamp(data.headPitch(), -MAX_HEAD_PITCH, MAX_HEAD_PITCH) * amount * Mth.DEG_TO_RAD;
            CoreGeoBone neck = this.getAnimationProcessor().getBone("neck");
            if (neck != null && HorseView.lowersNeck(entity)) {
                neck.setRotX(neck.getRotX() - HorseView.NECK_DIP * Mth.DEG_TO_RAD);
            }
            if (neck != null) { // a real neck takes half of the turn
                yaw *= 0.5F;
                neck.setRotY(neck.getRotY() + yaw);
            }
            head.setRotY(head.getRotY() + yaw);
            head.setRotX(head.getRotX() + pitch);
        }
    }
}
