package net.mysith.entity;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.entity.boss.BossDifficultyProfile;
import com.Momik.usless_mobs.entity.boss.BossMinions;
import com.Momik.usless_mobs.entity.boss.BossMoves;
import com.Momik.usless_mobs.entity.boss.BossRest;
import com.Momik.usless_mobs.entity.boss.BossZones;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.mysith.registry.ModEntities;
import net.mysith.registry.ModItems;
import net.mysith.registry.ModParticles;
import org.joml.Vector3f;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

import java.util.EnumMap;
import java.util.Map;

/**
 * Void Reaper, the boss of the Void path: three phases (100 / 66 / 33 % health), one attack at a time, every attack
 * is announced on the ground or by its pose and can be avoided.
 * <ul>
 * <li>Phase 1: scythe cut in front, void rift (lane), soul chain that hauls a hit player in, shadow step.</li>
 * <li>Phase 2: calls soul endermites once; the cut is followed by a full return cut, the rift splits into three
 * lanes, the soul siphon heals it unless enough damage breaks the channel (then it staggers).</li>
 * <li>Phase 3: the harvest, a spinning pull with three cuts, after which it staggers; the death mark, which fades
 * when the marked player breaks its line of sight.</li>
 * </ul>
 * Players of the Void path are left alone.
 */
public class VoidReaperEntity extends Monster implements GeoEntity {
    private static final EntityDataAccessor<Integer> REAPER_ACTION =
            SynchedEntityData.defineId(VoidReaperEntity.class, EntityDataSerializers.INT);
    private static final int ACTION_IDLE = 0;
    private static final DustParticleOptions VOID_RIFT_DUST =
            new DustParticleOptions(new Vector3f(0.45F, 0.10F, 0.75F), 1.5F);
    private static final DustParticleOptions BLOOD_DUST =
            new DustParticleOptions(new Vector3f(0.80F, 0.08F, 0.18F), 1.3F);

    /**
     * The attacks with their length, cooldown and clip. The hit ticks below follow the clips: the controller blends
     * five ticks in, so a key at clip second s is seen on tick 20 s + 5.
     */
    public enum Attack implements BossMoves.Move {
        CLEAVE(24, 34, "cleave"),
        REAP(24, 0, "reap"),
        RIFT(36, 150, "rift_cast"),
        SNARE(26, 130, "snare"),
        SIPHON(42, 320, "siphon"),
        SHADOW_STEP(19, 140, "shadow_step"),
        DEATH_MARK(46, 280, "death_mark"),
        HARVEST(68, 420, "harvest"),
        PHASE(40, 0, "phase"),
        STAGGER(45, 0, "stagger");

        private final int length;
        private final int cooldown;
        private final String clip;

        Attack(int length, int cooldown, String clip) {
            this.length = length;
            this.cooldown = cooldown;
            this.clip = clip;
        }

        @Override
        public int length() {
            return this.length;
        }

        @Override
        public int cooldown() {
            return this.cooldown;
        }
    }

    public static final int CLEAVE_HIT_TICK = 12;
    public static final int REAP_HIT_TICK = 14;
    public static final int RIFT_HIT_TICK = 24;
    public static final int SNARE_THROW_TICK = 10;
    private static final int SNARE_HAUL_TICK = 13;
    private static final int SIPHON_FIRST_TICK = 14;
    private static final int SIPHON_LAST_TICK = 34;
    private static final int STEP_VANISH_TICK = 11;
    public static final int MARK_RELEASE_TICK = 34;
    private static final int[] HARVEST_HIT_TICKS = {28, 40, 52};
    private static final int PHASE_BURST_TICK = 26;

    private static final double CLEAVE_RADIUS = 4.6D;
    private static final double CLEAVE_HALF_ANGLE = 75.0D;
    private static final double REAP_RADIUS = 5.0D;
    private static final double RIFT_LENGTH = 11.0D;
    private static final double RIFT_HALF_WIDTH = 1.1D;
    private static final double RIFT_FAN_DEGREES = 32.0D;
    private static final double SNARE_LENGTH = 15.0D;
    private static final double SNARE_HALF_WIDTH = 0.7D;
    private static final double SIPHON_RADIUS = 7.5D;
    private static final double HARVEST_RADIUS = 6.0D;
    private static final double HARVEST_PULL_RADIUS = 11.0D;
    private static final double MARK_RANGE = 22.0D;
    private static final double ATTACK_DAMAGE = 11.0D;
    /** Share of its health that breaks the siphon channel. */
    private static final float SIPHON_BREAK_SHARE = 0.05F;
    private static final float STAGGER_DAMAGE_FACTOR = 1.25F;

    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.void_reaper.idle");
    private static final RawAnimation FLOAT_WALK_ANIM = RawAnimation.begin().thenLoop("animation.void_reaper.float_walk");
    private static final RawAnimation HURT_ANIM = RawAnimation.begin().thenPlay("animation.void_reaper.hurt");
    private static final RawAnimation DEATH_ANIM = RawAnimation.begin().thenPlay("animation.void_reaper.death");
    private static final Map<Attack, RawAnimation> ACTION_ANIMS = new EnumMap<>(Attack.class);

    static {
        for (Attack attack : Attack.values()) {
            ACTION_ANIMS.put(attack, RawAnimation.begin().thenPlay("animation.void_reaper." + attack.clip));
        }
    }

    private final ServerBossEvent bossEvent = new ServerBossEvent(
            Component.translatable("entity.usless_mobs.void_reaper"),
            BossEvent.BossBarColor.PURPLE, BossEvent.BossBarOverlay.NOTCHED_6);
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private final BossMoves<Attack> moves = new BossMoves<>(Attack.class);
    private final BossMinions minions = new BossMinions();
    private final BossRest rest = new BossRest();

    private int phase = 1;
    private Vec3 aimOrigin = Vec3.ZERO;
    private Vec3 aim = new Vec3(0.0D, 0.0D, 1.0D);
    private LivingEntity marked;
    private LivingEntity chained;
    private float channelDamage;

    public VoidReaperEntity(EntityType<? extends VoidReaperEntity> entityType, Level level) {
        super(entityType, level);
        this.xpReward = 80;
        this.setPersistenceRequired();
        this.moves.delay(Attack.RIFT, 60);
        this.moves.delay(Attack.SNARE, 80);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 240.0D)
                .add(Attributes.ARMOR, 4.0D)
                .add(Attributes.ATTACK_DAMAGE, ATTACK_DAMAGE)
                .add(Attributes.MOVEMENT_SPEED, 0.32D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.90D)
                .add(Attributes.FOLLOW_RANGE, 42.0D);
    }

    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(0, new FloatGoal(this));
        this.goalSelector.addGoal(2, new ChaseGoal());
        this.goalSelector.addGoal(6, new WaterAvoidingRandomStrollGoal(this, 0.6D));
        this.goalSelector.addGoal(7, new LookAtPlayerGoal(this, Player.class, 16.0F));
        this.goalSelector.addGoal(8, new RandomLookAroundGoal(this));
        this.targetSelector.addGoal(1, new HurtByTargetGoal(this, SoulEndermite.class));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, false));
    }

    /** Follows its target; the hits come from the attacks, not from touching. */
    private final class ChaseGoal extends MeleeAttackGoal {
        private ChaseGoal() {
            super(VoidReaperEntity.this, 1.0D, true);
        }

        @Override
        public boolean canUse() {
            return !VoidReaperEntity.this.moves.busy() && super.canUse();
        }

        @Override
        public boolean canContinueToUse() {
            return !VoidReaperEntity.this.moves.busy() && super.canContinueToUse();
        }

        @Override
        protected void checkAndPerformAttack(LivingEntity target, double distanceSqr) {
        }
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(REAPER_ACTION, ACTION_IDLE);
    }

    @Override
    public MobType getMobType() {
        return MobType.UNDEAD;
    }

    private BossDifficultyProfile profile() {
        return BossDifficultyProfile.forDifficulty(this.level().getDifficulty());
    }

    /** 1, 2 or 3. */
    public int phase() {
        return this.phase;
    }

    /** The attack that is running, null while it only hunts. */
    public Attack currentAttack() {
        return this.moves.current();
    }

    // ------------------------------------------------------------------------------------ fight loop
    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        ServerLevel level = (ServerLevel) this.level();
        this.bossEvent.setProgress(this.getHealth() / this.getMaxHealth());
        this.moves.tick();
        if (this.getTarget() instanceof Player player && AllegianceUtil.hasPath(player, AllegiancePath.VOID)) {
            this.setTarget(null);
        }
        if (this.rest.tick(this)) {
            startOver(level);
        }
        if (this.tickCount % 8 == 0) {
            level.sendParticles(ModParticles.CRIMSON_MOTE.get(), this.getX(), this.getY(0.8D), this.getZ(),
                    3, 0.35D, 0.35D, 0.35D, 0.015D);
        }

        Attack running = this.moves.current();
        if (running != null) {
            this.getNavigation().stop();
            tickAttack(level, running, this.moves.elapsed());
            if (this.moves.current() == running && this.moves.elapsed() >= running.length()) {
                finish(running);
            }
            return;
        }
        int due = this.getHealth() <= this.getMaxHealth() * 0.33F ? 3 : this.getHealth() <= this.getMaxHealth() * 0.66F ? 2 : 1;
        if (due > this.phase) {
            this.phase++;
            startAttack(Attack.PHASE);
            return;
        }
        LivingEntity target = this.getTarget();
        if (target != null && target.isAlive() && this.moves.free() && this.hasLineOfSight(target)) {
            Attack next = this.moves.choose(offers(target), this.random);
            if (next != null) {
                startAttack(next);
            }
        } else if (target != null && target.isAlive() && this.moves.free() && this.tickCount % 20 == 0
                && this.moves.ready(Attack.SHADOW_STEP) && this.distanceTo(target) < 24.0F) {
            startAttack(Attack.SHADOW_STEP); // hidden behind a wall: it walks through the shadows
        }
    }

    private Map<Attack, Integer> offers(LivingEntity target) {
        Map<Attack, Integer> offers = new EnumMap<>(Attack.class);
        double distance = this.distanceTo(target);
        boolean level = Math.abs(target.getY() - this.getY()) < 2.5D;
        if (distance <= CLEAVE_RADIUS - 0.6D && level) {
            offers.put(Attack.CLEAVE, 6);
        }
        if (distance > 3.0D && distance <= RIFT_LENGTH && level) {
            offers.put(Attack.RIFT, 3);
        }
        if (distance > 5.0D && distance <= SNARE_LENGTH) {
            offers.put(Attack.SNARE, level ? 3 : 6); // a player on a pillar is fetched down
        }
        if (distance > 7.0D) {
            offers.put(Attack.SHADOW_STEP, 3);
        }
        if (this.phase >= 2 && distance <= SIPHON_RADIUS) {
            offers.put(Attack.SIPHON, 3);
        }
        if (this.phase >= 3) {
            if (distance <= HARVEST_PULL_RADIUS - 2.0D && level) {
                offers.put(Attack.HARVEST, 6);
            }
            if (distance <= MARK_RANGE) {
                offers.put(Attack.DEATH_MARK, 3);
            }
        }
        return offers;
    }

    /** Begins an attack now (AI, GameTests and visual QA). */
    public void startAttack(Attack attack) {
        this.moves.start(attack, profile());
        this.entityData.set(REAPER_ACTION, attack.ordinal() + 1);
        this.channelDamage = 0.0F;
        this.chained = null;
        this.marked = attack == Attack.DEATH_MARK ? this.getTarget() : null;
        takeAim();
        switch (attack) {
            case RIFT -> this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 0.9F, 1.1F);
            case DEATH_MARK -> {
                this.playSound(ModSounds.VOID_REAPER_MARK.get(), 0.9F, 1.0F);
                if (this.marked != null) {
                    this.marked.addEffect(new MobEffectInstance(MobEffects.GLOWING, MARK_RELEASE_TICK, 0, true, false, true));
                }
            }
            case HARVEST -> this.playSound(ModSounds.VOID_REAPER_SIPHON.get(), 1.4F, 0.6F);
            case PHASE -> this.playSound(ModSounds.VOID_REAPER_AMBIENT.get(), 1.5F, 0.6F);
            case STAGGER -> this.playSound(ModSounds.VOID_REAPER_HURT.get(), 1.4F, 0.6F);
            default -> { }
        }
    }

    private void finish(Attack attack) {
        this.entityData.set(REAPER_ACTION, ACTION_IDLE);
        this.moves.end(switch (attack) {
            case CLEAVE, REAP -> 12;
            case SHADOW_STEP, PHASE -> 4;
            default -> 18;
        });
        if (attack == Attack.CLEAVE && this.phase >= 2 && this.getTarget() != null
                && this.distanceTo(this.getTarget()) <= REAP_RADIUS + 1.0D) {
            startAttack(Attack.REAP);
        } else if (attack == Attack.SHADOW_STEP && this.getTarget() != null
                && this.distanceTo(this.getTarget()) <= CLEAVE_RADIUS) {
            startAttack(Attack.CLEAVE);
        } else if (attack == Attack.HARVEST) {
            startAttack(Attack.STAGGER);
        }
    }

    /** Turns to the target and remembers the direction; the ground marks and the hit both use it. */
    private void takeAim() {
        this.aimOrigin = this.position();
        LivingEntity target = this.getTarget();
        if (target != null) {
            this.aim = BossZones.direction(this.position(), target.position(), this.getLookAngle());
        }
        faceAim();
    }

    private void faceAim() {
        float yaw = (float) (Mth.atan2(this.aim.z, this.aim.x) * Mth.RAD_TO_DEG) - 90.0F;
        this.setYRot(yaw);
        this.yBodyRot = yaw;
        this.yHeadRot = yaw;
    }

    private void tickAttack(ServerLevel level, Attack attack, int tick) {
        if (attack != Attack.HARVEST && attack != Attack.STAGGER) {
            faceAim();
        }
        switch (attack) {
            case CLEAVE -> tickCleave(level, tick);
            case REAP -> tickReap(level, tick);
            case RIFT -> tickRift(level, tick);
            case SNARE -> tickSnare(level, tick);
            case SIPHON -> tickSiphon(level, tick);
            case SHADOW_STEP -> tickShadowStep(level, tick);
            case DEATH_MARK -> tickDeathMark(level, tick);
            case HARVEST -> tickHarvest(level, tick);
            case PHASE -> tickPhase(level, tick);
            case STAGGER -> {
                if (tick % 5 == 0) {
                    level.sendParticles(ModParticles.VOID_WISP.get(), this.getX(), this.getY(1.0D), this.getZ(),
                            3, 0.3D, 0.2D, 0.3D, 0.01D);
                }
            }
        }
    }

    // ------------------------------------------------------------------------------------ attacks
    private void tickCleave(ServerLevel level, int tick) {
        if (tick < CLEAVE_HIT_TICK) {
            if (tick % 3 == 1) {
                BossZones.drawSector(level, BLOOD_DUST, this.position(), this.aim, CLEAVE_HALF_ANGLE, CLEAVE_RADIUS);
            }
            if (tick == 7) {
                this.playSound(ModSounds.VOID_REAPER_CLEAVE.get(), 1.2F, 0.9F); // the sound peaks five ticks in
            }
        } else if (tick == CLEAVE_HIT_TICK) {
            for (LivingEntity victim : BossZones.inRing(level, this.position(), CLEAVE_RADIUS, 2.5D, this::isValidReaperTarget)) {
                if (BossZones.inSector(victim, this.position(), this.aim, CLEAVE_HALF_ANGLE)) {
                    this.doHurtTarget(victim);
                }
            }
            sweep(level, CLEAVE_RADIUS * 0.6D);
        }
    }

    private void tickReap(ServerLevel level, int tick) {
        if (tick < REAP_HIT_TICK) {
            if (tick % 3 == 1) {
                BossZones.drawRing(level, BLOOD_DUST, this.position(), REAP_RADIUS);
            }
            if (tick == 9) {
                this.playSound(ModSounds.VOID_REAPER_CLEAVE.get(), 1.2F, 0.75F);
            }
        } else if (tick == REAP_HIT_TICK) {
            for (LivingEntity victim : BossZones.inRing(level, this.position(), REAP_RADIUS, 2.5D, this::isValidReaperTarget)) {
                if (victim.hurt(this.damageSources().mobAttack(this), profile().damage(8.0F))) {
                    victim.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0), this);
                    BossZones.push(victim, this.position(), -0.6D, 0.1D);
                }
            }
            sweep(level, REAP_RADIUS * 0.6D);
        }
    }

    private void sweep(ServerLevel level, double spread) {
        level.sendParticles(ParticleTypes.SWEEP_ATTACK, this.getX() + this.aim.x * 1.6D, this.getY(0.6D),
                this.getZ() + this.aim.z * 1.6D, 5, spread * 0.5D, 0.2D, spread * 0.5D, 0.0D);
        level.sendParticles(ModParticles.CRIMSON_MOTE.get(), this.getX() + this.aim.x * 1.6D, this.getY(0.5D),
                this.getZ() + this.aim.z * 1.6D, 20, spread * 0.5D, 0.3D, spread * 0.5D, 0.04D);
    }

    /** Lanes of the rift: one, from phase 2 on a fan of three. */
    private int riftLanes() {
        return this.phase >= 2 ? 3 : 1;
    }

    private void tickRift(ServerLevel level, int tick) {
        if (tick > RIFT_HIT_TICK) {
            return;
        }
        for (int lane = 0; lane < riftLanes(); lane++) {
            Vec3 direction = BossZones.turn(this.aim, (lane == 2 ? -1 : lane) * RIFT_FAN_DEGREES);
            if (tick < RIFT_HIT_TICK) {
                if (tick % 3 == 1) {
                    BossZones.drawLane(level, VOID_RIFT_DUST, this.aimOrigin, direction, RIFT_LENGTH, RIFT_HALF_WIDTH);
                }
                continue;
            }
            for (double step = 0.5D; step <= RIFT_LENGTH; step += 0.6D) {
                Vec3 at = this.aimOrigin.add(direction.scale(step));
                level.sendParticles(ModParticles.VOID_WISP.get(), at.x, at.y + 0.3D, at.z, 3, 0.4D, 0.5D, 0.4D, 0.02D);
                level.sendParticles(ParticleTypes.REVERSE_PORTAL, at.x, at.y + 0.2D, at.z, 4, 0.4D, 0.2D, 0.4D, 0.06D);
            }
        }
        if (tick == RIFT_HIT_TICK) {
            this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 1.2F, 0.8F);
            for (LivingEntity victim : BossZones.inRing(level, this.aimOrigin, RIFT_LENGTH + 1.0D, 2.5D, this::isValidReaperTarget)) {
                if (inRift(victim) && victim.hurt(this.damageSources().indirectMagic(this, this), profile().damage(8.0F))) {
                    victim.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 70, 0), this);
                    victim.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 50, 1), this);
                }
            }
        }
    }

    private boolean inRift(LivingEntity victim) {
        for (int lane = 0; lane < riftLanes(); lane++) {
            Vec3 direction = BossZones.turn(this.aim, (lane == 2 ? -1 : lane) * RIFT_FAN_DEGREES);
            if (BossZones.inLane(victim, this.aimOrigin, direction, RIFT_LENGTH, RIFT_HALF_WIDTH)) {
                return true;
            }
        }
        return false;
    }

    /** The soul chain flies along the marked line on tick 10 and hauls in whom it touches on tick 13. */
    private void tickSnare(ServerLevel level, int tick) {
        if (tick < SNARE_THROW_TICK) {
            if (tick % 2 == 1) {
                BossZones.drawLane(level, BLOOD_DUST, this.aimOrigin, this.aim, SNARE_LENGTH, SNARE_HALF_WIDTH);
            }
            if (tick == 6) {
                this.playSound(ModSounds.VOID_REAPER_SNARE.get(), 1.1F, 1.0F);
            }
        } else if (tick == SNARE_THROW_TICK) {
            this.chained = null;
            for (LivingEntity victim : BossZones.inRing(level, this.aimOrigin, SNARE_LENGTH, 8.0D, this::isValidReaperTarget)) {
                if (BossZones.inLane(victim, this.aimOrigin, this.aim, SNARE_LENGTH, SNARE_HALF_WIDTH) && this.hasLineOfSight(victim)
                        && (this.chained == null || this.distanceToSqr(victim) < this.distanceToSqr(this.chained))) {
                    this.chained = victim;
                }
            }
            drawChain(level, this.chained == null ? this.getEyePosition().add(this.aim.scale(SNARE_LENGTH)) : this.chained.getEyePosition());
        } else if (tick == SNARE_HAUL_TICK && this.chained != null && this.chained.isAlive()) {
            drawChain(level, this.chained.getEyePosition());
            if (this.chained.hurt(this.damageSources().mobAttack(this), profile().damage(5.0F))) {
                double haul = Math.min(2.2D, this.distanceTo(this.chained) * 0.22D);
                BossZones.push(this.chained, this.position(), -haul, 0.3D);
                this.chained.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 1), this);
            }
            this.chained = null;
        }
    }

    private void drawChain(ServerLevel level, Vec3 end) {
        Vec3 start = this.getEyePosition().subtract(0.0D, 0.4D, 0.0D);
        int links = Math.max(4, (int) (start.distanceTo(end) * 2.5D));
        for (int i = 0; i <= links; i++) {
            Vec3 at = start.lerp(end, i / (double) links);
            level.sendParticles(ModParticles.VOID_WISP.get(), at.x, at.y, at.z, 1, 0.03D, 0.03D, 0.03D, 0.0D);
        }
    }

    /** Drains everybody near it three times and heals; enough damage meanwhile breaks the channel. */
    private void tickSiphon(ServerLevel level, int tick) {
        if (tick % 4 == 1 && tick < SIPHON_LAST_TICK) {
            BossZones.drawRing(level, VOID_RIFT_DUST, this.position(), SIPHON_RADIUS);
        }
        if (tick == 5) {
            this.playSound(ModSounds.VOID_REAPER_SIPHON.get(), 1.2F, 1.0F);
        }
        if (tick < SIPHON_FIRST_TICK || tick > SIPHON_LAST_TICK || (tick - SIPHON_FIRST_TICK) % 10 != 0) {
            return;
        }
        for (LivingEntity victim : BossZones.inRing(level, this.position(), SIPHON_RADIUS, 3.0D, this::isValidReaperTarget)) {
            if (this.hasLineOfSight(victim) && victim.hurt(this.damageSources().indirectMagic(this, this), profile().damage(3.0F))) {
                this.heal(5.0F);
                drawChain(level, victim.getEyePosition());
            }
        }
    }

    private void tickShadowStep(ServerLevel level, int tick) {
        if (tick == 1 || tick == STEP_VANISH_TICK + 1) {
            level.sendParticles(ModParticles.VOID_WISP.get(), this.getX(), this.getY(0.3D), this.getZ(),
                    30, 0.45D, 0.6D, 0.45D, 0.04D);
        }
        if (tick == 2) {
            this.playSound(ModSounds.VOID_REAPER_STEP.get(), 1.25F, 1.0F);
        }
        LivingEntity target = this.getTarget();
        if (tick == STEP_VANISH_TICK && target != null) {
            stepBehind(target);
            takeAim();
        }
    }

    private void stepBehind(LivingEntity target) {
        Vec3 old = this.position();
        Vec3 look = BossZones.direction(Vec3.ZERO, target.getLookAngle(), target.position().subtract(old));
        for (int attempt = 0; attempt < 10; attempt++) {
            Vec3 spot = target.position().subtract(BossZones.turn(look, attempt * 36.0D).scale(2.6D));
            if (this.randomTeleport(spot.x, target.getY() + 0.5D, spot.z, false)) {
                if (this.hasLineOfSight(target) && Math.abs(this.getY() - target.getY()) < 3.0D) {
                    return;
                }
                this.teleportTo(old.x, old.y, old.z);
            }
        }
    }

    /** The marked player has 34 ticks to put a wall between itself and the reaper; otherwise its soul is called in. */
    private void tickDeathMark(ServerLevel level, int tick) {
        LivingEntity victim = this.marked;
        if (victim == null || tick > MARK_RELEASE_TICK) {
            return;
        }
        if (!victim.isAlive() || !isValidReaperTarget(victim) || victim.level() != level) {
            this.marked = null;
            return;
        }
        boolean seen = this.hasLineOfSight(victim) && this.distanceTo(victim) <= MARK_RANGE + 4.0D;
        if (tick < MARK_RELEASE_TICK) {
            if (tick % 2 == 0) {
                level.sendParticles(seen ? ModParticles.CRIMSON_MOTE.get() : ModParticles.VOID_WISP.get(),
                        victim.getX(), victim.getY(1.25D), victim.getZ(), 3, 0.25D, 0.15D, 0.25D, 0.01D);
            }
            if (seen && tick % 6 == 0) {
                drawChain(level, victim.getEyePosition());
            }
            return;
        }
        this.marked = null;
        victim.removeEffect(MobEffects.GLOWING);
        if (seen) {
            victim.hurt(this.damageSources().indirectMagic(this, this), profile().damage(9.0F));
            victim.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, 1), this);
            this.playSound(ModSounds.VOID_REAPER_MARK.get(), 1.1F, 1.3F);
            level.sendParticles(ModParticles.VOID_WISP.get(), victim.getX(), victim.getY(0.8D), victim.getZ(),
                    30, 0.5D, 0.5D, 0.5D, 0.05D);
        }
    }

    /** The ring pulls everybody in, then the scythe goes round three times. Outrun it or hold a shield up. */
    private void tickHarvest(ServerLevel level, int tick) {
        if (tick <= HARVEST_HIT_TICKS[2] && tick % 4 == 1) {
            BossZones.drawRing(level, BLOOD_DUST, this.position(), HARVEST_RADIUS);
            BossZones.drawRing(level, ModParticles.VOID_WISP.get(), this.position(), HARVEST_PULL_RADIUS * (1.0D - (tick % 24) / 24.0D));
        }
        if (tick >= 12 && tick <= HARVEST_HIT_TICKS[2]) {
            for (LivingEntity victim : BossZones.inRing(level, this.position(), HARVEST_PULL_RADIUS, 4.0D, this::isValidReaperTarget)) {
                if (BossZones.flatDistance(victim, this.position()) > 2.5D && this.hasLineOfSight(victim)) {
                    BossZones.push(victim, this.position(), -0.055D, 0.0D);
                }
            }
        }
        for (int hit : HARVEST_HIT_TICKS) {
            if (tick == hit - 5) {
                this.playSound(ModSounds.VOID_REAPER_CLEAVE.get(), 1.3F, 0.8F);
            } else if (tick == hit) {
                for (LivingEntity victim : BossZones.inRing(level, this.position(), HARVEST_RADIUS, 2.5D, this::isValidReaperTarget)) {
                    victim.hurt(this.damageSources().mobAttack(this), profile().damage(8.0F));
                }
                level.sendParticles(ParticleTypes.SWEEP_ATTACK, this.getX(), this.getY(0.6D), this.getZ(), 12, 2.6D, 0.2D, 2.6D, 0.0D);
            }
        }
    }

    private void tickPhase(ServerLevel level, int tick) {
        if (tick < PHASE_BURST_TICK) {
            level.sendParticles(ParticleTypes.PORTAL, this.getX(), this.getY(0.6D), this.getZ(), 6, 0.6D, 0.8D, 0.6D, 0.6D);
            if (tick % 4 == 1) {
                BossZones.drawRing(level, VOID_RIFT_DUST, this.position(), 5.0D);
            }
        } else if (tick == PHASE_BURST_TICK) {
            for (LivingEntity victim : BossZones.inRing(level, this.position(), 5.0D, 3.0D, this::isValidReaperTarget)) {
                victim.hurt(this.damageSources().indirectMagic(this, this), profile().damage(4.0F));
                BossZones.push(victim, this.position(), 1.3D, 0.4D);
            }
            level.sendParticles(ParticleTypes.REVERSE_PORTAL, this.getX(), this.getY(0.5D), this.getZ(), 120, 0.5D, 0.6D, 0.5D, 0.6D);
            level.sendParticles(ModParticles.CRIMSON_MOTE.get(), this.getX(), this.getY(0.5D), this.getZ(), 60, 1.8D, 0.8D, 1.8D, 0.08D);
            this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 1.6F, 0.55F);
            this.bossEvent.setColor(barColor());
            if (this.phase == 2) {
                callSouls(level);
            }
        }
    }

    private BossEvent.BossBarColor barColor() {
        return this.phase >= 3 ? BossEvent.BossBarColor.RED : BossEvent.BossBarColor.PURPLE;
    }

    private void callSouls(ServerLevel level) {
        int count = 1 + profile().rewardTier();
        for (int i = 0; i < count; i++) {
            SoulEndermite soul = ModEntities.SOUL_ENDERMITE.get().create(level);
            if (soul == null) {
                return;
            }
            Vec3 at = this.position().add(BossZones.turn(this.aim, 90.0D + 360.0D * i / count).scale(1.8D));
            soul.moveTo(at.x, at.y, at.z, this.getYRot(), 0.0F);
            if (!level.noCollision(soul)) {
                soul.moveTo(this.getX(), this.getY(), this.getZ(), this.getYRot(), 0.0F);
            }
            soul.setTarget(this.getTarget());
            this.minions.spawn(level, soul);
        }
    }

    private void startOver(ServerLevel level) {
        this.phase = 1;
        this.bossEvent.setColor(barColor());
        this.minions.dismiss(level);
    }

    // ------------------------------------------------------------------------------------ damage
    /** A scythe cut: attack damage plus a short wither. */
    @Override
    public boolean doHurtTarget(Entity target) {
        if (!(target instanceof LivingEntity living) || !isValidReaperTarget(living)) {
            return false;
        }
        if (!living.hurt(this.damageSources().mobAttack(this),
                profile().damage((float) this.getAttributeValue(Attributes.ATTACK_DAMAGE)))) {
            return false;
        }
        living.addEffect(new MobEffectInstance(MobEffects.WITHER, 50, 0), this);
        BossZones.push(living, this.position(), 0.45D, 0.1D);
        this.heal(2.0F);
        return true;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean absolute = source.is(DamageTypeTags.BYPASSES_INVULNERABILITY);
        Attack running = this.moves.current();
        if (!absolute && running == Attack.PHASE) {
            return false; // the change of phase cannot be skipped by a burst of damage
        }
        float before = this.getHealth();
        boolean hurt = super.hurt(source, !absolute && running == Attack.STAGGER ? amount * STAGGER_DAMAGE_FACTOR : amount);
        if (hurt && !this.level().isClientSide) {
            this.rest.disturbed();
            if (running == Attack.SIPHON && this.isAlive()) {
                this.channelDamage += before - this.getHealth();
                if (this.channelDamage >= this.getMaxHealth() * SIPHON_BREAK_SHARE) {
                    startAttack(Attack.STAGGER);
                }
            }
        }
        return hurt;
    }

    private boolean isValidReaperTarget(LivingEntity living) {
        if (living == this || !living.isAlive() || living instanceof SoulEndermite || living instanceof VoidReaperEntity) {
            return false;
        }
        if (living instanceof Player player) {
            return !player.isCreative() && !player.isSpectator() && !AllegianceUtil.hasPath(player, AllegiancePath.VOID);
        }
        return living == this.getTarget();
    }

    @Override
    public boolean canAttack(LivingEntity target) {
        return super.canAttack(target) && !(target instanceof Player player && AllegianceUtil.hasPath(player, AllegiancePath.VOID));
    }

    @Override
    public boolean causeFallDamage(float distance, float multiplier, DamageSource source) {
        return false; // it floats
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        if (this.level() instanceof ServerLevel level) {
            this.bossEvent.setProgress(0.0F);
            this.minions.dismiss(level);
        }
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        int safeLooting = Mth.clamp(looting, 0, 5);
        this.spawnAtLocation(EditionRegister.stack(ModItems.VOID_CRYSTAL));
        this.spawnAtLocation(EditionRegister.stack(ModItems.VOID_CORE));
        this.spawnAtLocation(EditionRegister.stack(com.Momik.usless_mobs.registry.ModItems.VOID_VITALITY_TEMPLATE));
        this.spawnAtLocation(EditionRegister.stack(ModItems.SOUL_FRAGMENT, 4 + this.random.nextInt(3 + safeLooting)));
    }

    // ------------------------------------------------------------------------------------ saving, boss bar
    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("ReaperPhase", this.phase);
        this.minions.save(tag);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.phase = Mth.clamp(tag.getInt("ReaperPhase"), 1, 3);
        this.minions.load(tag);
        this.bossEvent.setColor(barColor());
        this.setItemSlot(EquipmentSlot.MAINHAND, ItemStack.EMPTY); // older worlds saved a second scythe in its hand
        if (this.hasCustomName()) {
            this.bossEvent.setName(this.getDisplayName());
        }
    }

    @Override
    public void setCustomName(Component name) {
        super.setCustomName(name);
        this.bossEvent.setName(this.getDisplayName());
    }

    @Override
    public void startSeenByPlayer(ServerPlayer player) {
        super.startSeenByPlayer(player);
        this.bossEvent.addPlayer(player);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        this.bossEvent.removePlayer(player);
    }

    // ------------------------------------------------------------------------------------ animation, sounds
    /** Visual QA: plays one of the reaper's attacks by clip name (server side). */
    public boolean qaPlayAction(String name) {
        for (Attack attack : Attack.values()) {
            if (attack.clip.equals(name)) {
                startAttack(attack);
                return true;
            }
        }
        return false;
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "main", 5, state -> {
            int action = this.entityData.get(REAPER_ACTION);
            if (this.isDeadOrDying()) {
                state.setAnimation(DEATH_ANIM);
            } else if (this.hurtTime > 0 && action == ACTION_IDLE) { // a hit never restarts an attack's clip
                state.setAnimation(HURT_ANIM);
            } else if (action != ACTION_IDLE) {
                state.setAnimation(ACTION_ANIMS.get(Attack.values()[action - 1]));
            } else if (this.getDeltaMovement().horizontalDistanceSqr() > 0.0025D) {
                state.setAnimation(FLOAT_WALK_ANIM);
            } else {
                state.setAnimation(IDLE_ANIM);
            }
            return PlayState.CONTINUE;
        }));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.VOID_REAPER_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.VOID_REAPER_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.VOID_REAPER_DEATH.get();
    }
}
