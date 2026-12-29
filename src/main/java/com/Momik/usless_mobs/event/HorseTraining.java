package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.GraveSteedEntity;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.Locale;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Horses, donkeys and mules keep their looks but lose their old faults: they swim with a rider instead of sinking under
 * him, none is born hopeless, and golden food trains them up to the best a horse can be.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class HorseTraining {
    public static final double MAX_HEALTH = 30.0D;
    public static final double MAX_SPEED = 0.3375D;
    public static final double MAX_JUMP = 1.0D;
    public static final double MIN_HEALTH = 20.0D;
    /** Faster than a sprinting player. */
    public static final double MIN_SPEED = 0.175D;
    public static final double MIN_JUMP = 0.6D;
    /** Share of the way from the worst to the best horse that one meal is worth. */
    public static final double CARROT = 0.04D;
    public static final double APPLE = 0.12D;
    private static final double BLOCKS_PER_SECOND = 42.16D;

    private HorseTraining() {}

    public static boolean isHorse(Entity entity) {
        EntityType<?> type = entity.getType();
        return type == EntityType.HORSE || type == EntityType.DONKEY || type == EntityType.MULE;
    }

    // ------------------------------------------------------------------ swimming

    @SubscribeEvent
    public static void onTick(LivingEvent.LivingTickEvent event) {
        if (event.getEntity() instanceof AbstractHorse horse && (isHorse(horse) || horse instanceof GraveSteedEntity) && horse.isInWater() && horse.isControlledByLocalInstance()
                && horse.getControllingPassenger() instanceof Player && horse.getFluidHeight(FluidTags.WATER) > horse.getBbHeight() * 0.5D) {
            horse.setDeltaMovement(horse.getDeltaMovement().add(0.0D, 0.04D, 0.0D));
        }
    }

    // ------------------------------------------------------------------ birth

    @SubscribeEvent
    public static void onJoin(EntityJoinLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel && !event.loadedFromDisk() && event.getEntity() instanceof AbstractHorse horse && isHorse(horse)) {
            raiseToFloor(horse);
        }
    }

    public static void raiseToFloor(AbstractHorse horse) {
        boolean healthy = horse.getHealth() >= horse.getMaxHealth();
        atLeast(horse, Attributes.MAX_HEALTH, MIN_HEALTH);
        if (healthy) {
            horse.setHealth(horse.getMaxHealth());
        }
        if (horse.getType() == EntityType.HORSE) { // donkeys and mules have fixed or inherited values
            atLeast(horse, Attributes.MOVEMENT_SPEED, MIN_SPEED);
            atLeast(horse, Attributes.JUMP_STRENGTH, MIN_JUMP);
        }
    }

    private static void atLeast(AbstractHorse horse, Attribute attribute, double floor) {
        AttributeInstance value = horse.getAttribute(attribute);
        if (value != null && value.getBaseValue() < floor) {
            value.setBaseValue(floor);
        }
    }

    // ------------------------------------------------------------------ training

    @SubscribeEvent
    public static void onFeed(PlayerInteractEvent.EntityInteract event) {
        ItemStack stack = event.getItemStack();
        double gain = stack.is(Items.GOLDEN_CARROT) ? CARROT : stack.is(Items.GOLDEN_APPLE) || stack.is(Items.ENCHANTED_GOLDEN_APPLE) ? APPLE : 0.0D;
        if (gain == 0.0D || !(event.getTarget() instanceof AbstractHorse horse) || !isHorse(horse) || !horse.isTamed() || horse.isBaby()
                || horse.isVehicle() || event.getEntity().isSecondaryUseActive() || !canImprove(horse)) {
            return;
        }
        Player player = event.getEntity();
        if (!event.getLevel().isClientSide) {
            train(horse, gain);
            horse.heal(stack.is(Items.GOLDEN_CARROT) ? 4.0F : 10.0F);
            if (horse.getAge() == 0 && !horse.isInLove()) {
                horse.setInLove(player); // as in vanilla
            }
            if (!player.getAbilities().instabuild) {
                stack.shrink(1);
            }
            horse.level().playSound(null, horse, ModSounds.HORSE_TRAIN.get(), horse.getSoundSource(), 0.8F, 1.0F);
            player.displayClientMessage(describe(horse), true);
            CoreAdvancements.grant(player, CoreAdvancements.HORSE_TRAINED);
        }
        event.setCancellationResult(InteractionResult.sidedSuccess(event.getLevel().isClientSide));
        event.setCanceled(true);
    }

    public static boolean canImprove(AbstractHorse horse) {
        return horse.getAttributeBaseValue(Attributes.MAX_HEALTH) < MAX_HEALTH || horse.getAttributeBaseValue(Attributes.MOVEMENT_SPEED) < MAX_SPEED
                || horse.getAttributeBaseValue(Attributes.JUMP_STRENGTH) < MAX_JUMP;
    }

    /** Vanilla's ranges: health 15 to 30, speed 0.1125 to 0.3375, jump strength 0.4 to 1. */
    public static void train(AbstractHorse horse, double share) {
        gain(horse, Attributes.MAX_HEALTH, share * 15.0D, MAX_HEALTH);
        gain(horse, Attributes.MOVEMENT_SPEED, share * 0.225D, MAX_SPEED);
        gain(horse, Attributes.JUMP_STRENGTH, share * 0.6D, MAX_JUMP);
    }

    private static void gain(AbstractHorse horse, Attribute attribute, double amount, double best) {
        AttributeInstance value = horse.getAttribute(attribute);
        if (value != null && value.getBaseValue() < best) {
            value.setBaseValue(Math.min(best, value.getBaseValue() + amount));
        }
    }

    private static Component describe(AbstractHorse horse) {
        return Component.translatable("message.usless_mobs.horse_trained", number(horse.getAttributeBaseValue(Attributes.MAX_HEALTH) / 2.0D),
                number(horse.getAttributeBaseValue(Attributes.MOVEMENT_SPEED) * BLOCKS_PER_SECOND),
                number(jumpHeight(horse.getAttributeBaseValue(Attributes.JUMP_STRENGTH))));
    }

    /** Height in blocks that a jump strength reaches (a fit to vanilla's gravity and drag). */
    public static double jumpHeight(double strength) {
        return -0.1817584952D * strength * strength * strength + 3.689713992D * strength * strength + 2.128599134D * strength - 0.343930367D;
    }

    private static String number(double value) {
        return String.format(Locale.ROOT, "%.1f", value);
    }
}
