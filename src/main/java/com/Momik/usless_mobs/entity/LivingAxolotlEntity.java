package com.Momik.usless_mobs.entity;

import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.advancements.Advancement;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.axolotl.Axolotl;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.core.animation.RawAnimation;

/**
 * Dedicated UMR axolotl; vanilla axolotls retain their vanilla model. In UMR Core it stands in for the
 * vanilla axolotl, so it keeps everything the vanilla one does (bucket, breeding, kill support, the
 * vanilla advancements via the {@code usless_mobs:axolotls} entity tag) and adds:
 * <ul>
 * <li>Mobliste "Blasenstoss": while it hunts (vanilla brain attack target) and the prey is 2.5-10
 * blocks away in sight, it spits a water bolt (2 damage, short slowness) every 3 seconds. The bolt
 * never hurts players, tame pets or other axolotls.</li>
 * <li>"Atemspende": a diving player within 5 blocks who is low on air (under 30 %) gets a full lung of
 * air from it, at most every 20 seconds per axolotl.</li>
 * <li>Regeneration: after breeding each parent sheds one Axolotl Gill (it grows a new one), so the
 * gills come without killing the helper.</li>
 * </ul>
 */
public final class LivingAxolotlEntity extends Axolotl implements UmrBlockbenchMob {
    private static final int BUBBLE_COOLDOWN = 60;
    /** Atemspende: range, trigger threshold and cooldown (ticks). */
    public static final double AIR_SHARE_RANGE = 5.0D;
    public static final float AIR_SHARE_THRESHOLD = 0.3F;
    public static final int AIR_SHARE_COOLDOWN = 20 * 20;
    public static final String AIR_SHARE_ADVANCEMENT = "wilds/axolotl_air";
    private int airShareCooldown;
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int bubbleCooldown = 20;
    public LivingAxolotlEntity(EntityType<? extends Axolotl> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Axolotl.createAttributes()
                .add(Attributes.MAX_HEALTH, 20.0D)
                // vanilla is 1.0 (the brain scales it: 0.5-0.6 in water, 0.15 on land); the old 0.24 made it
                // too slow to catch its prey or to keep up with a diving player
                .add(Attributes.MOVEMENT_SPEED, 0.85D);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide || this.isPlayingDead()) {
            return;
        }
        if (this.airShareCooldown > 0) {
            this.airShareCooldown--;
        } else if (this.isInWaterOrBubble()) {
            for (Player player : this.level().getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(AIR_SHARE_RANGE),
                    LivingAxolotlEntity::needsAir)) {
                if (this.shareAir(player)) {
                    break;
                }
            }
        }
        if (this.bubbleCooldown > 0) {
            this.bubbleCooldown--;
            return;
        }
        LivingEntity target = this.getBrain().getMemory(MemoryModuleType.ATTACK_TARGET).orElse(null);
        if (target == null || !target.isAlive() || !this.hasLineOfSight(target)) {
            return;
        }
        double distance = this.distanceToSqr(target);
        if (distance > 6.25D && distance < 100.0D) {
            this.triggerAnim(UmrBlockbenchMob.ACTION, "bubble");
            WaterShotProjectile shot = new WaterShotProjectile(this.level(), this, 2.0F, 40);
            shot.setPos(this.getX(), this.getEyeY() - 0.1D, this.getZ());
            this.level().addFreshEntity(shot.aimAt(target, 1.1F));
            this.playSound(com.Momik.usless_mobs.registry.ModSounds.LIVING_AXOLOTL_BUBBLE.get(), 0.9F, 0.9F + this.random.nextFloat() * 0.2F);
            this.bubbleCooldown = BUBBLE_COOLDOWN;
        }
    }

    /** A diving survival player who is running out of air. */
    public static boolean needsAir(Player player) {
        return player.isAlive() && !player.isSpectator() && !player.getAbilities().invulnerable
                && player.isUnderWater() && player.getAirSupply() < player.getMaxAirSupply() * AIR_SHARE_THRESHOLD;
    }

    /** Atemspende: refill the player's air; false when it is on cooldown or the player does not need it. */
    public boolean shareAir(Player player) {
        if (this.airShareCooldown > 0 || !needsAir(player) || !(this.level() instanceof ServerLevel server)) {
            return false;
        }
        player.setAirSupply(player.getMaxAirSupply());
        this.airShareCooldown = AIR_SHARE_COOLDOWN;
        this.triggerAnim(UmrBlockbenchMob.ACTION, "bubble");
        server.sendParticles(ParticleTypes.BUBBLE, player.getX(), player.getEyeY(), player.getZ(), 24, 0.3D, 0.3D, 0.3D, 0.05D);
        server.sendParticles(ParticleTypes.BUBBLE_POP, this.getX(), this.getY(0.6D), this.getZ(), 10, 0.3D, 0.2D, 0.3D, 0.02D);
        this.playSound(com.Momik.usless_mobs.registry.ModSounds.LIVING_AXOLOTL_HEAL.get(), 0.9F, 1.2F);
        if (player instanceof ServerPlayer serverPlayer) {
            grantAdvancement(serverPlayer, AIR_SHARE_ADVANCEMENT);
        }
        return true;
    }

    public int getAirShareCooldown() {
        return this.airShareCooldown;
    }

    private static void grantAdvancement(ServerPlayer player, String id) {
        Advancement advancement = player.server.getAdvancements().getAdvancement(
                ResourceLocation.tryBuild(com.Momik.usless_mobs.Usless_mobs.MODID, id));
        if (advancement != null) {
            player.getAdvancements().award(advancement, "trigger");
        }
    }

    /** The baby of two Living Axolotls is a Living Axolotl (vanilla would hand back a plain axolotl). */
    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingAxolotlEntity baby = ModEntities.LIVING_AXOLOTL.get().create(level);
        if (baby != null) {
            Axolotl.Variant variant;
            if (this.random.nextInt(1200) == 0) { // vanilla's rare blue chance
                variant = Axolotl.Variant.getRareSpawnVariant(this.random);
            } else {
                variant = this.random.nextBoolean() || !(partner instanceof Axolotl other) ? this.getVariant() : other.getVariant();
            }
            baby.setVariant(variant);
            baby.setPersistenceRequired();
        }
        return baby;
    }

    /** Regeneration: both parents shed one gill after breeding. */
    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        super.spawnChildFromBreeding(level, partner);
        this.shedGill();
        if (partner instanceof LivingAxolotlEntity other) {
            other.shedGill();
        }
    }

    public void shedGill() {
        if (this.level() instanceof ServerLevel server) {
            this.spawnAtLocation(new ItemStack(ModItems.AXOLOTL_GILLS.get()), 0.4F);
            server.sendParticles(ParticleTypes.BUBBLE_POP, this.getX(), this.getY(0.7D), this.getZ(), 8, 0.25D, 0.2D, 0.25D, 0.02D);
        }
    }

    /** Its own bucket, so the Living Axolotl comes back out as itself. */
    @Override
    public ItemStack getBucketItemStack() {
        return new ItemStack(ModItems.LIVING_AXOLOTL_BUCKET.get());
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"bubble"};
    }

    /** Client side: the play-dead get-up is running into this loop (null = none). */
    private String getUpInto;
    private boolean wasPlayingDead;
    private int getUpStart;

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (this.isPlayingDead()) {
            this.wasPlayingDead = true;
            this.getUpInto = null;
            return "play_dead"; // vanilla play-dead (synced): flops onto its side, limp, gills folded
        }
        String clip = this.isInWater() && !this.onGround()
                ? "swim" // an axolotl in open water floats with tucked legs, even when it hangs still
                : moving ? "walk" : "idle";
        if (this.wasPlayingDead) { // play-dead just ended: roll back upright, then the loop
            this.wasPlayingDead = false;
            this.getUpInto = clip;
            this.getUpStart = this.tickCount;
        }
        if (this.getUpInto != null) {
            if (this.getUpInto.equals(clip)) {
                return GET_UP + clip; // same RawAnimation until the loop changes: no restart
            }
            this.getUpInto = null;
        }
        return clip;
    }

    private static final String GET_UP = "play_dead_end>";

    @Override
    public RawAnimation umrLocomotionAnimation(String clip) {
        String prefix = "animation." + umrAssetId() + ".";
        if ("play_dead".equals(clip)) {
            return RawAnimation.begin().thenPlay(prefix + "play_dead_intro").thenLoop(prefix + "play_dead");
        }
        if (clip.startsWith(GET_UP)) {
            return RawAnimation.begin().thenPlay(prefix + "play_dead_end").thenLoop(prefix + clip.substring(GET_UP.length()));
        }
        return UmrBlockbenchMob.super.umrLocomotionAnimation(clip);
    }

    @Override
    public double umrLocomotionSpeed(String clip, float limbSwingAmount) {
        if ("play_dead".equals(clip)) {
            return 1.0D;
        }
        if (clip.startsWith(GET_UP)) {
            if (this.tickCount - this.getUpStart < 12) {
                return 1.0D; // the 0.6 s get-up at its authored rate
            }
            clip = clip.substring(GET_UP.length());
        }
        if ("swim".equals(clip)) {
            // drifting: a slow, lazy tail beat; swimming: the full beat
            return this.getDeltaMovement().lengthSqr() > 1.0E-3D ? 1.0D : 0.35D;
        }
        return UmrBlockbenchMob.super.umrLocomotionSpeed(clip, limbSwingAmount);
    }

    @Override
    public String umrAssetId() {
        return "living_axolotl";
    }

    @Override
    public boolean umrIsMoving(boolean geckoMoving) {
        // Swimmers and fliers move by impulse; GeckoLib's limb-swing test stays false.
        return this.getDeltaMovement().lengthSqr() > 1.0E-4D;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getAmbientSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_AXOLOTL_AMBIENT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_AXOLOTL_HURT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_AXOLOTL_DEATH.get();
    }
}
