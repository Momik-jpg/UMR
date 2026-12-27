package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.item.KingSlimeCrownItem;
import com.Momik.usless_mobs.item.NetheriteCrownItem;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.ForgeHooksClient;
import net.minecraftforge.registries.ForgeRegistries;

/** The light of a king's crown worn in the helmet slot, see {@link CrownLight}. The crown itself is drawn as armour. */
public final class KingCrownLightLayer<T extends LivingEntity, M extends HumanoidModel<T>> extends RenderLayer<T, M> {
    public KingCrownLightLayer(RenderLayerParent<T, M> parent) {
        super(parent);
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffer, int packedLight, T entity, float limbSwing,
                       float limbSwingAmount, float partialTick, float ageInTicks, float netHeadYaw, float headPitch) {
        ItemStack stack = entity.getItemBySlot(EquipmentSlot.HEAD);
        if (entity.isInvisible() || !(stack.getItem() instanceof KingSlimeCrownItem || stack.getItem() instanceof NetheriteCrownItem)) {
            return;
        }
        if (ForgeHooksClient.getArmorModel(entity, stack, EquipmentSlot.HEAD, getParentModel()) instanceof HumanoidModel<?> crown) {
            CrownLight.onHead(ForgeRegistries.ITEMS.getKey(stack.getItem()).getPath(), crown, 0.0F, entity, pose, buffer, partialTick);
        }
    }
}
