package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.StructureTags;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.monster.ElderGuardian;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * The elder guardian's mining fatigue guards the monument and nothing else: it only strikes players in it or right next
 * to it, runs out about a minute after they leave, and is lifted when the last elder dies.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class ElderGuardianCurse {
    /** Blocks around the monument that count as part of it. */
    public static final int MARGIN = 8;
    /** Reach of an elder that lives outside a monument. */
    public static final double FREE_RANGE = 16.0D;
    /** Every elder renews the curse once in 1200 ticks. */
    public static final int DURATION = 1400;
    private static final int RENEW_BELOW = 1199;
    private static final int AMPLIFIER = 2;
    private static final double MONUMENT_SIZE = 64.0D;

    private ElderGuardianCurse() {}

    /** Curses the players it guards against; returns those who were free of it, who are to see the elder's ghost. */
    public static List<ServerPlayer> curse(ServerLevel level, ElderGuardian elder) {
        List<ServerPlayer> fresh = new ArrayList<>();
        for (ServerPlayer player : List.copyOf(level.players())) {
            if (!player.gameMode.isSurvival() || !reaches(level, elder, player)) {
                continue;
            }
            MobEffectInstance running = player.getEffect(MobEffects.DIG_SLOWDOWN);
            if (running != null && running.getAmplifier() >= AMPLIFIER && !running.endsWithin(RENEW_BELOW)) {
                continue;
            }
            player.addEffect(new MobEffectInstance(MobEffects.DIG_SLOWDOWN, DURATION, AMPLIFIER), elder);
            if (running == null) {
                fresh.add(player);
            }
        }
        return fresh;
    }

    public static boolean reaches(ServerLevel level, ElderGuardian elder, ServerPlayer player) {
        StructureStart monument = level.structureManager().getStructureWithPieceAt(elder.blockPosition(), StructureTags.ON_OCEAN_EXPLORER_MAPS);
        BlockPos pos = player.blockPosition();
        return monument.isValid() ? monument.getBoundingBox().inflatedBy(MARGIN).isInside(pos) : elder.distanceToSqr(player) <= FREE_RANGE * FREE_RANGE;
    }

    @SubscribeEvent
    public static void onDeath(LivingDeathEvent event) {
        if (!(event.getEntity() instanceof ElderGuardian elder) || !(elder.level() instanceof ServerLevel level)
                || !level.getEntitiesOfClass(ElderGuardian.class, elder.getBoundingBox().inflate(MONUMENT_SIZE), e -> e != elder && e.isAlive()).isEmpty()) {
            return;
        }
        for (ServerPlayer player : List.copyOf(level.players())) {
            MobEffectInstance running = player.getEffect(MobEffects.DIG_SLOWDOWN);
            if (running != null && running.getAmplifier() == AMPLIFIER && player.distanceToSqr(elder) < MONUMENT_SIZE * MONUMENT_SIZE) {
                player.removeEffect(MobEffects.DIG_SLOWDOWN);
                CoreAdvancements.grant(player, CoreAdvancements.MONUMENT_FREED);
            }
        }
    }
}
