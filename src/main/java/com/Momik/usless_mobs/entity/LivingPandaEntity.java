package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModEntities;
import java.util.EnumSet;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.TargetGoal;
import net.minecraft.world.entity.animal.Panda;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;

/**
 * Panda friend: fed with bamboo by a player, it sneezes out a small gift a few seconds later (at most every five
 * minutes) and from then on defends that player against monsters. Tougher than vanilla. Vanilla model and textures.
 */
public class LivingPandaEntity extends Panda {
    public static final String FRIEND_KEY = "UmrPandaFriend";
    private static final String NEXT_GIFT_KEY = "UmrPandaNextGift";
    public static final int GIFT_DELAY_TICKS = 60;
    public static final long GIFT_COOLDOWN_TICKS = 20L * 60L * 5L;
    private int giftTimer;

    public LivingPandaEntity(EntityType<? extends Panda> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Panda.createAttributes()
                .add(Attributes.MAX_HEALTH, 30.0D)
                .add(Attributes.ATTACK_DAMAGE, 7.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.targetSelector.addGoal(1, new DefendFriendGoal(this));
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        boolean bamboo = stack.is(Items.BAMBOO) && !this.isBaby();
        InteractionResult result = super.mobInteract(player, hand);
        if (bamboo && result.consumesAction() && this.level() instanceof ServerLevel level) {
            this.getPersistentData().putUUID(FRIEND_KEY, player.getUUID());
            if (this.getPersistentData().getLong(NEXT_GIFT_KEY) <= level.getGameTime()) {
                this.getPersistentData().putLong(NEXT_GIFT_KEY, level.getGameTime() + GIFT_COOLDOWN_TICKS);
                this.giftTimer = GIFT_DELAY_TICKS;
            }
        }
        return result;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.giftTimer > 0 && !this.level().isClientSide && --this.giftTimer == 0) {
            this.sneeze(true);
            this.spawnAtLocation(rollGift());
            if (this.getPersistentData().hasUUID(FRIEND_KEY) && this.level() instanceof ServerLevel level) {
                Player friend = level.getPlayerByUUID(this.getPersistentData().getUUID(FRIEND_KEY));
                if (friend != null) {
                    com.Momik.usless_mobs.event.CoreAdvancements.grant(friend, com.Momik.usless_mobs.event.CoreAdvancements.PANDA_GIFT);
                }
            }
        }
    }

    /** Mostly jungle things, rarely an emerald; a playful panda finds emeralds twice as often. */
    public ItemStack rollGift() {
        int roll = this.random.nextInt(100);
        int emerald = this.getVariant() == Gene.PLAYFUL ? 14 : 7;
        if (roll < emerald) return new ItemStack(Items.EMERALD);
        if (roll < 35) return new ItemStack(Items.BAMBOO, 4);
        if (roll < 55) return new ItemStack(Items.COCOA_BEANS, 2);
        if (roll < 70) return new ItemStack(Items.GLOW_BERRIES, 2);
        if (roll < 85) return new ItemStack(Items.SLIME_BALL);
        return new ItemStack(Items.MELON_SLICE, 3);
    }

    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingPandaEntity baby = ModEntities.LIVING_PANDA.get().create(level);
        if (baby == null || !(partner instanceof Panda other)) {
            return super.getBreedOffspring(level, partner);
        }
        baby.setMainGene(this.random.nextBoolean() ? this.getMainGene() : other.getHiddenGene());
        baby.setHiddenGene(this.random.nextBoolean() ? this.getHiddenGene() : other.getMainGene());
        return baby;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrGiftTimer", this.giftTimer);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.giftTimer = tag.getInt("UmrGiftTimer");
    }

    private static final class DefendFriendGoal extends TargetGoal {
        private final LivingPandaEntity panda;
        private LivingEntity attacker;

        DefendFriendGoal(LivingPandaEntity panda) {
            super(panda, false);
            this.panda = panda;
            this.setFlags(EnumSet.of(Flag.TARGET));
        }

        @Override
        public boolean canUse() {
            if (!this.panda.getPersistentData().hasUUID(FRIEND_KEY) || !(this.panda.level() instanceof ServerLevel level)) {
                return false;
            }
            UUID friend = this.panda.getPersistentData().getUUID(FRIEND_KEY);
            Player player = level.getPlayerByUUID(friend);
            if (player == null || player.distanceToSqr(this.panda) > 12.0D * 12.0D) {
                return false;
            }
            LivingEntity hurtBy = player.getLastHurtByMob();
            this.attacker = hurtBy instanceof Enemy && hurtBy.isAlive()
                    && player.tickCount - player.getLastHurtByMobTimestamp() < 100 ? hurtBy : null;
            return this.attacker != null;
        }

        @Override
        public void start() {
            this.panda.setTarget(this.attacker);
            super.start();
        }
    }
}
