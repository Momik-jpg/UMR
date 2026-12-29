package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.animal.sniffer.Sniffer;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * A fed sniffer picks up the next scent at once instead of resting for eight minutes. What it digs up depends on the
 * biome ({@code data/minecraft/loot_tables/gameplay/sniffer_digging.json}).
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class SnifferScent {
    private SnifferScent() {}

    @SubscribeEvent
    public static void onFeed(PlayerInteractEvent.EntityInteract event) {
        if (!(event.getTarget() instanceof Sniffer sniffer) || sniffer.isBaby() || !sniffer.isFood(event.getItemStack())) {
            return;
        }
        if (event.getLevel().isClientSide) {
            return; // only the server knows whether it rests
        }
        if (!sniffer.getBrain().hasMemoryValue(MemoryModuleType.SNIFF_COOLDOWN)) {
            return;
        }
        sniffer.getBrain().eraseMemory(MemoryModuleType.SNIFF_COOLDOWN);
        Player player = event.getEntity();
        if (sniffer.getAge() == 0 && sniffer.canFallInLove()) {
            return; // vanilla takes the seed for breeding
        }
        if (!player.getAbilities().instabuild) {
            event.getItemStack().shrink(1);
        }
        sniffer.level().playSound(null, sniffer, ModSounds.SNIFFER_SCENT.get(), sniffer.getSoundSource(), 1.0F, 1.0F);
        event.setCancellationResult(InteractionResult.SUCCESS);
        event.setCanceled(true);
    }
}
