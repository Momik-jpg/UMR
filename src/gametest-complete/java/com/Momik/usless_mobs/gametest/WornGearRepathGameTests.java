package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.armor.ArmorSet;
import com.Momik.usless_mobs.armor.ArmorSetHandler;
import com.Momik.usless_mobs.effect.KingSlimeCrownEffects;
import com.Momik.usless_mobs.event.AllegianceQuestHandler;
import com.Momik.usless_mobs.event.RabbitTransformationHandler;
import com.Momik.usless_mobs.item.PathTalismanItem;
import com.Momik.usless_mobs.registry.ModEffects;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModPotions;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.monster.Silverfish;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.ForgeMod;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.player.AttackEntityEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * The rest of the gear and effects as their tooltips promise them: crystal helmets, Rootstorm Boots, Slime Reactor,
 * Corrupted Crystal Leggings (and their set bonus with the reactor), King and Netherite King's Crown, Balanced Crown,
 * Armor of Balance, path talismans, the witch's Rabbit Form, the Death Mark enchantment and the brewing recipes.
 * Worn pieces run their own inventoryTick; player.tickCount is set where an effect runs on a rhythm.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class WornGearRepathGameTests {

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) for (int z = 0; z < 8; z++) helper.setBlock(x, 0, z, Blocks.STONE);
    }

    private static void effect(GameTestHelper helper, LivingEntity entity, MobEffect effect, int amplifier, String what) {
        helper.assertTrue(entity.hasEffect(effect), what + ": missing " + effect.getDescriptionId());
        helper.assertTrue(entity.getEffect(effect).getAmplifier() == amplifier,
                what + ": " + effect.getDescriptionId() + " level " + (entity.getEffect(effect).getAmplifier() + 1));
    }

    private static ServerPlayer player(GameTestHelper helper) {
        return TestPlayers.survival(helper);
    }

    private static void wear(ServerPlayer player, EquipmentSlot slot, Item item) {
        player.setItemSlot(slot, new ItemStack(item));
    }

    /** The worn piece's own tick, exactly as the inventory calls it. */
    private static void tick(ServerPlayer player, EquipmentSlot slot) {
        ItemStack worn = player.getItemBySlot(slot);
        worn.getItem().inventoryTick(worn, player.level(), player, 36 + slot.getIndex(), false);
    }

    private static void health(ServerPlayer player, float fraction) {
        player.setHealth(player.getMaxHealth() * fraction);
    }

    /** Resistance, Absorption, Speed, Jump Boost, Haste, Strength: none of the armour hands them out any more. */
    private static void noPotionPowers(GameTestHelper helper, LivingEntity entity, String what) {
        for (MobEffect effect : new MobEffect[]{MobEffects.DAMAGE_RESISTANCE, MobEffects.ABSORPTION, MobEffects.MOVEMENT_SPEED,
                MobEffects.JUMP, MobEffects.DIG_SPEED, MobEffects.DAMAGE_BOOST, MobEffects.GLOWING, MobEffects.SLOW_FALLING,
                MobEffects.FIRE_RESISTANCE, MobEffects.HEALTH_BOOST}) {
            helper.assertFalse(entity.hasEffect(effect), what + " must not give " + effect.getDescriptionId());
        }
    }

    // ---- crystal helmets and Rootstorm Boots -------------------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void voidCrystalHelmetGuardsBelow35Percent(GameTestHelper helper) {
        floor(helper);
        ServerPlayer healthy = player(helper);
        wear(healthy, EquipmentSlot.HEAD, ModItems.VOID_CRYSTAL_HELMET.get());
        tick(healthy, EquipmentSlot.HEAD);
        helper.assertFalse(healthy.hasEffect(ModEffects.SHADOW_FORM.get()), "no guard at full health");

        ServerPlayer hurt = player(helper);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(3.5, 1, 3.5));
        zombie.setNoAi(true);
        zombie.setTarget(hurt);
        wear(hurt, EquipmentSlot.HEAD, ModItems.VOID_CRYSTAL_HELMET.get());
        health(hurt, 0.30F);
        tick(hurt, EquipmentSlot.HEAD);
        effect(helper, hurt, ModEffects.SHADOW_FORM.get(), 0, "void guard");
        helper.assertTrue(zombie.getTarget() == null, "Shadow Form shakes off the hunter");
        noPotionPowers(helper, hurt, "void guard");
        hurt.removeAllEffects();
        tick(hurt, EquipmentSlot.HEAD);
        helper.assertFalse(hurt.hasEffect(ModEffects.SHADOW_FORM.get()), "the void guard has a cooldown");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingCrystalHelmetGuardsAndPairsWithRootBoots(GameTestHelper helper) {
        floor(helper);
        ServerPlayer alone = player(helper);
        wear(alone, EquipmentSlot.HEAD, ModItems.LIVING_CRYSTAL_HELMET.get());
        health(alone, 0.35F);
        tick(alone, EquipmentSlot.HEAD);
        effect(helper, alone, MobEffects.REGENERATION, 0, "living guard");
        helper.assertFalse(alone.hasEffect(ModEffects.BARK_SKIN.get()), "Bark Skin only with the Rootstorm Boots");

        ServerPlayer paired = player(helper);
        wear(paired, EquipmentSlot.HEAD, ModItems.LIVING_CRYSTAL_HELMET.get());
        wear(paired, EquipmentSlot.FEET, ModItems.LIVING_ROOT_BOOTS.get());
        health(paired, 0.35F);
        tick(paired, EquipmentSlot.HEAD);
        effect(helper, paired, ModEffects.BARK_SKIN.get(), 0, "set bonus with the boots");
        noPotionPowers(helper, paired, "living guard");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void rootBootsOnNaturalBlocksFallsAndFrost(GameTestHelper helper) {
        floor(helper);
        helper.setBlock(1, 0, 1, Blocks.GRASS_BLOCK);   // under the test player
        ServerPlayer onGrass = player(helper);
        wear(onGrass, EquipmentSlot.FEET, ModItems.LIVING_ROOT_BOOTS.get());
        wear(onGrass, EquipmentSlot.HEAD, ModItems.LIVING_CRYSTAL_HELMET.get());
        health(onGrass, 0.5F);
        onGrass.setTicksFrozen(100);
        onGrass.setOnGround(false);
        onGrass.setDeltaMovement(0.0D, -0.6D, 0.0D);
        onGrass.fallDistance = 12.0F;
        tick(onGrass, EquipmentSlot.FEET);
        effect(helper, onGrass, MobEffects.REGENERATION, 0, "root mending with the helmet");
        noPotionPowers(helper, onGrass, "root boots");
        helper.assertTrue(onGrass.fallDistance <= 1.5F, "fall distance must be capped, is " + onGrass.fallDistance);
        helper.assertTrue(onGrass.getTicksFrozen() == 96, "frost must thaw, frozen " + onGrass.getTicksFrozen());
        var boots = new ItemStack(ModItems.LIVING_ROOT_BOOTS.get()).getAttributeModifiers(EquipmentSlot.FEET);
        helper.assertTrue(boots.containsKey(Attributes.MOVEMENT_SPEED), "the boots walk faster by themselves");
        helper.assertTrue(boots.containsKey(ForgeMod.STEP_HEIGHT_ADDITION.get()), "the boots step up a full block");
        helper.succeed();
    }

    // ---- Slime Reactor and Corrupted Crystal Leggings -----------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void slimeReactorElasticityGuardAndCrownSet(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = player(helper);
        wear(player, EquipmentSlot.CHEST, ModItems.SCHLEIMREAKTOR_BRUSTPANZER.get());
        player.fallDistance = 10.0F;
        tick(player, EquipmentSlot.CHEST);
        effect(helper, player, ModEffects.ELASTICITY.get(), 0, "reactor");
        effect(helper, player, ModEffects.GOLDEN_FLOW.get(), 0, "reactor");
        helper.assertTrue(player.fallDistance <= 1.0F, "reactor caps the fall, is " + player.fallDistance);
        health(player, 0.35F);
        tick(player, EquipmentSlot.CHEST);
        effect(helper, player, ModEffects.GOLDEN_FLOW.get(), 1, "reactor guard");
        noPotionPowers(helper, player, "reactor");
        helper.assertTrue(ArmorSet.worn(player) == null, "no set without a crown");
        helper.assertTrue(ArmorSetHandler.diggingBonus(player) == 0.0F, "faster digging only with a crown");

        ServerPlayer crowned = player(helper);
        wear(crowned, EquipmentSlot.CHEST, ModItems.SCHLEIMREAKTOR_BRUSTPANZER.get());
        wear(crowned, EquipmentSlot.HEAD, ModItems.KING_SLIME_KRONE.get());
        tick(crowned, EquipmentSlot.CHEST);
        helper.assertTrue(ArmorSet.worn(crowned) == ArmorSet.SLIME, "reactor and King crown are a set");
        helper.assertTrue(ArmorSetHandler.diggingBonus(crowned) == 0.2F, "crown set digs 20 % faster");
        noPotionPowers(helper, crowned, "crown set");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void corruptedLeggingsUndergroundGuardAndSwarm(GameTestHelper helper) {
        floor(helper);
        helper.setBlock(1, 4, 1, Blocks.STONE);   // roof over the test player: "underground"
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(3.5, 1, 3.5));
        zombie.setNoAi(true);
        Silverfish silverfish = helper.spawn(EntityType.SILVERFISH, new Vec3(2.5, 1, 1.5));
        silverfish.setNoAi(true);

        ServerPlayer player = player(helper);
        silverfish.setTarget(player);
        wear(player, EquipmentSlot.LEGS, ModItems.CORRUPTED_CRYSTAL_LEGGINGS.get());
        player.tickCount = 120;
        tick(player, EquipmentSlot.LEGS);
        helper.assertTrue(silverfish.getTarget() == null, "silverfish must lose the wearer");
        helper.assertTrue(ArmorSetHandler.diggingBonus(player) == 0.2F, "20 % faster digging underground");
        health(player, 0.35F);
        player.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 200, 0));
        tick(player, EquipmentSlot.LEGS);
        effect(helper, player, ModEffects.SHADOW_FORM.get(), 0, "crystal guard");
        helper.assertFalse(player.hasEffect(MobEffects.DARKNESS), "the guard clears Darkness");
        noPotionPowers(helper, player, "crystal leggings");
        helper.assertTrue(zombie.getActiveEffects().isEmpty(), "no effect aura on monsters");
        helper.assertTrue(silverfish.getActiveEffects().isEmpty(), "no Glowing on silverfish");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void corruptedLeggingsSetBonusWithReactor(GameTestHelper helper) {
        floor(helper);
        helper.setBlock(1, 4, 1, Blocks.STONE);
        ServerPlayer player = player(helper);
        wear(player, EquipmentSlot.LEGS, ModItems.CORRUPTED_CRYSTAL_LEGGINGS.get());
        wear(player, EquipmentSlot.CHEST, ModItems.SCHLEIMREAKTOR_BRUSTPANZER.get());
        health(player, 0.35F);
        player.tickCount = 120;
        tick(player, EquipmentSlot.LEGS);
        helper.assertTrue(ArmorSetHandler.diggingBonus(player) == 0.4F, "set bonus: 40 % faster digging");
        effect(helper, player, ModEffects.SHADOW_FORM.get(), 0, "crystal guard");
        helper.assertTrue(player.getEffect(ModEffects.SHADOW_FORM.get()).getDuration() > 80, "longer Shadow Form with the reactor");
        helper.assertTrue(player.getHealth() > player.getMaxHealth() * 0.35F, "set bonus healing pulse");
        helper.succeed();
    }

    // ---- King crowns ------------------------------------------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void kingSlimeCrownGuardPushAndObedientSlimes(GameTestHelper helper) {
        floor(helper);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(3.5, 1, 1.5));
        zombie.setNoAi(true);
        Slime slime = helper.spawn(EntityType.SLIME, new Vec3(1.5, 1, 3.5));
        slime.setNoAi(true);
        ServerPlayer player = player(helper);
        slime.setTarget(player);
        wear(player, EquipmentSlot.HEAD, ModItems.KING_SLIME_KRONE.get());
        player.tickCount = 60;
        tick(player, EquipmentSlot.HEAD);
        effect(helper, player, ModEffects.GOLDEN_FLOW.get(), 0, "crown");
        helper.assertTrue(slime.getTarget() == null, "slimes obey the crown");
        health(player, 0.25F);
        player.tickCount = 61;
        tick(player, EquipmentSlot.HEAD);
        effect(helper, player, ModEffects.GOLDEN_FLOW.get(), 1, "crown guard at 30 %");
        noPotionPowers(helper, player, "King crown");
        helper.assertTrue(zombie.getActiveEffects().isEmpty(), "no effect aura on monsters");
        KingSlimeCrownEffects.answerHit(player, zombie);
        helper.assertTrue(zombie.getDeltaMovement().x > 0.2D, "whoever hits the bearer flies away, got " + zombie.getDeltaMovement());
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void netheriteKingsCrownIsStronger(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = player(helper);
        wear(player, EquipmentSlot.HEAD, ModItems.NETHERITE_KINGS_KRONE.get());
        health(player, 0.38F);
        player.setSecondsOnFire(5);
        player.addEffect(new MobEffectInstance(MobEffects.WITHER, 200, 0));
        player.tickCount = 240;
        tick(player, EquipmentSlot.HEAD);
        effect(helper, player, ModEffects.GOLDEN_FLOW.get(), 2, "netherite guard at 40 %");
        noPotionPowers(helper, player, "netherite crown");
        helper.assertFalse(player.isOnFire(), "fire safety");
        helper.assertFalse(player.hasEffect(MobEffects.WITHER), "periodic Wither cleansing");
        helper.succeed();
    }

    // ---- Balance ----------------------------------------------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void balancedCrownRecoversAndCleanses(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = player(helper);
        wear(player, EquipmentSlot.HEAD, ModItems.TRUE_CROWN.get());
        health(player, 0.30F);
        player.addEffect(new MobEffectInstance(MobEffects.WITHER, 200, 0));
        player.tickCount = 60;
        tick(player, EquipmentSlot.HEAD);
        helper.assertTrue(player.getHealth() == 12.0F, "emergency recovery gives 6 health, is " + player.getHealth());
        effect(helper, player, MobEffects.REGENERATION, 1, "emergency recovery");
        helper.assertFalse(player.hasEffect(MobEffects.WITHER), "the crown cleanses Wither");
        noPotionPowers(helper, player, "balanced crown");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void armorOfBalanceFullSetBonus(GameTestHelper helper) {
        floor(helper);
        ServerPlayer partial = player(helper);
        wear(partial, EquipmentSlot.CHEST, ModItems.ARMOR_OF_BALANCE_CHESTPLATE.get());
        helper.assertTrue(ArmorSetHandler.diggingBonus(partial) == 0.0F, "no set bonus with one piece");

        for (Item helmet : new Item[]{ModItems.ARMOR_OF_BALANCE_HELMET.get(), ModItems.TRUE_CROWN.get()}) {
            ServerPlayer full = player(helper);
            wear(full, EquipmentSlot.HEAD, helmet);
            wear(full, EquipmentSlot.CHEST, ModItems.ARMOR_OF_BALANCE_CHESTPLATE.get());
            wear(full, EquipmentSlot.LEGS, ModItems.ARMOR_OF_BALANCE_LEGGINGS.get());
            wear(full, EquipmentSlot.FEET, ModItems.ARMOR_OF_BALANCE_BOOTS.get());
            full.setHealth(10.0F);
            full.tickCount = 120;
            tick(full, EquipmentSlot.CHEST);
            helper.assertTrue(ArmorSet.worn(full) == ArmorSet.BALANCE, helmet + " completes the balance set");
            helper.assertTrue(ArmorSetHandler.diggingBonus(full) == 0.4F, "balance set digs 40 % faster");
            helper.assertTrue(full.getHealth() == 11.0F, "half a heart every 6 s, health " + full.getHealth());
            noPotionPowers(helper, full, "balance set");
        }
        helper.succeed();
    }

    // ---- talismans, Rabbit Form, Death Mark ---------------------------------------------------------------------

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void talismansWorkOnTheirPathAndLastTheWholeInterval(GameTestHelper helper) {
        floor(helper);
        Object[][] talismans = {
                {ModItems.VOID_TALISMAN.get(), "VOID", MobEffects.DAMAGE_BOOST},
                {ModItems.CELESTIAL_TALISMAN.get(), "CELESTIAL", MobEffects.MOVEMENT_SPEED},
                {ModItems.LIVING_TALISMAN.get(), "LIVING", MobEffects.REGENERATION}};
        for (Object[] t : talismans) {
            MobEffect passive = (MobEffect) t[2];
            ServerPlayer stranger = player(helper);
            stranger.getInventory().add(new ItemStack((Item) t[0]));
            AllegianceQuestHandler.applyTalismans(stranger);
            helper.assertFalse(stranger.hasEffect(passive), t[0] + " must not work without its path");

            ServerPlayer follower = player(helper);
            follower.getPersistentData().putString("UslessMobs_FinalAllegiance", (String) t[1]);
            follower.getInventory().add(new ItemStack((Item) t[0]));
            AllegianceQuestHandler.applyTalismans(follower);
            effect(helper, follower, passive, 0, t[0].toString());
            // the handler runs every 100 ticks: the passive must not have gaps
            helper.assertTrue(follower.getEffect(passive).getDuration() > 100,
                    t[0] + " lasts only " + follower.getEffect(passive).getDuration() + " ticks");
        }
        helper.assertTrue(PathTalismanItem.PASSIVE_DURATION > 100, "talisman duration");
        helper.succeed();
    }



    // ---- brewing ----------------------------------------------------------------------------------------------

    private static void brews(GameTestHelper helper, Potion from, Item ingredient, Potion to, MobEffect effect) {
        ItemStack out = BrewingRecipeRegistry.getOutput(PotionUtils.setPotion(new ItemStack(Items.POTION), from), new ItemStack(ingredient));
        helper.assertTrue(PotionUtils.getPotion(out) == to, from.getName("") + " + " + ingredient + " must brew " + to.getName(""));
        helper.assertTrue(PotionUtils.getMobEffects(out).stream().anyMatch(i -> i.getEffect() == effect), to.getName("") + " carries its effect");
    }

}
