package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.LivingTropicalFishEntity;
import java.util.List;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Putzerfisch: a school of {@link LivingTropicalFishEntity#CLEANER_SCHOOL} or more living tropical fish around a
 * swimming player cleans off Poison and Hunger and weakens Mining Fatigue to level I (the elder guardian's curse
 * becomes workable). Checked once a second.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class TropicalFishHandler {
    public static final int INTERVAL = 20;

    private TropicalFishHandler() {
    }

    @SubscribeEvent
    public static void onPlayerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer player) || player.tickCount % INTERVAL != 0) {
            return;
        }
        if (player.isInWater() && LivingTropicalFishEntity.needsCleaning(player)) {
            clean(player);
        }
    }

    /** Cleans the player if a school swims close enough; returns whether it did. */
    public static boolean clean(Player player) {
        List<LivingTropicalFishEntity> school = player.level().getEntitiesOfClass(LivingTropicalFishEntity.class,
                player.getBoundingBox().inflate(LivingTropicalFishEntity.CLEANER_RANGE), f -> f.isAlive() && f.isInWater());
        if (school.size() < LivingTropicalFishEntity.CLEANER_SCHOOL) {
            return false;
        }
        boolean cleaned = player.removeEffect(MobEffects.POISON);
        cleaned |= player.removeEffect(MobEffects.HUNGER);
        MobEffectInstance fatigue = player.getEffect(MobEffects.DIG_SLOWDOWN);
        if (fatigue != null && fatigue.getAmplifier() > 0) {
            int duration = fatigue.getDuration();
            player.removeEffect(MobEffects.DIG_SLOWDOWN);
            player.addEffect(new MobEffectInstance(MobEffects.DIG_SLOWDOWN, duration, 0, fatigue.isAmbient(), fatigue.isVisible(), fatigue.showIcon()));
            cleaned = true;
        }
        if (!cleaned) {
            return false;
        }
        for (LivingTropicalFishEntity fish : school) {
            fish.nibble();
        }
        if (player.level() instanceof ServerLevel server) {
            server.sendParticles(ParticleTypes.BUBBLE, player.getX(), player.getY() + 1.0D, player.getZ(), 12, 0.4D, 0.6D, 0.4D, 0.02D);
        }
        LivingTropicalFishEntity.cleanSound(player);
        CoreAdvancements.grant(player, CoreAdvancements.REEF_CLEANER);
        return true;
    }
}
