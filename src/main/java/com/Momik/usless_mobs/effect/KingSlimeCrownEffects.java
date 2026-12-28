package com.Momik.usless_mobs.effect;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.armor.ArmorGuards;
import com.Momik.usless_mobs.entity.KingSlimeEntity;
import com.Momik.usless_mobs.registry.ModEffects;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * The King crowns: Golden Flow, item magnetism, obedient slimes and a push for whoever hits the wearer. No Speed, Jump
 * Boost or Resistance: the strength of the slime set is its ability (ArmorAbilities) and its armour.
 */
public final class KingSlimeCrownEffects {

    // Per-tick dedup marker so wearing the crown in both helmet AND curio slot
    // doesn't apply the heal twice or stack buffs.
    private static final String LAST_TICK_KEY = "UslessMobs_KingCrown_LastTick";
    private static final String NEXT_PUSH_TICK_KEY = "UslessMobs_KingCrown_NextPushTick";
    private static final String NEXT_GUARD_TICK_KEY = "UslessMobs_KingCrown_NextGuardTick";

    /**
     * Configurable tier — controls effect strength so the netherite-upgrade crown
     * can reuse the same apply() logic with stronger values.
     */
    public static final class Tier {
        public final int healInterval;
        public final float healAmount;
        public final float guardThreshold;
        public final int guardCooldown;
        public final double auraRadius;
        public final double magnetRadius;
        public final double magnetPullStrength;
        public final boolean lavaImmunity;
        public final boolean witherImmunity;

        public Tier(int healInterval, float healAmount,
                    float guardThreshold, int guardCooldown,
                    double auraRadius, double magnetRadius, double magnetPullStrength,
                    boolean lavaImmunity, boolean witherImmunity) {
            this.healInterval = healInterval;
            this.healAmount = healAmount;
            this.guardThreshold = guardThreshold;
            this.guardCooldown = guardCooldown;
            this.auraRadius = auraRadius;
            this.magnetRadius = magnetRadius;
            this.magnetPullStrength = magnetPullStrength;
            this.lavaImmunity = lavaImmunity;
            this.witherImmunity = witherImmunity;
        }
    }

    public static final Tier STANDARD = new Tier(
            120, // heal every 6s, only when wounded
            0.5F,
            0.30F,  // guard at 30% HP
            900,    // 45s cooldown
            4.0D,
            3.5D, 0.10D,
            false, false
    );

    public static final Tier NETHERITE = new Tier(
            100, // heal every 5s, only when wounded
            0.75F,
            0.40F,  // guard at 40% HP
            700,    // 35s cooldown
            5.5D,
            5.5D, 0.14D,
            true, true   // fire safety + periodic wither cleanse
    );

    private KingSlimeCrownEffects() {}

    public static void apply(Player player) {
        apply(player, STANDARD);
    }

    private static void applyFiltered(Player player, MobEffect effect, int duration, int amplifier) {
        SlimePowerToggle.applyFiltered(player, effect, duration, amplifier);
    }

    public static boolean isCrownActive(Player player) {
        CompoundTag data = player.getPersistentData();
        if (!data.contains(LAST_TICK_KEY)) {
            return false;
        }
        int lastAppliedTick = data.getInt(LAST_TICK_KEY);
        return lastAppliedTick == player.tickCount || lastAppliedTick == player.tickCount - 1;
    }

    public static void apply(Player player, Tier tier) {
        if (SlimePowerToggle.areEffectsDisabled(player)) {
            return;
        }

        CompoundTag data = player.getPersistentData();
        int now = player.tickCount;
        if (data.contains(LAST_TICK_KEY) && data.getInt(LAST_TICK_KEY) == now) {
            return;
        }
        data.putInt(LAST_TICK_KEY, now);

        player.fallDistance = Math.min(player.fallDistance, tier == NETHERITE ? 2.0F : 3.0F);
        if (tier.lavaImmunity && player.isOnFire()) {
            player.clearFire();
        }

        applyFiltered(player, ModEffects.GOLDEN_FLOW.get(), 60, 0);
        // Netherite tier: the crown shakes off Wither now and then instead of being immune to it.
        if (tier.witherImmunity && now % 80 == 0 && player.hasEffect(MobEffects.WITHER)) {
            player.removeEffect(MobEffects.WITHER);
        }

        if (!player.onGround() && player.isShiftKeyDown() && player.getDeltaMovement().y < -0.08D) {
            Vec3 movement = player.getDeltaMovement();
            player.setDeltaMovement(movement.x, -0.12D, movement.z);
            player.fallDistance = 0.0F;
            player.hasImpulse = true;
        }

        if (now % tier.healInterval == 0 && player.getHealth() < player.getMaxHealth() * 0.75F) {
            player.heal(tier.healAmount);
        }

        // Emergency guard: Golden Flow II (III with the netherite crown) for eight seconds.
        if (ArmorGuards.trigger(player, NEXT_GUARD_TICK_KEY, tier.guardThreshold, tier.guardCooldown, AllegiancePath.NONE)) {
            applyFiltered(player, ModEffects.GOLDEN_FLOW.get(), 160, tier == NETHERITE ? 2 : 1);
        }

        // Royal comfort: trims exhaustion occasionally, instead of deleting all hunger cost every tick.
        if (now % 40 == 0 && player.getFoodData().getExhaustionLevel() > 2.0F) {
            player.getFoodData().setExhaustion(0F);
        }

        tickItemMagnetism(player, now, tier);
        tickRoyalAura(player, now, tier);
        emitCrownParticles(player, now);
    }

    private static void tickItemMagnetism(Player player, int tick, Tier tier) {
        if (!(player.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        // Run every 2 ticks for perf; items still feel snappy.
        if (tick % 2 != 0) {
            return;
        }

        AABB pullArea = player.getBoundingBox().inflate(tier.magnetRadius);
        for (ItemEntity item : serverLevel.getEntitiesOfClass(ItemEntity.class, pullArea,
                ie -> ie.isAlive() && !ie.hasPickUpDelay())) {
            Vec3 toPlayer = player.position().add(0.0D, 0.5D, 0.0D).subtract(item.position());
            double dist = toPlayer.length();
            if (dist < 1.2D || dist > tier.magnetRadius) {
                continue;
            }
            Vec3 pull = toPlayer.normalize().scale(tier.magnetPullStrength);
            item.setDeltaMovement(item.getDeltaMovement().add(pull));
            item.hasImpulse = true;
        }
    }

    private static void tickRoyalAura(Player player, int tick, Tier tier) {
        if (!(player.level() instanceof ServerLevel serverLevel)) {
            return;
        }

        AABB aura = player.getBoundingBox().inflate(tier.auraRadius);

        if (tick % 20 == 0) {
            for (Slime slime : serverLevel.getEntitiesOfClass(Slime.class, aura, slime -> slime.isAlive() && !(slime instanceof KingSlimeEntity))) {
                if (slime.getTarget() == player) {
                    slime.setTarget(null);
                }
            }
        }
    }

    /** Whoever strikes the crown bearer in melee is thrown back, at most once every three seconds. */
    public static void answerHit(Player player, LivingEntity attacker) {
        if (attacker instanceof KingSlimeEntity || !GuardCooldown.isReady(player, NEXT_PUSH_TICK_KEY)) {
            return;
        }
        GuardCooldown.start(player, NEXT_PUSH_TICK_KEY, 60);
        Vec3 away = attacker.position().subtract(player.position()).multiply(1.0D, 0.0D, 1.0D);
        away = away.lengthSqr() < 1.0E-4D ? new Vec3(0.0D, 0.0D, 1.0D) : away.normalize();
        attacker.knockback(0.9D, -away.x, -away.z);
        if (player.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ParticleTypes.ITEM_SLIME, attacker.getX(), attacker.getY(0.5D), attacker.getZ(),
                    8, 0.3D, 0.3D, 0.3D, 0.02D);
        }
    }

    /** A drop of nectar now and then; it falls at shoulder height, never in front of the eyes. */
    private static void emitCrownParticles(Player player, int tick) {
        if (tick % 40 == 0 && player.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ParticleTypes.FALLING_NECTAR,
                    player.getX(), player.getY(0.75D), player.getZ(), 1, 0.35D, 0.05D, 0.35D, 0.0D);
        }
    }
}
