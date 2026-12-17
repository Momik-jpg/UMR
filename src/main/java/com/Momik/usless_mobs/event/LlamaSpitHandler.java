package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.LivingLlamaEntity;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.projectile.LlamaSpit;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** A Caravan Llama's spit stings (+2 damage) and slows the target (Slowness II, 3 s). */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class LlamaSpitHandler {
    public static final float EXTRA_DAMAGE = 2.0F;

    private LlamaSpitHandler() {}

    @SubscribeEvent
    public static void onLivingHurt(LivingHurtEvent event) {
        if (event.getSource().getDirectEntity() instanceof LlamaSpit spit && spit.getOwner() instanceof LivingLlamaEntity llama) {
            event.setAmount(event.getAmount() + EXTRA_DAMAGE);
            event.getEntity().addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1), llama);
        }
    }
}
