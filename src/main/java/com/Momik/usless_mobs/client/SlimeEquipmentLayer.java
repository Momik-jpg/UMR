package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.SlimeModel;
import net.minecraft.client.model.geom.EntityModelSet;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.Sheets;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.DyeableLeatherItem;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.ForgeHooksClient;

/**
 * What is left of a swallowed player: the slime's armour and weapon do not fit it, they are stuck askew in the jelly,
 * half inside and half out. The pieces are the player's own armour shapes and textures, so every material works. The
 * layer has to be drawn before the translucent shell, then the sunken halves shimmer through it, and it draws in the
 * space of the slime, so everything grows, squashes and jumps with it.
 */
public class SlimeEquipmentLayer extends RenderLayer<Slime, SlimeModel<Slime>> {

    private static final int MIN_SLIME_SIZE_FOR_EQUIPMENT = 3;

    private final HumanoidModel<LivingEntity> outerArmor;
    private final HumanoidModel<LivingEntity> innerArmor;

    public SlimeEquipmentLayer(RenderLayerParent<Slime, SlimeModel<Slime>> parent, EntityModelSet models) {
        super(parent);
        this.outerArmor = new HumanoidModel<>(models.bakeLayer(ModelLayers.PLAYER_OUTER_ARMOR));
        this.innerArmor = new HumanoidModel<>(models.bakeLayer(ModelLayers.PLAYER_INNER_ARMOR));
        for (HumanoidModel<LivingEntity> model : new HumanoidModel[] {this.outerArmor, this.innerArmor}) {
            // limp sleeves and legs, nobody is inside any more
            model.rightArm.zRot = 0.5F;
            model.rightArm.xRot = 0.15F; // never flush with the chest, or the two faces flicker
            model.leftArm.zRot = -0.25F;
            model.leftArm.xRot = -0.5F;
        }
        this.innerArmor.rightLeg.xRot = -0.45F;
        this.innerArmor.leftLeg.zRot = -0.2F;
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, float limbSwing, float limbSwingAmount, float partialTicks, float ageInTicks, float netHeadYaw, float headPitch) {
        if (!(slime instanceof BlueSlimeEntity) || slime.getSize() < MIN_SLIME_SIZE_FOR_EQUIPMENT || slime.isInvisible()) {
            return;
        }
        // Slime pixels: the jelly fills x and z -4..4 and y 16..24 (y points down, the face looks along -z).
        HumanoidModel<?> helmet = model(slime, EquipmentSlot.HEAD, this.outerArmor);
        stuck(pose, buffers, light, slime, EquipmentSlot.HEAD, -1.5F, 15.25F, 1.0F, -14.0F, 28.0F, -24.0F, 0.5F, 0.0F, -4.0F, helmet.head, helmet.hat);
        HumanoidModel<?> chest = model(slime, EquipmentSlot.CHEST, this.outerArmor);
        stuck(pose, buffers, light, slime, EquipmentSlot.CHEST, 4.5F, 19.75F, 0.5F, 0.0F, 35.0F, 66.0F, 0.5F, 0.0F, 5.0F, chest.body, chest.rightArm, chest.leftArm);
        HumanoidModel<?> legs = model(slime, EquipmentSlot.LEGS, this.innerArmor);
        stuck(pose, buffers, light, slime, EquipmentSlot.LEGS, -4.5F, 20.0F, 1.0F, 0.0F, -40.0F, 72.0F, 0.5F, 0.0F, 18.0F, legs.body, legs.rightLeg, legs.leftLeg);
        HumanoidModel<?> boots = model(slime, EquipmentSlot.FEET, this.outerArmor);
        stuck(pose, buffers, light, slime, EquipmentSlot.FEET, -3.0F, 22.5F, -4.0F, -75.0F, 25.0F, 15.0F, 0.42F, 1.9F, 21.0F, boots.leftLeg);
        stuck(pose, buffers, light, slime, EquipmentSlot.FEET, 0.5F, 18.75F, 4.5F, 65.0F, 15.0F, -20.0F, 0.5F, -1.9F, 21.0F, boots.rightLeg);
        stuckWeapon(pose, buffers, light, slime);
    }

    private static HumanoidModel<?> model(Slime slime, EquipmentSlot slot, HumanoidModel<LivingEntity> fallback) {
        return ForgeHooksClient.getArmorModel(slime, slime.getItemBySlot(slot), slot, fallback) instanceof HumanoidModel<?> own ? own : fallback;
    }

    /** Draws parts of a player's armour with their centre (0, middle, 0) at x, y, z of the slime, turned and scaled. */
    private static void stuck(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, EquipmentSlot slot,
                              float x, float y, float z, float xRot, float yRot, float zRot, float scale,
                              float centreX, float centreY, ModelPart... parts) {
        ItemStack stack = slime.getItemBySlot(slot);
        if (!(stack.getItem() instanceof ArmorItem armor) || armor.getEquipmentSlot() != slot) {
            return;
        }
        pose.pushPose();
        pose.translate(x / 16.0F, y / 16.0F, z / 16.0F);
        pose.mulPose(Axis.ZP.rotationDegrees(zRot));
        pose.mulPose(Axis.YP.rotationDegrees(yRot));
        pose.mulPose(Axis.XP.rotationDegrees(xRot));
        pose.scale(scale, scale, scale);
        pose.translate(-centreX / 16.0F, -centreY / 16.0F, 0.0F);
        if (armor instanceof DyeableLeatherItem dyed) {
            int color = dyed.getColor(stack);
            draw(pose, buffers, light, slime, stack, slot, null, parts, (color >> 16 & 255) / 255.0F, (color >> 8 & 255) / 255.0F, (color & 255) / 255.0F);
            draw(pose, buffers, light, slime, stack, slot, "overlay", parts, 1.0F, 1.0F, 1.0F);
        } else {
            draw(pose, buffers, light, slime, stack, slot, null, parts, 1.0F, 1.0F, 1.0F);
        }
        pose.popPose();
    }

    private static void draw(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, ItemStack stack, EquipmentSlot slot,
                             String type, ModelPart[] parts, float red, float green, float blue) {
        RenderType sheet = RenderType.armorCutoutNoCull(texture(slime, stack, slot, type));
        for (ModelPart part : parts) {
            part.render(pose, ItemRenderer.getArmorFoilBuffer(buffers, sheet, false, stack.hasFoil()), light, OverlayTexture.NO_OVERLAY, red, green, blue, 1.0F);
        }
    }

    private static ResourceLocation texture(Slime slime, ItemStack stack, EquipmentSlot slot, String type) {
        ResourceLocation material = ResourceLocation.tryParse(((ArmorItem) stack.getItem()).getMaterial().getName());
        String path = material.getNamespace() + ":textures/models/armor/" + material.getPath()
                + (slot == EquipmentSlot.LEGS ? "_layer_2" : "_layer_1") + (type == null ? "" : "_" + type) + ".png";
        return ResourceLocation.tryParse(ForgeHooksClient.getArmorTexture(slime, stack, path, slot, type));
    }

    /** The weapon went in from above: grip and guard stand out of the top, the point comes out of the other side. */
    private static void stuckWeapon(PoseStack pose, MultiBufferSource buffers, int light, Slime slime) {
        ItemStack stack = slime.getMainHandItem();
        if (stack.isEmpty()) {
            return;
        }
        pose.pushPose();
        pose.translate(3.0F / 16.0F, 14.5F / 16.0F, -1.0F / 16.0F);
        pose.mulPose(Axis.ZP.rotationDegrees(50.0F));
        pose.mulPose(Axis.XP.rotationDegrees(-8.0F));
        pose.mulPose(Axis.YP.rotationDegrees(90.0F));
        pose.scale(0.72F, 0.72F, 0.72F);
        Minecraft.getInstance().getItemRenderer().renderStatic(stack, ItemDisplayContext.THIRD_PERSON_RIGHT_HAND, light,
                OverlayTexture.NO_OVERLAY, pose, buffers, slime.level(), slime.getId());
        pose.popPose();
        if (buffers instanceof MultiBufferSource.BufferSource batch) {
            // items are batched until the end of the frame; the shell drawn next would hide the sunken blade
            batch.endBatch(Sheets.translucentCullBlockSheet());
            batch.endBatch(Sheets.cutoutBlockSheet());
        }
    }
}
