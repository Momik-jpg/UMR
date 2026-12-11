package com.Momik.usless_mobs.gametest;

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
public final class WornGearGameTests {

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

    // ---- crystal helmets and Rootstorm Boots -------------------------------------------------------------------




    // ---- Slime Reactor and Corrupted Crystal Leggings -----------------------------------------------------------




    // ---- King crowns ------------------------------------------------------------------------------------------



    // ---- Balance ----------------------------------------------------------------------------------------------



    // ---- talismans, Rabbit Form, Death Mark ---------------------------------------------------------------------


    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void rabbitFormShrinksAndDisarmsUntilDeath(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = player(helper);
        player.onAddedToWorld();   // the form only counts for players in a world
        try {
            float normalWidth = player.getBbWidth();
            player.addEffect(new MobEffectInstance(ModEffects.RABBIT_FORM.get(), 400, 0));
            RabbitTransformationHandler.onPlayerTick(new TickEvent.PlayerTickEvent(TickEvent.Phase.END, player));
            helper.assertTrue(Math.abs(player.getBbWidth() - 0.45F) < 0.01F, "rabbit size, width " + player.getBbWidth());

            Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(3.5, 1, 3.5));
            zombie.setNoAi(true);
            AttackEntityEvent attack = new AttackEntityEvent(player, zombie);
            MinecraftForge.EVENT_BUS.post(attack);
            helper.assertTrue(attack.isCanceled(), "a rabbit cannot attack");
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BREAD));
            PlayerInteractEvent.RightClickItem use = new PlayerInteractEvent.RightClickItem(player, InteractionHand.MAIN_HAND);
            MinecraftForge.EVENT_BUS.post(use);
            helper.assertTrue(use.isCanceled(), "a rabbit cannot use items");

            RabbitTransformationHandler.onDeath(new LivingDeathEvent(player, helper.getLevel().damageSources().generic()));
            helper.assertFalse(player.hasEffect(ModEffects.RABBIT_FORM.get()), "death ends the rabbit form");
            helper.assertTrue(Math.abs(player.getBbWidth() - normalWidth) < 0.01F, "normal size again, width " + player.getBbWidth());
        } finally {
            player.onRemovedFromWorld();
        }
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void deathMarkMakesMarkedEnemiesTakeMore(GameTestHelper helper) {
        floor(helper);
        ItemStack marker = new ItemStack(Items.IRON_SWORD);
        marker.enchant(net.mysith.registry.ModEnchantments.DEATH_MARK.get(), 2);
        ServerPlayer reaper = player(helper);
        reaper.setItemInHand(InteractionHand.MAIN_HAND, marker);
        ServerPlayer ally = player(helper);   // empty hand

        Pig marked = helper.spawn(EntityType.PIG, new Vec3(3.5, 1, 3.5));
        marked.setNoAi(true);
        marked.hurt(helper.getLevel().damageSources().playerAttack(reaper), 5.0F);
        effect(helper, marked, net.mysith.registry.ModEffects.DEATH_MARK.get(), 1, "Death Mark II");
        helper.assertTrue(Math.abs(marked.getHealth() - 4.0F) < 0.01F, "the marking hit deals +20 %, health " + marked.getHealth());
        marked.invulnerableTime = 0;
        marked.hurt(helper.getLevel().damageSources().playerAttack(ally), 2.0F);
        helper.assertTrue(Math.abs(marked.getHealth() - 1.6F) < 0.01F, "another attacker also deals +20 %, health " + marked.getHealth());

        Pig unmarked = helper.spawn(EntityType.PIG, new Vec3(5.5, 1, 5.5));
        unmarked.setNoAi(true);
        unmarked.hurt(helper.getLevel().damageSources().playerAttack(ally), 2.0F);
        helper.assertTrue(Math.abs(unmarked.getHealth() - 8.0F) < 0.01F, "control: no bonus without the mark");
        helper.succeed();
    }

    // ---- brewing ----------------------------------------------------------------------------------------------

    private static void brews(GameTestHelper helper, Potion from, Item ingredient, Potion to, MobEffect effect) {
        ItemStack out = BrewingRecipeRegistry.getOutput(PotionUtils.setPotion(new ItemStack(Items.POTION), from), new ItemStack(ingredient));
        helper.assertTrue(PotionUtils.getPotion(out) == to, from.getName("") + " + " + ingredient + " must brew " + to.getName(""));
        helper.assertTrue(PotionUtils.getMobEffects(out).stream().anyMatch(i -> i.getEffect() == effect), to.getName("") + " carries its effect");
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void brewingRecipesMakeTheOwnPotions(GameTestHelper helper) {
        if (!com.Momik.usless_mobs.registry.EditionRegister.has(ModItems.BLAUER_SCHLEIMBALL)) {
            // UMR Core has no slimes, so no slimeball potions
            helper.succeed();
            return;
        }
        brews(helper, Potions.AWKWARD, ModItems.BLAUER_SCHLEIMBALL.get(), ModPotions.ELASTICITY_POTION.get(), ModEffects.ELASTICITY.get());
        brews(helper, ModPotions.ELASTICITY_POTION.get(), Items.REDSTONE, ModPotions.LONG_ELASTICITY_POTION.get(), ModEffects.ELASTICITY.get());
        brews(helper, Potions.AWKWARD, ModItems.GOLDENER_SCHLEIMBALL.get(), ModPotions.GOLDEN_FLOW_POTION.get(), ModEffects.GOLDEN_FLOW.get());
        brews(helper, ModPotions.GOLDEN_FLOW_POTION.get(), Items.GLOWSTONE_DUST, ModPotions.STRONG_GOLDEN_FLOW_POTION.get(), ModEffects.GOLDEN_FLOW.get());
        helper.succeed();
    }
}
