package net.mysith.event;

import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.Usless_mobs;
import net.minecraftforge.event.entity.EntityAttributeCreationEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.mysith.entity.SoulEndermite;
import net.mysith.entity.VoidReaperEntity;
import net.mysith.registry.ModEntities;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, bus = Mod.EventBusSubscriber.Bus.MOD)
public class CommonModEvents {
    @SubscribeEvent
    public static void onAttributeCreation(EntityAttributeCreationEvent event) {
        event.put(ModEntities.SOUL_ENDERMITE.get(), SoulEndermite.createAttributes().build());
        if (EditionRegister.has(ModEntities.VOID_REAPER)) {
            event.put(ModEntities.VOID_REAPER.get(), VoidReaperEntity.createAttributes().build());
        }
    }
}
