package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModItems;
import java.lang.reflect.Field;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Pufferfish;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraftforge.fml.util.ObfuscationReflectionHelper;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Stachel-Kugelfisch: a guard instead of a trap. It only blows up against monsters (drowned, guardians, ...) and
 * against a player who hurt it in the last ten seconds; everyone else can swim past without being stung. Fully
 * puffed it pricks monsters with its spines (extra damage and slowness, which also works on the poison-immune
 * drowned). Shears take a Giftstachel (poison spine) from it every five minutes without hurting it; killed by a
 * player it drops one or two. Own Blockbench model, vanilla voice and vanilla pufferfish loot.
 */
public class LivingPufferfishEntity extends Pufferfish implements UmrBlockbenchMob {
    // ---- own sounds (tools/sounds/generate_umr_sounds.py) instead of the vanilla ones
    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_PUFFERFISH_HURT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_PUFFERFISH_DEATH.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getFlopSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_PUFFERFISH_FLOP.get();
    }

    @Override
    public void playSound(net.minecraft.sounds.SoundEvent sound, float volume, float pitch) {
        super.playSound(UmrSoundSwap.swap(sound), volume, pitch);
    }

    public static final double THREAT_RANGE = 2.5D;
    public static final int ANGER_TICKS = 200;
    public static final int SHEAR_COOLDOWN = 6000;
    public static final float SPINE_DAMAGE = 2.0F;
    public static final String SHEAR_COOLDOWN_KEY = "UmrSpineCooldown";

    private static final Field INFLATE_COUNTER = ObfuscationReflectionHelper.findField(Pufferfish.class, "f_29598_");
    private static final Field DEFLATE_TIMER = ObfuscationReflectionHelper.findField(Pufferfish.class, "f_29599_");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int shearCooldown;

    public LivingPufferfishEntity(EntityType<? extends Pufferfish> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Pufferfish.createAttributes().add(Attributes.MAX_HEALTH, 6.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        // vanilla puffs at every player and land mob nearby: our own threat test in tick() replaces it
        this.goalSelector.removeAllGoals(goal -> goal.getClass().getEnclosingClass() == Pufferfish.class);
    }

    /** True for a player who hurt this fish within the last ten seconds. */
    public boolean isAngryAt(LivingEntity entity) {
        return entity instanceof Player player && !player.isCreative() && !player.isSpectator()
                && this.getLastHurtByMob() == player && this.tickCount - this.getLastHurtByMobTimestamp() < ANGER_TICKS;
    }

    /** A monster or an angry player close enough to make it blow up. */
    public boolean isThreat(LivingEntity entity) {
        if (entity == this || !entity.isAlive() || entity instanceof Pufferfish) {
            return false;
        }
        return entity instanceof Enemy || isAngryAt(entity);
    }

    public boolean threatNearby() {
        LivingEntity attacker = this.getLastHurtByMob();
        if (attacker != null && isAngryAt(attacker) && attacker.distanceToSqr(this) < (THREAT_RANGE + 1.0D) * (THREAT_RANGE + 1.0D)) {
            return true;
        }
        return !this.level().getEntitiesOfClass(LivingEntity.class, this.getBoundingBox().inflate(THREAT_RANGE), this::isThreat).isEmpty();
    }

    @Override
    public void tick() {
        if (!this.level().isClientSide && this.isAlive() && this.isEffectiveAi()) {
            try {
                if (threatNearby()) {
                    if (INFLATE_COUNTER.getInt(this) == 0) {  // like the vanilla puff goal's start()
                        INFLATE_COUNTER.setInt(this, 1);
                        DEFLATE_TIMER.setInt(this, 0);
                    }
                } else {
                    INFLATE_COUNTER.setInt(this, 0);  // like the vanilla puff goal's stop()
                }
            } catch (IllegalAccessException e) {
                throw new IllegalStateException(e);
            }
            if (this.shearCooldown > 0) {
                this.shearCooldown--;
            }
        }
        super.tick();
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!this.level().isClientSide && this.isAlive() && this.getPuffState() == 2 && this.tickCount % 20 == 0) {
            for (Mob mob : this.level().getEntitiesOfClass(Mob.class, this.getBoundingBox().inflate(1.0D),
                    m -> m instanceof Enemy && m.isAlive())) {
                // the spines stick: slowness even while the vanilla sting keeps the monster in its hurt cooldown
                mob.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1), this);
                mob.invulnerableTime = 0;
                mob.hurt(this.damageSources().thorns(this), SPINE_DAMAGE);
            }
        }
    }

    @Override
    public void playerTouch(Player player) {
        if (isAngryAt(player)) {
            super.playerTouch(player);
        }
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack held = player.getItemInHand(hand);
        if (held.is(Items.SHEARS)) {
            if (this.shearCooldown > 0) {
                return InteractionResult.PASS;
            }
            if (!this.level().isClientSide) {
                this.shearCooldown = SHEAR_COOLDOWN;
                this.spawnAtLocation(new ItemStack(ModItems.PUFFER_SPINE.get()), 0.3F);
                this.level().playSound(null, this, SoundEvents.SHEEP_SHEAR, SoundSource.PLAYERS, 0.8F, 1.6F);
                this.playSound(SoundEvents.PUFFER_FISH_BLOW_UP, 1.0F, 1.2F);
                this.setPuffState(1);
                held.hurtAndBreak(1, player, p -> p.broadcastBreakEvent(hand));
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    public int shearCooldown() {
        return this.shearCooldown;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt(SHEAR_COOLDOWN_KEY, this.shearCooldown);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.shearCooldown = tag.getInt(SHEAR_COOLDOWN_KEY);
    }

    @Override
    public void saveToBucketTag(ItemStack bucket) {
        super.saveToBucketTag(bucket);
        bucket.getOrCreateTag().putInt(SHEAR_COOLDOWN_KEY, this.shearCooldown);
    }

    @Override
    public void loadFromBucketTag(CompoundTag tag) {
        super.loadFromBucketTag(tag);
        this.shearCooldown = tag.getInt(SHEAR_COOLDOWN_KEY);
    }

    @Override
    protected ResourceLocation getDefaultLootTable() {
        return EntityType.PUFFERFISH.getDefaultLootTable();
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        int safeLooting = Math.max(0, looting);
        if (recentlyHit) {
            this.spawnAtLocation(new ItemStack(ModItems.PUFFER_SPINE.get(), 1 + this.random.nextInt(2 + safeLooting)));
        }
    }

    @Override
    public ItemStack getBucketItemStack() {
        return new ItemStack(ModItems.LIVING_PUFFERFISH_BUCKET.get());
    }

    @Override
    public String umrAssetId() {
        return "living_pufferfish";
    }

    @Override
    public boolean umrIsMoving(boolean geckoMoving) {
        double dx = this.getX() - this.xo;
        double dz = this.getZ() - this.zo;
        double dy = this.getY() - this.yo;
        return dx * dx + dy * dy + dz * dz > 2.5E-4D;
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (!this.isInWater() && this.onGround()) {
            return "flop";
        }
        return switch (this.getPuffState()) {
            case 2 -> "puff";
            case 1 -> "half";
            default -> moving ? "walk" : "idle";
        };
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
