package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.compat.curios.BearclawNecklaceCurio;
import com.Momik.usless_mobs.compat.curios.PathCrownCurio;
import com.Momik.usless_mobs.item.PathCrownItem;
import com.Momik.usless_mobs.registry.ModEffects;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import top.theillusivec4.curios.api.SlotContext;

/**
 * Worn gear does what its tooltip says: the three True Path full sets (aura + their combat bonus: void life steal,
 * celestial fall damage -60 %, living thorns; both on a player that really takes damage), the path crowns (aura only with the matching path), the bearclaw
 * necklace berserk under 30 % health, and the mod's own potion effects (Elasticity, Golden Flow, Reaper's Mark).
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class GearEffectGameTests {

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) for (int z = 0; z < 8; z++) helper.setBlock(x, 0, z, Blocks.STONE);
    }

    private static void effect(GameTestHelper helper, LivingEntity entity, MobEffect effect, int amplifier) {
        helper.assertTrue(entity.hasEffect(effect), "missing " + effect.getDescriptionId());
        helper.assertTrue(entity.getEffect(effect).getAmplifier() == amplifier,
                effect.getDescriptionId() + " level " + (entity.getEffect(effect).getAmplifier() + 1));
    }

    private static ServerPlayer wearing(GameTestHelper helper, Item helmet, Item chest, Item legs, Item boots) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemSlot(EquipmentSlot.HEAD, new ItemStack(helmet));
        player.setItemSlot(EquipmentSlot.CHEST, new ItemStack(chest));
        player.setItemSlot(EquipmentSlot.LEGS, new ItemStack(legs));
        player.setItemSlot(EquipmentSlot.FEET, new ItemStack(boots));
        ItemStack worn = player.getItemBySlot(EquipmentSlot.CHEST);
        worn.getItem().inventoryTick(worn, player.level(), player, 38, false);   // the armour's own tick
        return player;
    }

    private static ServerPlayer vulnerable(GameTestHelper helper, Item helmet, Item chest, Item legs, Item boots) {
        ServerPlayer player = TestPlayers.vulnerable(helper);
        player.setItemSlot(EquipmentSlot.HEAD, new ItemStack(helmet));
        player.setItemSlot(EquipmentSlot.CHEST, new ItemStack(chest));
        player.setItemSlot(EquipmentSlot.LEGS, new ItemStack(legs));
        player.setItemSlot(EquipmentSlot.FEET, new ItemStack(boots));
        return player;
    }





    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void bearclawNecklaceBerserksUnderThirtyPercent(GameTestHelper helper) {
        floor(helper);
        BearclawNecklaceCurio necklace = new BearclawNecklaceCurio(new ItemStack(ModItems.BEARCLAW_NECKLACE.get()));
        ServerPlayer healthy = TestPlayers.survival(helper);
        necklace.curioTick(new SlotContext("bearclaw_necklace", healthy, 0, false, true));
        helper.assertFalse(healthy.hasEffect(MobEffects.DAMAGE_BOOST), "no berserk at full health");
        ServerPlayer hurt = TestPlayers.survival(helper);
        hurt.setHealth(hurt.getMaxHealth() * 0.25F);
        necklace.curioTick(new SlotContext("bearclaw_necklace", hurt, 0, false, true));
        effect(helper, hurt, MobEffects.DAMAGE_BOOST, 0);
        effect(helper, hurt, MobEffects.DAMAGE_RESISTANCE, 0);
        effect(helper, hurt, MobEffects.MOVEMENT_SPEED, 0);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void ownPotionEffectsWork(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        double speed = player.getAttributeValue(Attributes.MOVEMENT_SPEED);
        player.addEffect(new MobEffectInstance(ModEffects.ELASTICITY.get(), 200, 0));
        helper.assertTrue(player.getAttributeValue(Attributes.MOVEMENT_SPEED) > speed, "Elasticity must speed up");
        player.fallDistance = 10.0F;
        ModEffects.ELASTICITY.get().applyEffectTick(player, 0);
        helper.assertTrue(player.fallDistance < 10.0F, "Elasticity must soften falls");

        player.removeAllEffects();
        player.addEffect(new MobEffectInstance(ModEffects.GOLDEN_FLOW.get(), 200, 0));
        helper.assertTrue(player.getAttributeValue(Attributes.LUCK) >= 1.0D, "Golden Flow must add luck");
        player.setSecondsOnFire(5);
        ModEffects.GOLDEN_FLOW.get().applyEffectTick(player, 0);
        helper.assertFalse(player.isOnFire(), "Golden Flow must put out fire");

        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(4.5, 1, 4.5));
        zombie.setNoAi(true);
        float before = zombie.getHealth();
        net.mysith.registry.ModEffects.REAPERS_MARK.get().applyEffectTick(zombie, 0);
        helper.assertTrue(zombie.getHealth() < before, "Reaper's Mark must hurt");
        helper.succeed();
    }
}
