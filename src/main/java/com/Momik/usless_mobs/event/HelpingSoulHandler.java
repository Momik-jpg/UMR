package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.HelpingAllayEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.Locale;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.animal.allay.Allay;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public class HelpingSoulHandler {
    private static final String HELPED_KEY = "UslessMobsHelpingSoulGiven";
    private static final String OWNER_KEY = "UslessMobsHelpingSoulOwner";
    private static final String SUPPORT_UNTIL_KEY = "UslessMobsHelpingSoulSupportUntil";
    /** Set on an allay once it has given a Helping Soul, so re-bonding the same allay gives none. */
    public static final String REWARDED_KEY = "UslessMobsHelpingSoulRewarded";

    private HelpingSoulHandler() {
    }

    @SubscribeEvent
    public static void onAllayTick(LivingEvent.LivingTickEvent event) {
        if (!(event.getEntity() instanceof Allay allay) || !(allay.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        if (allay instanceof HelpingAllayEntity) {
            return;
        }
        if (!allay.getPersistentData().getBoolean(HELPED_KEY) || !allay.getPersistentData().hasUUID(OWNER_KEY)) {
            return;
        }
        convertToHelpingAllay(
                serverLevel,
                allay,
                allay.getPersistentData().getUUID(OWNER_KEY),
                allay.getPersistentData().getLong(SUPPORT_UNTIL_KEY));
    }

    @SubscribeEvent
    public static void onAllayInteract(PlayerInteractEvent.EntityInteract event) {
        if (!(event.getTarget() instanceof Allay allay)) {
            return;
        }
        Player player = event.getEntity();
        InteractionHand hand = event.getHand();
        ItemStack stack = player.getItemInHand(hand);
        boolean amethyst = stack.is(ModItems.HELPING_AMETHYST.get());
        boolean flare = stack.is(ModItems.GLOW_FLARE.get());

        if (allay instanceof HelpingAllayEntity helpingAllay) {
            if (amethyst || flare) {
                if (!player.level().isClientSide && player.level() instanceof ServerLevel serverLevel) {
                    feedHelpingAllay(serverLevel, helpingAllay, player, stack, amethyst);
                }
                cancel(event);
            } else if (stack.isEmpty() && player.isShiftKeyDown()
                    && helpingAllay.ownerId().filter(player.getUUID()::equals).isPresent()) {
                if (!player.level().isClientSide) {
                    showRemaining(helpingAllay, player);
                }
                cancel(event);
            }
            return;
        }
        if (!amethyst || allay.getPersistentData().getBoolean(HELPED_KEY)) {
            return;
        }

        if (!player.level().isClientSide && player.level() instanceof ServerLevel serverLevel) {
            long supportUntil = serverLevel.getGameTime() + HelpingAllayEntity.BOND_TICKS;
            HelpingAllayEntity helpingAllay = convertToHelpingAllay(serverLevel, allay, player.getUUID(), supportUntil);
            if (helpingAllay == null) {
                return;
            }
            if (!player.getAbilities().instabuild) {
                stack.shrink(1);
            }
            bonded(serverLevel, helpingAllay, player);
        }
        cancel(event);
    }

    /**
     * A Helping Amethyst or a Glow Flare on a Helping Allay. A wild one (from Core's allay replacement), an expired one
     * or the player's own takes it; one still singing for somebody else refuses.
     */
    public static boolean feedHelpingAllay(ServerLevel serverLevel, HelpingAllayEntity allay, Player player, ItemStack stack,
            boolean amethyst) {
        long now = serverLevel.getGameTime();
        boolean mine = allay.ownerId().filter(player.getUUID()::equals).isPresent();
        if (allay.isSupporting(now) && !mine) {
            player.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.taken")
                    .withStyle(ChatFormatting.GRAY), true);
            return false;
        }
        if (!amethyst && !allay.isSupporting(now) && allay.ownerId().isEmpty()) {
            // a Glow Flare only keeps an existing song going; the first bond needs a Helping Amethyst
            player.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.needs_amethyst")
                    .withStyle(ChatFormatting.GRAY), true);
            return false;
        }
        if (allay.remainingSupport(now) >= HelpingAllayEntity.MAX_SUPPORT_TICKS - 20L) {
            player.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.full")
                    .withStyle(ChatFormatting.GRAY), true);
            return false;
        }
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        boolean fresh = !allay.isSupporting(now);
        allay.extendSupport(player.getUUID(), now, amethyst ? HelpingAllayEntity.BOND_TICKS : HelpingAllayEntity.FLARE_TICKS);
        allay.setCustomName(Component.translatable("entity.usless_mobs.helping_allay"));
        allay.setPersistenceRequired();
        if (fresh && amethyst) {
            bonded(serverLevel, allay, player);
        } else {
            serverLevel.sendParticles(ParticleTypes.GLOW,
                    allay.getX(), allay.getY(0.8D), allay.getZ(),
                    18, 0.25D, 0.25D, 0.25D, 0.02D);
            serverLevel.playSound(null, allay.blockPosition(), ModSounds.HELPING_ALLAY_BOND.get(), SoundSource.NEUTRAL, 0.8F, 1.35F);
            player.displayClientMessage(Component.translatable("item.usless_mobs.helping_soul.extended")
                    .withStyle(ChatFormatting.AQUA), true);
        }
        if (allay.remainingSupport(now) >= HelpingAllayEntity.MAX_SUPPORT_TICKS - 20L && player instanceof ServerPlayer serverPlayer) {
            HelpingAllayAdvancements.grant(serverPlayer, HelpingAllayAdvancements.LONG_SONG);
        }
        return true;
    }

    /** A new bond: the allay gives a Helping Soul, but only the first time it bonds with anyone. */
    private static void bonded(ServerLevel serverLevel, HelpingAllayEntity helpingAllay, Player player) {
        if (!helpingAllay.getPersistentData().getBoolean(REWARDED_KEY)) {
            helpingAllay.getPersistentData().putBoolean(REWARDED_KEY, true);
            ItemStack reward = new ItemStack(ModItems.HELPING_SOUL.get());
            if (!player.getInventory().add(reward)) {
                player.drop(reward, false);
            }
            player.displayClientMessage(Component.translatable("item.usless_mobs.helping_soul.received")
                    .withStyle(ChatFormatting.AQUA), true);
            CoreAdvancements.grant(player, CoreAdvancements.HELPING_ALLAY);
        } else {
            player.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.bonded")
                    .withStyle(ChatFormatting.AQUA), true);
        }
        serverLevel.sendParticles(ParticleTypes.NOTE,
                helpingAllay.getX(), helpingAllay.getY(0.8D), helpingAllay.getZ(),
                12, 0.25D, 0.25D, 0.25D, 0.0D);
        serverLevel.playSound(null, helpingAllay.blockPosition(), ModSounds.HELPING_ALLAY_BOND.get(), SoundSource.NEUTRAL, 0.9F, 1.25F);
    }

    private static void showRemaining(HelpingAllayEntity allay, Player player) {
        long ticks = allay.remainingSupport(player.level().getGameTime());
        if (ticks <= 0L) {
            player.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.support_ended")
                    .withStyle(ChatFormatting.GRAY), true);
            return;
        }
        long seconds = ticks / 20L;
        player.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.remaining",
                String.format(Locale.ROOT, "%d:%02d", seconds / 60L, seconds % 60L))
                .withStyle(ChatFormatting.AQUA), true);
    }

    private static void cancel(PlayerInteractEvent.EntityInteract event) {
        event.setCancellationResult(InteractionResult.SUCCESS);
        event.setCanceled(true);
    }

    public static HelpingAllayEntity convertToHelpingAllay(
            ServerLevel serverLevel,
            Allay allay,
            UUID owner,
            long supportUntil) {
        HelpingAllayEntity replacement = ModEntities.HELPING_ALLAY.get().create(serverLevel);
        if (replacement == null) {
            return null;
        }
        copyAllayState(allay, replacement);
        replacement.bind(owner, supportUntil);
        replacement.setCustomName(Component.translatable("entity.usless_mobs.helping_allay"));
        replacement.setPersistenceRequired();
        if (!serverLevel.addFreshEntity(replacement)) {
            return null;
        }
        allay.discard();
        return replacement;
    }

    private static void copyAllayState(Allay source, HelpingAllayEntity target) {
        target.moveTo(source.getX(), source.getY(), source.getZ(), source.getYRot(), source.getXRot());
        target.setYHeadRot(source.getYHeadRot());
        target.setYBodyRot(source.yBodyRot);
        target.setDeltaMovement(source.getDeltaMovement());
        target.setHealth(source.getHealth());
        target.setCustomName(source.getCustomName());
        target.setCustomNameVisible(source.isCustomNameVisible());
        target.setNoAi(source.isNoAi());
        target.setSilent(source.isSilent());
        target.setNoGravity(source.isNoGravity());
        target.setInvulnerable(source.isInvulnerable());
        target.setGlowingTag(source.isCurrentlyGlowing());
        target.setItemInHand(InteractionHand.MAIN_HAND, source.getItemInHand(InteractionHand.MAIN_HAND).copy());
        target.getPersistentData().merge(source.getPersistentData().copy());
        if (source.isPersistenceRequired()) {
            target.setPersistenceRequired();
        }
    }
}
