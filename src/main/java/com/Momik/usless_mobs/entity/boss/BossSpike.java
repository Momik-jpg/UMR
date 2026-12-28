package com.Momik.usless_mobs.entity.boss;

import java.util.function.Consumer;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * A spike that breaks out of the ground like the fangs of an evoker: its tip shows first, then it shoots up and hits
 * whoever stands on it, stays for a moment and sinks back. Bosses raise them through {@link BossSpikes}. Never saved.
 */
public class BossSpike extends Entity {
    /** What it is made of; the name is its texture. */
    public enum Kind {
        ROOT(SoundEvents.MANGROVE_ROOTS_BREAK),
        THORN(SoundEvents.SWEET_BERRY_BUSH_BREAK);

        private final SoundEvent sound;

        Kind(SoundEvent sound) {
            this.sound = sound;
        }
    }

    /** How long somebody can still walk into a spike that has just come up. */
    private static final int BITE_TICKS = 3;
    private static final int RISE_TICKS = 2;
    private static final int SINK_TICKS = 6;
    private static final float TIP = 0.22F;

    private static final EntityDataAccessor<Integer> KIND = SynchedEntityData.defineId(BossSpike.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> DELAY = SynchedEntityData.defineId(BossSpike.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> WARN = SynchedEntityData.defineId(BossSpike.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> HOLD = SynchedEntityData.defineId(BossSpike.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Float> SIZE = SynchedEntityData.defineId(BossSpike.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Float> LEAN = SynchedEntityData.defineId(BossSpike.class, EntityDataSerializers.FLOAT);

    @Nullable
    private LivingEntity boss;
    private Predicate<LivingEntity> victim = living -> false;
    private Consumer<LivingEntity> hit = living -> { };
    private boolean loud;
    /** Raised by a dying boss: it stays until the boss is gone. */
    private boolean mourning;

    public BossSpike(EntityType<? extends BossSpike> type, Level level) {
        super(type, level);
        this.noPhysics = true;
    }

    /** Set up by {@link BossSpikes}. */
    void prepare(LivingEntity boss, Kind kind, int delay, int warn, int hold, float size, float lean, boolean loud,
                 Predicate<LivingEntity> victim, Consumer<LivingEntity> hit) {
        this.boss = boss;
        this.victim = victim;
        this.hit = hit;
        this.loud = loud;
        this.mourning = boss.isDeadOrDying();
        this.entityData.set(KIND, kind.ordinal());
        this.entityData.set(DELAY, delay);
        this.entityData.set(WARN, warn);
        this.entityData.set(HOLD, hold);
        this.entityData.set(SIZE, size);
        this.entityData.set(LEAN, lean);
    }

    @Override
    protected void defineSynchedData() {
        this.entityData.define(KIND, 0);
        this.entityData.define(DELAY, 0);
        this.entityData.define(WARN, 8);
        this.entityData.define(HOLD, 12);
        this.entityData.define(SIZE, 1.0F);
        this.entityData.define(LEAN, 0.0F);
    }

    public Kind kind() {
        return Kind.values()[Mth.clamp(this.entityData.get(KIND), 0, Kind.values().length - 1)];
    }

    public float size() {
        return this.entityData.get(SIZE);
    }

    /** Degrees it bends forward once it is all the way up; before that it stands open, bent back a little. */
    public float lean(float rise) {
        float lean = this.entityData.get(LEAN);
        return Mth.lerp(rise, -lean * 0.5F, lean);
    }

    /** How far it is out of the ground: 0 hidden, a tip while it warns, 1 all the way up. */
    public float rise(float partialTick) {
        float age = this.tickCount + partialTick - this.entityData.get(DELAY);
        float warn = this.entityData.get(WARN);
        if (age <= 0.0F) {
            return 0.0F;
        }
        if (age < warn) {
            return TIP * Math.min(1.0F, age / 4.0F);
        }
        float up = age - warn;
        if (up < RISE_TICKS) {
            return Mth.lerp(up / RISE_TICKS, TIP, 1.0F);
        }
        return Mth.clamp(1.0F - (up - RISE_TICKS - this.entityData.get(HOLD)) / SINK_TICKS, 0.0F, 1.0F);
    }

    /** True while the tip trembles before the strike. */
    public boolean warning() {
        int age = this.tickCount - this.entityData.get(DELAY);
        return age >= 0 && age < this.entityData.get(WARN);
    }

    @Override
    public void tick() {
        super.tick();
        if (!(this.level() instanceof ServerLevel level)) {
            return;
        }
        int age = this.tickCount - this.entityData.get(DELAY);
        int warn = this.entityData.get(WARN);
        if (this.boss == null || this.boss.isRemoved() || (!this.boss.isAlive() && !this.mourning) || age > warn + RISE_TICKS + this.entityData.get(HOLD) + SINK_TICKS) {
            this.discard();
            return;
        }
        if (age >= 0 && age < warn && age % 3 == 0) {
            dust(level, 3);
        }
        if (age == warn) {
            dust(level, 10);
            if (this.loud) {
                level.playSound(null, this.getX(), this.getY(), this.getZ(), kind().sound, SoundSource.HOSTILE, 1.6F, 0.7F + this.random.nextFloat() * 0.3F);
            }
        }
        if (age >= warn && age < warn + BITE_TICKS) {
            for (LivingEntity living : level.getEntitiesOfClass(LivingEntity.class, this.getBoundingBox(), this.victim)) {
                this.hit.accept(living);
            }
        }
    }

    private void dust(ServerLevel level, int count) {
        BlockState ground = level.getBlockState(BlockPos.containing(this.getX(), this.getY() - 0.2D, this.getZ()));
        if (!ground.isAir()) {
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), this.getX(), this.getY() + 0.1D, this.getZ(),
                    count, 0.25D, 0.05D, 0.25D, 0.08D);
        }
    }

    /** The top of the ground near {@code at}, at most three blocks below or one and a half above it; null when there is none. */
    @Nullable
    public static Vec3 ground(Level level, Vec3 at) {
        BlockPos.MutableBlockPos pos = BlockPos.containing(at.x, at.y + 1.5D, at.z).mutable();
        for (int depth = 0; depth <= 5; depth++, pos.move(0, -1, 0)) {
            double top = level.getBlockState(pos).getCollisionShape(level, pos).max(Direction.Axis.Y);
            if (top > 0.0D) {
                return depth == 0 ? null : new Vec3(at.x, pos.getY() + top, at.z);
            }
        }
        return null;
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {
    }

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {
    }
}
