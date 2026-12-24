package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.allegiance.AllegianceStage;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.effect.GuardCooldown;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** What a player has reached on the paths must survive death, the End and a new login. */
@GameTestHolder(Usless_mobs.MODID)
@PrefixGameTestTemplate(false)
public class PlayerProgressGameTests {
    private static final String ARENA = "corrupted_silverfish_arena";

    @GameTest(template = ARENA, timeoutTicks = 20)
    public static void pathAndTrialSurviveDeathButSoulStacksDoNot(GameTestHelper helper) {
        ServerPlayer dead = TestPlayers.survival(helper);
        AllegianceUtil.setIfUnset(dead, AllegiancePath.LIVING);
        AllegianceUtil.setStage(dead, AllegianceStage.PATH_CHOSEN);
        AllegianceUtil.incrementPathKills(dead);
        dead.getPersistentData().putInt("MysithSoulStacks", 7);

        ServerPlayer respawned = TestPlayers.survival(helper);
        MinecraftForge.EVENT_BUS.post(new PlayerEvent.Clone(respawned, dead, true));
        helper.assertTrue(AllegianceUtil.hasPath(respawned, AllegiancePath.LIVING), "the path is chosen for good");
        helper.assertTrue(AllegianceUtil.getStage(respawned) == AllegianceStage.PATH_CHOSEN, "the trial goes on");
        helper.assertTrue(AllegianceUtil.getPathKills(respawned) == 1, "trial kills are kept");
        helper.assertTrue(respawned.getPersistentData().getInt("MysithSoulStacks") == 0, "soul stacks end with the death");

        ServerPlayer backFromTheEnd = TestPlayers.survival(helper);
        MinecraftForge.EVENT_BUS.post(new PlayerEvent.Clone(backFromTheEnd, dead, false));
        helper.assertTrue(backFromTheEnd.getPersistentData().getInt("MysithSoulStacks") == 7, "leaving the End costs nothing");
        helper.succeed();
    }

    @GameTest(template = ARENA, timeoutTicks = 20)
    public static void aGuardCooldownEndsAlsoAfterANewLogin(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        player.tickCount = 500_000;
        GuardCooldown.start(player, "umr_test_guard", 10);
        helper.assertFalse(GuardCooldown.isReady(player, "umr_test_guard"), "the cooldown runs");
        player.tickCount = 0; // a new login starts counting again
        helper.runAfterDelay(11, () -> {
            helper.assertTrue(GuardCooldown.isReady(player, "umr_test_guard"), "ten ticks later it is over");
            helper.succeed();
        });
    }
}
