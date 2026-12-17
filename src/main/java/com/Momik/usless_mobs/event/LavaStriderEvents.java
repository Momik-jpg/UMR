package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.LivingStriderEntity;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.Items;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Lava Strider rider perks: a rider does not take fire or lava damage, and reeling in a rod during a lava bite
 * lands a catch from the lava fishing table instead of the vanilla retrieve.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class LavaStriderEvents {
    private LavaStriderEvents() {}

    @SubscribeEvent
    public static void onAttack(LivingAttackEvent event) {
        if (event.getEntity().getVehicle() instanceof LivingStriderEntity
                && event.getSource().is(DamageTypeTags.IS_FIRE)) {
            event.getEntity().clearFire();
            event.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void onRightClickItem(PlayerInteractEvent.RightClickItem event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || !event.getItemStack().is(Items.FISHING_ROD)
                || player.fishing == null || !(player.getVehicle() instanceof LivingStriderEntity strider)
                || !strider.isLavaBite()) {
            return;
        }
        if (!strider.reelInLava(player, event.getHand()).isEmpty() || player.fishing == null) {
            event.setCanceled(true);
            event.setCancellationResult(InteractionResult.SUCCESS);
        }
    }
}
