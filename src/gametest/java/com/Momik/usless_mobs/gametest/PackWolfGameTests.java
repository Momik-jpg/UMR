package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingWolfEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.animal.Wolf;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Pack Wolf: health, food, armour, retreat, rescue and fetching. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class PackWolfGameTests {
    private PackWolfGameTests() {
    }

    /** A test player is not in the level's player list, so the wolf is told who his owner is. */
    private static LivingWolfEntity tamed(GameTestHelper helper, ServerPlayer owner, int x, int z) {
        LivingWolfEntity wolf = new LivingWolfEntity(ModEntities.LIVING_WOLF.get(), helper.getLevel()) {
            @Override
            public LivingEntity getOwner() {
                return owner;
            }
        };
        Vec3 at = helper.absoluteVec(new Vec3(x + 0.5D, 1.0D, z + 0.5D));
        wolf.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        wolf.tame(owner);
        helper.getLevel().addFreshEntity(wolf);
        return wolf;
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_pack_wolf")
    public static void tamedHealthSurvivesSaving(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingWolfEntity wolf = tamed(helper, player, 3, 3);
        helper.assertTrue(wolf.getMaxHealth() == 40.0F && wolf.getHealth() == 40.0F, "tamed he has 40 health");
        wolf.setHealth(11.0F);
        wolf.setArmor(new ItemStack(Items.IRON_HORSE_ARMOR));
        CompoundTag tag = wolf.saveWithoutId(new CompoundTag());
        LivingWolfEntity loaded = ModEntities.LIVING_WOLF.get().create(helper.getLevel());
        loaded.load(tag);
        helper.assertTrue(loaded.getMaxHealth() == 40.0F && loaded.getHealth() == 11.0F, "a reload does not heal him: " + loaded.getHealth());
        helper.assertTrue(loaded.getArmorValue() == 5 && loaded.getArmor().is(Items.IRON_HORSE_ARMOR), "he still wears his armour: " + loaded.getArmorValue());
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_pack_wolf")
    public static void foodHealsTwiceAsMuch(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingWolfEntity wolf = tamed(helper, player, 3, 3);
        wolf.setHealth(10.0F);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COOKED_BEEF, 2));
        wolf.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(wolf.getHealth() == 26.0F && player.getMainHandItem().getCount() == 1, "8 nutrition heal 16: " + wolf.getHealth());
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_pack_wolf")
    public static void wearsHorseArmour(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingWolfEntity wolf = tamed(helper, player, 3, 3);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.DIAMOND_HORSE_ARMOR));
        wolf.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(player.getMainHandItem().isEmpty() && wolf.getArmorValue() == 11, "diamond gives 11: " + wolf.getArmorValue());
        helper.assertTrue(wolf.umrShowBone("armor_diamond") && wolf.umrShowBone("helmet_diamond") && !wolf.umrShowBone("armor_iron"), "and only it is seen");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SHEARS));
        wolf.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(wolf.getArmor().isEmpty() && wolf.getArmorValue() == 0, "shears take it off");
        AABB around = wolf.getBoundingBox().inflate(3.0D);
        helper.assertTrue(helper.getLevel().getEntitiesOfClass(ItemEntity.class, around, i -> i.getItem().is(Items.DIAMOND_HORSE_ARMOR)).size() == 1, "and it lies there");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_pack_wolf", timeoutTicks = 60)
    public static void breaksOffBeforeHeDies(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingWolfEntity wolf = tamed(helper, player, 5, 5);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, 5, 1, 2);
        zombie.setNoAi(true);
        helper.assertTrue(wolf.wantsToAttack(zombie, player), "healthy he fights");
        wolf.setHealth(10.0F);
        wolf.setTarget(zombie);
        helper.runAtTickTime(5, () -> {
            helper.assertTrue(wolf.isWeary() && wolf.getTarget() == null && !wolf.wantsToAttack(zombie, player), "badly hurt he does not");
            wolf.setHealth(24.0F);
        });
        helper.runAtTickTime(10, () -> {
            helper.assertTrue(!wolf.isWeary() && wolf.wantsToAttack(zombie, player), "recovered he fights again");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_pack_wolf", timeoutTicks = 60)
    public static void comesBackOutOfLava(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        player.setOnGround(true);
        for (BlockPos pos : BlockPos.betweenClosed(4, 1, 4, 6, 1, 6)) {
            helper.setBlock(pos, pos.getX() == 5 && pos.getZ() == 5 ? Blocks.LAVA : Blocks.STONE);
        }
        LivingWolfEntity wolf = tamed(helper, player, 5, 5);
        helper.runAtTickTime(20, () -> {
            helper.assertTrue(wolf.isAlive() && wolf.distanceTo(player) < 4.0F && !wolf.isInLava(), "he is back with his owner: " + wolf.distanceTo(player));
            helper.setBlock(5, 1, 5, Blocks.AIR);
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_pack_wolf_fetch", timeoutTicks = 260)
    public static void fetchesHisOwnersArrows(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingWolfEntity wolf = tamed(helper, player, 2, 2);
        Arrow arrow = new Arrow(helper.getLevel(), player);
        Vec3 at = helper.absoluteVec(new Vec3(5.5D, 1.6D, 5.5D));
        arrow.moveTo(at.x, at.y, at.z);
        arrow.pickup = AbstractArrow.Pickup.ALLOWED;
        helper.getLevel().addFreshEntity(arrow);
        helper.succeedWhen(() -> helper.assertTrue(!arrow.isAlive() && player.getInventory().countItem(Items.ARROW) == 1, "the arrow is not back yet; wolf at " + wolf.distanceTo(arrow)));
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_pack_wolf")
    public static void pupTakesAfterItsParents(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingWolfEntity one = tamed(helper, player, 3, 3);
        LivingWolfEntity two = tamed(helper, player, 4, 3);
        one.setCoat(2);
        two.setCoat(2);
        Wolf pup = one.getBreedOffspring(helper.getLevel(), two);
        helper.assertTrue(pup instanceof LivingWolfEntity young && young.getCoat() == 2 && young.isTame() && player.getUUID().equals(young.getOwnerUUID()),
                "a tame Pack Wolf with its parents' coat");
        helper.succeed();
    }
}
