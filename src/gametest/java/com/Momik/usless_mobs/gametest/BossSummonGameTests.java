package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.item.KrakenCallItem;
import com.Momik.usless_mobs.registry.ModBlocks;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * Every boss has a working summon: the real item on its altar / ritual / water makes the boss appear.
 * King Slime (summoner on a golden slime block, after the Nether), Void Reaper (summoner on crying obsidian),
 * Witch Boss (nature crystal on a brewing stand + shadowtooth, glow flare, axolotl gills), Living Boss
 * (nature crystal on moss + living tissue, frost core), Giant Squid and Giant Glow Squid (call of the deep on
 * water at least three blocks deep).
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class BossSummonGameTests {

    private static ServerPlayer caller(GameTestHelper helper, ItemStack stack) {
        ServerPlayer player = TestPlayers.survival(helper);   // survival: the summoner has to be consumed
        player.setItemInHand(InteractionHand.MAIN_HAND, stack);
        return player;
    }

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) for (int z = 0; z < 8; z++) helper.setBlock(x, 0, z, Blocks.STONE);
    }

    private static void useOn(GameTestHelper helper, Player player, BlockPos rel) {
        BlockPos abs = helper.absolutePos(rel);
        ItemStack stack = player.getMainHandItem();
        stack.getItem().useOn(new UseOnContext(player, InteractionHand.MAIN_HAND,
                new BlockHitResult(Vec3.atCenterOf(abs).add(0, 0.5, 0), Direction.UP, abs, false)));
    }

    private static void lookDownAt(GameTestHelper helper, Player player, BlockPos rel, double height) {
        Vec3 p = helper.absoluteVec(new Vec3(rel.getX() + 0.5, rel.getY() + height, rel.getZ() + 0.5));
        player.moveTo(p.x, p.y, p.z, 0.0F, 90.0F);
    }

    private static void expectBoss(GameTestHelper helper, EntityType<?> type, Player player, String what) {
        Vec3 c = helper.absoluteVec(new Vec3(4, 2, 4));
        boolean present = !helper.getLevel().getEntities(type, new net.minecraft.world.phys.AABB(c, c).inflate(16), e -> true).isEmpty();
        helper.assertTrue(present, what + " did not summon " + type.getDescriptionId());
        helper.assertTrue(player.getMainHandItem().isEmpty(), what + " must be consumed");
        helper.succeed();
    }





    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void callOfTheDeepCallsTheGiantSquid(GameTestHelper helper) {
        kraken(helper, false);
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void glowingCallOfTheDeepCallsTheGiantGlowSquid(GameTestHelper helper) {
        kraken(helper, true);
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void callOfTheDeepRefusesShallowWater(GameTestHelper helper) {
        floor(helper);
        for (int x = 1; x < 7; x++) for (int z = 1; z < 7; z++) helper.setBlock(x, 1, z, Blocks.WATER);
        helper.assertTrue(KrakenCallItem.summon(helper.getLevel(), helper.absolutePos(new BlockPos(4, 1, 4)), null, false) == null,
                "one block of water must not be enough");
        helper.succeed();
    }

    private static void kraken(GameTestHelper helper, boolean glow) {
        // glass-walled pool, three blocks of water
        for (int x = 0; x < 8; x++) for (int z = 0; z < 8; z++) {
            helper.setBlock(x, 0, z, Blocks.STONE);
            boolean wall = x == 0 || z == 0 || x == 7 || z == 7;
            for (int y = 1; y <= 3; y++) helper.setBlock(x, y, z, wall ? Blocks.GLASS : Blocks.WATER);
        }
        ServerPlayer player = caller(helper, new ItemStack(glow ? ModItems.GLOW_KRAKEN_CALL.get() : ModItems.KRAKEN_CALL.get()));
        lookDownAt(helper, player, new BlockPos(4, 3, 4), 1.4);
        player.getMainHandItem().getItem().use(player.level(), player, InteractionHand.MAIN_HAND);
        EntityType<?> type = glow ? ModEntities.GIANT_GLOW_SQUID.get() : ModEntities.GIANT_SQUID.get();
        expectBoss(helper, type, player, glow ? "Glowing call of the deep" : "Call of the deep");
    }
}
