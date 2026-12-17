package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Phantom;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.living.LivingDropsEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * The phantom rework (vanilla phantom, no new entity): a fair, visible swoop, and the Nightmare Phantom that hunts
 * players who stay awake far too long. Beating a Nightmare Phantom counts as a night of sleep.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class PhantomReworkHandler {
    public static final String NIGHTMARE_KEY = "UmrNightmare";
    private static final String NEXT_WARNING_KEY = "UmrSwoopWarnAt";
    /** Six nights without sleep (vanilla phantoms start after three). */
    public static final int NIGHTMARE_REST_TICKS = 6 * 24000;
    private static final float NIGHTMARE_CHANCE = 0.35F;
    public static final double NIGHTMARE_HEALTH = 34.0D;
    private static final int NIGHTMARE_EXTRA_SIZE = 2;

    private PhantomReworkHandler() {}

    public static boolean isNightmare(Phantom phantom) {
        return phantom.getPersistentData().getBoolean(NIGHTMARE_KEY);
    }

    /** Turns a phantom into a Nightmare Phantom: bigger (so it hits harder), more health, a name. */
    public static void makeNightmare(Phantom phantom) {
        phantom.getPersistentData().putBoolean(NIGHTMARE_KEY, true);
        phantom.setPhantomSize(Math.max(phantom.getPhantomSize(), 0) + NIGHTMARE_EXTRA_SIZE);
        if (phantom.getAttribute(Attributes.MAX_HEALTH) != null) {
            phantom.getAttribute(Attributes.MAX_HEALTH).setBaseValue(NIGHTMARE_HEALTH);
        }
        phantom.setHealth(phantom.getMaxHealth());
        phantom.setCustomName(Component.translatable("entity.usless_mobs.nightmare_phantom"));
    }

    /**
     * Rolled when a phantom first joins the world: the vanilla phantom spawner calls finalizeSpawn directly, so
     * Forge's FinalizeSpawn event never sees it. Phantoms loaded from disk keep what they are.
     */
    @SubscribeEvent
    public static void onJoinLevel(EntityJoinLevelEvent event) {
        if (!(event.getEntity() instanceof Phantom phantom) || event.loadedFromDisk()
                || !(event.getLevel() instanceof ServerLevel level) || isNightmare(phantom)) {
            return;
        }
        Player player = level.getNearestPlayer(phantom, 64.0D);
        if (player instanceof ServerPlayer serverPlayer && !serverPlayer.isCreative() && !serverPlayer.isSpectator()
                && serverPlayer.getStats().getValue(Stats.CUSTOM.get(Stats.TIME_SINCE_REST)) >= NIGHTMARE_REST_TICKS
                && phantom.getRandom().nextFloat() < NIGHTMARE_CHANCE) {
            makeNightmare(phantom);
        }
    }

    /** Before a swoop the phantom screeches and glows, and it trails sparks while it dives: it never hits unseen. */
    @SubscribeEvent
    public static void onLivingTick(LivingEvent.LivingTickEvent event) {
        if (!(event.getEntity() instanceof Phantom phantom) || !(phantom.level() instanceof ServerLevel level)) {
            return;
        }
        LivingEntity target = phantom.getTarget();
        if (target == null || !isSwoopingAt(phantom, target)) {
            return;
        }
        boolean nightmare = isNightmare(phantom);
        if (phantom.tickCount % 2 == 0) {
            level.sendParticles(nightmare ? ParticleTypes.SCULK_SOUL : ParticleTypes.END_ROD,
                    phantom.getX(), phantom.getY(0.5D), phantom.getZ(), 2, 0.25D, 0.1D, 0.25D, 0.0D);
        }
        long now = level.getGameTime();
        if (phantom.getPersistentData().getLong(NEXT_WARNING_KEY) > now) {
            return;
        }
        phantom.getPersistentData().putLong(NEXT_WARNING_KEY, now + 60L);
        phantom.addEffect(new MobEffectInstance(MobEffects.GLOWING, 40, 0, false, false));
        level.playSound(null, phantom.blockPosition(), SoundEvents.PHANTOM_SWOOP, SoundSource.HOSTILE,
                2.0F, nightmare ? 0.6F : 0.85F);
    }

    /** Diving towards the target: moving down and towards it, from up to 24 blocks away. */
    public static boolean isSwoopingAt(Phantom phantom, LivingEntity target) {
        Vec3 motion = phantom.getDeltaMovement();
        if (motion.y > -0.12D || phantom.distanceToSqr(target) > 24.0D * 24.0D) {
            return false;
        }
        Vec3 toTarget = target.position().subtract(phantom.position());
        return toTarget.lengthSqr() > 1.0E-4D && motion.normalize().dot(toTarget.normalize()) > 0.6D;
    }

    /** A Nightmare Phantom's bite darkens the view for a moment. */
    @SubscribeEvent
    public static void onLivingHurt(LivingHurtEvent event) {
        if (event.getSource().getEntity() instanceof Phantom phantom && isNightmare(phantom)
                && event.getEntity() instanceof Player player) {
            player.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 60, 0), phantom);
        }
    }

    /** Beating your own nightmare counts as a night of sleep: no more phantoms until you stay awake again. */
    @SubscribeEvent
    public static void onLivingDeath(LivingDeathEvent event) {
        if (event.getEntity() instanceof Phantom phantom && isNightmare(phantom)
                && event.getSource().getEntity() instanceof ServerPlayer player) {
            player.resetStat(Stats.CUSTOM.get(Stats.TIME_SINCE_REST));
            player.displayClientMessage(Component.translatable("entity.usless_mobs.nightmare_phantom.rested"), true);
        }
    }

    @SubscribeEvent
    public static void onLivingDrops(LivingDropsEvent event) {
        if (!(event.getEntity() instanceof Phantom phantom) || !isNightmare(phantom) || !event.isRecentlyHit()) {
            return;
        }
        int count = 1 + phantom.getRandom().nextInt(2 + Math.max(0, event.getLootingLevel()));
        event.getDrops().add(new ItemEntity(phantom.level(), phantom.getX(), phantom.getY(), phantom.getZ(),
                new ItemStack(Items.PHANTOM_MEMBRANE, count)));
    }
}
