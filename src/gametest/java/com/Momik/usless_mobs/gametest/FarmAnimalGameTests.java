package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.BabyShape;
import com.Momik.usless_mobs.entity.UmrBlockbenchMob;
import com.Momik.usless_mobs.entity.LivingChickenEntity;
import com.Momik.usless_mobs.entity.LivingCowEntity;
import com.Momik.usless_mobs.entity.LivingPigEntity;
import com.Momik.usless_mobs.entity.LivingRabbitEntity;
import com.Momik.usless_mobs.entity.LivingSheepEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Silverfish;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The farm animal rework: truffles, bell and manure, winter wool and rams, roosters, rabbit friends. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class FarmAnimalGameTests {
    private FarmAnimalGameTests() {
    }

    private static int itemsNear(GameTestHelper helper, Animal animal, net.minecraft.world.item.Item item) {
        return helper.getLevel().getEntitiesOfClass(ItemEntity.class, animal.getBoundingBox().inflate(5.0D), e -> e.getItem().is(item))
                .stream().mapToInt(e -> e.getItem().getCount()).sum();
    }

    /** Roosters and rams are chosen by UUID: draws new ones until the animal is what the test needs. */
    private static void reroll(java.util.function.BooleanSupplier wanted, Animal animal) {
        for (int i = 0; i < 200 && !wanted.getAsBoolean(); i++) {
            animal.setUUID(UUID.randomUUID());
        }
    }

    private static LivingChickenEntity chicken(GameTestHelper helper, boolean rooster, double x, double z) {
        LivingChickenEntity chicken = ModEntities.LIVING_CHICKEN.get().create(helper.getLevel());
        reroll(() -> chicken.isRooster() == rooster, chicken);
        var at = helper.absoluteVec(new net.minecraft.world.phys.Vec3(x, 1, z));
        chicken.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        helper.getLevel().addFreshEntity(chicken);
        return chicken;
    }

    private static LivingSheepEntity sheep(GameTestHelper helper, boolean ram, double x, double z) {
        LivingSheepEntity sheep = ModEntities.LIVING_SHEEP.get().create(helper.getLevel());
        reroll(() -> sheep.isRam() == ram, sheep);
        var at = helper.absoluteVec(new net.minecraft.world.phys.Vec3(x, 1, z));
        sheep.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        helper.getLevel().addFreshEntity(sheep);
        return sheep;
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm", timeoutTicks = 400)
    public static void fedPigDigsUpATruffleBesideATree(GameTestHelper helper) {
        for (int x = 0; x < 6; x++) {
            for (int z = 0; z < 6; z++) {
                helper.setBlock(x, 0, z, Blocks.GRASS_BLOCK);
            }
        }
        helper.setBlock(3, 1, 3, Blocks.OAK_LOG);
        for (int side = 1; side <= 5; side++) { // a small pen, or the pig may wander off the soil
            for (int y = 1; y <= 2; y++) {
                helper.setBlock(side, y, 1, Blocks.GLASS);
                helper.setBlock(side, y, 5, Blocks.GLASS);
                helper.setBlock(1, y, side, Blocks.GLASS);
                helper.setBlock(5, y, side, Blocks.GLASS);
            }
        }
        LivingPigEntity pig = helper.spawn(ModEntities.LIVING_PIG.get(), 2, 1, 3);
        helper.assertTrue(pig.smellTruffles(null), "the fed pig starts searching");
        helper.assertFalse(pig.smellTruffles(null), "it searches once at a time");
        helper.succeedWhen(() -> helper.assertTrue(itemsNear(helper, pig, ModItems.TRUFFLE.get()) == 1, "no truffle yet"));
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm")
    public static void pigsHaveLittersOfOurKind(GameTestHelper helper) {
        LivingPigEntity one = helper.spawn(ModEntities.LIVING_PIG.get(), 2, 1, 2);
        LivingPigEntity two = helper.spawn(ModEntities.LIVING_PIG.get(), 3, 1, 2);
        one.spawnChildFromBreeding(helper.getLevel(), two);
        List<LivingPigEntity> piglets = helper.getLevel().getEntitiesOfClass(LivingPigEntity.class, one.getBoundingBox().inflate(4.0D), LivingPigEntity::isBaby);
        helper.assertTrue(piglets.size() == 2 || piglets.size() == 3, "litter of " + piglets.size());
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm")
    public static void cowWearsABellAndGivesItBack(GameTestHelper helper) {
        LivingCowEntity cow = helper.spawn(ModEntities.LIVING_COW.get(), 2, 1, 2);
        LivingCowEntity other = helper.spawn(ModEntities.LIVING_COW.get(), 4, 1, 4);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BELL));
        cow.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(cow.hasBell() && player.getMainHandItem().isEmpty(), "the bell hangs on the cow");
        helper.assertTrue(cow.herd().contains(other), "the other cow belongs to the herd");
        player.setShiftKeyDown(true);
        cow.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(!cow.hasBell() && player.getMainHandItem().is(Items.BELL), "the bell comes back");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm")
    public static void fedCowManuresCrops(GameTestHelper helper) {
        helper.setBlock(3, 0, 2, Blocks.FARMLAND);
        helper.setBlock(3, 1, 2, Blocks.WHEAT);
        LivingCowEntity cow = helper.spawn(ModEntities.LIVING_COW.get(), 2, 1, 2);
        cow.setNoAi(true);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT, 3));
        cow.mobInteract(player, InteractionHand.MAIN_HAND);
        int manure = cow.getManure();
        helper.assertTrue(manure > 0, "feeding fills the manure");
        helper.assertTrue(cow.manureCrops(helper.getLevel()), "found the crop");
        int age = helper.getBlockState(new BlockPos(3, 1, 2)).getValue(CropBlock.AGE);
        helper.assertTrue(age == 1 && cow.getManure() == manure - 1, "crop age " + age);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm")
    public static void grazingSheepGrowsWinterWool(GameTestHelper helper) {
        LivingSheepEntity sheep = sheep(helper, false, 2.5, 2.5);
        sheep.setNoAi(true);
        sheep.setColor(DyeColor.BROWN);
        for (int meal = 0; meal < LivingSheepEntity.MEALS_FOR_WINTER_WOOL; meal++) {
            helper.assertFalse(sheep.hasWinterWool(), "too early at meal " + meal);
            sheep.ate();
        }
        helper.assertTrue(sheep.hasWinterWool() && !sheep.canFreeze(), "thick fleece keeps the cold out");
        int wool = sheep.onSheared(null, new ItemStack(Items.SHEARS), helper.getLevel(), sheep.blockPosition(), 0).stream()
                .filter(stack -> stack.is(Items.BROWN_WOOL)).mapToInt(ItemStack::getCount).sum();
        helper.assertTrue(wool >= 3 && wool <= 6, "winter wool " + wool);
        helper.assertTrue(sheep.isSheared() && !sheep.hasWinterWool(), "shorn");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm", timeoutTicks = 200)
    public static void ramDefendsTheFlock(GameTestHelper helper) {
        LivingSheepEntity ewe = sheep(helper, false, 1.5, 1.5);
        sheep(helper, true, 4.5, 4.5);
        ewe.setNoAi(true);
        Zombie zombie = helper.spawnWithNoFreeWill(EntityType.ZOMBIE, 2, 1, 3);
        ewe.hurt(helper.getLevel().damageSources().mobAttack(zombie), 1.0F);
        helper.succeedWhen(() -> helper.assertTrue(zombie.getHealth() < zombie.getMaxHealth(), "the ram has not hit yet"));
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm", timeoutTicks = 100)
    public static void roosterAlarmWeakensTheUndead(GameTestHelper helper) {
        LivingChickenEntity rooster = chicken(helper, true, 1.5, 1.5);
        rooster.setNoAi(true);
        Zombie zombie = helper.spawnWithNoFreeWill(EntityType.ZOMBIE, 4, 1, 4);
        rooster.crow();
        helper.assertTrue(zombie.hasEffect(MobEffects.WEAKNESS) && zombie.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "the crow weakens the zombie");
        rooster.eggTime = 1;
        LivingChickenEntity hen = chicken(helper, false, 3.5, 1.5);
        hen.eggTime = 1;
        helper.runAtTickTime(20, () -> {
            helper.assertTrue(itemsNear(helper, rooster, Items.EGG) == 1, "one egg, from the hen only");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm", timeoutTicks = 300)
    public static void henPecksSilverfish(GameTestHelper helper) {
        chicken(helper, false, 2.5, 2.5);
        Silverfish silverfish = EntityType.SILVERFISH.create(helper.getLevel());
        silverfish.addTag(com.Momik.usless_mobs.event.CoreMobReplacement.NO_REPLACE_TAG);
        var at = helper.absoluteVec(new net.minecraft.world.phys.Vec3(4.5, 1, 4.5));
        silverfish.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        silverfish.setNoAi(true);
        helper.getLevel().addFreshEntity(silverfish);
        helper.succeedWhen(() -> helper.assertTrue(silverfish.getHealth() < silverfish.getMaxHealth(), "the hen has not pecked yet"));
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_farm")
    public static void rabbitFriendStaysWarnsAndDigs(GameTestHelper helper) {
        LivingRabbitEntity rabbit = helper.spawn(ModEntities.LIVING_RABBIT.get(), 2, 1, 2);
        helper.assertTrue(rabbit.getMaxHealth() == 8.0F, "rabbit health " + rabbit.getMaxHealth());
        rabbit.causeFallDamage(6.0F, 1.0F, helper.getLevel().damageSources().fall());
        helper.assertTrue(rabbit.getHealth() == rabbit.getMaxHealth(), "a six block hop costs nothing");
        ServerPlayer player = TestPlayers.survival(helper);
        for (int i = 0; i < 200 && !rabbit.isFriendly(); i++) {
            rabbit.setInLoveTime(0);
            rabbit.setAge(0);
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.CARROT));
            rabbit.mobInteract(player, InteractionHand.MAIN_HAND);
        }
        helper.assertTrue(rabbit.isFriendly() && rabbit.isPersistenceRequired(), "carrots make a friend");
        player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        rabbit.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(rabbit.isStaying(), "the friend waits when told to");
        Zombie zombie = helper.spawnWithNoFreeWill(EntityType.ZOMBIE, 5, 1, 5);
        helper.assertTrue(rabbit.thump(helper.getLevel()) >= 1 && zombie.hasEffect(MobEffects.GLOWING), "the thump marks the zombie");
        rabbit.dropDugItem(helper.getLevel());
        helper.assertTrue(!helper.getLevel().getEntitiesOfClass(ItemEntity.class, rabbit.getBoundingBox().inflate(3.0D)).isEmpty(), "dug nothing up");
        helper.succeed();
    }

    /** Every kind breeds its own kind, never a vanilla animal. */
    @GameTest(template = "umr_combat_empty", batch = "umr_farm")
    public static void youngAreOfOurKind(GameTestHelper helper) {
        for (var type : List.of(ModEntities.LIVING_PIG.get(), ModEntities.LIVING_COW.get(), ModEntities.LIVING_SHEEP.get(),
                ModEntities.LIVING_CHICKEN.get(), ModEntities.LIVING_RABBIT.get())) {
            Animal one = (Animal) type.create(helper.getLevel());
            Animal two = (Animal) type.create(helper.getLevel());
            var at = helper.absoluteVec(new net.minecraft.world.phys.Vec3(2.5, 1, 2.5));
            one.moveTo(at);
            two.moveTo(at);
            var young = one.getBreedOffspring(helper.getLevel(), two);
            helper.assertTrue(young != null && young.getType() == type, "young of " + type);
        }
        helper.succeed();
    }

    /** Young animals have their own proportions, and the body sinks by exactly what the legs lose. */
    @GameTest(template = "umr_combat_empty", batch = "umr_baby_shapes")
    public static void youngHaveTheirOwnShape(GameTestHelper helper) {
        for (var type : List.of(ModEntities.LIVING_COW, ModEntities.LIVING_SHEEP, ModEntities.LIVING_PIG, ModEntities.LIVING_RABBIT, ModEntities.LIVING_LLAMA,
                ModEntities.LIVING_POLAR_BEAR, ModEntities.LIVING_PANDA, ModEntities.LIVING_OCELOT, ModEntities.STORM_STEED,
                ModEntities.LIVING_WOLF, ModEntities.LIVING_MOOSHROOM, ModEntities.GRAVE_STEED)) {
            BabyShape shape = ((UmrBlockbenchMob) type.get().create(helper.getLevel())).umrBabyShape();
            helper.assertTrue(shape.head() > 1.0F && Math.abs(shape.scaleOf("head")[0] * shape.neck() - shape.head()) < 0.001F, type.getId() + " needs a larger head");
            float[] leg = shape.scaleOf("leg_front_left");
            float lost = leg == null ? 0.0F : shape.hip() * (1.0F - leg[1]);
            helper.assertTrue(Math.abs(shape.drop() - lost) < 0.001F && shape.scaleOf("leg_front_left_lower") == null, type.getId() + " must stand on the ground");
        }
        helper.succeed();
    }
}
