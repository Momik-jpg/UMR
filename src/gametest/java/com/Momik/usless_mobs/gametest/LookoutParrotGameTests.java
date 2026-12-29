package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingParrotEntity;
import com.Momik.usless_mobs.event.ParrotCompanion;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Lookout Parrot: care, young, his place on the shoulder and what he does there. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class LookoutParrotGameTests {
    private LookoutParrotGameTests() {
    }

    private static LivingParrotEntity parrot(GameTestHelper helper, ServerPlayer owner, int x) {
        LivingParrotEntity parrot = helper.spawn(ModEntities.LIVING_PARROT.get(), x, 1, 3);
        parrot.setNoAi(true);
        parrot.tame(owner);
        return parrot;
    }

    /** With a bird of the given type on his shoulder, long enough that vanilla would throw it off. */
    private static ServerPlayer carrier(GameTestHelper helper, EntityType<?> bird) {
        ServerPlayer player = TestPlayers.vulnerable(helper);
        player.setOnGround(true);
        CompoundTag tag = new CompoundTag();
        tag.putString("id", EntityType.getKey(bird).toString());
        tag.putInt("Variant", 2);
        helper.assertTrue(player.setEntityOnShoulder(tag), "the bird sits down");
        return player;
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_lookout_parrot")
    public static void seedsHealAndMelonBreeds(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingParrotEntity one = parrot(helper, player, 3);
        LivingParrotEntity two = parrot(helper, player, 4);
        helper.assertTrue(one.getMaxHealth() == 14.0F, "14 health");
        one.setHealth(5.0F);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT_SEEDS, 3));
        one.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(one.getHealth() == 8.0F && player.getMainHandItem().getCount() == 2, "seeds heal him: " + one.getHealth());
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.MELON_SLICE, 2));
        one.mobInteract(player, InteractionHand.MAIN_HAND);
        two.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(one.isInLove() && one.canMate(two) && player.getMainHandItem().isEmpty(), "melon brings them together");
        one.setVariant(Parrot.Variant.BLUE);
        two.setVariant(Parrot.Variant.BLUE);
        helper.assertTrue(one.getBreedOffspring(helper.getLevel(), two) instanceof LivingParrotEntity chick && chick.isTame() && chick.getVariant() == Parrot.Variant.BLUE,
                "their chick is tame and has their colour");
        one.setAge(-24000);
        helper.assertTrue(one.isBaby() && !one.canSitOnShoulder(), "a chick does not sit on shoulders");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_lookout_parrot", timeoutTicks = 80)
    public static void holdsOnWhereVanillaFallsOff(GameTestHelper helper) {
        ServerPlayer ours = carrier(helper, ModEntities.LIVING_PARROT.get());
        ServerPlayer vanilla = carrier(helper, EntityType.PARROT);
        helper.runAtTickTime(40, () -> {
            ours.hurt(ours.damageSources().generic(), 1.0F);
            vanilla.hurt(vanilla.damageSources().generic(), 1.0F);
            helper.assertTrue(vanilla.getShoulderEntityLeft().isEmpty(), "vanilla's parrot is thrown off by a blow");
            helper.assertTrue(ParrotCompanion.carriesLookout(ours), "ours holds on");
            ours.setShiftKeyDown(true);
            ours.hurt(ours.damageSources().generic(), 1.5F);
            helper.assertTrue(ParrotCompanion.carriesLookout(ours), "also when his owner crouches");
            ours.fallDistance = 0.6F;
            helper.assertTrue(!ParrotCompanion.holdsOn(ours), "but a crouched drop lets him go");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_lookout_parrot")
    public static void warnsOfWhatComesFromBehind(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, 1, 1, 6);
        zombie.setNoAi(true);
        player.setYRot(0.0F); // south, towards the zombie
        zombie.setTarget(player);
        helper.assertTrue(!ParrotCompanion.warn(player), "no word about what he sees himself");
        player.setYRot(180.0F);
        player.setYHeadRot(180.0F);
        helper.assertTrue(ParrotCompanion.threatBehind(player) == zombie && ParrotCompanion.warn(player) && zombie.hasEffect(MobEffects.GLOWING), "a warning, and it glows");
        helper.assertTrue(!ParrotCompanion.warn(player), "but not all the time");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_lookout_parrot")
    public static void pecksTheAttacker(GameTestHelper helper) {
        ServerPlayer player = carrier(helper, ModEntities.LIVING_PARROT.get());
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, 2, 1, 2);
        zombie.setNoAi(true);
        float health = zombie.getHealth();
        player.hurt(player.damageSources().mobAttack(zombie), 2.0F);
        helper.assertTrue(zombie.getHealth() < health && zombie.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "pecked and slowed: " + zombie.getHealth());
        helper.succeed();
    }
}
