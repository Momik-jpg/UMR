package com.Momik.usless_mobs.client.weapon;

import com.Momik.usless_mobs.item.weapon.UmrWeapon;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.BlockEntityWithoutLevelRenderer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;

import java.util.function.Supplier;

/** Client extensions of a UMR weapon: first-person animation and third-person arm pose (optionally a custom renderer). */
public final class WeaponClientExtensions implements IClientItemExtensions {
    private final UmrWeapon weapon;
    private final Supplier<BlockEntityWithoutLevelRenderer> rendererFactory;
    private BlockEntityWithoutLevelRenderer renderer;

    private WeaponClientExtensions(UmrWeapon weapon, Supplier<BlockEntityWithoutLevelRenderer> rendererFactory) {
        this.weapon = weapon;
        this.rendererFactory = rendererFactory;
    }

    public static IClientItemExtensions of(UmrWeapon weapon) {
        return new WeaponClientExtensions(weapon, null);
    }

    /** For weapons drawn by their own renderer (the GeckoLib scythes). */
    public static IClientItemExtensions of(UmrWeapon weapon, Supplier<BlockEntityWithoutLevelRenderer> rendererFactory) {
        return new WeaponClientExtensions(weapon, rendererFactory);
    }

    @Override
    public HumanoidModel.ArmPose getArmPose(LivingEntity entity, InteractionHand hand, ItemStack stack) {
        // the off hand keeps vanilla's item pose: the cut and the two-handed grip belong to the main hand
        if (hand != InteractionHand.MAIN_HAND) return null;
        return WeaponArmPoses.get(weapon.weaponKind());
    }

    @Override
    public boolean applyForgeHandTransform(PoseStack poseStack, LocalPlayer player, HumanoidArm arm, ItemStack stack,
                                           float partialTick, float equipProcess, float swingProcess) {
        if (player.getMainHandItem() != stack) return false;   // off-hand copy: vanilla
        return WeaponHandAnimations.apply(weapon.weaponKind(), poseStack, player, arm, stack, partialTick,
                equipProcess, swingProcess);
    }

    @Override
    public BlockEntityWithoutLevelRenderer getCustomRenderer() {
        if (rendererFactory == null) return IClientItemExtensions.super.getCustomRenderer();
        if (renderer == null) renderer = rendererFactory.get();
        return renderer;
    }
}
