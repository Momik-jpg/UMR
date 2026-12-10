package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Strider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;

/**
 * Lava ferry: ridden, it is a quarter faster and catches items around it before the lava burns them (they go
 * straight into the rider's inventory). Sometimes drops magma cream. Vanilla model and textures.
 */
public class LivingStriderEntity extends Strider {
    public static final float RIDDEN_SPEED_BONUS = 1.25F;
    public static final double RESCUE_RADIUS = 6.0D;

    public LivingStriderEntity(EntityType<? extends Strider> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Strider.createAttributes();
    }

    @Override
    protected float getRiddenSpeed(Player rider) {
        return super.getRiddenSpeed(rider) * RIDDEN_SPEED_BONUS;
    }

    @Override
    public void tick() {
        super.tick();
        if (!this.level().isClientSide && this.getControllingPassenger() instanceof Player rider) {
            if (rescueItems(rider) > 0) {
                com.Momik.usless_mobs.event.CoreAdvancements.grant(rider, com.Momik.usless_mobs.event.CoreAdvancements.LAVA_RESCUE);
            }
        }
    }

    /** Items in or falling into lava near the ridden strider go to the rider instead of burning. */
    public int rescueItems(Player rider) {
        if (!(this.level() instanceof ServerLevel level)) {
            return 0;
        }
        AABB area = this.getBoundingBox().inflate(RESCUE_RADIUS, 3.0D, RESCUE_RADIUS);
        int rescued = 0;
        for (ItemEntity item : level.getEntitiesOfClass(ItemEntity.class, area, ItemEntity::isAlive)) {
            boolean lavaRisk = item.isInLava()
                    || level.getFluidState(item.blockPosition()).is(FluidTags.LAVA)
                    || level.getFluidState(item.blockPosition().below()).is(FluidTags.LAVA);
            if (!lavaRisk) {
                continue;
            }
            ItemStack stack = item.getItem().copy();
            int before = stack.getCount();
            rider.getInventory().add(stack);
            if (stack.isEmpty()) {
                item.discard();
            } else {
                item.setItem(stack);
            }
            rescued += before - stack.getCount();
        }
        return rescued;
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        if (recentlyHit && this.random.nextFloat() < 0.25F + 0.05F * looting) {
            this.spawnAtLocation(new ItemStack(Items.MAGMA_CREAM));
        }
    }

    @Override
    public Strider getBreedOffspring(ServerLevel level, net.minecraft.world.entity.AgeableMob partner) {
        Strider baby = ModEntities.LIVING_STRIDER.get().create(level);
        return baby != null ? baby : super.getBreedOffspring(level, partner);
    }
}
