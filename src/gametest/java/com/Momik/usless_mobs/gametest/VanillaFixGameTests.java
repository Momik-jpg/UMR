package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.event.HorseTraining;
import com.Momik.usless_mobs.event.SnifferScent;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.EntityTypeTags;
import net.minecraft.util.Unit;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.animal.horse.Horse;
import net.minecraft.world.entity.animal.sniffer.Sniffer;
import net.minecraft.world.entity.monster.ElderGuardian;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Mobs that keep their looks but lose an old fault: horses, the sniffer, the elder guardian. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class VanillaFixGameTests {
    private VanillaFixGameTests() {
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_vanilla_fixes")
    public static void noHorseIsBornHopeless(GameTestHelper helper) {
        Horse horse = EntityType.HORSE.create(helper.getLevel());
        horse.getAttribute(Attributes.MAX_HEALTH).setBaseValue(15.0D);
        horse.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0.1125D);
        horse.getAttribute(Attributes.JUMP_STRENGTH).setBaseValue(0.4D);
        horse.setHealth(15.0F);
        Vec3 at = helper.absoluteVec(new Vec3(3.5D, 1.0D, 3.5D));
        horse.moveTo(at.x, at.y, at.z);
        helper.getLevel().addFreshEntity(horse);
        helper.assertTrue(horse.getMaxHealth() == 20.0F && horse.getHealth() == 20.0F, "20 health: " + horse.getHealth());
        helper.assertTrue(horse.getAttributeBaseValue(Attributes.MOVEMENT_SPEED) == HorseTraining.MIN_SPEED
                && horse.getAttributeBaseValue(Attributes.JUMP_STRENGTH) == HorseTraining.MIN_JUMP, "faster than a sprinter, jumps two blocks");
        helper.assertTrue(HorseTraining.jumpHeight(HorseTraining.MIN_JUMP) > 2.0D, "two blocks: " + HorseTraining.jumpHeight(HorseTraining.MIN_JUMP));
        for (EntityType<?> type : List.of(EntityType.HORSE, EntityType.DONKEY, EntityType.MULE)) {
            helper.assertTrue(!type.is(EntityTypeTags.DISMOUNTS_UNDERWATER), type + " keeps its rider in the water");
        }
        helper.assertTrue(EntityType.PIG.is(EntityTypeTags.DISMOUNTS_UNDERWATER), "the rest of the tag is untouched");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_vanilla_fixes")
    public static void goldenFoodTrainsUpToTheVanillaBest(GameTestHelper helper) {
        Horse horse = helper.spawn(EntityType.HORSE, 3, 1, 3);
        horse.setTamed(true);
        horse.setAge(0);
        ServerPlayer player = TestPlayers.survival(helper);
        horse.getAttribute(Attributes.MAX_HEALTH).setBaseValue(20.0D);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.GOLDEN_CARROT, 40));
        var event = new PlayerInteractEvent.EntityInteract(player, InteractionHand.MAIN_HAND, horse);
        HorseTraining.onFeed(event);
        helper.assertTrue(event.isCanceled() && Math.abs(horse.getMaxHealth() - 20.6D) < 0.001D && horse.isInLove(), "a bit more health, and in love as in vanilla: " + horse.getMaxHealth());
        for (int i = 0; i < 30; i++) {
            HorseTraining.train(horse, HorseTraining.CARROT);
        }
        helper.assertTrue(horse.getAttributeBaseValue(Attributes.MOVEMENT_SPEED) == HorseTraining.MAX_SPEED && horse.getMaxHealth() == 30.0F && !HorseTraining.canImprove(horse), "never beyond vanilla's best");
        var full = new PlayerInteractEvent.EntityInteract(player, InteractionHand.MAIN_HAND, horse);
        HorseTraining.onFeed(full);
        helper.assertTrue(!full.isCanceled() && player.getMainHandItem().getCount() == 39, "a finished horse is left to vanilla");
        helper.succeed();
    }

    /** Real physics: a ridden horse comes up from the bottom of a pool, a riderless one is left to vanilla. */
    @GameTest(template = "umr_combat_empty", batch = "umr_vanilla_fixes", timeoutTicks = 100)
    public static void riddenHorseSwims(GameTestHelper helper) {
        for (int x = 0; x < 7; x++) {
            for (int z = 0; z < 7; z++) {
                boolean wall = x == 0 || z == 0 || x == 6 || z == 6;
                for (int y = 1; y <= 5; y++) {
                    helper.setBlock(x, y, z, wall ? net.minecraft.world.level.block.Blocks.GLASS : y == 5 ? net.minecraft.world.level.block.Blocks.AIR : net.minecraft.world.level.block.Blocks.WATER);
                }
            }
        }
        Horse horse = new Horse(EntityType.HORSE, helper.getLevel()) {
            @Override
            public boolean isControlledByLocalInstance() {
                return true; // the rider's client moves it; here the server stands in for him
            }
        };
        Vec3 at = helper.absoluteVec(new Vec3(3.5D, 1.0D, 3.5D));
        horse.moveTo(at.x, at.y, at.z);
        horse.setTamed(true);
        horse.equipSaddle(null);
        horse.goalSelector.removeAllGoals(goal -> true);
        helper.getLevel().addFreshEntity(horse);
        ServerPlayer player = TestPlayers.survival(helper);
        player.startRiding(horse, true);
        helper.runAtTickTime(80, () -> {
            double height = horse.getY() - at.y;
            helper.assertTrue(player.getVehicle() == horse && height > 2.6D, "swims " + height + " above the ground, rider " + player.getVehicle());
            player.stopRiding();
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_vanilla_fixes")
    public static void snifferFindsMoreThanFlowers(GameTestHelper helper) {
        Sniffer sniffer = helper.spawn(EntityType.SNIFFER, 3, 1, 3);
        LootTable table = helper.getLevel().getServer().getLootData().getLootTable(new ResourceLocation("minecraft", "gameplay/sniffer_digging"));
        LootParams params = new LootParams.Builder(helper.getLevel()).withParameter(LootContextParams.ORIGIN, sniffer.position())
                .withParameter(LootContextParams.THIS_ENTITY, sniffer).create(LootContextParamSets.GIFT);
        Set<Item> found = new HashSet<>();
        for (int i = 0; i < 400; i++) {
            List<ItemStack> find = table.getRandomItems(params);
            helper.assertTrue(find.size() == 1, "one find per hole");
            found.add(find.get(0).getItem());
        }
        helper.assertTrue(found.contains(Items.TORCHFLOWER_SEEDS) && found.contains(Items.PITCHER_POD) && found.size() >= 6, "found only " + found);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.TORCHFLOWER_SEEDS, 3));
        sniffer.getBrain().setMemoryWithExpiry(MemoryModuleType.SNIFF_COOLDOWN, Unit.INSTANCE, 9600L);
        sniffer.setAge(1000);
        var event = new PlayerInteractEvent.EntityInteract(player, InteractionHand.MAIN_HAND, sniffer);
        SnifferScent.onFeed(event);
        helper.assertTrue(event.isCanceled() && !sniffer.getBrain().hasMemoryValue(MemoryModuleType.SNIFF_COOLDOWN) && player.getMainHandItem().getCount() == 2, "fed it digs on");
        helper.succeed();
    }

    /** Runs the elder's own tick, so the mixin is part of the test. */
    @GameTest(template = "umr_combat_empty", batch = "umr_elder_guardian")
    public static void miningFatigueStaysNearTheElder(GameTestHelper helper) {
        ElderGuardian elder = helper.spawn(EntityType.ELDER_GUARDIAN, 3, 2, 3);
        ServerPlayer near = TestPlayers.survival(helper);
        ServerPlayer far = TestPlayers.survival(helper);
        far.moveTo(far.getX() + 30.0D, far.getY(), far.getZ());
        List<ServerPlayer> players = helper.getLevel().players();
        players.add(near);
        players.add(far);
        try {
            elder.tickCount = 1200 * 4 - elder.getId() % 1200;
            elder.tick();
            helper.assertTrue(near.hasEffect(MobEffects.DIG_SLOWDOWN) && near.getEffect(MobEffects.DIG_SLOWDOWN).getDuration() <= 1400, "next to it he is cursed, for a minute");
            helper.assertTrue(!far.hasEffect(MobEffects.DIG_SLOWDOWN), "30 blocks away he is not (vanilla: 50)");
            elder.kill();
            helper.assertTrue(!near.hasEffect(MobEffects.DIG_SLOWDOWN), "with the last elder the curse ends");
        } finally {
            players.remove(near);
            players.remove(far);
        }
        helper.succeed();
    }
}
