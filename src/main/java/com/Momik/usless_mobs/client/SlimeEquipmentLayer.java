package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import java.util.EnumMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.SlimeModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.ArmorMaterials;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;

/**
 * Real armour for the blue and the golden slime: solid plates cut for its cube (helmet with crest, shoulder and
 * back plates with a throat guard, belt, four boots), textured per material (tools/slime_armor.py). The layer
 * draws in the space of the slime, so the armour grows, squashes and jumps with it.
 */
public class SlimeEquipmentLayer extends RenderLayer<Slime, SlimeModel<Slime>> {

    private static final int MIN_SLIME_SIZE_FOR_EQUIPMENT = 3;
    private static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

    private final Map<EquipmentSlot, ModelPart> armor = new EnumMap<>(EquipmentSlot.class);

    public SlimeEquipmentLayer(RenderLayerParent<Slime, SlimeModel<Slime>> parent) {
        super(parent);
        ModelPart root = createArmor().bakeRoot();
        for (EquipmentSlot slot : ARMOR) {
            this.armor.put(slot, root.getChild(slot.getName()));
        }
    }

    /** Boxes in slime pixels: the jelly fills x and z -4..4 and y 16..24 (y points down, the face looks along -z). */
    private static LayerDefinition createArmor() {
        MeshDefinition mesh = new MeshDefinition();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild(EquipmentSlot.HEAD.getName(), CubeListBuilder.create()
                .texOffs(0, 0).addBox(-4.5F, 14.0F, -4.5F, 9, 3, 9)
                .texOffs(0, 12).addBox(-5.0F, 16.25F, -5.0F, 10, 1, 10)
                .texOffs(40, 0).addBox(-0.5F, 17.0F, -5.25F, 1, 2, 1)
                .texOffs(40, 3).addBox(-1.0F, 12.25F, -4.0F, 2, 2, 9), PartPose.ZERO);
        CubeListBuilder chest = CubeListBuilder.create()
                .texOffs(24, 23).addBox(-3.0F, 18.0F, 3.75F, 6, 4, 1)
                .texOffs(38, 23).addBox(-3.5F, 20.25F, -4.75F, 7, 2, 1);
        for (int side = -1; side <= 1; side += 2) {
            chest.mirror(side < 0);
            chest.texOffs(0, 23).addBox(side < 0 ? -5.75F : 3.75F, 18.25F, -2.5F, 2, 3, 5);
            chest.texOffs(14, 23).addBox(side < 0 ? -5.0F : 4.0F, 21.0F, -2.0F, 1, 2, 4);
        }
        root.addOrReplaceChild(EquipmentSlot.CHEST.getName(), chest, PartPose.ZERO);
        root.addOrReplaceChild(EquipmentSlot.LEGS.getName(), CubeListBuilder.create()
                .texOffs(0, 31).addBox(-4.5F, 22.25F, -4.5F, 9, 1, 9)
                .texOffs(36, 31).addBox(-1.0F, 21.75F, -5.0F, 2, 2, 1), PartPose.ZERO);
        CubeListBuilder boots = CubeListBuilder.create();
        for (int side = -1; side <= 1; side += 2) {
            for (int end = -1; end <= 1; end += 2) {
                boots.texOffs(0, 42).addBox(side < 0 ? -5.0F : 2.0F, 22.0F, end < 0 ? -5.25F : 2.25F, 3, 2, 3);
            }
        }
        root.addOrReplaceChild(EquipmentSlot.FEET.getName(), boots, PartPose.ZERO);
        return LayerDefinition.create(mesh, 64, 64);
    }

    @Override
    public void render(PoseStack poseStack, MultiBufferSource bufferSource, int packedLight, Slime slime, float limbSwing, float limbSwingAmount, float partialTicks, float ageInTicks, float netHeadYaw, float headPitch) {
        if (!(slime instanceof BlueSlimeEntity) || slime.getSize() < MIN_SLIME_SIZE_FOR_EQUIPMENT || slime.isInvisible()) {
            return;
        }
        for (EquipmentSlot slot : ARMOR) {
            renderArmor(poseStack, bufferSource, packedLight, slime.getItemBySlot(slot), this.armor.get(slot));
        }
        renderHeldWeapon(poseStack, bufferSource, packedLight, Minecraft.getInstance().getItemRenderer(), slime,
                slime.getItemBySlot(EquipmentSlot.MAINHAND));
    }

    private static void renderArmor(PoseStack poseStack, MultiBufferSource bufferSource, int packedLight,
                                    ItemStack stack, ModelPart plates) {
        if (!(stack.getItem() instanceof ArmorItem item)) {
            return;
        }
        plates.render(poseStack, ItemRenderer.getArmorFoilBuffer(bufferSource, RenderType.armorCutoutNoCull(sheet(item.getMaterial())),
                false, stack.hasFoil()), packedLight, OverlayTexture.NO_OVERLAY, 1.0F, 1.0F, 1.0F, 1.0F);
    }

    private static ResourceLocation sheet(ArmorMaterial material) {
        String name = material == ArmorMaterials.LEATHER || material == ArmorMaterials.CHAIN || material == ArmorMaterials.GOLD
                || material == ArmorMaterials.DIAMOND ? ((ArmorMaterials) material).getName() : "iron";
        return ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/entity/slime_armor/" + name + ".png");
    }

    /** The weapon is carried beside the body, its point up and to the front. */
    private static void renderHeldWeapon(PoseStack poseStack, MultiBufferSource bufferSource, int packedLight,
                                         ItemRenderer renderer, Slime slime, ItemStack stack) {
        if (stack.isEmpty()) {
            return;
        }
        poseStack.pushPose();
        poseStack.translate(-6.25F / 16.0F, 22.0F / 16.0F, -4.0F / 16.0F);
        poseStack.mulPose(Axis.XP.rotationDegrees(-150.0F));
        poseStack.mulPose(Axis.YP.rotationDegrees(180.0F));
        poseStack.scale(0.55F, 0.55F, 0.55F);
        renderer.renderStatic(stack, ItemDisplayContext.THIRD_PERSON_RIGHT_HAND, packedLight,
                OverlayTexture.NO_OVERLAY, poseStack, bufferSource, slime.level(), slime.getId());
        poseStack.popPose();
    }
}
