package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterials;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.TieredItem;
import net.minecraft.world.item.Tiers;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import net.mysith.enchantment.SlipperyCurseEnchantment;
import net.mysith.registry.ModEnchantments;

import java.util.List;

/** What blue and golden slimes carry, and the curse on the weapons they leave behind. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class SlipperyCurseGameTests {

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void blueSlimesCarryChainAndIronGoldenOnesGoldAndDiamond(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        int chain = 0, iron = 0, gold = 0, diamond = 0, enchantedDiamond = 0;
        for (int i = 0; i < 20000; i++) {
            BlueSlimeEntity slime = ModEntities.BLAUER_SCHLEIM.get().create(level);
            slime.setPos(helper.absoluteVec(new Vec3(4.0D, 60.0D, 4.0D)));
            slime.finalizeSpawn(level, level.getCurrentDifficultyAt(helper.absolutePos(BlockPos.ZERO)), MobSpawnType.NATURAL, null, null);
            ItemStack weapon = slime.getMainHandItem();
            if (weapon.isEmpty()) {
                continue;
            }
            Object tier = ((TieredItem) weapon.getItem()).getTier();
            helper.assertTrue(slime.isGolden() ? tier == Tiers.GOLD || tier == Tiers.DIAMOND : tier == Tiers.IRON, "wrong weapon " + weapon + ", golden " + slime.isGolden());
            helper.assertFalse(SlipperyCurseEnchantment.isOn(weapon), "the curse already shows inside the slime");
            if (tier == Tiers.GOLD) gold++;
            if (tier == Tiers.DIAMOND) {
                diamond++;
                enchantedDiamond += weapon.isEnchanted() ? 1 : 0;
            }
            for (ItemStack stack : slime.getArmorSlots()) {
                if (stack.isEmpty()) {
                    continue;
                }
                Object material = ((ArmorItem) stack.getItem()).getMaterial();
                if (slime.isGolden()) {
                    helper.assertTrue(material == (tier == Tiers.GOLD ? ArmorMaterials.GOLD : ArmorMaterials.DIAMOND), "mixed golden set " + stack);
                } else {
                    helper.assertTrue(material == ArmorMaterials.CHAIN || material == ArmorMaterials.IRON, "wrong armour " + stack);
                    if (material == ArmorMaterials.CHAIN) chain++; else iron++;
                }
            }
        }
        helper.assertTrue(chain > 0 && iron > 0 && gold > 0 && enchantedDiamond > 0 && diamond > enchantedDiamond,
                "chain " + chain + ", iron " + iron + ", gold " + gold + ", diamond " + diamond + ", enchanted " + enchantedDiamond);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void someWeaponsFromSlimesAreSlippery(GameTestHelper helper) {
        for (int i = 0; i < 60; i++) {
            BlueSlimeEntity slime = helper.spawn(ModEntities.BLAUER_SCHLEIM.get(), new BlockPos(4, 2, 4));
            slime.setSize(1, true);
            slime.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.IRON_SWORD));
            slime.setDropChance(EquipmentSlot.MAINHAND, 2.0F);
            slime.hurt(helper.getLevel().damageSources().genericKill(), 1000.0F);
        }
        helper.runAfterDelay(5, () -> {
            List<ItemEntity> swords = helper.getEntities(EntityType.ITEM, new BlockPos(4, 2, 4), 8.0D).stream()
                    .filter(item -> item.getItem().is(Items.IRON_SWORD)).toList();
            long slippery = swords.stream().filter(item -> SlipperyCurseEnchantment.isOn(item.getItem())).count();
            helper.assertTrue(swords.size() == 60 && slippery > 5 && slippery < 40, slippery + " of " + swords.size() + " swords are slippery");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void slipperyWeaponSlipsOutOfTheHandInAFight(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        ItemStack sword = slipperySword();
        CompoundTag before = sword.save(new CompoundTag());
        player.getInventory().setItem(player.getInventory().selected, sword);
        Zombie zombie = helper.spawnWithNoFreeWill(EntityType.ZOMBIE, new BlockPos(2, 1, 2));
        int hits = 0;
        while (!player.getMainHandItem().isEmpty() && hits++ < 400) {
            zombie.setHealth(zombie.getMaxHealth());
            zombie.invulnerableTime = 0;
            zombie.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F);
        }
        helper.assertTrue(player.getMainHandItem().isEmpty(), "never slipped in " + hits + " hits");
        List<ItemEntity> dropped = helper.getLevel().getEntitiesOfClass(ItemEntity.class, player.getBoundingBox().inflate(3.0D));
        helper.assertTrue(dropped.size() == 1 && dropped.get(0).getItem().save(new CompoundTag()).equals(before), "the weapon was lost, doubled or changed");

        // an ordinary weapon stays in the hand
        player.getInventory().setItem(player.getInventory().selected, new ItemStack(Items.IRON_SWORD));
        for (int i = 0; i < 200; i++) {
            zombie.setHealth(zombie.getMaxHealth());
            zombie.invulnerableTime = 0;
            zombie.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F);
        }
        helper.assertFalse(player.getMainHandItem().isEmpty(), "a clean sword slipped");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 300)
    public static void bubbleColumnWashesTheCurseOff(GameTestHelper helper) {
        TestPools.fill(helper, 4);
        helper.setBlock(new BlockPos(2, 0, 2), Blocks.SOUL_SAND);
        helper.runAfterDelay(30, () -> {
            helper.assertBlockPresent(Blocks.BUBBLE_COLUMN, new BlockPos(2, 3, 2));
            ItemEntity washed = lay(helper, new Vec3(2.5D, 5.2D, 2.5D));
            ItemEntity wet = lay(helper, new Vec3(6.5D, 5.2D, 6.5D));
            helper.succeedWhen(() -> {
                helper.assertFalse(SlipperyCurseEnchantment.isOn(washed.getItem()), "still slippery after the bubbles");
                helper.assertTrue(washed.isAlive() && EnchantmentHelper.getTagEnchantmentLevel(Enchantments.SHARPNESS, washed.getItem()) == 3, "the other enchantments are gone");
                helper.assertTrue(SlipperyCurseEnchantment.isOn(wet.getItem()), "plain water washed the curse off");
            });
        });
    }

    private static ItemEntity lay(GameTestHelper helper, Vec3 at) {
        Vec3 p = helper.absoluteVec(at);
        ItemEntity item = new ItemEntity(helper.getLevel(), p.x, p.y, p.z, slipperySword(), 0.0D, 0.0D, 0.0D);
        helper.getLevel().addFreshEntity(item);
        return item;
    }

    private static ItemStack slipperySword() {
        ItemStack sword = new ItemStack(Items.IRON_SWORD);
        sword.enchant(Enchantments.SHARPNESS, 3);
        sword.enchant(ModEnchantments.SLIPPERY_CURSE.get(), 1);
        return sword;
    }
}
