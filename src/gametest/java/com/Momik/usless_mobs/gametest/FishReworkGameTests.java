package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.entity.LivingCodEntity;
import com.Momik.usless_mobs.entity.LivingPufferfishEntity;
import com.Momik.usless_mobs.entity.LivingSalmonEntity;
import com.Momik.usless_mobs.entity.PufferSpineProjectile;
import com.Momik.usless_mobs.event.CoreMobReplacement;
import com.Momik.usless_mobs.event.FishReworkHandler;
import com.Momik.usless_mobs.item.SalmonRoeItem;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.AbstractFish;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Schwarm-Kabeljau, Wanderlachs and Stachel-Kugelfisch: Core replacement, abilities and drops. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class FishReworkGameTests {
    private FishReworkGameTests() {
    }

    /** Fills the 8 x 8 test area with a stone floor and water up to {@code height}. */
    private static void pool(GameTestHelper helper, int height) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                for (int y = 1; y <= height; y++) {
                    helper.setBlock(x, y, z, Blocks.WATER);
                }
            }
        }
    }

    private static AABB area(GameTestHelper helper) {
        return new AABB(helper.absolutePos(BlockPos.ZERO)).inflate(9.0D);
    }

    /** Core: vanilla cod, salmon and pufferfish become ours (with their bucket state); Complete keeps them. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void coreReplacesTheVanillaFish(GameTestHelper helper) {
        pool(helper, 3);
        helper.assertTrue(CoreMobReplacement.replacementFor(EntityType.COD) == ModEntities.LIVING_COD.get(), "cod mapping");
        helper.assertTrue(CoreMobReplacement.replacementFor(EntityType.SALMON) == ModEntities.LIVING_SALMON.get(), "salmon mapping");
        helper.assertTrue(CoreMobReplacement.replacementFor(EntityType.PUFFERFISH) == ModEntities.LIVING_PUFFERFISH.get(), "pufferfish mapping");
        int x = 1;
        for (EntityType<? extends AbstractFish> type : java.util.List.of(EntityType.COD, EntityType.SALMON, EntityType.PUFFERFISH)) {
            AbstractFish fish = type.create(helper.getLevel());
            Vec3 at = helper.absoluteVec(new Vec3(x + 0.5, 2, 3.5));
            fish.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
            helper.getLevel().addFreshEntity(fish);
            x += 2;
        }
        helper.runAtTickTime(5, () -> {
            AABB box = area(helper);
            int living = helper.getLevel().getEntitiesOfClass(LivingCodEntity.class, box).size()
                    + helper.getLevel().getEntitiesOfClass(LivingSalmonEntity.class, box).size()
                    + helper.getLevel().getEntitiesOfClass(LivingPufferfishEntity.class, box).size();
            int vanilla = helper.getLevel().getEntitiesOfClass(AbstractFish.class, box,
                    f -> f.getType() == EntityType.COD || f.getType() == EntityType.SALMON || f.getType() == EntityType.PUFFERFISH).size();
            if (UmrEdition.COMPLETE) {
                helper.assertTrue(living == 0 && vanilla == 3, "Complete keeps vanilla fish: living " + living + " vanilla " + vanilla);
            } else {
                helper.assertTrue(living == 3 && vanilla == 0, "Core replaces the fish: living " + living + " vanilla " + vanilla);
            }
            helper.succeed();
        });
    }

    /** A bucket gives back our fish, not a vanilla one. */
    @GameTest(template = "umr_combat_empty")
    public static void fishBucketsKeepTheUmrFish(GameTestHelper helper) {
        LivingCodEntity cod = ModEntities.LIVING_COD.get().create(helper.getLevel());
        LivingSalmonEntity salmon = ModEntities.LIVING_SALMON.get().create(helper.getLevel());
        LivingPufferfishEntity puffer = ModEntities.LIVING_PUFFERFISH.get().create(helper.getLevel());
        helper.assertTrue(cod.getBucketItemStack().is(ModItems.LIVING_COD_BUCKET.get()), "cod bucket");
        helper.assertTrue(salmon.getBucketItemStack().is(ModItems.LIVING_SALMON_BUCKET.get()), "salmon bucket");
        helper.assertTrue(puffer.getBucketItemStack().is(ModItems.LIVING_PUFFERFISH_BUCKET.get()), "pufferfish bucket");
        helper.assertTrue(cod.getLootTable().equals(EntityType.COD.getDefaultLootTable()), "cod keeps the vanilla cod loot");
        helper.succeed();
    }

    /** Cod swim to a hook in the water; with three of them around it the hook counts as a school. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 260)
    public static void codSchoolGathersAroundTheHook(GameTestHelper helper) {
        pool(helper, 3);
        ServerPlayer angler = TestPlayers.survival(helper);
        angler.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.FISHING_ROD));
        FishingHook hook = new FishingHook(angler, helper.getLevel(), 0, 0);
        Vec3 bobber = helper.absoluteVec(new Vec3(6.5, 3.4, 6.5));
        hook.moveTo(bobber.x, bobber.y, bobber.z);
        hook.setNoGravity(true);
        hook.setDeltaMovement(Vec3.ZERO);
        helper.getLevel().addFreshEntity(hook);
        LivingCodEntity[] school = new LivingCodEntity[3];
        for (int i = 0; i < 3; i++) {
            school[i] = helper.spawn(ModEntities.LIVING_COD.get(), new Vec3(0.5 + i, 1.5, 0.5));
        }
        double start = school[0].distanceTo(hook);
        helper.succeedWhen(() -> {
            helper.assertTrue(hook.isAlive(), "the hook is still out");
            double now = school[0].distanceTo(hook);
            helper.assertTrue(now < start - 2.0D && now < 4.0D, "cod moved to the hook: " + start + " -> " + now);
            helper.assertTrue(FishReworkHandler.schoolAtHook(hook), "school at the hook: " + LivingCodEntity.schoolAround(hook));
        });
    }

    /** The Wanderlachs climbs a waterfall. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 200)
    public static void salmonClimbsAWaterfall(GameTestHelper helper) {
        for (int y = 0; y <= 4; y++) {
            for (int x = 2; x <= 4; x++) {
                for (int z = 2; z <= 4; z++) {
                    if (x != 3 || z != 3 || y == 0) {
                        helper.setBlock(x, y, z, Blocks.GLASS);
                    }
                }
            }
        }
        helper.setBlock(3, 4, 3, Blocks.WATER);  // the source on top falls down the glass tube
        LivingSalmonEntity[] salmon = new LivingSalmonEntity[1];
        helper.runAtTickTime(20, () -> {
            salmon[0] = helper.spawn(ModEntities.LIVING_SALMON.get(), new Vec3(3.5, 1.1, 3.5));
        });
        helper.runAfterDelay(21, () -> helper.succeedWhen(() -> {
            double y = salmon[0].getY() - helper.absolutePos(BlockPos.ZERO).getY();
            helper.assertTrue(y > 2.6D, "the salmon is at y " + y);
        }));
    }

    /** Lachsrogen hatches two salmon in water. */
    @GameTest(template = "umr_combat_empty")
    public static void salmonRoeHatchesYoungSalmon(GameTestHelper helper) {
        pool(helper, 2);
        int hatched = SalmonRoeItem.hatch(helper.getLevel(), helper.absolutePos(new BlockPos(3, 1, 3)));
        helper.assertTrue(hatched == SalmonRoeItem.HATCH_COUNT, "hatched " + hatched);
        int salmon = helper.getLevel().getEntitiesOfClass(LivingSalmonEntity.class, area(helper)).size();
        helper.assertTrue(salmon == SalmonRoeItem.HATCH_COUNT, "salmon in the water " + salmon);
        helper.succeed();
    }

    /** A player who leaves the pufferfish alone is not stung; a monster makes it blow up and gets pricked. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 200)
    public static void pufferfishSparesPlayersAndGuardsAgainstMonsters(GameTestHelper helper) {
        // a one block wide, three deep well: the pufferfish cannot swim away from the monster
        for (int y = 0; y <= 4; y++) {
            for (int x = 2; x <= 4; x++) {
                for (int z = 2; z <= 4; z++) {
                    helper.setBlock(x, y, z, (x == 3 && z == 3 && y > 0) ? Blocks.WATER : Blocks.GLASS);
                }
            }
        }
        LivingPufferfishEntity puffer = helper.spawn(ModEntities.LIVING_PUFFERFISH.get(), new Vec3(3.5, 1.2, 3.5));
        ServerPlayer swimmer = TestPlayers.vulnerable(helper);
        Vec3 at = helper.absoluteVec(new Vec3(3.5, 2.2, 3.5));
        swimmer.moveTo(at.x, at.y, at.z);
        Zombie[] zombie = new Zombie[1];
        helper.runAtTickTime(40, () -> {
            helper.assertTrue(puffer.getPuffState() == 0, "puffed at a peaceful player: " + puffer.getPuffState());
            puffer.playerTouch(swimmer);
            helper.assertTrue(!swimmer.hasEffect(MobEffects.POISON), "a peaceful player was stung");
            zombie[0] = helper.spawn(EntityType.ZOMBIE, new Vec3(3.5, 2.6, 3.5));
            zombie[0].setNoAi(true);
            zombie[0].setNoGravity(true);
        });
        helper.runAfterDelay(41, () -> helper.succeedWhen(() -> {
            helper.assertTrue(puffer.getPuffState() == 2, "not fully puffed at the zombie: " + puffer.getPuffState());
            helper.assertTrue(zombie[0].hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "the zombie is not pricked yet");
        }));
    }

    /** A player who hits the pufferfish is stung again. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 100)
    public static void pufferfishStingsThePlayerWhoHitIt(GameTestHelper helper) {
        pool(helper, 3);
        LivingPufferfishEntity puffer = helper.spawn(ModEntities.LIVING_PUFFERFISH.get(), new Vec3(2.5, 1.5, 2.5));
        ServerPlayer attacker = TestPlayers.vulnerable(helper);
        Vec3 at = helper.absoluteVec(new Vec3(3.5, 1.2, 2.5));
        attacker.moveTo(at.x, at.y, at.z);
        puffer.hurt(helper.getLevel().damageSources().playerAttack(attacker), 1.0F);
        helper.assertTrue(puffer.isAngryAt(attacker), "angry at the attacker");
        helper.succeedWhen(() -> {
            helper.assertTrue(puffer.getPuffState() > 0, "puffs at the attacker");
            puffer.playerTouch(attacker);
            helper.assertTrue(attacker.hasEffect(MobEffects.POISON), "the attacker is stung");
        });
    }

    /** Shears take a spine every five minutes. */
    @GameTest(template = "umr_combat_empty")
    public static void shearsTakeAPoisonSpine(GameTestHelper helper) {
        pool(helper, 3);
        LivingPufferfishEntity puffer = helper.spawn(ModEntities.LIVING_PUFFERFISH.get(), new Vec3(2.5, 1.5, 2.5));
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SHEARS));
        helper.assertTrue(player.interactOn(puffer, InteractionHand.MAIN_HAND).consumesAction(), "first shear works");
        helper.assertTrue(puffer.shearCooldown() == LivingPufferfishEntity.SHEAR_COOLDOWN, "cooldown " + puffer.shearCooldown());
        int spines = helper.getLevel().getEntitiesOfClass(ItemEntity.class, area(helper), e -> e.getItem().is(ModItems.PUFFER_SPINE.get())).size();
        helper.assertTrue(spines == 1, "spines dropped " + spines);
        helper.assertTrue(!player.interactOn(puffer, InteractionHand.MAIN_HAND).consumesAction(), "second shear right away");
        helper.succeed();
    }

    /** A thrown spine poisons living mobs and slows the undead. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void thrownSpinePoisonsAndSlowsUndead(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
        Pig pig = helper.spawnWithNoFreeWill(EntityType.PIG, 2, 1, 6);
        Zombie zombie = helper.spawnWithNoFreeWill(EntityType.ZOMBIE, 5, 1, 6);
        ServerPlayer thrower = TestPlayers.survival(helper);
        for (net.minecraft.world.entity.LivingEntity target : java.util.List.of(pig, zombie)) {
            PufferSpineProjectile spine = new PufferSpineProjectile(helper.getLevel(), thrower);
            spine.moveTo(target.getX(), target.getY() + 2.5D, target.getZ());
            spine.setDeltaMovement(0.0D, -1.0D, 0.0D);
            helper.getLevel().addFreshEntity(spine);
        }
        float pigHealth = pig.getHealth();
        helper.succeedWhen(() -> {
            helper.assertTrue(pig.getHealth() < pigHealth, "the pig is hit");
            helper.assertTrue(pig.hasEffect(MobEffects.POISON), "the pig is poisoned");
            helper.assertTrue(zombie.hasEffect(MobEffects.MOVEMENT_SLOWDOWN) && !zombie.hasEffect(MobEffects.POISON), "the zombie is slowed");
        });
    }

    /** Lebertran cures Hunger and Poison and gives Regeneration; the spine makes poison arrows. */
    @GameTest(template = "umr_combat_empty")
    public static void codLiverOilAndPoisonArrows(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        player.addEffect(new MobEffectInstance(MobEffects.HUNGER, 600));
        player.addEffect(new MobEffectInstance(MobEffects.POISON, 600));
        ItemStack oil = new ItemStack(ModItems.COD_LIVER_OIL.get());
        oil.finishUsingItem(helper.getLevel(), player);
        helper.assertTrue(!player.hasEffect(MobEffects.HUNGER) && !player.hasEffect(MobEffects.POISON), "hunger and poison cured");
        helper.assertTrue(player.hasEffect(MobEffects.REGENERATION), "regeneration");
        var recipe = helper.getLevel().getRecipeManager()
                .byKey(ResourceLocation.tryBuild("usless_mobs", "poison_arrows_from_puffer_spine")).orElseThrow();
        ItemStack arrows = recipe.getResultItem(helper.getLevel().registryAccess());
        helper.assertTrue(arrows.is(Items.TIPPED_ARROW) && arrows.getCount() == 8, "result " + arrows);
        helper.assertTrue(PotionUtils.getPotion(arrows) == Potions.POISON, "arrows of poison: " + PotionUtils.getPotion(arrows));
        helper.succeed();
    }
}
