package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.MirrorDecoyEntity;
import com.Momik.usless_mobs.entity.MirrorMageEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.Arrays;
import java.util.List;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.raid.Raid;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Mirror Mage of UMR Complete: images one can walk around, the swap, harmless arrows, and the mirror shard. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class MirrorMageGameTests {
    private MirrorMageGameTests() {
    }

    private static MirrorMageEntity mage(GameTestHelper helper) {
        MirrorMageEntity mage = helper.spawn(ModEntities.MIRROR_MAGE.get(), new Vec3(4.5D, 1.0D, 4.5D));
        mage.setNoAi(true);
        return mage;
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage")
    public static void imagesStandAroundAndBurst(GameTestHelper helper) {
        MirrorMageEntity mage = mage(helper);
        int made = mage.castImages(helper.getLevel());
        List<MirrorMageEntity> images = mage.images();
        helper.assertTrue(made >= 3 && images.size() == made, made + " made, " + images.size() + " found");
        MirrorMageEntity image = images.get(0);
        helper.assertTrue(image.isImage() && !image.shouldBeSaved() && !image.umrCastsShadow() && mage.umrCastsShadow(), "only the real one has a shadow");
        image.hurt(helper.getLevel().damageSources().generic(), 1.0F);
        helper.assertTrue(image.isRemoved() && mage.images().size() == made - 1, "the first blow bursts it");
        helper.assertTrue(helper.getLevel().getEntitiesOfClass(ItemEntity.class, mage.getBoundingBox().inflate(8.0D)).isEmpty(), "it drops nothing");
        mage.images().forEach(MirrorMageEntity::burst);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage")
    public static void struckMageSwapsAndDeathEndsTheImages(GameTestHelper helper) {
        MirrorMageEntity mage = mage(helper);
        mage.castImages(helper.getLevel());
        Vec3 before = mage.position();
        helper.assertTrue(mage.hurt(helper.getLevel().damageSources().generic(), 4.0F) && mage.isAlive(), "the real one is hurt");
        helper.assertTrue(mage.position().distanceTo(before) > 1.0D, "he changes places");
        helper.assertTrue(mage.images().stream().anyMatch(image -> image.position().distanceTo(before) < 0.1D), "an image stands where he was");
        List<MirrorMageEntity> images = mage.images();
        mage.invulnerableTime = 0;
        mage.hurt(helper.getLevel().damageSources().generic(), 100.0F);
        helper.assertTrue(!mage.isAlive() && images.stream().allMatch(MirrorMageEntity::isRemoved), "his death ends them");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage", timeoutTicks = 100)
    public static void arrowsOfImagesAreSmoke(GameTestHelper helper) {
        MirrorMageEntity mage = mage(helper);
        mage.castImages(helper.getLevel());
        Villager villager = helper.spawn(EntityType.VILLAGER, new Vec3(1.5D, 1.0D, 1.5D));
        villager.setNoAi(true);
        mage.images().forEach(image -> {
            image.setNoAi(true);
            image.performRangedAttack(villager, 1.0F);
        });
        helper.runAtTickTime(40, () -> {
            helper.assertTrue(villager.getHealth() == villager.getMaxHealth(), "health " + villager.getHealth());
            helper.assertEntityNotPresent(EntityType.ARROW);
            mage.images().forEach(MirrorMageEntity::burst);
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage", timeoutTicks = 260)
    public static void shardLeavesAnImageThatDrawsMonsters(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        player.moveTo(helper.absoluteVec(new Vec3(3.5D, 1.0D, 3.5D)));
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(6.5D, 1.0D, 6.5D));
        zombie.setNoAi(true);
        zombie.setTarget(player);
        ItemStack shard = new ItemStack(ModItems.MIRROR_SHARD.get());
        player.setItemInHand(InteractionHand.MAIN_HAND, shard);
        player.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.IRON_CHESTPLATE));
        shard.use(helper.getLevel(), player, InteractionHand.MAIN_HAND);
        helper.assertTrue(zombie.getTarget() instanceof MirrorDecoyEntity, "the zombie takes the image");
        MirrorDecoyEntity decoy = (MirrorDecoyEntity) zombie.getTarget();
        helper.assertTrue(player.getUUID().equals(decoy.getOwnerId()) && decoy.getItemBySlot(EquipmentSlot.CHEST).is(Items.IRON_CHESTPLATE), "it wears his gear");
        helper.assertTrue(shard.getDamageValue() == 1 && player.getCooldowns().isOnCooldown(shard.getItem()), "worn by one use, cooling down");
        helper.runAtTickTime(MirrorDecoyEntity.LIFE + 10, () -> {
            helper.assertTrue(decoy.isRemoved(), "gone after ten seconds");
            helper.assertTrue(helper.getLevel().getEntitiesOfClass(ItemEntity.class, zombie.getBoundingBox().inflate(8.0D)).isEmpty(), "and it left no gear behind");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage")
    public static void joinsRaids(GameTestHelper helper) {
        helper.assertTrue(Arrays.stream(Raid.RaiderType.values()).anyMatch(type -> type.name().equals("USLESS_MOBS_MIRROR_MAGE")), "no raider type");
        helper.succeed();
    }
}
