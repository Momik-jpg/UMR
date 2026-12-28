package com.Momik.usless_mobs.armor;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.effect.GuardCooldown;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModEffects;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.RegistryObject;

/**
 * The emergency guards of the armour: short own effects that only exist while they work, instead of permanent
 * Resistance and Absorption. Shadow Form hides its wearer, the Star Shield takes three hits, Bark Skin holds on.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class ArmorGuards {
    public static final float SHADOW_DAMAGE = 0.6F;
    public static final float STAR_DAMAGE = 0.4F;
    public static final float BARK_DAMAGE = 0.5F;
    public static final int STAR_CHARGES = 3;

    private ArmorGuards() {
    }

    /** Server only: true (and the cooldown starts) when the player is below the health share and the guard is ready. */
    public static boolean trigger(Player player, String cooldownKey, float healthShare, int cooldownTicks, AllegiancePath path) {
        if (player.level().isClientSide || !player.isAlive() || player.getHealth() > player.getMaxHealth() * healthShare
                || !GuardCooldown.isReady(player, cooldownKey)) {
            return false;
        }
        GuardCooldown.start(player, cooldownKey, PathCrownPower.shorten(player, path, cooldownTicks));
        return true;
    }

    /** Shadow Form: less damage, and everything that hunts the wearer loses them once. */
    public static void shadowForm(Player player, int ticks) {
        SlimePowerToggle.applyFiltered(player, ModEffects.SHADOW_FORM.get(), ticks, 0);
        for (Mob mob : player.level().getEntitiesOfClass(Mob.class, player.getBoundingBox().inflate(16.0D),
                mob -> mob.getTarget() == player && mob.getMaxHealth() < 100.0F)) {   // bosses keep their eye on you
            mob.setTarget(null);
        }
        play(player, SoundEvents.ILLUSIONER_MIRROR_MOVE, 0.7F);
    }

    public static void starShield(Player player, int ticks) {
        SlimePowerToggle.applyFiltered(player, ModEffects.STAR_SHIELD.get(), ticks, STAR_CHARGES - 1);
        play(player, SoundEvents.BEACON_ACTIVATE, 1.6F);
    }

    public static void barkSkin(Player player, int ticks) {
        SlimePowerToggle.applyFiltered(player, ModEffects.BARK_SKIN.get(), ticks, 0);
        play(player, SoundEvents.WOOD_PLACE, 0.6F);
    }

    private static void play(Player player, net.minecraft.sounds.SoundEvent sound, float pitch) {
        player.level().playSound(null, player.getX(), player.getY(), player.getZ(), sound, SoundSource.PLAYERS, 0.8F, pitch);
    }

    @SubscribeEvent(priority = EventPriority.LOW)
    public static void onHurt(LivingHurtEvent event) {
        if (!(event.getEntity() instanceof Player player) || player.level().isClientSide || !guardable(event.getSource())) {
            return;
        }
        float amount = event.getAmount();
        if (has(player, ModEffects.SHADOW_FORM)) {
            amount *= SHADOW_DAMAGE;
        }
        if (has(player, ModEffects.BARK_SKIN)) {
            amount *= BARK_DAMAGE;
        }
        if (has(player, ModEffects.STAR_SHIELD)) {
            amount *= STAR_DAMAGE;
            loseCharge(player);
        }
        event.setAmount(amount);
    }

    /** The void, /kill and everything that ignores Resistance ignores the guards as well. */
    private static boolean guardable(DamageSource source) {
        return !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY) && !source.is(DamageTypeTags.BYPASSES_RESISTANCE);
    }

    private static boolean has(Player player, RegistryObject<MobEffect> effect) {
        return EditionRegister.has(effect) && player.hasEffect(effect.get());
    }

    private static void loseCharge(Player player) {
        MobEffect shield = ModEffects.STAR_SHIELD.get();
        MobEffectInstance active = player.getEffect(shield);
        player.removeEffect(shield);
        if (active.getAmplifier() > 0) {
            player.addEffect(new MobEffectInstance(shield, active.getDuration(), active.getAmplifier() - 1, true, false, true));
        }
        play(player, SoundEvents.AMETHYST_BLOCK_CHIME, 0.8F + active.getAmplifier() * 0.3F);
    }
}
