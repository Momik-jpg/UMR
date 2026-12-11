package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.entity.LivingLlamaEntity;
import com.Momik.usless_mobs.entity.LivingPandaEntity;
import com.Momik.usless_mobs.entity.LivingStriderEntity;
import com.Momik.usless_mobs.entity.LivingSquidEntity;
import com.Momik.usless_mobs.event.CoreMobReplacement;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Squid;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.projectile.LlamaSpit;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * UMR Core replaces vanilla mobs with ours (Complete adds them), and the Caravan Llama, Living Panda and Lava Strider
 * reworks.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class AnimalReworkGameTests {
    private AnimalReworkGameTests() {
    }

    /** Core: a vanilla squid becomes a Living Squid; Complete keeps it vanilla. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void coreReplacesTheVanillaSquid(GameTestHelper helper) {
        for (int x = 0; x < 5; x++) {
            for (int z = 0; z < 5; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                helper.setBlock(x, 1, z, Blocks.WATER);
                helper.setBlock(x, 2, z, Blocks.WATER);
            }
        }
        helper.assertTrue(CoreMobReplacement.replacementFor(EntityType.SQUID) == ModEntities.LIVING_SQUID.get(), "squid mapping");
        helper.assertTrue(CoreMobReplacement.replacementFor(EntityType.LLAMA) == ModEntities.LIVING_LLAMA.get(), "llama mapping");
        helper.assertTrue(CoreMobReplacement.replacementFor(EntityType.ZOMBIE) == null, "zombie has no replacement");
        Squid squid = EntityType.SQUID.create(helper.getLevel());
        Vec3 at = helper.absoluteVec(new Vec3(2.5, 1.5, 2.5));
        squid.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        helper.getLevel().addFreshEntity(squid);
        helper.runAtTickTime(5, () -> {
            var area = new net.minecraft.world.phys.AABB(helper.absolutePos(net.minecraft.core.BlockPos.ZERO)).inflate(6.0D);
            int living = helper.getLevel().getEntitiesOfClass(LivingSquidEntity.class, area).size();
            int vanilla = helper.getLevel().getEntitiesOfClass(Squid.class, area, s -> s.getType() == EntityType.SQUID).size();
            if (UmrEdition.COMPLETE) {
                helper.assertTrue(living == 0 && vanilla == 1, "Complete keeps the vanilla squid: living " + living + " vanilla " + vanilla);
            } else {
                helper.assertTrue(living == 1 && vanilla == 0, "Core replaces the squid: living " + living + " vanilla " + vanilla);
            }
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty")
    public static void caravanLlamaCarriesFifteenSlotsAndItsSpitSlows(GameTestHelper helper) {
        LivingLlamaEntity llama = ModEntities.LIVING_LLAMA.get().create(helper.getLevel());
        llama.setChest(true);
        helper.assertTrue(llama.getInventoryColumns() == 5, "chest columns " + llama.getInventoryColumns());
        Vec3 at = helper.absoluteVec(new Vec3(1.5, 1, 1.5));
        llama.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        llama.setNoAi(true);
        helper.getLevel().addFreshEntity(llama);
        Zombie zombie = helper.spawnWithNoFreeWill(EntityType.ZOMBIE, 4, 1, 4);
        float before = zombie.getHealth();
        LlamaSpit spit = new LlamaSpit(EntityType.LLAMA_SPIT, helper.getLevel());
        spit.setOwner(llama);
        zombie.hurt(helper.getLevel().damageSources().mobProjectile(spit, llama), 1.0F);
        helper.assertTrue(before - zombie.getHealth() >= 2.9F, "spit damage " + (before - zombie.getHealth()));
        helper.assertTrue(zombie.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "spit slows");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 120)
    public static void livingPandaSneezesAGiftAfterBamboo(GameTestHelper helper) {
        LivingPandaEntity panda = helper.spawn(ModEntities.LIVING_PANDA.get(), 3, 1, 3);
        helper.assertTrue(Math.abs(panda.getMaxHealth() - 30.0F) < 0.01F, "panda health " + panda.getMaxHealth());
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, new ItemStack(Items.BAMBOO, 8));
        panda.mobInteract(player, net.minecraft.world.InteractionHand.MAIN_HAND);
        helper.assertTrue(panda.getPersistentData().hasUUID(LivingPandaEntity.FRIEND_KEY), "the panda remembers its friend");
        helper.runAtTickTime(LivingPandaEntity.GIFT_DELAY_TICKS + 10, () -> {
            boolean gift = !helper.getLevel().getEntitiesOfClass(ItemEntity.class, panda.getBoundingBox().inflate(4.0D)).isEmpty();
            helper.assertTrue(gift, "no gift after bamboo");
            helper.succeed();
        });
    }

    private static LivingPandaEntity panda(GameTestHelper helper, net.minecraft.world.entity.animal.Panda.Gene gene) {
        LivingPandaEntity panda = helper.spawn(ModEntities.LIVING_PANDA.get(), 3, 1, 3);
        panda.setNoAi(true);
        panda.setMainGene(gene);
        panda.setHiddenGene(gene);
        return panda;
    }

    @GameTest(template = "umr_combat_empty")
    public static void livingPandaDropsVanillaLootAndUsesGeneTextures(GameTestHelper helper) {
        LivingPandaEntity panda = panda(helper, net.minecraft.world.entity.animal.Panda.Gene.LAZY);
        helper.assertTrue(panda.getLootTable().equals(EntityType.PANDA.getDefaultLootTable()), "loot " + panda.getLootTable());
        helper.assertTrue("_lazy".equals(panda.umrTextureVariant()), "lazy texture " + panda.umrTextureVariant());
        panda.setMainGene(net.minecraft.world.entity.animal.Panda.Gene.NORMAL);
        panda.setHiddenGene(net.minecraft.world.entity.animal.Panda.Gene.NORMAL);
        helper.assertTrue(panda.umrTextureVariant().isEmpty(), "normal uses the base texture");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void weakPandaSneezesAHealingCloudOnceAtHalfHealth(GameTestHelper helper) {
        LivingPandaEntity panda = panda(helper, net.minecraft.world.entity.animal.Panda.Gene.WEAK);
        ServerPlayer player = TestPlayers.survival(helper);
        player.moveTo(panda.getX() + 2, panda.getY(), panda.getZ());
        panda.personalityTick(player);
        helper.assertTrue(!player.hasEffect(MobEffects.REGENERATION), "no heal at full health");
        player.setHealth(8.0F);
        panda.personalityTick(player);
        helper.assertTrue(player.hasEffect(MobEffects.REGENERATION), "healing sneeze at half health");
        int clouds = helper.getLevel().getEntitiesOfClass(net.minecraft.world.entity.AreaEffectCloud.class, panda.getBoundingBox().inflate(6)).size();
        helper.assertTrue(clouds == 1, "one cloud " + clouds);
        panda.personalityTick(player);
        clouds = helper.getLevel().getEntitiesOfClass(net.minecraft.world.entity.AreaEffectCloud.class, panda.getBoundingBox().inflate(6)).size();
        helper.assertTrue(clouds == 1, "cooldown: still one cloud " + clouds);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void worriedPandaMakesMonstersNearItsFriendGlow(GameTestHelper helper) {
        LivingPandaEntity panda = panda(helper, net.minecraft.world.entity.animal.Panda.Gene.WORRIED);
        ServerPlayer player = TestPlayers.survival(helper);
        player.moveTo(panda.getX() + 1, panda.getY(), panda.getZ());
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, 6, 1, 6);
        zombie.setNoAi(true);
        panda.tickCount = 40;
        panda.personalityTick(player);
        helper.assertTrue(zombie.hasEffect(MobEffects.GLOWING), "the zombie glows");
        helper.assertTrue(!panda.hasEffect(MobEffects.GLOWING), "the panda itself does not");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void lazyPandaGivesRegenerationOnlyToACrouchingFriend(GameTestHelper helper) {
        LivingPandaEntity panda = panda(helper, net.minecraft.world.entity.animal.Panda.Gene.LAZY);
        ServerPlayer player = TestPlayers.survival(helper);
        player.moveTo(panda.getX() + 1.5, panda.getY(), panda.getZ());
        panda.personalityTick(player);
        helper.assertTrue(!player.hasEffect(MobEffects.REGENERATION), "standing friend gets nothing");
        player.setShiftKeyDown(true);
        panda.personalityTick(player);
        helper.assertTrue(player.hasEffect(MobEffects.REGENERATION), "cuddle break");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void playfulAndBrownPandasGiveBetterGifts(GameTestHelper helper) {
        LivingPandaEntity playful = panda(helper, net.minecraft.world.entity.animal.Panda.Gene.PLAYFUL);
        helper.assertTrue(playful.giftCooldown() < LivingPandaEntity.GIFT_COOLDOWN_TICKS, "playful gifts more often");
        LivingPandaEntity brown = panda(helper, net.minecraft.world.entity.animal.Panda.Gene.BROWN);
        helper.assertTrue(brown.giftCooldown() == LivingPandaEntity.GIFT_COOLDOWN_TICKS, "brown keeps the normal cooldown");
        int emeralds = 0;
        for (int i = 0; i < 400; i++) {
            ItemStack gift = brown.rollGift();
            helper.assertTrue(!gift.is(Items.SLIME_BALL) && !gift.is(Items.BAMBOO), "brown table " + gift);
            if (gift.is(Items.EMERALD)) {
                emeralds++;
            }
        }
        helper.assertTrue(emeralds > 20 && emeralds < 110, "brown emeralds ~15 % " + emeralds);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void befriendingRemembersEveryPandaGene(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingPandaEntity panda = panda(helper, net.minecraft.world.entity.animal.Panda.Gene.NORMAL);
        for (net.minecraft.world.entity.animal.Panda.Gene gene : net.minecraft.world.entity.animal.Panda.Gene.values()) {
            panda.setMainGene(gene);
            panda.setHiddenGene(gene);
            panda.befriend(player);
        }
        int genes = player.getPersistentData().getCompound(net.minecraft.world.entity.player.Player.PERSISTED_NBT_TAG)
                .getInt(LivingPandaEntity.PLAYER_GENES_KEY);
        helper.assertTrue(Integer.bitCount(genes) == 7, "genes " + Integer.toBinaryString(genes));
        helper.assertTrue(player.getUUID().equals(panda.getPersistentData().getUUID(LivingPandaEntity.FRIEND_KEY)), "friend");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void lavaStriderRescuesItemsForItsRider(GameTestHelper helper) {
        for (int x = 0; x < 6; x++) {
            for (int z = 0; z < 6; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                helper.setBlock(x, 1, z, Blocks.LAVA);
            }
        }
        LivingStriderEntity strider = helper.spawn(ModEntities.LIVING_STRIDER.get(), 2, 2, 2);
        ServerPlayer rider = TestPlayers.survival(helper);
        Vec3 drop = helper.absoluteVec(new Vec3(4.5, 1.2, 4.5));
        ItemEntity item = new ItemEntity(helper.getLevel(), drop.x, drop.y, drop.z, new ItemStack(Items.DIAMOND, 3));
        helper.getLevel().addFreshEntity(item);
        int rescued = strider.rescueItems(rider);
        helper.assertTrue(rescued == 3, "rescued " + rescued);
        helper.assertTrue(rider.getInventory().countItem(Items.DIAMOND) == 3, "diamonds in the rider's inventory");
        helper.assertTrue(!item.isAlive(), "the item entity is gone");
        helper.succeed();
    }
}
