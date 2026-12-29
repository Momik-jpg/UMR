package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.StormSteedEntity;
import net.minecraft.world.entity.Mob;
import net.minecraftforge.event.entity.living.LivingChangeTargetEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** The undead take a rider on a Storm Steed for one of their own until he strikes them. */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class StormSteedEvents {
    private StormSteedEvents() {}

    @SubscribeEvent
    public static void onChangeTarget(LivingChangeTargetEvent event) {
        if (event.getNewTarget() != null && event.getEntity() instanceof Mob mob && StormSteedEntity.ignoresRider(mob, event.getNewTarget())) {
            event.setCanceled(true);
        }
    }
}
