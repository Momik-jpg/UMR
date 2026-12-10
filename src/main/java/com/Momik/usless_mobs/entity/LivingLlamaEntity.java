package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModEntities;
import java.util.UUID;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.TargetGoal;
import net.minecraft.world.entity.animal.horse.Llama;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

import java.util.EnumSet;

/**
 * Caravan llama: always the full 15 chest slots, its spit slows and stings (see LlamaReworkHandler), and a tamed
 * llama spits at monsters that attack its owner. Vanilla model and textures.
 */
public class LivingLlamaEntity extends Llama {
    public static final int CHEST_COLUMNS = 5;

    public LivingLlamaEntity(EntityType<? extends Llama> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Llama.createAttributes().add(Attributes.FOLLOW_RANGE, 24.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.targetSelector.addGoal(1, new DefendOwnerGoal(this));
    }

    /** Every caravan llama carries the most a llama can: 15 slots with a chest. */
    @Override
    public int getInventoryColumns() {
        return this.hasChest() ? CHEST_COLUMNS : 0;
    }

    @Override
    protected Llama makeNewLlama() {
        Llama baby = ModEntities.LIVING_LLAMA.get().create(this.level());
        return baby != null ? baby : super.makeNewLlama();
    }

    /** The monster that last hurt the owner, close enough to spit at. */
    static LivingEntity ownerAttacker(LivingLlamaEntity llama) {
        UUID owner = llama.getOwnerUUID();
        if (!llama.isTamed() || owner == null || !(llama.level() instanceof ServerLevel level)) {
            return null;
        }
        Player player = level.getPlayerByUUID(owner);
        if (player == null || player.distanceToSqr(llama) > 20.0D * 20.0D) {
            return null;
        }
        LivingEntity attacker = player.getLastHurtByMob();
        return attacker instanceof Enemy && attacker.isAlive() && attacker.distanceToSqr(llama) < 16.0D * 16.0D
                && player.tickCount - player.getLastHurtByMobTimestamp() < 100 ? attacker : null;
    }

    private static final class DefendOwnerGoal extends TargetGoal {
        private final LivingLlamaEntity llama;
        private LivingEntity attacker;

        DefendOwnerGoal(LivingLlamaEntity llama) {
            super(llama, false);
            this.llama = llama;
            this.setFlags(EnumSet.of(Flag.TARGET));
        }

        @Override
        public boolean canUse() {
            this.attacker = ownerAttacker(this.llama);
            return this.attacker != null;
        }

        @Override
        public void start() {
            this.llama.setTarget(this.attacker);
            super.start();
        }
    }
}
