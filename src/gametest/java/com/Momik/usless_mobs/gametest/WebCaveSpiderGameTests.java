package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.WebCaveSpiderEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.world.TemporaryWebs;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Web Cave Spider rework (Core replaces the vanilla cave spider with it): balance, the web, drops and their use. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class WebCaveSpiderGameTests {
    private WebCaveSpiderGameTests() {
    }

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
    }

    private static WebCaveSpiderEntity spider(GameTestHelper helper, double x, double z) {
        WebCaveSpiderEntity spider = helper.spawn(ModEntities.WEB_CAVE_SPIDER.get(), new Vec3(x, 1, z));
        spider.setNoAi(true);
        return spider;
    }

    private static Zombie dummy(GameTestHelper helper, double x, double z) {
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(x, 1, z));
        zombie.setNoAi(true);
        zombie.getAttribute(Attributes.MAX_HEALTH).setBaseValue(100);
        zombie.setHealth(100);
        return zombie;
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void webSpiderIsOnlyALittleTougherThanACaveSpider(GameTestHelper helper) {
        WebCaveSpiderEntity spider = spider(helper, 3.5, 3.5);
        helper.assertTrue(spider.getAttributeValue(Attributes.MAX_HEALTH) == 18.0D, "18 HP, got " + spider.getAttributeValue(Attributes.MAX_HEALTH));
        helper.assertTrue(spider.getAttributeValue(Attributes.ATTACK_DAMAGE) == 3.0D, "3 damage, got " + spider.getAttributeValue(Attributes.ATTACK_DAMAGE));
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 160)
    public static void theWebIsARealCobwebThatDissolves(GameTestHelper helper) {
        floor(helper);
        WebCaveSpiderEntity spider = spider(helper, 1.5, 1.5);
        Zombie target = dummy(helper, 6.5, 6.5);
        BlockPos feet = helper.absolutePos(new BlockPos(6, 1, 6));
        helper.runAtTickTime(2, () -> {
            spider.spinWebAt(target);
            helper.assertBlockPresent(Blocks.COBWEB, new BlockPos(6, 1, 6));
            helper.assertTrue(TemporaryWebs.isTracked(helper.getLevel(), feet), "the web is tracked for dissolving");
            helper.assertTrue(!target.hasEffect(MobEffects.DIG_SLOWDOWN) && !target.hasEffect(MobEffects.WEAKNESS),
                    "no mining fatigue or weakness: the target must be able to cut itself free");
        });
        helper.runAtTickTime(120, () -> {
            helper.assertBlockNotPresent(Blocks.COBWEB, new BlockPos(6, 1, 6));
            helper.assertTrue(!TemporaryWebs.isTracked(helper.getLevel(), feet), "no stale entry left");
            helper.succeed();
        });
    }

    /** With its own AI the spider webs its prey and then closes in to bite. */
    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void theSpiderReachesAndBitesItsPrey(GameTestHelper helper) {
        floor(helper);
        WebCaveSpiderEntity spider = helper.spawn(ModEntities.WEB_CAVE_SPIDER.get(), new Vec3(1.5, 1, 1.5));
        Zombie target = dummy(helper, 6.5, 6.5);
        helper.onEachTick(() -> {
            if (spider.getTarget() != target) {
                spider.setTarget(target);
            }
        });
        helper.succeedWhen(() -> helper.assertTrue(target.getHealth() < target.getMaxHealth(),
                "not bitten yet, distance " + spider.distanceTo(target) + ", aggressive " + spider.isAggressive()));
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void aWebNeverReplacesABlock(GameTestHelper helper) {
        floor(helper);
        WebCaveSpiderEntity spider = spider(helper, 1.5, 1.5);
        Zombie target = dummy(helper, 6.5, 6.5);
        helper.setBlock(6, 1, 6, Blocks.WATER);
        helper.runAtTickTime(2, () -> {
            spider.spinWebAt(target);
            helper.assertBlockPresent(Blocks.WATER, new BlockPos(6, 1, 6));
            MobEffectInstance slow = target.getEffect(MobEffects.MOVEMENT_SLOWDOWN);
            helper.assertTrue(slow != null && slow.getAmplifier() == 1, "no room for a web: Slowness II instead, got " + slow);
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void noChainLockNoFireNoCloseRange(GameTestHelper helper) {
        floor(helper);
        WebCaveSpiderEntity spider = spider(helper, 1.5, 1.5);
        Zombie target = dummy(helper, 6.5, 6.5);
        Zombie close = dummy(helper, 2.5, 2.5);
        helper.runAtTickTime(2, () -> {
            helper.assertTrue(spider.canStartWeb(target), "a free target in range can be webbed");
            helper.assertTrue(!spider.canStartWeb(close), "closer than 3 blocks it bites instead");
            target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 0));
            helper.assertTrue(!spider.canStartWeb(target), "a slowed target is not webbed again");
            target.removeAllEffects();
            spider.setSecondsOnFire(5);
            helper.assertTrue(!spider.canStartWeb(target), "a burning spider cannot spin");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void spidersOfOneSpawnerTakeTurns(GameTestHelper helper) {
        floor(helper);
        WebCaveSpiderEntity first = spider(helper, 1.5, 1.5);
        WebCaveSpiderEntity second = spider(helper, 1.5, 3.5);
        Zombie target = dummy(helper, 6.5, 6.5);
        helper.runAtTickTime(2, () -> {
            first.resetWebCooldown();
            second.resetWebCooldown();
            helper.assertTrue(first.tryStartWebCast(target), "the first spider spins");
            helper.assertTrue(first.isWindingUpWeb(), "with a visible wind-up");
            helper.assertTrue(!second.tryStartWebCast(target), "the second waits for its turn");
            helper.assertTrue(!first.tryStartWebCast(target), "no second web during the cooldown");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void theWebGlandOnlyBindsHostileMobs(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        Zombie zombie = dummy(helper, 3.5, 1.5);
        Villager villager = helper.spawn(EntityType.VILLAGER, new Vec3(1.5, 1, 3.5));
        villager.setNoAi(true);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ModItems.WEB_GLAND.get(), 2));
        ModItems.WEB_GLAND.get().use(player.level(), player, InteractionHand.MAIN_HAND);
        helper.assertTrue(zombie.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "the zombie is bound");
        helper.assertTrue(!villager.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "the villager stays free");
        helper.assertTrue(player.getMainHandItem().getCount() == 1, "one gland used");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void dropsAreUsefulInCore(GameTestHelper helper) {
        var server = helper.getLevel().getServer();
        LootTable loot = server.getLootData().getLootTable(ModEntities.WEB_CAVE_SPIDER.get().getDefaultLootTable());
        helper.assertTrue(loot != LootTable.EMPTY, "string and spider eyes like the cave spider it replaces");
        helper.assertTrue(server.getRecipeManager().byKey(new ResourceLocation("usless_mobs", "cobweb_from_web_gland")).isPresent(),
                "web gland + string -> cobwebs");
        for (String name : new String[] {"web_cave_spider", "silk_weaver", "caught_in_the_web"}) {
            ResourceLocation id = new ResourceLocation("usless_mobs", "wilds/" + name);
            helper.assertTrue(server.getAdvancements().getAdvancement(id) != null, "advancement missing: " + id);
        }
        ItemStack awkward = PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.AWKWARD);
        ItemStack water = PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.WATER);
        ItemStack gland = new ItemStack(ModItems.WEB_GLAND.get());
        helper.assertTrue(PotionUtils.getPotion(BrewingRecipeRegistry.getOutput(awkward, gland)) == Potions.SLOWNESS,
                "awkward potion + web gland -> slowness");
        helper.assertTrue(BrewingRecipeRegistry.getOutput(water, gland).isEmpty(), "a water bottle does not take the gland");
        helper.succeed();
    }
}
