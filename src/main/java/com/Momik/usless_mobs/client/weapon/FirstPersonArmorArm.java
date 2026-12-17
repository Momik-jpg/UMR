package com.Momik.usless_mobs.client.weapon;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.client.ArmorGlowRenderType;
import com.Momik.usless_mobs.client.WornArmorGlowLayer;
import com.Momik.usless_mobs.item.ArmorOfBalanceItem;
import com.Momik.usless_mobs.item.TruePathArmorItem;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.Model;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.ForgeHooksClient;
import net.minecraftforge.client.event.RenderArmEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * First person with an empty hand: the arm wears the sleeve of the worn True Path / Balance chestplate (vanilla
 * shows a bare arm), including its glow, which breathes like the worn armour in third person.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class FirstPersonArmorArm {
    private FirstPersonArmorArm() {
    }

    @SubscribeEvent
    public static void onRenderArm(RenderArmEvent event) {
        AbstractClientPlayer player = event.getPlayer();
        ItemStack chest = player.getItemBySlot(EquipmentSlot.CHEST);
        if (!(chest.getItem() instanceof TruePathArmorItem || chest.getItem() instanceof ArmorOfBalanceItem)) return;
        if (!(Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(player) instanceof PlayerRenderer renderer)) return;
        PlayerModel<AbstractClientPlayer> playerModel = renderer.getModel();
        // the same arm pose vanilla's renderHand gives the bare arm
        playerModel.attackTime = 0F;
        playerModel.crouching = false;
        playerModel.swimAmount = 0F;
        playerModel.setupAnim(player, 0F, 0F, 0F, 0F, 0F);
        Model model = ForgeHooksClient.getArmorModel(player, chest, EquipmentSlot.CHEST, playerModel);
        if (!(model instanceof HumanoidModel<?> armor)) return;
        boolean right = event.getArm() == HumanoidArm.RIGHT;
        ModelPart arm = right ? armor.rightArm : armor.leftArm;
        arm.copyFrom(right ? playerModel.rightArm : playerModel.leftArm);
        arm.xRot = 0F;
        String texture = ForgeHooksClient.getArmorTexture(player, chest, "", EquipmentSlot.CHEST, null);
        ResourceLocation tex = texture == null ? null : ResourceLocation.tryParse(texture);
        if (tex == null) return;
        PoseStack ps = event.getPoseStack();
        arm.render(ps, event.getMultiBufferSource().getBuffer(RenderType.armorCutoutNoCull(tex)), event.getPackedLight(),
                OverlayTexture.NO_OVERLAY);
        ResourceLocation glow = WornArmorGlowLayer.glowMask(player, chest, EquipmentSlot.CHEST);
        if (glow != null) {
            float pulse = 0.78F + 0.22F * Mth.sin((player.tickCount + Minecraft.getInstance().getFrameTime() + player.getId() * 13) * 0.07F);
            arm.render(ps, event.getMultiBufferSource().getBuffer(ArmorGlowRenderType.armorGlow(glow)), LightTexture.FULL_BRIGHT,
                    OverlayTexture.NO_OVERLAY, pulse, pulse, pulse, 1F);
        }
    }
}
