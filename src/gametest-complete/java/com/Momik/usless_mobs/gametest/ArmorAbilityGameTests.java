package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.armor.ArmorAbilities;
import com.Momik.usless_mobs.armor.ArmorGuards;
import com.Momik.usless_mobs.armor.ArmorHealthHandler;
import com.Momik.usless_mobs.armor.ArmorSet;
import com.Momik.usless_mobs.armor.HeartLayout;
import com.Momik.usless_mobs.armor.HeartTheme;
import com.Momik.usless_mobs.armor.PathCrownPower;
import com.Momik.usless_mobs.armor.SpecialHearts;
import com.Momik.usless_mobs.registry.ModEffects;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.world.TrueCrownTracker;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * What the armour gives instead of potion effects: special hearts (twice the health in the same row), one ability per
 * set and the own guards Shadow Form, Star Shield and Bark Skin.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class ArmorAbilityGameTests {
    private static final EquipmentSlot[] SLOTS = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

    private static Item[] voidSet() {
        return new Item[]{ModItems.TRUE_VOID_HELMET.get(), ModItems.TRUE_VOID_CHESTPLATE.get(),
                ModItems.TRUE_VOID_LEGGINGS.get(), ModItems.TRUE_VOID_BOOTS.get()};
    }

    private static Item[] celestialSet() {
        return new Item[]{ModItems.TRUE_CELESTIAL_HELMET.get(), ModItems.TRUE_CELESTIAL_CHESTPLATE.get(),
                ModItems.TRUE_CELESTIAL_LEGGINGS.get(), ModItems.TRUE_CELESTIAL_BOOTS.get()};
    }

    private static Item[] livingSet() {
        return new Item[]{ModItems.TRUE_LIVING_HELMET.get(), ModItems.TRUE_LIVING_CHESTPLATE.get(),
                ModItems.TRUE_LIVING_LEGGINGS.get(), ModItems.TRUE_LIVING_BOOTS.get()};
    }

    private static Item[] balanceSet() {
        return new Item[]{ModItems.ARMOR_OF_BALANCE_HELMET.get(), ModItems.ARMOR_OF_BALANCE_CHESTPLATE.get(),
                ModItems.ARMOR_OF_BALANCE_LEGGINGS.get(), ModItems.ARMOR_OF_BALANCE_BOOTS.get()};
    }

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) for (int z = 0; z < 8; z++) helper.setBlock(x, 0, z, Blocks.STONE);
    }

    /** Dresses the player; the attributes count at once (a fake player never ticks). */
    private static ServerPlayer dress(ServerPlayer player, Item... set) {
        for (int i = 0; i < set.length; i++) {
            ItemStack stack = new ItemStack(set[i]);
            player.setItemSlot(SLOTS[i], stack);
            player.getAttributes().addTransientAttributeModifiers(stack.getAttributeModifiers(SLOTS[i]));
        }
        player.setHealth(player.getMaxHealth());
        return player;
    }

    /** One player per path and world may wear a crown helmet: start every test without a holder. */
    private static void freePaths(GameTestHelper helper) {
        helper.getLevel().getServer().overworld().getDataStorage().set(TrueCrownTracker.DATA_NAME, new TrueCrownTracker());
    }

    private static Zombie zombie(GameTestHelper helper, double x, double z) {
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(x, 1, z));
        zombie.setNoAi(true);
        return zombie;
    }

    // ---- wings ------------------------------------------------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void wingsGlideOnlyWithTheFullSet(GameTestHelper helper) {
        for (Item[] set : new Item[][]{voidSet(), celestialSet()}) {
            ServerPlayer player = dress(TestPlayers.survival(helper), set);
            player.setOnGround(false);
            helper.assertTrue(player.tryToStartFallFlying(), set[1] + ": the full set glides");
            player.stopFallFlying();
            ItemStack chest = player.getItemBySlot(EquipmentSlot.CHEST);
            for (int tick = 0; tick < 40; tick++) {
                helper.assertTrue(chest.elytraFlightTick(player, tick), "keeps gliding");
            }
            helper.assertTrue(chest.getDamageValue() <= 2, "at most one durability a second, lost " + chest.getDamageValue());
            chest.setDamageValue(chest.getMaxDamage() - 1);
            helper.assertFalse(player.tryToStartFallFlying(), "worn out wings do not carry");
            chest.setDamageValue(0);
            player.setItemSlot(EquipmentSlot.FEET, ItemStack.EMPTY);
            helper.assertFalse(player.tryToStartFallFlying(), "without boots no gliding");
        }
        for (Item[] set : new Item[][]{livingSet(), balanceSet()}) {
            ServerPlayer player = dress(TestPlayers.survival(helper), set);
            player.setOnGround(false);
            helper.assertFalse(player.tryToStartFallFlying(), set[1] + " has no wings");
        }
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void starLeapPushesAGlidingPlayer(GameTestHelper helper) {
        freePaths(helper);
        ServerPlayer player = dress(TestPlayers.survival(helper), celestialSet());
        player.setOnGround(false);
        helper.assertTrue(player.tryToStartFallFlying(), "glides");
        helper.assertTrue(ArmorAbilities.use(player), "the ability works in flight");
        helper.assertTrue(player.isFallFlying(), "and does not end the flight");
        helper.assertTrue(player.getDeltaMovement().length() > 1.0D, "it pushes");
        ArmorAbilities.tickLeap(player);
        helper.assertFalse(ArmorAbilities.isLeaping(player), "no landing strike after gliding");
        helper.succeed();
    }

    // ---- hearts -----------------------------------------------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void bestSetsDoubleTheHealthInTheSameTenHearts(GameTestHelper helper) {
        HeartTheme[] themes = {HeartTheme.VOID, HeartTheme.CELESTIAL, HeartTheme.LIVING};
        Item[][] sets = {voidSet(), celestialSet(), livingSet()};
        for (int i = 0; i < sets.length; i++) {
            ServerPlayer player = dress(TestPlayers.survival(helper), sets[i]);
            helper.assertTrue(player.getMaxHealth() == 40.0F, themes[i] + " set must give 40 health, is " + player.getMaxHealth());
            HeartLayout layout = HeartLayout.of(player.getMaxHealth(), SpecialHearts.of(player).size() * 2.0F);
            helper.assertTrue(layout.special() == 10 && layout.normal() == 0, "ten special hearts, got " + layout);
            HeartTheme theme = themes[i];
            helper.assertTrue(SpecialHearts.of(player).stream().allMatch(t -> t == theme), "all hearts look like " + theme);
        }
        ServerPlayer balanced = dress(TestPlayers.survival(helper), balanceSet());
        helper.assertTrue(balanced.getMaxHealth() == 32.0F, "balance set: 32 health, is " + balanced.getMaxHealth());
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void aSpecialHeartLosesHalfForTwoDamage(GameTestHelper helper) {
        HeartLayout full = HeartLayout.of(40.0F, 20.0F);
        helper.assertTrue(full.filled(9, 40) == 4, "full heart");
        helper.assertTrue(full.filled(9, 38) == 2, "2 damage: half a heart");
        helper.assertTrue(full.filled(9, 36) == 0 && full.filled(8, 36) == 4, "4 damage: one heart, the next untouched");
        HeartLayout mixed = HeartLayout.of(26.0F, 6.0F);
        helper.assertTrue(mixed.special() == 3 && mixed.normal() == 7 && mixed.total() == 10, "a helmet alone: " + mixed);
        helper.assertTrue(mixed.filled(3, 13) == 1 && mixed.filled(2, 13) == 4, "special hearts empty last");
        HeartLayout none = HeartLayout.of(20.0F, 0.0F);
        helper.assertTrue(none.special() == 0 && none.normal() == 10, "without armour nothing changes");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void healthAboveTwentySurvivesALogin(GameTestHelper helper) {
        ServerPlayer player = dress(TestPlayers.survival(helper), livingSet());
        player.setHealth(33.0F);
        player.tickCount = 100;
        ArmorHealthHandler.onTick(new TickEvent.PlayerTickEvent(TickEvent.Phase.END, player));
        // the game cuts the health to 20 while loading, before the armour counts
        ArmorHealthHandler.onLogin(new PlayerEvent.PlayerLoggedInEvent(player));
        player.setHealth(20.0F);
        player.tickCount = 1;
        ArmorHealthHandler.onTick(new TickEvent.PlayerTickEvent(TickEvent.Phase.END, player));
        player.tickCount = 5;
        ArmorHealthHandler.onTick(new TickEvent.PlayerTickEvent(TickEvent.Phase.END, player));
        helper.assertTrue(player.getHealth() == 33.0F, "the health must come back, is " + player.getHealth());
        helper.succeed();
    }

    // ---- abilities ----------------------------------------------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void noAbilityWithoutAFullSet(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = dress(TestPlayers.survival(helper), balanceSet());
        player.setItemSlot(EquipmentSlot.FEET, new ItemStack(Items.NETHERITE_BOOTS));
        helper.assertTrue(ArmorSet.worn(player) == null, "three pieces are no set");
        helper.assertFalse(ArmorAbilities.use(player), "no ability without the set");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void voidStepCutsThroughAndEmpowersTheNextHit(GameTestHelper helper) {
        floor(helper);
        freePaths(helper);
        ServerPlayer player = dress(TestPlayers.teleporting(helper), voidSet());
        Vec3 before = player.position();
        Zombie zombie = zombie(helper, 1.5, 3.5);   // the player looks along +z
        for (int y = 1; y < 4; y++) for (int x = 0; x < 4; x++) helper.setBlock(x, y, 7, Blocks.STONE);
        float full = zombie.getHealth();
        helper.assertTrue(ArmorAbilities.use(player), "the step must happen");
        double moved = player.position().distanceTo(before);
        helper.assertTrue(moved > 3.0D && moved < 6.0D, "steps up to the wall, moved " + moved);
        helper.assertTrue(helper.getLevel().noCollision(player), "never inside a block");
        helper.assertTrue(zombie.getHealth() < full, "the enemy on the way is cut");
        helper.assertFalse(ArmorAbilities.use(player), "the ability has a cooldown");
        helper.assertTrue(player.getCooldowns().isOnCooldown(ModItems.TRUE_VOID_CHESTPLATE.get()), "and the hotbar can show it");
        helper.assertTrue(ArmorAbilities.consumeAmbush(player), "the next hit is stronger");
        helper.assertFalse(ArmorAbilities.consumeAmbush(player), "but only one");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void starLeapLandsWithoutFallDamageAndStrikes(GameTestHelper helper) {
        floor(helper);
        freePaths(helper);
        ServerPlayer player = dress(TestPlayers.survival(helper), celestialSet());
        Zombie zombie = zombie(helper, 3.5, 3.5);
        Cow cow = helper.spawn(EntityType.COW, new Vec3(1.5, 1, 3.5));
        cow.setNoAi(true);
        float full = zombie.getHealth();
        helper.assertTrue(ArmorAbilities.use(player), "the leap must start");
        helper.assertTrue(player.getDeltaMovement().y > 0.8D, "upwards, got " + player.getDeltaMovement());
        player.setOnGround(false);
        player.fallDistance = 9.0F;
        ArmorAbilities.tickLeap(player);
        helper.assertTrue(player.fallDistance == 0.0F && ArmorAbilities.isLeaping(player), "no fall while leaping");
        helper.runAfterDelay(6, () -> {
            player.setOnGround(true);
            ArmorAbilities.tickLeap(player);
            helper.assertFalse(ArmorAbilities.isLeaping(player), "the landing ends the leap");
            helper.assertTrue(zombie.getHealth() < full, "the landing strikes the monster");
            helper.assertTrue(cow.getHealth() == cow.getMaxHealth(), "but not the cattle");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void rootGraspHoldsEnemiesAndHeals(GameTestHelper helper) {
        floor(helper);
        freePaths(helper);
        ServerPlayer player = dress(TestPlayers.survival(helper), livingSet());
        player.setHealth(10.0F);
        Zombie near = zombie(helper, 3.5, 3.5);
        Zombie second = zombie(helper, 1.5, 4.5);
        helper.assertTrue(ArmorAbilities.use(player), "the roots must grow");
        for (Zombie zombie : new Zombie[]{near, second}) {
            helper.assertTrue(zombie.hasEffect(MobEffects.MOVEMENT_SLOWDOWN) && zombie.getEffect(MobEffects.MOVEMENT_SLOWDOWN).getAmplifier() == 6,
                    "held by the roots");
        }
        helper.assertTrue(player.getHealth() >= 16.0F, "2 + 2 per enemy, health " + player.getHealth());
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void balanceStrikesWhenHealthyAndHealsWhenHurt(GameTestHelper helper) {
        floor(helper);
        Zombie zombie = zombie(helper, 3.5, 1.5);
        float full = zombie.getHealth();
        ServerPlayer hurt = dress(TestPlayers.survival(helper), balanceSet());
        hurt.setHealth(8.0F);
        helper.assertTrue(ArmorAbilities.use(hurt), "heals");
        helper.assertTrue(hurt.getHealth() == 18.0F, "10 health back, is " + hurt.getHealth());
        helper.assertTrue(zombie.getHealth() == full, "healing does not strike");
        helper.assertTrue(ArmorAbilities.use(dress(TestPlayers.survival(helper), balanceSet())), "strikes");
        helper.assertTrue(zombie.getHealth() < full, "the healthy scales strike");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void theMatchingCrownShortensTheCooldown(GameTestHelper helper) {
        ServerPlayer player = dress(TestPlayers.survival(helper), voidSet());
        helper.assertTrue(ArmorSet.VOID.cooldownTicks(player) == 240, "12 s without a crown");
        PathCrownPower.mark(player, AllegiancePath.LIVING);
        helper.assertTrue(ArmorSet.VOID.cooldownTicks(player) == 240, "another path's crown changes nothing");
        PathCrownPower.mark(player, AllegiancePath.VOID);
        helper.assertTrue(ArmorSet.VOID.cooldownTicks(player) == 180, "9 s with the void crown");
        helper.succeed();
    }

    // ---- set strikes and guards ----------------------------------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void everyFifthHitIsTheSetsStrike(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = dress(TestPlayers.survival(helper), voidSet());
        for (int hit = 1; hit <= 5; hit++) {
            Zombie zombie = zombie(helper, 4.5, 4.5);
            zombie.hurt(helper.getLevel().damageSources().playerAttack(player), 2.0F);
            helper.assertTrue(zombie.hasEffect(MobEffects.WITHER) == (hit == 5), "Wither on the fifth hit only, hit " + hit);
            zombie.discard();
        }
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void trueHelmetsAnswerWithTheirOwnGuard(GameTestHelper helper) {
        floor(helper);
        Object[][] cases = {{voidSet(), ModEffects.SHADOW_FORM.get(), 0}, {celestialSet(), ModEffects.STAR_SHIELD.get(), 2},
                {livingSet(), ModEffects.BARK_SKIN.get(), 0}};
        for (Object[] c : cases) {
            freePaths(helper);
            ServerPlayer player = dress(TestPlayers.survival(helper), (Item[]) c[0]);
            player.setHealth(player.getMaxHealth() * 0.3F);
            ItemStack helmet = player.getItemBySlot(EquipmentSlot.HEAD);
            helmet.getItem().inventoryTick(helmet, player.level(), player, 39, false);
            var guard = player.getEffect((net.minecraft.world.effect.MobEffect) c[1]);
            helper.assertTrue(guard != null && guard.getAmplifier() == (int) c[2], helmet + " must give its guard");
            helper.assertFalse(player.hasEffect(MobEffects.DAMAGE_RESISTANCE) || player.hasEffect(MobEffects.ABSORPTION),
                    helmet + " must not give Resistance or Absorption");
        }
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void guardsReduceDamageAndTheStarShieldBreaksAfterThreeHits(GameTestHelper helper) {
        var magic = helper.getLevel().damageSources().magic();   // ignores armour
        ServerPlayer shadow = TestPlayers.vulnerable(helper);
        ArmorGuards.shadowForm(shadow, 100);
        shadow.hurt(magic, 10.0F);
        near(helper, shadow.getHealth(), 14.0F, "Shadow Form takes 40 %");
        ServerPlayer bark = TestPlayers.vulnerable(helper);
        ArmorGuards.barkSkin(bark, 100);
        bark.hurt(magic, 10.0F);
        near(helper, bark.getHealth(), 15.0F, "Bark Skin halves");
        ServerPlayer star = TestPlayers.vulnerable(helper);
        ArmorGuards.starShield(star, 200);
        for (int hit = 1; hit <= 3; hit++) {
            helper.assertTrue(star.hasEffect(ModEffects.STAR_SHIELD.get()), "the shield holds before hit " + hit);
            star.invulnerableTime = 0;
            star.hurt(magic, 5.0F);
        }
        near(helper, star.getHealth(), 14.0F, "three hits of 5 arrive as 2");
        helper.assertFalse(star.hasEffect(ModEffects.STAR_SHIELD.get()), "the third hit breaks the shield");
        helper.succeed();
    }

    private static void near(GameTestHelper helper, float is, float expected, String what) {
        helper.assertTrue(Math.abs(is - expected) < 0.01F, what + ": health " + is + ", expected " + expected);
    }
}
