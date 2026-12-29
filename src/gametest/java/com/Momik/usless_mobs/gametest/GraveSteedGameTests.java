package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.GraveSteedEntity;
import com.Momik.usless_mobs.event.GraveSteedEvents;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Grave Steed: its zombie rider, breaking it in, food and the night. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class GraveSteedGameTests {
    private GraveSteedGameTests() {
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_grave_steed", timeoutTicks = 100)
    public static void zombieRidesItAndStaysOn(GameTestHelper helper) {
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, 3, 1, 3);
        zombie.setBaby(false);
        zombie.setItemSlot(net.minecraft.world.entity.EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET));
        GraveSteedEntity steed = GraveSteedEvents.mount(helper.getLevel(), zombie);
        helper.assertTrue(steed != null && zombie.getVehicle() == steed && !steed.isTamed(), "the zombie sits on a wild steed");
        ServerPlayer player = TestPlayers.survival(helper);
        helper.assertTrue(steed.removeWhenFarAway(200.0D), "wild it may vanish");
        helper.runAtTickTime(80, () -> {
            helper.assertTrue(zombie.getVehicle() == steed, "it does not buck him off");
            zombie.discard();
            steed.mobInteract(player, InteractionHand.MAIN_HAND);
            helper.assertTrue(player.getVehicle() == steed, "without him a player can get on");
            player.stopRiding();
            steed.tameWithName(player);
            helper.assertTrue(steed.isTamed() && !steed.removeWhenFarAway(200.0D), "tamed it stays");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_grave_steed")
    public static void rottenFleshHealsItAndSparesTheRider(GameTestHelper helper) {
        GraveSteedEntity steed = helper.spawn(ModEntities.GRAVE_STEED.get(), 3, 1, 3);
        ServerPlayer player = TestPlayers.survival(helper);
        steed.setHealth(10.0F);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.ROTTEN_FLESH, 2));
        steed.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(steed.getHealth() == 14.0F && steed.getTemper() == GraveSteedEntity.FLESH_TEMPER && player.getMainHandItem().getCount() == 1, "healed and calmer");
        player.addEffect(new MobEffectInstance(MobEffects.HUNGER, 100));
        helper.assertTrue(player.hasEffect(MobEffects.HUNGER), "on foot it still turns his stomach");
        player.removeAllEffects();
        player.startRiding(steed, true);
        player.addEffect(new MobEffectInstance(MobEffects.HUNGER, 100));
        helper.assertTrue(!player.hasEffect(MobEffects.HUNGER), "in the saddle it does not");
        player.stopRiding();
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_grave_steed")
    public static void fasterAtNight(GameTestHelper helper) {
        GraveSteedEntity steed = helper.spawn(ModEntities.GRAVE_STEED.get(), 3, 1, 3);
        steed.setNightSpeed(false);
        double day = steed.getAttributeValue(Attributes.MOVEMENT_SPEED);
        steed.setNightSpeed(true);
        steed.setNightSpeed(true);
        helper.assertTrue(Math.abs(steed.getAttributeValue(Attributes.MOVEMENT_SPEED) / day - 1.0D - GraveSteedEntity.NIGHT_SPEED) < 0.001D, "a quarter faster, once");
        helper.succeed();
    }
}
