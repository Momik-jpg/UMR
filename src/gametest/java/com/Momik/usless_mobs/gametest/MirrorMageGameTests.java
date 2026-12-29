package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.entity.MirrorDecoyEntity;
import com.Momik.usless_mobs.entity.MirrorMageEntity;
import com.Momik.usless_mobs.event.CaravanTraderReplacement;
import com.Momik.usless_mobs.event.CoreMobReplacement;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.Arrays;
import java.util.List;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.entity.animal.horse.TraderLlama;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.WanderingTrader;
import net.minecraft.world.entity.raid.Raid;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Mirror Mage: his disguise as a trader, images one can walk around, the swap, harmless arrows, and the mirror shard. */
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
        boolean raids = Arrays.stream(Raid.RaiderType.values()).anyMatch(type -> type.name().equals("USLESS_MOBS_MIRROR_MAGE"));
        helper.assertTrue(raids == UmrEdition.COMPLETE, "raider only in Complete, was " + raids);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage")
    public static void falseTraderComesWithoutLlamasAndShadow(GameTestHelper helper) {
        WanderingTrader old = helper.spawn(EntityType.WANDERING_TRADER, 2, 1, 2);
        TraderLlama llama = helper.spawn(EntityType.TRADER_LLAMA, 4, 1, 2);
        llama.setLeashedTo(old, true);
        MirrorMageEntity mage = CaravanTraderReplacement.replaceWithFalse(helper.getLevel(), old);
        helper.assertTrue(mage != null && old.isRemoved() && llama.isRemoved(), "he comes alone");
        helper.assertTrue(mage.isDisguised() && !mage.umrCastsShadow() && mage.getMainHandItem().isEmpty(), "no shadow, no bow");
        helper.assertTrue(mage.getName().equals(ModEntities.CARAVAN_TRADER.get().getDescription()), "the trader's name");
        CompoundTag saved = mage.saveWithoutId(new CompoundTag());
        MirrorMageEntity loaded = ModEntities.MIRROR_MAGE.get().create(helper.getLevel());
        loaded.load(saved);
        helper.assertTrue(loaded.isDisguised() && loaded.requiresCustomPersistence(), "still disguised after loading");
        mage.discard();
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage")
    public static void wouldBeCustomerFacesFiveOfHim(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        player.moveTo(helper.absoluteVec(new Vec3(4.5D, 1.0D, 2.5D)));
        MirrorMageEntity mage = mage(helper);
        mage.disguise();
        player.interactOn(mage, InteractionHand.MAIN_HAND);
        helper.assertTrue(!mage.isDisguised() && mage.getTarget() == player && mage.getMainHandItem().is(Items.BOW), "he drops the disguise and fights");
        helper.assertTrue(mage.images().size() >= 3, "images " + mage.images().size());
        mage.images().forEach(MirrorMageEntity::burst);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage")
    public static void firstStrikeCatchesHimOffGuard(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        MirrorMageEntity mage = mage(helper);
        mage.disguise();
        float before = mage.getHealth();
        mage.hurt(helper.getLevel().damageSources().playerAttack(player), 5.0F);
        helper.assertTrue(!mage.isDisguised() && mage.images().isEmpty(), "caught, no images yet");
        helper.assertTrue(Math.abs(before - mage.getHealth() - 5.0F * MirrorMageEntity.CAUGHT_DAMAGE) < 0.01F, "damage " + (before - mage.getHealth()));
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_mirror_mage", timeoutTicks = 160)
    public static void animalsKeepAwayFromTheFalseTrader(GameTestHelper helper) {
        MirrorMageEntity mage = helper.spawn(ModEntities.MIRROR_MAGE.get(), new Vec3(2.5D, 1.0D, 2.5D));
        mage.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0.0D);
        mage.disguise();
        Cow cow = EntityType.COW.create(helper.getLevel());
        cow.addTag(CoreMobReplacement.NO_REPLACE_TAG);
        cow.moveTo(helper.absoluteVec(new Vec3(4.0D, 1.0D, 4.0D)));
        helper.getLevel().addFreshEntity(cow);
        helper.succeedWhen(() -> {
            helper.assertTrue(cow.distanceTo(mage) > 3.5F, "distance " + cow.distanceTo(mage));
            helper.assertTrue(mage.isDisguised() && mage.getTarget() == null, "he goes on pretending");
        });
    }
}
