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
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.DyeableLeatherItem;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.ForgeHooksClient;

/**
 * What a slime has swallowed, seen through its jelly. A small slime only fits a weapon: the blade is stuck inside and
 * the grip stands out of the top. A large one has swallowed the whole adventurer: the bones float in the jelly, curled
 * up, in their full armour and with the weapon still in hand, and everything is covered. The pieces are the player's
 * own armour shapes and textures, so every material works. The layer is drawn before the translucent shell and in the
 * space of the slime, so everything grows, squashes and jumps with it; on landing the find sloshes a little.
 */
public class SlimeEquipmentLayer extends RenderLayer<Slime, SlimeModel<Slime>> {

    private static final ResourceLocation BONES = ResourceLocation.tryParse("minecraft:textures/entity/skeleton/skeleton.png");

    private final HumanoidModel<LivingEntity> outerArmor;
    private final HumanoidModel<LivingEntity> innerArmor;
    private final HumanoidModel<LivingEntity> bones;

    public SlimeEquipmentLayer(RenderLayerParent<Slime, SlimeModel<Slime>> parent, EntityModelSet models) {
        super(parent);
        this.outerArmor = new HumanoidModel<>(models.bakeLayer(ModelLayers.PLAYER_OUTER_ARMOR));
        this.innerArmor = new HumanoidModel<>(models.bakeLayer(ModelLayers.PLAYER_INNER_ARMOR));
        this.bones = new HumanoidModel<>(models.bakeLayer(ModelLayers.SKELETON));
    }

    /** True if something swallowed has to be seen: then the slime has no solid core and its shell is clearer. */
    static boolean hasSwallowed(Slime slime) {
        return slime instanceof BlueSlimeEntity && !slime.isInvisible() && (!slime.getMainHandItem().isEmpty() || isLarge(slime) && wearsArmor(slime));
    }

    private static boolean isLarge(Slime slime) {
        return slime.getSize() >= BlueSlimeEntity.FULL_SET_SIZE;
    }

    private static boolean wearsArmor(Slime slime) {
        for (ItemStack stack : slime.getArmorSlots()) {
            if (!stack.isEmpty()) {
                return true;
            }
        }
        return false;
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, float limbSwing, float limbSwingAmount, float partialTicks, float ageInTicks, float netHeadYaw, float headPitch) {
        if (!hasSwallowed(slime)) {
            return;
        }
        float slosh = Mth.clamp(Mth.lerp(partialTicks, slime.oSquish, slime.squish), -0.5F, 0.5F);
        if (isLarge(slime)) {
            swallowedAdventurer(pose, buffers, light, slime, slosh);
        } else {
            swallowedWeapon(pose, buffers, light, slime);
        }
        if (buffers instanceof MultiBufferSource.BufferSource batch) {
            // items and glints are batched until the end of the frame; the shell drawn next would hide them
            batch.endLastBatch();
            batch.endBatch(Sheets.translucentCullBlockSheet());
            batch.endBatch(Sheets.cutoutBlockSheet());
            batch.endBatch(RenderType.armorEntityGlint());
            batch.endBatch(RenderType.glint());
            batch.endBatch(RenderType.entityGlint());
            batch.endBatch(RenderType.entityGlintDirect());
        }
    }

    // Slime pixels: the jelly fills x and z -4..4 and y 16..24 (y points down, the face looks along -z).
    private void swallowedAdventurer(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, float slosh) {
        curlUp(this.bones, slosh);
        pose.pushPose();
        pose.translate(0.0F, (20.4F - slosh) / 16.0F, 0.9F / 16.0F);
        pose.mulPose(Axis.ZP.rotationDegrees(16.0F));
        pose.mulPose(Axis.YP.rotationDegrees(-14.0F));
        pose.mulPose(Axis.XP.rotationDegrees(-10.0F));
        pose.scale(0.26F, 0.26F, 0.26F);
        pose.translate(0.0F, -5.5F / 16.0F, 0.0F);
        this.bones.renderToBuffer(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(BONES)), light, OverlayTexture.NO_OVERLAY, 1.0F, 1.0F, 1.0F, 1.0F);
        for (EquipmentSlot slot : new EquipmentSlot[] {EquipmentSlot.LEGS, EquipmentSlot.FEET, EquipmentSlot.CHEST, EquipmentSlot.HEAD}) {
            armor(pose, buffers, light, slime, slot);
        }
        ItemStack weapon = slime.getMainHandItem();
        if (!weapon.isEmpty()) {
            this.bones.translateToHand(HumanoidArm.RIGHT, pose);
            pose.mulPose(Axis.XP.rotationDegrees(-90.0F));
            pose.mulPose(Axis.YP.rotationDegrees(180.0F));
            pose.translate(1.0F / 16.0F, 2.0F / 16.0F, -10.0F / 16.0F);
            pose.scale(1.2F, 1.2F, 1.2F);
            item(pose, buffers, light, slime, weapon, ItemDisplayContext.THIRD_PERSON_RIGHT_HAND);
        }
        pose.popPose();
    }

    /** Knees drawn up, one arm hanging, the sword arm in front of the chest, the skull sunk to the side. */
    private static void curlUp(HumanoidModel<LivingEntity> model, float slosh) {
        model.setAllVisible(true);
        model.young = false;
        model.head.setRotation(0.15F + slosh * 0.5F, 0.2F, 0.2F);
        model.hat.copyFrom(model.head);
        model.rightArm.setRotation(-0.9F + slosh * 0.4F, 0.0F, 0.25F);
        model.leftArm.setRotation(-0.35F - slosh * 0.4F, 0.0F, -0.35F);
        model.rightLeg.setRotation(-1.25F + slosh * 0.3F, 0.15F, 0.0F);
        model.leftLeg.setRotation(-0.8F - slosh * 0.3F, -0.15F, 0.0F);
    }

    /** The weapon went in point first: the blade ends inside the jelly, only the grip stands out of the top. */
    private static void swallowedWeapon(PoseStack pose, MultiBufferSource buffers, int light, Slime slime) {
        pose.pushPose();
        pose.translate(0.5F / 16.0F, 18.0F / 16.0F, 0.5F / 16.0F);
        pose.mulPose(Axis.YP.rotationDegrees(-30.0F));
        pose.mulPose(Axis.XP.rotationDegrees(180.0F));
        pose.mulPose(Axis.ZP.rotationDegrees(-157.0F)); // the item's own diagonal is 45 degrees: this points it down and askew
        pose.scale(0.55F, 0.55F, 0.55F);
        item(pose, buffers, light, slime, slime.getMainHandItem(), ItemDisplayContext.NONE);
        pose.popPose();
    }

    private static void item(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, ItemStack stack, ItemDisplayContext context) {
        Minecraft.getInstance().getItemRenderer().renderStatic(stack, context, light, OverlayTexture.NO_OVERLAY, pose, buffers, slime.level(), slime.getId());
    }

    private void armor(PoseStack pose, MultiBufferSource buffers, int light, Slime slime, EquipmentSlot slot) {
        ItemStack stack = slime.getItemBySlot(slot);
        if (!(stack.getItem() instanceof ArmorItem armor) || armor.getEquipmentSlot() != slot) {
            return;
        }
        HumanoidModel<LivingEntity> plain = slot == EquipmentSlot.LEGS ? this.innerArmor : this.outerArmor;
        HumanoidModel<?> model = ForgeHooksClient.getArmorModel(slime, stack, slot, plain) instanceof HumanoidModel<?> own ? own : plain;
        model.head.copyFrom(this.bones.head);
        model.hat.copyFrom(this.bones.head);
        model.body.copyFrom(this.bones.body);
        model.rightArm.copyFrom(this.bones.rightArm);
        model.leftArm.copyFrom(this.bones.leftArm);
        model.rightLeg.copyFrom(this.bones.rightLeg);
        model.leftLeg.copyFrom(this.bones.leftLeg);
        ModelPart[] parts = switch (slot) {
            case HEAD -> new ModelPart[] {model.head, model.hat};
            case CHEST -> new ModelPart[] {model.body, model.rightArm, model.leftArm};
            case LEGS -> new ModelPart[] {model.body, model.rightLeg, model.leftLeg};
            default -> new ModelPart[] {model.rightLeg, model.leftLeg};
        };
        model.setAllVisible(true);
        if (armor instanceof DyeableLeatherItem dyed) {
            int color = dyed.getColor(stack);
            draw(pose, buffers, light, slime, stack, slot, null, parts, (color >> 16 & 255) / 255.0F, (color >> 8 & 255) / 255.0F, (color & 255) / 255.0F);
            draw(pose, buffers, light, slime, stack, slot, "overlay", parts, 1.0F, 1.0F, 1.0F);
        } else {
            draw(pose, buffers, light, slime, stack, slot, null, parts, 1.0F, 1.0F, 1.0F);
        }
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
}
