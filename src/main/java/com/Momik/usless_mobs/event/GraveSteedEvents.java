package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.GraveSteedEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import javax.annotation.Nullable;
import net.minecraft.server.TickTask;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.entity.living.MobEffectEvent;
import net.minecraftforge.event.entity.living.MobSpawnEvent;
import net.minecraftforge.eventbus.api.Event;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Brings the Grave Steed into the world, under a zombie, and spares its rider the hunger of rotten flesh. */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class GraveSteedEvents {
    /** Share of the zombies that come up under the open night sky on horseback. */
    public static final float RIDER_SHARE = 0.025F;

    private GraveSteedEvents() {}

    @SubscribeEvent
    public static void onFinalizeSpawn(MobSpawnEvent.FinalizeSpawn event) {
        if (event.getSpawnType() != MobSpawnType.NATURAL || event.getEntity().getType() != EntityType.ZOMBIE
                || !(event.getEntity() instanceof Zombie zombie) || !(zombie.level() instanceof ServerLevel level)
                || level.random.nextFloat() >= RIDER_SHARE) {
            return;
        }
        // whether he is a baby or rides a chicken is only decided after this event
        level.getServer().tell(new TickTask(level.getServer().getTickCount(), () -> {
            if (level.canSeeSky(zombie.blockPosition())) {
                mount(level, zombie);
            }
        }));
    }

    /** Puts a grown zombie on a steed; null if he is no rider. */
    @Nullable
    public static GraveSteedEntity mount(ServerLevel level, Zombie zombie) {
        if (!zombie.isAlive() || !zombie.isAddedToWorld() || zombie.isBaby() || zombie.isPassenger()) {
            return null;
        }
        GraveSteedEntity steed = ModEntities.GRAVE_STEED.get().create(level);
        if (steed == null) {
            return null;
        }
        steed.moveTo(zombie.getX(), zombie.getY(), zombie.getZ(), zombie.getYRot(), 0.0F);
        if (!level.noCollision(steed)) {
            return null;
        }
        steed.finalizeSpawn(level, level.getCurrentDifficultyAt(zombie.blockPosition()), MobSpawnType.JOCKEY, null, null);
        steed.setAge(0);
        level.addFreshEntity(steed);
        zombie.startRiding(steed, true);
        return steed;
    }

    @SubscribeEvent
    public static void onEffect(MobEffectEvent.Applicable event) {
        if (event.getEffectInstance().getEffect() == MobEffects.HUNGER && event.getEntity() instanceof Player rider
                && rider.getVehicle() instanceof GraveSteedEntity) {
            event.setResult(Event.Result.DENY);
        }
    }
}
