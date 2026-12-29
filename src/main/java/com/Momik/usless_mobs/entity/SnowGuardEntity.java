package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.MoveTowardsRestrictionGoal;
import net.minecraft.world.entity.animal.SnowGolem;
import net.minecraft.world.entity.monster.Blaze;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Snowball;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.EntityHitResult;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Snow Guard, the UMR rework of the snow golem. His snowballs hurt and freeze monsters, rain no longer melts him, he
 * keeps to the place he was built at, snow mends him, and packed ice hardens him for deserts and the Nether.
 */
public class SnowGuardEntity extends SnowGolem implements UmrBlockbenchMob {
    public static final int POST_RADIUS = 12;
    public static final float SNOWBALL_DAMAGE = 2.0F;
    public static final float BLAZE_DAMAGE = 5.0F;
    public static final float SNOWBALL_REPAIR = 2.0F;
    public static final float SNOW_BLOCK_REPAIR = 8.0F;
    public static final double ICE_ARMOR = 8.0D;
    /** Frost each hit adds; a mob that reaches vanilla's limit takes freezing damage on top. */
    private static final int FROST_PER_HIT = 70;
    private static final EntityDataAccessor<Boolean> DATA_ICED = SynchedEntityData.defineId(SnowGuardEntity.class, EntityDataSerializers.BOOLEAN);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private boolean hasPost;

    public SnowGuardEntity(EntityType<? extends SnowGolem> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return SnowGolem.createAttributes().add(Attributes.MAX_HEALTH, 14.0D).add(Attributes.ARMOR, 0.0D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_ICED, false);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(2, new MoveTowardsRestrictionGoal(this, 1.0D));
    }

    public boolean isIced() {
        return this.entityData.get(DATA_ICED);
    }

    public void setIced(boolean iced) {
        this.entityData.set(DATA_ICED, iced);
        this.getAttribute(Attributes.ARMOR).setBaseValue(iced ? ICE_ARMOR : 0.0D);
    }

    // ------------------------------------------------------------------ post

    /** He wanders and fights around this place and walks back to it. */
    public void setPost() {
        this.restrictTo(this.blockPosition(), POST_RADIUS);
        this.hasPost = true;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        // led on a lead or carried off, his new post is where he ends up
        if (!this.level().isClientSide && this.isAlive() && (!this.hasPost || this.isLeashed() || this.isPassenger())) {
            this.setPost();
        }
    }

    // ------------------------------------------------------------------ frost

    @Override
    public void performRangedAttack(LivingEntity target, float power) {
        Snowball snowball = new FrostSnowball(this.level(), this);
        double x = target.getX() - this.getX();
        double z = target.getZ() - this.getZ();
        double y = target.getEyeY() - 1.1D - snowball.getY() + Math.sqrt(x * x + z * z) * 0.2D;
        snowball.shoot(x, y, z, 1.6F, 6.0F);
        this.playSound(ModSounds.SNOW_GUARD_THROW.get(), 1.0F, 0.9F + this.random.nextFloat() * 0.2F);
        this.level().addFreshEntity(snowball);
        this.triggerAnim(ACTION, "attack");
    }

    /** What a snowball of his does; bystanders only feel the snow. */
    public boolean freeze(Entity hit, DamageSource source) {
        if (!(hit instanceof LivingEntity living) || !(hit instanceof Enemy) && living != this.getTarget()) {
            return false;
        }
        boolean hurt = living.hurt(source, living instanceof Blaze ? BLAZE_DAMAGE : SNOWBALL_DAMAGE);
        if (hurt && living.canFreeze()) {
            living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 0), this);
            living.setTicksFrozen(Math.min(living.getTicksRequiredToFreeze() + FROST_PER_HIT, living.getTicksFrozen() + FROST_PER_HIT));
        }
        return hurt;
    }

    /** Server side only; the client shows an ordinary snowball. */
    private static final class FrostSnowball extends Snowball {
        FrostSnowball(Level level, SnowGuardEntity guard) {
            super(level, guard);
        }

        @Override
        protected void onHitEntity(EntityHitResult result) {
            if (!(this.getOwner() instanceof SnowGuardEntity guard) || !guard.freeze(result.getEntity(), this.damageSources().thrown(this, guard))) {
                super.onHitEntity(result);
            }
        }
    }

    @Override
    public boolean isSensitiveToWater() {
        return false;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        // vanilla melts snow golems in hot biomes with "on fire" damage although they do not burn
        if (this.isIced() && source.is(DamageTypes.ON_FIRE) && !this.isOnFire()) {
            return false;
        }
        return super.hurt(source, amount);
    }

    // ------------------------------------------------------------------ care

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        boolean ice = stack.is(Items.PACKED_ICE) && !this.isIced();
        boolean pumpkin = stack.is(Items.CARVED_PUMPKIN) && !this.hasPumpkin();
        float repair = this.getHealth() >= this.getMaxHealth() ? 0.0F : stack.is(Items.SNOWBALL) ? SNOWBALL_REPAIR : stack.is(Items.SNOW_BLOCK) ? SNOW_BLOCK_REPAIR : 0.0F;
        if (!ice && !pumpkin && repair <= 0.0F) {
            return super.mobInteract(player, hand);
        }
        if (this.level() instanceof ServerLevel level) {
            if (ice) {
                this.setIced(true);
                this.playSound(ModSounds.SNOW_GUARD_HARDEN.get(), 1.0F, 1.0F);
                CoreAdvancements.grant(player, CoreAdvancements.SNOW_GUARD_ICE);
            } else if (pumpkin) {
                this.setPumpkin(true);
                this.playSound(ModSounds.SNOW_GUARD_REPAIR.get(), 1.0F, 0.8F);
            } else {
                this.heal(repair);
                this.playSound(ModSounds.SNOW_GUARD_REPAIR.get(), 1.0F, 1.0F);
            }
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, (ice ? Blocks.PACKED_ICE : Blocks.SNOW_BLOCK).defaultBlockState()),
                    this.getX(), this.getY(0.6D), this.getZ(), 16, 0.35D, 0.4D, 0.35D, 0.02D);
            this.triggerAnim(ACTION, "greet");
            if (!player.getAbilities().instabuild) {
                stack.shrink(1);
            }
        }
        return InteractionResult.sidedSuccess(this.level().isClientSide);
    }

    @Override
    protected void dropEquipment() {
        super.dropEquipment();
        if (this.isIced()) {
            this.spawnAtLocation(Items.PACKED_ICE);
        }
    }

    // ------------------------------------------------------------------ saving

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("UmrIced", this.isIced());
        if (this.hasPost) {
            tag.putLong("UmrPost", this.getRestrictCenter().asLong());
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.setIced(tag.getBoolean("UmrIced"));
        this.hasPost = tag.contains("UmrPost");
        if (this.hasPost) {
            this.restrictTo(BlockPos.of(tag.getLong("UmrPost")), POST_RADIUS);
        }
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "snow_guard";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"greet"};
    }

    /** The throw is triggered when the snowball leaves his hand, not when it hits. */
    @Override
    public boolean umrAutoAttackAnimation() {
        return false;
    }

    @Override
    public String umrTextureVariant() {
        return this.isIced() ? "_ice" : "";
    }

    @Override
    public boolean umrHasOptionalBones() {
        return true;
    }

    @Override
    public boolean umrShowBone(String bone) {
        return switch (bone) {
            case "pumpkin" -> this.hasPumpkin();
            case "ice" -> this.isIced();
            default -> true;
        };
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 2.4D ? "run" : "walk";
    }

    @Override
    public float umrHeadLook() {
        return 0.8F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "ice" -> this.setIced(true);
            case "no_pumpkin" -> this.setPumpkin(false);
            default -> {
                return false;
            }
        }
        return true;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
