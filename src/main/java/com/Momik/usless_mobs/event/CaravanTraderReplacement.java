package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.CaravanTraderEntity;
import com.Momik.usless_mobs.entity.LivingLlamaEntity;
import com.Momik.usless_mobs.entity.MirrorMageEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import java.util.List;
import javax.annotation.Nullable;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.animal.horse.TraderLlama;
import net.minecraft.world.entity.npc.WanderingTrader;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * The Caravan Trader takes the place of the wandering trader: always in UMR Core, every second time in UMR Complete.
 * Vanilla first spawns the trader and then his llamas, leads and despawn time, so the swap waits for his second tick
 * and takes the llamas along. Named traders stay what they are.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class CaravanTraderReplacement {
    public static final float COMPLETE_SHARE = 0.5F;
    /** One in five arrivals is no trader at all. */
    public static final float FALSE_TRADER_SHARE = 0.2F;
    public static final float CRIA_CHANCE = 0.25F;
    private static final double LLAMA_RANGE = 16.0D;
    private static final int HOME_RADIUS = 16;

    private CaravanTraderReplacement() {}

    @SubscribeEvent
    public static void onTick(LivingEvent.LivingTickEvent event) {
        if (event.getEntity().getType() != EntityType.WANDERING_TRADER || !(event.getEntity() instanceof WanderingTrader trader)
                || !(trader.level() instanceof ServerLevel level) || trader.tickCount < 2
                || trader.getPersistentData().getBoolean(CoreMobReplacement.ROLLED_KEY)) {
            return;
        }
        trader.getPersistentData().putBoolean(CoreMobReplacement.ROLLED_KEY, true);
        if (trader.hasCustomName() || trader.getTags().contains(CoreMobReplacement.NO_REPLACE_TAG) || trader.isPassenger() || trader.isVehicle()
                || trader.isTrading() || UmrEdition.COMPLETE && level.random.nextFloat() >= COMPLETE_SHARE) {
            return;
        }
        // only traders that came by themselves have a despawn time, eggs and commands always give a real one
        if (trader.getDespawnDelay() > 0 && level.getDifficulty() != Difficulty.PEACEFUL && level.random.nextFloat() < FALSE_TRADER_SHARE) {
            replaceWithFalse(level, trader);
            return;
        }
        replace(level, trader);
    }

    /** The Mirror Mage comes in the trader's clothes, without llamas. */
    @Nullable
    public static MirrorMageEntity replaceWithFalse(ServerLevel level, WanderingTrader old) {
        MirrorMageEntity mage = ModEntities.MIRROR_MAGE.get().create(level);
        if (mage == null) {
            return null;
        }
        mage.moveTo(old.getX(), old.getY(), old.getZ(), old.getYRot(), 0.0F);
        mage.finalizeSpawn(level, level.getCurrentDifficultyAt(old.blockPosition()), MobSpawnType.EVENT, null, null);
        mage.disguise();
        if (old.hasRestriction()) {
            mage.restrictTo(old.getRestrictCenter(), HOME_RADIUS);
        }
        level.addFreshEntity(mage);
        for (TraderLlama llama : llamasOf(level, old)) {
            llama.dropLeash(true, false);
            llama.discard();
        }
        old.discard();
        CaravanTraderEntity.callOut(level, mage);
        return mage;
    }

    private static List<TraderLlama> llamasOf(ServerLevel level, WanderingTrader old) {
        return level.getEntitiesOfClass(TraderLlama.class, old.getBoundingBox().inflate(LLAMA_RANGE), llama -> llama.getLeashHolder() == old);
    }

    /** Swaps the trader and the llamas he leads; returns the new trader. */
    @Nullable
    public static CaravanTraderEntity replace(ServerLevel level, WanderingTrader old) {
        CaravanTraderEntity trader = ModEntities.CARAVAN_TRADER.get().create(level);
        if (trader == null) {
            return null;
        }
        CompoundTag tag = old.saveWithoutId(new CompoundTag());
        tag.remove("UUID");
        tag.remove("Offers"); // his own goods, chosen for this place
        tag.remove("Attributes");
        trader.load(tag);
        if (old.hasRestriction()) {
            trader.restrictTo(old.getRestrictCenter(), HOME_RADIUS);
        }
        level.addFreshEntity(trader);
        LivingLlamaEntity mother = null;
        for (TraderLlama oldLlama : llamasOf(level, old)) {
            LivingLlamaEntity llama = ModEntities.LIVING_LLAMA.get().create(level);
            if (llama == null) {
                continue;
            }
            llama.moveTo(oldLlama.getX(), oldLlama.getY(), oldLlama.getZ(), oldLlama.getYRot(), oldLlama.getXRot());
            llama.setVariant(oldLlama.getVariant());
            llama.getPersistentData().putBoolean(CoreMobReplacement.ROLLED_KEY, true);
            level.addFreshEntity(llama);
            llama.joinTrader(trader, trader.getDespawnDelay());
            mother = llama;
            oldLlama.dropLeash(true, false);
            oldLlama.discard();
        }
        if (mother != null && level.random.nextFloat() < CRIA_CHANCE) {
            trader.bringCria(level, mother);
        }
        old.discard();
        trader.announceArrival();
        return trader;
    }
}
