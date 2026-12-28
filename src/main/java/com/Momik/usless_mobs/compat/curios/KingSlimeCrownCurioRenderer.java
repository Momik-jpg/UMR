package com.Momik.usless_mobs.compat.curios;

import net.minecraft.world.item.ArmorItem;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.RenderType;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.Momik.usless_mobs.client.CrownLight;
import com.Momik.usless_mobs.client.KingCrownWornModel;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import top.theillusivec4.curios.api.client.ICurioRenderer;
import top.theillusivec4.curios.api.SlotContext;

/**
 * King crowns in the Curios crown slot. The King Slime crown and its netherite form are the same worn model as in the
 * helmet slot; the crowns of the three path kings are still drawn as items.
 */
public class KingSlimeCrownCurioRenderer implements ICurioRenderer {
    private KingCrownWornModel model;

    @Override
    public <T extends LivingEntity, M extends EntityModel<T>> void render(
            ItemStack stack, SlotContext slotContext, PoseStack matrixStack,
            RenderLayerParent<T, M> renderLayerParent, MultiBufferSource renderTypeBuffer,
            int light, float limbSwing, float limbSwingAmount, float partialTicks,
            float ageInTicks, float netHeadYaw, float headPitch) {

        LivingEntity entity = slotContext.entity();
        if (renderLayerParent.getModel() instanceof HumanoidModel<?> parent && stack.getItem() instanceof ArmorItem crown) {
            renderWorn(stack, crown, entity, parent, matrixStack, renderTypeBuffer, light, partialTicks);
            return;
        }
        matrixStack.pushPose();

        // Align with head bone so the crown follows head rotation (look up/down/around).
        if (renderLayerParent.getModel() instanceof HumanoidModel<?> humanoid) {
            humanoid.head.translateAndRotate(matrixStack);
        }

        // Flip back upright (vanilla entity render has Y-axis inverted).
        // The 3D model's display.head transform handles positioning/scale from here.
        matrixStack.mulPose(Axis.ZP.rotationDegrees(180.0F));

        // -0.385 sits directly on the head; over a helmet the ring lies on its upper edge, 2 px higher.
        double yOffset = CrownFit.overHelmet(entity) ? -0.25D : -0.385D;
        matrixStack.translate(0.0D, yOffset, 0.0D);

        Minecraft.getInstance().getItemRenderer().renderStatic(
                stack, ItemDisplayContext.HEAD, light, OverlayTexture.NO_OVERLAY,
                matrixStack, renderTypeBuffer, entity.level(), entity.getId());

        matrixStack.popPose();
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    private void renderWorn(ItemStack stack, ArmorItem crown, LivingEntity entity, HumanoidModel<?> parent,
                            PoseStack matrixStack, MultiBufferSource buffer, int light, float partialTick) {
        String id = ForgeRegistries.ITEMS.getKey(crown).getPath();
        if (model == null) {
            model = KingCrownWornModel.create();
        }
        ((HumanoidModel) parent).copyPropertiesTo((HumanoidModel) model);
        KingCrownWornModel.showCrown(model);
        // every cube is a direct child of the head
        float lift = CrownFit.place(model, entity, model.head.getAllParts().filter(part -> part != model.head).toList());
        VertexConsumer consumer = ItemRenderer.getArmorFoilBuffer(buffer,
                RenderType.armorCutoutNoCull(CrownLight.texture(id)), false, stack.hasFoil());
        model.renderToBuffer(matrixStack, consumer, light, OverlayTexture.NO_OVERLAY, 1.0F, 1.0F, 1.0F, 1.0F);
        CrownLight.onHead(id, model, lift, entity, matrixStack, buffer, partialTick);
    }
}
