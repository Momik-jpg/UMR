package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.LivingPigEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.goal.target.NonTameRandomTargetGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Wolf;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Places where vanilla asks for exactly its own pig, sheep or rabbit; our kinds are treated the same there. */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class FarmAnimalEvents {
    private FarmAnimalEvents() {}

    /** Wild wolves hunt our sheep and rabbits too. */
    @SubscribeEvent
    public static void onJoinLevel(EntityJoinLevelEvent event) {
        if (!event.getLevel().isClientSide() && event.getEntity() instanceof Wolf wolf && wolf.getType() == EntityType.WOLF) {
            wolf.targetSelector.addGoal(5, new NonTameRandomTargetGoal<>(wolf, Animal.class, false,
                    prey -> prey.getType() == ModEntities.LIVING_SHEEP.get() || prey.getType() == ModEntities.LIVING_RABBIT.get()));
        }
    }

    /** The carrot on a stick speeds up our pig as well (its item only knows minecraft:pig). */
    @SubscribeEvent
    public static void onRightClickItem(PlayerInteractEvent.RightClickItem event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || !event.getItemStack().is(Items.CARROT_ON_A_STICK)
                || !(player.getVehicle() instanceof LivingPigEntity pig) || !pig.boost()) {
            return;
        }
        ItemStack stick = event.getItemStack();
        stick.hurtAndBreak(7, player, rider -> rider.broadcastBreakEvent(event.getHand()));
        if (stick.isEmpty()) {
            player.setItemInHand(event.getHand(), new ItemStack(Items.FISHING_ROD));
        }
        event.setCanceled(true);
        event.setCancellationResult(InteractionResult.SUCCESS);
    }
}
