package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.RunAroundLikeCrazyGoal;
import net.minecraft.world.entity.animal.horse.ZombieHorse;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Grave Steed, the UMR rework of the zombie horse, which vanilla never spawns. Zombies ride it at night
 * ({@code GraveSteedEvents}); without its rider it can be broken in, rotten flesh feeds and heals it, it is faster at
 * night, and in its saddle rotten flesh turns nobody's stomach.
 */
public class GraveSteedEntity extends ZombieHorse implements UmrBlockbenchMob {
    public static final float FLESH_HEAL = 4.0F;
    public static final int FLESH_TEMPER = 10;
    public static final double NIGHT_SPEED = 0.25D;
    private static final UUID NIGHT_ID = UUID.fromString("7d9e6a34-4b0f-4a63-8e02-90c1c4f0d6b8");
    private static final BabyShape BABY = new BabyShape(1.22F, 0.78F, 0.9F, 1.14F, 14.75F, 0.0F);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public GraveSteedEntity(EntityType<? extends ZombieHorse> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return ZombieHorse.createAttributes().add(Attributes.MAX_HEALTH, 25.0D).add(Attributes.MOVEMENT_SPEED, 0.225D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        // it bucks under players who want to break it in, not under the dead who ride it
        this.goalSelector.removeAllGoals(goal -> goal instanceof RunAroundLikeCrazyGoal);
        this.goalSelector.addGoal(1, new RunAroundLikeCrazyGoal(this, 1.2D) {
            @Override
            public boolean canUse() {
                return GraveSteedEntity.this.getFirstPassenger() instanceof Player && super.canUse();
            }
        });
        this.goalSelector.addGoal(0, new FloatGoal(this));
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level() instanceof ServerLevel level && this.tickCount % 20 == 0) {
            this.setNightSpeed(level.isNight());
        }
    }

    public void setNightSpeed(boolean night) {
        AttributeInstance speed = this.getAttribute(Attributes.MOVEMENT_SPEED);
        if (night != (speed.getModifier(NIGHT_ID) != null)) {
            speed.removeModifier(NIGHT_ID);
            if (night) {
                speed.addTransientModifier(new AttributeModifier(NIGHT_ID, "UMR night gallop", NIGHT_SPEED, AttributeModifier.Operation.MULTIPLY_TOTAL));
            }
        }
    }

    // ------------------------------------------------------------------ care, taming

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        boolean hurt = this.getHealth() < this.getMaxHealth();
        if (stack.is(Items.ROTTEN_FLESH) && (hurt || !this.isTamed() && this.getTemper() < this.getMaxTemper())) {
            if (!this.level().isClientSide) {
                this.heal(FLESH_HEAL);
                if (!this.isTamed()) {
                    this.modifyTemper(FLESH_TEMPER);
                }
                this.playSound(ModSounds.GRAVE_STEED_EAT.get(), 0.8F, 0.8F);
                if (!player.getAbilities().instabuild) {
                    stack.shrink(1);
                }
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        if (!this.isTamed() && !this.isBaby() && !this.isVehicle()) { // vanilla lets nobody on
            this.doPlayerRide(player);
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    @Override
    public boolean tameWithName(Player player) {
        boolean tamed = super.tameWithName(player);
        CoreAdvancements.grant(player, CoreAdvancements.GRAVE_STEED_TAMED);
        return tamed;
    }

    /** Wild ones vanish like the zombies that brought them. */
    @Override
    public boolean removeWhenFarAway(double distance) {
        return !this.isTamed() && !this.isSaddled() && !this.hasCustomName() && !this.isLeashed();
    }

    @Override
    public void setStanding(boolean standing) {
        if (standing && !this.isStanding() && !this.level().isClientSide) {
            this.triggerAnim(ACTION, "rear");
        }
        super.setStanding(standing);
    }

    @Nullable
    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob partner) {
        return ModEntities.GRAVE_STEED.get().create(level);
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "grave_steed";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"rear", "graze"};
    }

    @Override
    public boolean umrHasOptionalBones() {
        return true;
    }

    @Override
    public boolean umrShowBone(String bone) {
        return !bone.equals("saddle") || this.isSaddled();
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 3.0D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 0.990D : "run".equals(clip) ? 5.480D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return this.isVehicle() ? 0.0F : 0.7F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        if (action.equals("saddle")) {
            this.equipSaddle(null);
            return true;
        }
        return false;
    }

    /** Foal: long legs, short neck. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
