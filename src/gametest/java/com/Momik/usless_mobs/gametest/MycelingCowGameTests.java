package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingMooshroomEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.animal.MushroomCow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Myceling Cow: shears take her mushrooms, not her kind. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class MycelingCowGameTests {
    private MycelingCowGameTests() {
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_myceling_cow")
    public static void staysAMooshroomWhenShorn(GameTestHelper helper) {
        LivingMooshroomEntity cow = helper.spawn(ModEntities.LIVING_MOOSHROOM.get(), 3, 1, 3);
        cow.setVariant(MushroomCow.MushroomType.BROWN);
        ServerPlayer player = TestPlayers.survival(helper);
        helper.assertTrue(cow.isShearable(new ItemStack(Items.SHEARS), helper.getLevel(), cow.blockPosition()), "full grown she can be shorn");
        List<ItemStack> mushrooms = cow.onSheared(player, new ItemStack(Items.SHEARS), helper.getLevel(), cow.blockPosition(), 0);
        helper.assertTrue(mushrooms.size() == 5 && mushrooms.stream().allMatch(stack -> stack.is(Items.BROWN_MUSHROOM)), "five brown mushrooms: " + mushrooms);
        helper.assertTrue(cow.isAlive() && cow.getStage() == 0 && !cow.readyForShearing(), "she is still there, bare");
        CompoundTag tag = cow.saveWithoutId(new CompoundTag());
        LivingMooshroomEntity loaded = ModEntities.LIVING_MOOSHROOM.get().create(helper.getLevel());
        loaded.load(tag);
        helper.assertTrue(loaded.getStage() == 0 && loaded.getVariant() == MushroomCow.MushroomType.BROWN, "and stays bare after a reload");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BONE_MEAL, 5));
        for (int i = 0; i < 3; i++) {
            cow.mobInteract(player, InteractionHand.MAIN_HAND);
        }
        helper.assertTrue(cow.readyForShearing() && player.getMainHandItem().getCount() == 2, "three bone meal bring them back");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_myceling_cow")
    public static void plantsOnlyAFewOnMycelium(GameTestHelper helper) {
        for (BlockPos pos : BlockPos.betweenClosed(1, 0, 1, 6, 0, 6)) {
            helper.setBlock(pos, Blocks.MYCELIUM);
        }
        LivingMooshroomEntity cow = helper.spawn(ModEntities.LIVING_MOOSHROOM.get(), 1, 1, 1);
        cow.setNoAi(true);
        int planted = 0;
        for (BlockPos pos : BlockPos.betweenClosed(1, 1, 1, 6, 1, 6)) {
            var at = helper.absoluteVec(net.minecraft.world.phys.Vec3.atBottomCenterOf(pos));
            cow.moveTo(at.x, at.y, at.z);
            planted += cow.plant(helper.getLevel()) ? 1 : 0;
        }
        helper.assertTrue(planted == 4, "four around her are enough: " + planted);
        for (BlockPos pos : BlockPos.betweenClosed(1, 0, 1, 6, 1, 6)) {
            helper.setBlock(pos, pos.getY() == 0 ? Blocks.STONE : Blocks.AIR);
        }
        helper.assertTrue(!cow.plant(helper.getLevel()), "nothing grows on stone");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_myceling_cow")
    public static void calfIsAMycelingCow(GameTestHelper helper) {
        LivingMooshroomEntity one = helper.spawn(ModEntities.LIVING_MOOSHROOM.get(), 3, 1, 3);
        LivingMooshroomEntity two = helper.spawn(ModEntities.LIVING_MOOSHROOM.get(), 4, 1, 3);
        helper.assertTrue(one.getBreedOffspring(helper.getLevel(), two) instanceof LivingMooshroomEntity, "her calf is one too");
        helper.succeed();
    }
}
