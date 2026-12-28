package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import javax.annotation.Nullable;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDamageEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** What the Lookout Parrot does for the player whose shoulder he sits on (or near whom he flies). */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class ParrotCompanion {
    public static final int WATCH_INTERVAL = 10;
    public static final double PARROT_RANGE = 16.0D;
    public static final double WARN_RANGE = 18.0D;
    /** Ticks between two warnings, and between two pecks. */
    public static final int COOLDOWN = 200;
    public static final float PECK_DAMAGE = 2.0F;
    private static final double PECK_RANGE = 4.0D;
    private static final String WARNED = "UmrParrotWarned";
    private static final String PECKED = "UmrParrotPecked";

    private ParrotCompanion() {}

    public static boolean isLookout(CompoundTag shoulder) {
        return ModEntities.LIVING_PARROT.getId().toString().equals(shoulder.getString("id"));
    }

    public static boolean carriesLookout(Player player) {
        return isLookout(player.getShoulderEntityLeft()) || isLookout(player.getShoulderEntityRight());
    }

    /** Vanilla throws the birds off at every jump, blow and puddle; ours holds on until his owner drops while crouching. */
    public static boolean holdsOn(Player player) {
        return carriesLookout(player) && !player.isDeadOrDying() && !player.isSleeping() && !player.isSpectator()
                && !(player.isShiftKeyDown() && player.fallDistance > 0.0F);
    }

    @SubscribeEvent
    public static void onPlayerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase == TickEvent.Phase.END && event.player instanceof ServerPlayer player && player.tickCount % WATCH_INTERVAL == 0
                && carriesLookout(player)) {
            warn(player);
        }
    }

    /** Warns of the nearest monster that is after the player from outside his view; true if there was one. */
    public static boolean warn(ServerPlayer player) {
        if (cooling(player, WARNED)) {
            return false;
        }
        Mob threat = threatBehind(player);
        if (threat == null) {
            return false;
        }
        cool(player, WARNED);
        threat.addEffect(new MobEffectInstance(MobEffects.GLOWING, 80, 0, false, false));
        player.level().playSound(null, player.blockPosition(), ModSounds.LOOKOUT_PARROT_ALARM.get(), SoundSource.NEUTRAL, 0.9F, 1.1F);
        player.displayClientMessage(Component.translatable("message.usless_mobs.parrot_warning", threat.getDisplayName()), true);
        CoreAdvancements.grant(player, CoreAdvancements.LOOKOUT_PARROT_WARNING);
        return true;
    }

    @Nullable
    public static Mob threatBehind(Player player) {
        Vec3 view = player.getViewVector(1.0F).multiply(1.0D, 0.0D, 1.0D).normalize();
        Mob nearest = null;
        double closest = WARN_RANGE * WARN_RANGE;
        for (Mob mob : player.level().getEntitiesOfClass(Mob.class, player.getBoundingBox().inflate(WARN_RANGE, 8.0D, WARN_RANGE),
                mob -> mob.isAlive() && mob.getTarget() == player)) {
            double distance = mob.distanceToSqr(player);
            Vec3 way = mob.position().subtract(player.position()).multiply(1.0D, 0.0D, 1.0D).normalize();
            if (distance < closest && way.dot(view) < 0.3D) {
                nearest = mob;
                closest = distance;
            }
        }
        return nearest;
    }

    /** From the shoulder he pecks whoever strikes his owner at close range. */
    @SubscribeEvent
    public static void onDamage(LivingDamageEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || !(event.getSource().getEntity() instanceof LivingEntity attacker) || attacker == player
                || !carriesLookout(player) || attacker.distanceToSqr(player) > PECK_RANGE * PECK_RANGE || cooling(player, PECKED)) {
            return;
        }
        cool(player, PECKED);
        attacker.hurt(player.damageSources().thorns(player), PECK_DAMAGE);
        attacker.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1), player);
        player.level().playSound(null, attacker.blockPosition(), ModSounds.LOOKOUT_PARROT_PECK.get(), SoundSource.NEUTRAL, 0.9F, 1.2F);
    }

    private static boolean cooling(Player player, String key) {
        long until = player.getPersistentData().getLong(key);
        long now = player.level().getGameTime();
        return until > now && until <= now + COOLDOWN; // another world's clock may run behind
    }

    private static void cool(Player player, String key) {
        player.getPersistentData().putLong(key, player.level().getGameTime() + COOLDOWN);
    }
}
