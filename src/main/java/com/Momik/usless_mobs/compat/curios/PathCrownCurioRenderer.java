package com.Momik.usless_mobs.compat.curios;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.client.KingCrownWornModel;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.ForgeRegistries;
import top.theillusivec4.curios.api.SlotContext;
import top.theillusivec4.curios.api.client.ICurioRenderer;

/**
 * Royal path crowns worn in the Curios crown slot: the same level block crown as the king krone
 * (KingCrownWornModel, band hugging the head top) in the path palette
 * (textures/models/armor/<item id>_worn.png). Scaled up a little over a helmet; over a path helm it is an
 * open ring around the helm crest (CrownFit).
 */
public class PathCrownCurioRenderer implements ICurioRenderer {
    private KingCrownWornModel model;

    @Override
    @SuppressWarnings({"rawtypes", "unchecked"})
    public <T extends LivingEntity, M extends EntityModel<T>> void render(
            ItemStack stack, SlotContext slotContext, PoseStack matrixStack,
            RenderLayerParent<T, M> renderLayerParent, MultiBufferSource renderTypeBuffer,
            int light, float limbSwing, float limbSwingAmount, float partialTicks,
            float ageInTicks, float netHeadYaw, float headPitch) {
        if (!(renderLayerParent.getModel() instanceof HumanoidModel<?> parent)) {
            return;
        }
        if (model == null) {
            model = KingCrownWornModel.create();
        }
        ((HumanoidModel) parent).copyPropertiesTo((HumanoidModel) model);
        KingCrownWornModel.showCrown(model);
        LivingEntity entity = slotContext.entity();
        CrownFit.Helm helm = CrownFit.of(entity);
        boolean path = CrownFit.isPathHelm(helm);
        float scale = helm == CrownFit.Helm.NONE ? 1.0F : path ? CrownFit.PATH_SCALE : CrownFit.OTHER_SCALE;
        // over a path helm the crest stands inside an open ring (see CrownFit)
        model.head.getChild("cap").visible = !path;
        model.head.getChild("orb").visible = !path;
        model.head.getChild("point_left").visible = helm != CrownFit.Helm.BALANCE;
        model.head.getChild("point_right").visible = helm != CrownFit.Helm.BALANCE;
        model.head.xScale = scale;
        model.head.yScale = scale;
        model.head.zScale = scale;
        ResourceLocation id = ForgeRegistries.ITEMS.getKey(stack.getItem());
        ResourceLocation texture = ResourceLocation.tryBuild(Usless_mobs.MODID,
                "textures/models/armor/" + (id == null ? "royal_void_crown" : id.getPath()) + "_worn.png");
        VertexConsumer consumer = ItemRenderer.getArmorFoilBuffer(renderTypeBuffer,
                RenderType.armorCutoutNoCull(texture), false, stack.hasFoil());
        model.renderToBuffer(matrixStack, consumer, light, OverlayTexture.NO_OVERLAY, 1.0F, 1.0F, 1.0F, 1.0F);
    }
}
