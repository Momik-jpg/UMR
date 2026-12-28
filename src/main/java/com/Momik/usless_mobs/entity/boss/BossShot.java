package com.Momik.usless_mobs.entity.boss;

import com.Momik.usless_mobs.registry.ModEntities;
import java.util.function.Consumer;
import java.util.function.Predicate;
import java.util.function.Supplier;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.ThrowableItemProjectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * What a boss throws, in the manner of a wither skull or a ghast's fireball: an item or block that is seen flying,
 * bursts where it lands and leaves blocks alone. It either flies straight or is lobbed so that it lands after a given
 * number of ticks, or it hangs in the air for a while and then darts off. The boss says who can be hit and what a hit does. Never saved with the world.
 */
public class BossShot extends ThrowableItemProjectile {
    private static final double DRAG = 0.99D;
    private static final float GRAVITY = 0.05F;
    private static final int LIFE_TICKS = 80;

    private Predicate<LivingEntity> victim = living -> false;
    private Consumer<LivingEntity> hit = living -> { };
    private Consumer<Vec3> landed = at -> { };
    private double radius = 1.0D;
    private ParticleOptions trail = ParticleTypes.SMOKE;
    private SoundEvent sound = SoundEvents.GENERIC_EXPLODE;
    /** Ticks it still hangs in the air. */
    private int waiting;
    private double dartSpeed;
    private Supplier<Vec3> dartTarget = () -> null;

    public BossShot(EntityType<? extends BossShot> type, Level level) {
        super(type, level);
    }

    /** Flies straight on with {@code velocity} (blocks per tick). */
    public static BossShot straight(LivingEntity boss, ItemStack item, Vec3 from, Vec3 velocity) {
        BossShot shot = create(boss, item, from, velocity);
        shot.setNoGravity(true);
        return shot;
    }

    /** Hangs at {@code from} for {@code ticks}, then flies straight at where {@code target} is at that moment (null: it drops). */
    public static BossShot hovering(LivingEntity boss, ItemStack item, Vec3 from, int ticks, double speed, Supplier<Vec3> target) {
        BossShot shot = straight(boss, item, from, Vec3.ZERO);
        shot.waiting = ticks;
        shot.dartSpeed = speed;
        shot.dartTarget = target;
        return shot;
    }

    /** Lobbed: it comes down at {@code to} after {@code ticks}. */
    public static BossShot lobbed(LivingEntity boss, ItemStack item, Vec3 from, Vec3 to, int ticks) {
        double share = 0.0D;
        double fall = 0.0D;
        double weight = 1.0D;
        double speed = 0.0D;
        for (int i = 0; i < ticks; i++) {
            share += weight;
            fall += speed;
            weight *= DRAG;
            speed = speed * DRAG - GRAVITY;
        }
        return create(boss, item, from, to.subtract(from).subtract(0.0D, fall, 0.0D).scale(1.0D / share));
    }

    private static BossShot create(LivingEntity boss, ItemStack item, Vec3 from, Vec3 velocity) {
        BossShot shot = new BossShot(ModEntities.BOSS_SHOT.get(), boss.level());
        shot.setOwner(boss);
        shot.setItem(item);
        shot.setPos(from);
        shot.setDeltaMovement(velocity);
        return shot;
    }

    /** Whom the burst hits within {@code blocks}, and what happens to them. */
    public BossShot hits(double blocks, Predicate<LivingEntity> who, Consumer<LivingEntity> what) {
        this.radius = blocks;
        this.victim = who;
        this.hit = what;
        return this;
    }

    public BossShot looks(ParticleOptions trailParticle, SoundEvent burstSound) {
        this.trail = trailParticle;
        this.sound = burstSound;
        return this;
    }

    public BossShot whenLanded(Consumer<Vec3> what) {
        this.landed = what;
        return this;
    }

    public void launch() {
        this.level().addFreshEntity(this);
    }

    @Override
    protected Item getDefaultItem() {
        return Items.FIRE_CHARGE;
    }

    @Override
    protected float getGravity() {
        return GRAVITY;
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        return !this.level().isClientSide && entity instanceof LivingEntity living && this.victim.test(living);
    }

    private void dart() {
        Vec3 target = this.dartTarget.get();
        if (target == null) {
            this.setNoGravity(false);
        } else {
            this.setDeltaMovement(target.subtract(this.position()).normalize().scale(this.dartSpeed));
            this.hasImpulse = true;
        }
        this.playSound(this.sound, 0.7F, 1.6F);
    }

    @Override
    public void tick() {
        if (this.waiting > 0 && --this.waiting == 0) {
            dart();
        }
        super.tick();
        if (this.level() instanceof ServerLevel level && !this.isRemoved()) {
            Entity owner = this.getOwner();
            if (this.tickCount > LIFE_TICKS || owner == null || !owner.isAlive()) {
                this.discard();
                return;
            }
            level.sendParticles(this.trail, this.getX(), this.getY() + 0.15D, this.getZ(), 1, 0.05D, 0.05D, 0.05D, 0.0D);
        }
    }

    @Override
    protected void onHit(HitResult result) {
        super.onHit(result);
        if (!(this.level() instanceof ServerLevel level) || this.isRemoved()) {
            return;
        }
        Vec3 at = result.getLocation();
        this.discard();
        level.sendParticles(ParticleTypes.EXPLOSION, at.x, at.y, at.z, 1, 0.0D, 0.0D, 0.0D, 0.0D);
        level.sendParticles(new ItemParticleOption(ParticleTypes.ITEM, this.getItem()), at.x, at.y + 0.2D, at.z, 14, 0.2D, 0.2D, 0.2D, 0.12D);
        level.playSound(null, at.x, at.y, at.z, this.sound, SoundSource.HOSTILE, 0.8F, 1.1F + this.random.nextFloat() * 0.3F);
        for (LivingEntity living : BossZones.inRing(level, at, this.radius, 2.0D, this.victim)) {
            this.hit.accept(living);
        }
        this.landed.accept(at);
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double distance) {
        return distance < 96.0D * 96.0D;
    }
}
