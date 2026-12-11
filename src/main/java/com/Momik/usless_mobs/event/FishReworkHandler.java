package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.LivingCodEntity;
import java.lang.reflect.Field;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.player.ItemFishedEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.util.ObfuscationReflectionHelper;

/**
 * Schwarm-Kabeljau and fishing: a school of {@link LivingCodEntity#SCHOOL_SIZE} or more living cod around the hook
 * makes the fish come twice as fast, and every catch brings a bonus cod (the school gets greedy).
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class FishReworkHandler {
    private static final Field TIME_UNTIL_LURED = ObfuscationReflectionHelper.findField(FishingHook.class, "f_37090_");

    private FishReworkHandler() {
    }

    /** True when enough living cod swim around this hook in the water. */
    public static boolean schoolAtHook(FishingHook hook) {
        return hook != null && hook.isAlive() && hook.level().getFluidState(hook.blockPosition()).is(FluidTags.WATER)
                && LivingCodEntity.schoolAround(hook) >= LivingCodEntity.SCHOOL_SIZE;
    }

    @SubscribeEvent
    public static void onPlayerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer player) || player.tickCount % 2 != 0) {
            return;
        }
        FishingHook hook = player.fishing;
        if (!schoolAtHook(hook)) {
            return;
        }
        try {
            // the hook counts this down by 1 per tick: one extra step every second tick = half the waiting time
            int lured = TIME_UNTIL_LURED.getInt(hook);
            if (lured > 2) {
                TIME_UNTIL_LURED.setInt(hook, lured - 2);
            }
        } catch (IllegalAccessException e) {
            throw new IllegalStateException(e);
        }
    }

    @SubscribeEvent
    public static void onItemFished(ItemFishedEvent event) {
        Player player = event.getEntity();
        FishingHook hook = event.getHookEntity();
        if (player == null || player.level().isClientSide || !schoolAtHook(hook)) {
            return;
        }
        // thrown to the player exactly like the vanilla catch
        ItemEntity bonus = new ItemEntity(hook.level(), hook.getX(), hook.getY(), hook.getZ(), new ItemStack(Items.COD));
        double dx = player.getX() - hook.getX();
        double dy = player.getY() - hook.getY();
        double dz = player.getZ() - hook.getZ();
        bonus.setDeltaMovement(dx * 0.1D, dy * 0.1D + Math.sqrt(Math.sqrt(dx * dx + dy * dy + dz * dz)) * 0.08D, dz * 0.1D);
        hook.level().addFreshEntity(bonus);
        hook.level().addFreshEntity(new ExperienceOrb(hook.level(), player.getX(), player.getY() + 0.5D, player.getZ() + 0.5D, 1));
        CoreAdvancements.grant(player, CoreAdvancements.COD_SCHOOL_CATCH);
    }
}
