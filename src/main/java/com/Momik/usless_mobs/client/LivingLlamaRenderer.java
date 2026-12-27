package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.LivingLlamaEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.item.DyeColor;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.constant.DataTickets;
import software.bernie.geckolib.core.animatable.model.CoreGeoBone;
import software.bernie.geckolib.core.animation.AnimationState;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.model.data.EntityModelData;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * Caravan Llama (Blockbench cuboid model, tools/blockbench/mobs/living_llama.py): the coat texture follows the
 * llama's colour variant, the pack chests show only with a chest, the fleece overlay hides once the llama is shorn,
 * and the caravan blanket ({@code decor_*} bones, painted in greys) is drawn in a second pass tinted with the
 * carpet colour. The long neck turns towards where the llama looks.
 */
public final class LivingLlamaRenderer extends GeoEntityRenderer<LivingLlamaEntity> {
    private static final String[] CHESTS = {"chest_left", "chest_right"};
    private static final String[] FLEECE = {"body_fleece", "neck_fleece", "leg_front_left_fleece", "leg_front_right_fleece",
            "leg_back_left_fleece", "leg_back_right_fleece"};

    public LivingLlamaRenderer(EntityRendererProvider.Context context) {
        super(context, new Model());
        this.shadowRadius = 0.7F;
        this.addRenderLayer(new BlanketLayer(this));
    }

    @Override
    public void preRender(PoseStack poseStack, LivingLlamaEntity llama, BakedGeoModel model, MultiBufferSource bufferSource,
                          VertexConsumer buffer, boolean isReRender, float partialTick, int packedLight, int packedOverlay,
                          float red, float green, float blue, float alpha) {
        super.preRender(poseStack, llama, model, bufferSource, buffer, isReRender, partialTick, packedLight, packedOverlay, red, green, blue, alpha);
        if (llama.isBaby()) {
            poseStack.scale(0.5F, 0.5F, 0.5F);
        }
        if (!isReRender) {
            for (GeoBone bone : model.topLevelBones()) {
                showBaseBones(bone, llama);
            }
        }
    }

    /** GeoBone#setHidden also hides the children, so every bone sets its own cubes and keeps its children drawn. */
    private static void showBaseBones(GeoBone bone, LivingLlamaEntity llama) {
        String name = bone.getName();
        if (name.startsWith("decor_")) {
            bone.setHidden(true);
        } else if (name.startsWith("chest_")) {
            bone.setHidden(!llama.hasChest());
        } else if (name.startsWith("trader_")) {
            bone.setHidden(!llama.showsTraderPack());
        } else if (name.endsWith("_fleece")) {
            bone.setHidden(llama.isShorn());
        } else {
            bone.setHidden(false);
        }
        bone.setChildrenHidden(false);
        for (GeoBone child : bone.getChildBones()) {
            showBaseBones(child, llama);
        }
    }

    /** Young mobs get their own proportions, see {@link BabyBones}. */
    @Override
    public void renderRecursively(PoseStack poseStack, LivingLlamaEntity animatable, GeoBone bone, RenderType renderType, MultiBufferSource bufferSource,
                                  VertexConsumer buffer, boolean isReRender, float partialTick, int packedLight, int packedOverlay,
                                  float red, float green, float blue, float alpha) {
        boolean young = animatable.isBaby();
        if (young) {
            poseStack.pushPose();
            BabyBones.shape(poseStack, bone, animatable.umrBabyShape());
        }
        super.renderRecursively(poseStack, animatable, bone, renderType, bufferSource, buffer, isReRender, partialTick,
                packedLight, packedOverlay, red, green, blue, alpha);
        if (young) {
            poseStack.popPose();
        }
    }

    @Override
    protected float getDeathMaxRotation(LivingLlamaEntity entity) {
        return 0; // the authored death clip rolls the llama over
    }

    /** Re-renders only the blanket bones, multiplied with the carpet colour. */
    private static final class BlanketLayer extends GeoRenderLayer<LivingLlamaEntity> {
        BlanketLayer(GeoRenderer<LivingLlamaEntity> renderer) {
            super(renderer);
        }

        @Override
        public void render(PoseStack poseStack, LivingLlamaEntity llama, BakedGeoModel model, RenderType renderType,
                           MultiBufferSource bufferSource, VertexConsumer buffer, float partialTick, int packedLight, int packedOverlay) {
            DyeColor swag = llama.getSwag();
            if (swag == null || llama.isInvisible() || llama.isBaby()) {
                return;
            }
            Map<GeoBone, boolean[]> saved = new HashMap<>();
            for (GeoBone bone : model.topLevelBones()) {
                onlyBlanket(bone, saved);
            }
            float[] rgb = swag.getTextureDiffuseColors();
            RenderType type = RenderType.entityCutoutNoCull(this.getTextureResource(llama));
            this.getRenderer().reRender(model, poseStack, bufferSource, llama, type, bufferSource.getBuffer(type), partialTick,
                    packedLight, packedOverlay, rgb[0], rgb[1], rgb[2], 1.0F);
            saved.forEach((bone, state) -> {
                bone.setHidden(state[0]);
                bone.setChildrenHidden(state[1]);
            });
        }

        private static void onlyBlanket(GeoBone bone, Map<GeoBone, boolean[]> saved) {
            saved.put(bone, new boolean[] {bone.isHidden(), bone.isHidingChildren()});
            bone.setHidden(!bone.getName().startsWith("decor_"));
            bone.setChildrenHidden(false);
            for (GeoBone child : bone.getChildBones()) {
                onlyBlanket(child, saved);
            }
        }
    }

    private static final class Model extends GeoModel<LivingLlamaEntity> {
        private static final ResourceLocation GEO = ResourceLocation.tryBuild("usless_mobs", "geo/living_llama.geo.json");
        private static final ResourceLocation ANIMATION = ResourceLocation.tryBuild("usless_mobs", "animations/living_llama.animation.json");
        private final Map<String, ResourceLocation> textures = new HashMap<>();

        @Override
        public ResourceLocation getModelResource(LivingLlamaEntity llama) {
            return GEO;
        }

        @Override
        public ResourceLocation getTextureResource(LivingLlamaEntity llama) {
            return this.textures.computeIfAbsent(llama.umrTextureVariant(),
                    v -> ResourceLocation.tryBuild("usless_mobs", "textures/entity/living_llama" + v + ".png"));
        }

        @Override
        public ResourceLocation getAnimationResource(LivingLlamaEntity llama) {
            return ANIMATION;
        }

        @Override
        public void setCustomAnimations(LivingLlamaEntity llama, long instanceId, AnimationState<LivingLlamaEntity> state) {
            super.setCustomAnimations(llama, instanceId, state);
            EntityModelData data = state.getData(DataTickets.ENTITY_MODEL_DATA);
            if (data == null || llama.isDeadOrDying()) {
                return;
            }
            CoreGeoBone neck = this.getAnimationProcessor().getBone("neck");
            CoreGeoBone head = this.getAnimationProcessor().getBone("head");
            float yaw = Mth.clamp(data.netHeadYaw(), -50.0F, 50.0F) * Mth.DEG_TO_RAD;
            float pitch = Mth.clamp(data.headPitch(), -30.0F, 30.0F) * Mth.DEG_TO_RAD;
            if (neck != null) {
                neck.setRotY(neck.getRotY() + yaw * 0.6F);
            }
            if (head != null) {
                head.setRotY(head.getRotY() + yaw * 0.4F);
                head.setRotX(head.getRotX() + pitch * 0.8F);
            }
        }
    }
}
