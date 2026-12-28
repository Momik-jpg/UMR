package net.mysith.entity;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.entity.boss.BossDifficultyProfile;
import com.Momik.usless_mobs.entity.boss.BossDeath;
import com.Momik.usless_mobs.entity.boss.BossShot;
import com.Momik.usless_mobs.entity.boss.BossMinions;
import com.Momik.usless_mobs.entity.boss.BossMoves;
import com.Momik.usless_mobs.entity.boss.BossRest;
import com.Momik.usless_mobs.entity.boss.BossStage;
import com.Momik.usless_mobs.entity.boss.BossZones;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModSounds;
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
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.damagesource.DamageType;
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
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.mysith.registry.ModEntities;
import net.mysith.registry.ModItems;
import net.mysith.registry.ModParticles;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

import java.util.EnumMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Void Reaper, the boss of the Void path: three phases (100 / 66 / 33 % health), one attack at a time, every attack
 * is announced by its pose or seen flying and can be avoided. It rises out of the void when the first player comes
 * close.
 * <ul>
 * <li>Phase 1: scythe cut in front, void skulls in the manner of the wither, soul chain that hauls a hit player in, shadow step.</li>
 * <li>Phase 2: calls soul endermites once; the cut is followed by a full return cut, the last skull is a fan
 * of three, the scythe is thrown and comes back along it, the soul siphon heals it unless enough damage breaks the channel (then it staggers).</li>
 * <li>Phase 3: the harvest, a spinning pull with three cuts, after which it staggers; the death mark, which fades
 * when the marked player breaks its line of sight.</li>
 * <li>Last stand at 15 %: the eclipse, skulls in all directions, turned a little further with every cast. Enough
 * damage breaks it off; either way it staggers afterwards.</li>
 * </ul>
 * Players of the Void path are left alone.
 */
public class VoidReaperEntity extends Monster implements GeoEntity, BossDeath.Dying {
    private static final EntityDataAccessor<Integer> REAPER_ACTION =
            SynchedEntityData.defineId(VoidReaperEntity.class, EntityDataSerializers.INT);
    private static final int ACTION_IDLE = 0;

    /**
     * The attacks with their length, cooldown and clip. The hit ticks below follow the clips: the controller blends
     * five ticks in, so a key at clip second s is seen on tick 20 s + 5.
     */
    public enum Attack implements BossMoves.Move {
        CLEAVE(24, 48, "cleave"),
        REAP(24, 0, "reap"),
        RIFT(36, 120, "rift_cast"),
        SNARE(26, 115, "snare"),
        SIPHON(42, 320, "siphon"),
        SHADOW_STEP(19, 140, "shadow_step"),
        DEATH_MARK(46, 280, "death_mark"),
        HARVEST(68, 420, "harvest"),
        SCYTHE_THROW(62, 200, "scythe_throw"),
        ECLIPSE(166, 0, "eclipse"),
        ENTRANCE(56, 0, "awaken"),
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
    /** The scythe leaves the hand, hangs at the end of its lane, turns back and is caught (the clip flies the same path). */
    public static final int THROW_TICK = 22;
    private static final int THROW_FAR_TICK = 34;
    public static final int THROW_BACK_TICK = 40;
    private static final int THROW_CATCH_TICK = 52;
    public static final int ECLIPSE_WARMUP_TICKS = 22;
    private static final int ECLIPSE_FIRST_TICK = 20;
    private static final int ECLIPSE_CASTS = 6;
    private static final int ENTRANCE_BURST_TICK = 38;

    private static final double CLEAVE_RADIUS = 4.6D;
    private static final double CLEAVE_HALF_ANGLE = 75.0D;
    private static final double REAP_RADIUS = 5.0D;
    private static final ResourceKey<DamageType> REAPING_DAMAGE =
            ResourceKey.create(Registries.DAMAGE_TYPE, new ResourceLocation("usless_mobs", "reaping"));
    private static final double RIFT_RANGE = 24.0D;
    /** One skull after the other, the last one on {@link #RIFT_HIT_TICK}. */
    private static final int[] RIFT_SHOT_TICKS = {12, 18, RIFT_HIT_TICK};
    private static final double RIFT_FAN_DEGREES = 24.0D;
    private static final double SKULL_SPEED = 0.85D;
    private static final double SKULL_BURST = 1.6D;
    private static final double SNARE_LENGTH = 15.0D;
    private static final double SNARE_HALF_WIDTH = 0.7D;
    private static final double SIPHON_RADIUS = 7.5D;
    private static final double HARVEST_RADIUS = 6.0D;
    private static final double HARVEST_PULL_RADIUS = 11.0D;
    private static final double MARK_RANGE = 22.0D;
    private static final double THROW_LENGTH = 13.0D;
    private static final double THROW_HALF_WIDTH = 1.5D;
    private static final double PHASE_RADIUS = 5.0D;
    private static final int ECLIPSE_SKULLS = 10;
    private static final double ECLIPSE_SKULL_SPEED = 0.55D;
    private static final float ECLIPSE_HEALTH = 0.15F;
    /** Share of its health that breaks the eclipse. */
    private static final float ECLIPSE_BREAK_SHARE = 0.04F;
    private static final double ATTACK_DAMAGE = 11.0D;
    /** Share of its health that breaks the siphon channel. */
    private static final float SIPHON_BREAK_SHARE = 0.035F;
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
    private final BossStage stage = new BossStage(this, this.bossEvent, "void_reaper");
    private final Set<UUID> struck = new HashSet<>();

    private int phase = 1;
    private Vec3 aimOrigin = Vec3.ZERO;
    private Vec3 aim = new Vec3(0.0D, 0.0D, 1.0D);
    private LivingEntity marked;
    private LivingEntity chained;
    private float channelDamage;
    private boolean eclipseSpent;

    public VoidReaperEntity(EntityType<? extends VoidReaperEntity> entityType, Level level) {
        super(entityType, level);
        this.xpReward = 80;
        this.setPersistenceRequired();
        this.moves.delay(Attack.RIFT, 60);
        this.moves.delay(Attack.SNARE, 80);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 420.0D)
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

    /** The scythe cuts the soul: armour, its enchantments and resistance do not help, only stepping aside does. */
    private DamageSource reaping() {
        return new DamageSource(this.level().registryAccess().registryOrThrow(Registries.DAMAGE_TYPE)
                .getHolderOrThrow(REAPING_DAMAGE), this);
    }

    /** What really arrives at the player; the game does not scale this damage type, so the steps are set here. */
    private float reapingDamage(float base) {
        return base * switch (this.level().getDifficulty()) {
            case PEACEFUL, EASY -> 0.6F;
            case HARD -> 1.1F;
            default -> 0.85F;
        };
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
        this.stage.showHealth();
        this.moves.tick();
        if (this.getTarget() instanceof Player player && AllegianceUtil.hasPath(player, AllegiancePath.VOID)) {
            this.setTarget(null);
        }
        if (this.rest.tick(this)) {
            startOver(level);
        }
        if (this.stage.tick()) {
            startAttack(Attack.ENTRANCE);
            this.stage.fillBar(Attack.ENTRANCE.length());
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
        if (this.phase == 3 && !this.eclipseSpent && this.getHealth() <= this.getMaxHealth() * ECLIPSE_HEALTH) {
            startAttack(Attack.ECLIPSE);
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
        if (distance <= RIFT_RANGE) { // it shoots at whoever keeps away or stands on a pillar
            offers.put(Attack.RIFT, distance > 6.0D ? 6 : 2);
        }
        if (distance > 5.0D && distance <= SNARE_LENGTH) {
            offers.put(Attack.SNARE, level ? 3 : 6); // a player on a pillar is fetched down
        }
        // from afar it closes in, face to face it slips behind its prey: standing still is never safe
        offers.put(Attack.SHADOW_STEP, distance > 7.0D ? 3 : 2);
        if (this.phase >= 2 && distance > 2.5D && distance <= THROW_LENGTH && level) {
            offers.put(Attack.SCYTHE_THROW, 5);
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
        this.struck.clear();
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
            case SCYTHE_THROW -> this.playSound(ModSounds.VOID_REAPER_AMBIENT.get(), 1.2F, 1.1F);
            case ECLIPSE -> {
                this.eclipseSpent = true;
                this.stage.finale();
                this.playSound(ModSounds.VOID_REAPER_SIPHON.get(), 1.8F, 0.5F);
            }
            case ENTRANCE -> this.playSound(ModSounds.VOID_REAPER_STEP.get(), 1.6F, 0.6F);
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
        } else if (attack == Attack.HARVEST || attack == Attack.ECLIPSE) {
            startAttack(Attack.STAGGER);
        }
    }

    /** Turns to the target and remembers the direction; the hit uses it too. */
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
            case SCYTHE_THROW -> tickScytheThrow(level, tick);
            case ECLIPSE -> tickEclipse(level, tick);
            case ENTRANCE -> tickEntrance(level, tick);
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
            if (tick == 9) {
                this.playSound(ModSounds.VOID_REAPER_CLEAVE.get(), 1.2F, 0.75F);
            }
        } else if (tick == REAP_HIT_TICK) {
            for (LivingEntity victim : BossZones.inRing(level, this.position(), REAP_RADIUS, 2.5D, this::isValidReaperTarget)) {
                if (victim.hurt(reaping(), reapingDamage(8.0F))) {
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

    /** Three skulls one after the other, each at where its prey is by then; from phase 2 on the last one is a fan. */
    private void tickRift(ServerLevel level, int tick) {
        LivingEntity target = this.getTarget();
        if (target != null && tick <= RIFT_HIT_TICK) {
            this.aim = BossZones.direction(this.position(), target.position(), this.aim);
        }
        for (int shot = 0; shot < RIFT_SHOT_TICKS.length; shot++) {
            if (tick != RIFT_SHOT_TICKS[shot]) {
                continue;
            }
            Vec3 from = skullOrigin();
            Vec3 way = target == null ? this.aim : target.getEyePosition().subtract(0.0D, 0.5D, 0.0D).subtract(from).normalize();
            int side = shot == RIFT_SHOT_TICKS.length - 1 && this.phase >= 2 ? 1 : 0;
            for (int i = -side; i <= side; i++) {
                Vec3 flat = BossZones.turn(new Vec3(way.x, 0.0D, way.z), i * RIFT_FAN_DEGREES);
                skull(from, new Vec3(flat.x, way.y, flat.z).scale(SKULL_SPEED), 6.0F);
            }
            this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 1.2F, 0.9F + 0.1F * shot);
        }
    }

    private Vec3 skullOrigin() {
        return new Vec3(this.getX() + this.aim.x * 0.9D, this.getY(0.65D), this.getZ() + this.aim.z * 0.9D);
    }

    /** A void skull that bursts where it hits and leaves blocks alone. */
    private void skull(Vec3 from, Vec3 velocity, float damage) {
        BossShot.straight(this, new ItemStack(Items.WITHER_SKELETON_SKULL), from, velocity)
                .hits(SKULL_BURST, this::isValidReaperTarget, victim -> {
                    if (victim.hurt(reaping(), reapingDamage(damage))) {
                        victim.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 0), this);
                    }
                })
                .looks(ModParticles.VOID_WISP.get(), ModSounds.VOID_REAPER_SNARE.get()).launch();
    }

    /** The soul chain flies straight ahead on tick 10 and hauls in whom it touches on tick 13. */
    private void tickSnare(ServerLevel level, int tick) {
        if (tick < SNARE_THROW_TICK) {
            Vec3 hand = skullOrigin(); // the chain gathers in its hand
            level.sendParticles(ModParticles.VOID_WISP.get(), hand.x, hand.y, hand.z, 3, 0.15D, 0.15D, 0.15D, 0.0D);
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
            if (this.chained.hurt(reaping(), reapingDamage(5.0F))) {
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
        if (tick < SIPHON_LAST_TICK && tick % 4 == 0) { // thin threads show whom it reaches
            for (LivingEntity victim : BossZones.inRing(level, this.position(), SIPHON_RADIUS, 3.0D, this::isValidReaperTarget)) {
                if (this.hasLineOfSight(victim)) {
                    drawChain(level, victim.getEyePosition());
                }
            }
        }
        if (tick == 5) {
            this.playSound(ModSounds.VOID_REAPER_SIPHON.get(), 1.2F, 1.0F);
        }
        if (tick < SIPHON_FIRST_TICK || tick > SIPHON_LAST_TICK || (tick - SIPHON_FIRST_TICK) % 10 != 0) {
            return;
        }
        for (LivingEntity victim : BossZones.inRing(level, this.position(), SIPHON_RADIUS, 3.0D, this::isValidReaperTarget)) {
            if (this.hasLineOfSight(victim) && victim.hurt(reaping(), reapingDamage(3.0F))) {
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
            victim.hurt(reaping(), reapingDamage(9.0F));
            victim.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, 1), this);
            this.playSound(ModSounds.VOID_REAPER_MARK.get(), 1.1F, 1.3F);
            level.sendParticles(ModParticles.VOID_WISP.get(), victim.getX(), victim.getY(0.8D), victim.getZ(),
                    30, 0.5D, 0.5D, 0.5D, 0.05D);
        }
    }

    /** Everything round it is sucked in, then the scythe goes round three times. Outrun it or hold a shield up. */
    private void tickHarvest(ServerLevel level, int tick) {
        if (tick <= HARVEST_HIT_TICKS[2]) {
            for (int i = 0; i < 6; i++) {
                double angle = this.random.nextDouble() * Math.PI * 2.0D;
                double away = 5.0D + this.random.nextDouble() * (HARVEST_PULL_RADIUS - 5.0D);
                level.sendParticles(i % 2 == 0 ? ParticleTypes.LARGE_SMOKE : ModParticles.VOID_WISP.get(),
                        this.getX() + Math.cos(angle) * away, this.getY() + 0.3D + this.random.nextDouble() * 1.8D, this.getZ() + Math.sin(angle) * away,
                        0, -Math.cos(angle), 0.0D, -Math.sin(angle), away * 0.06D);
            }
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
                    victim.hurt(reaping(), reapingDamage(8.0F));
                }
                level.sendParticles(ParticleTypes.SWEEP_ATTACK, this.getX(), this.getY(0.6D), this.getZ(), 12, 2.6D, 0.2D, 2.6D, 0.0D);
                this.stage.shake(1.4F, 14.0D);
            }
        }
    }

    /** How far the thrown scythe is down its lane (blocks); void_reaper's clip scythe_throw flies the same curve. */
    private static double scytheReach(int tick) {
        if (tick < THROW_TICK || tick > THROW_CATCH_TICK) {
            return 0.0D;
        }
        if (tick < THROW_FAR_TICK) {
            return THROW_LENGTH * Math.sin(Math.PI / 2.0D * (tick - THROW_TICK) / (THROW_FAR_TICK - THROW_TICK));
        }
        return tick <= THROW_BACK_TICK ? THROW_LENGTH
                : THROW_LENGTH * Math.cos(Math.PI / 2.0D * (tick - THROW_BACK_TICK) / (THROW_CATCH_TICK - THROW_BACK_TICK));
    }

    /** The scythe spins straight ahead, hangs there for a moment and comes back along it. */
    private void tickScytheThrow(ServerLevel level, int tick) {
        if (tick == THROW_TICK || tick == THROW_BACK_TICK) {
            this.playSound(ModSounds.VOID_REAPER_CLEAVE.get(), 1.4F, tick == THROW_TICK ? 0.7F : 0.85F);
            this.struck.clear(); // it can hit once on the way out and once on the way back
        }
        if (tick < THROW_TICK || tick > THROW_CATCH_TICK) {
            return;
        }
        double reach = scytheReach(tick);
        double before = scytheReach(Math.max(THROW_TICK, tick - 1));
        for (LivingEntity victim : BossZones.inRing(level, this.aimOrigin, THROW_LENGTH + 1.0D, 2.5D, this::isValidReaperTarget)) {
            double along = victim.position().subtract(this.aimOrigin).dot(this.aim);
            if (along > Math.min(reach, before) - 1.0D && along < Math.max(reach, before) + 1.0D
                    && BossZones.inLane(victim, this.aimOrigin, this.aim, THROW_LENGTH + 1.0D, THROW_HALF_WIDTH)
                    && this.struck.add(victim.getUUID())) {
                victim.hurt(reaping(), reapingDamage(8.0F));
            }
        }
        Vec3 at = this.aimOrigin.add(this.aim.scale(reach));
        level.sendParticles(ModParticles.CRIMSON_MOTE.get(), at.x, at.y + 1.0D, at.z, 4, 0.7D, 0.1D, 0.7D, 0.02D);
        if (tick % 4 == 0) {
            level.sendParticles(ParticleTypes.SWEEP_ATTACK, at.x, at.y + 1.0D, at.z, 1, 0.5D, 0.0D, 0.5D, 0.0D);
        }
    }

    /** The last stand: skulls in all directions, six times, and in between one straight at its prey. */
    private void tickEclipse(ServerLevel level, int tick) {
        LivingEntity target = this.getTarget();
        if (target != null) {
            this.aim = BossZones.direction(this.position(), target.position(), this.aim);
        }
        level.sendParticles(ParticleTypes.LARGE_SMOKE, this.getX(), this.getY(0.4D), this.getZ(), 2, 0.4D, 0.6D, 0.4D, 0.01D);
        int since = tick - ECLIPSE_FIRST_TICK;
        int cast = since / ECLIPSE_WARMUP_TICKS;
        if (since < 0 || cast >= ECLIPSE_CASTS) {
            return;
        }
        if (since % ECLIPSE_WARMUP_TICKS == 0) {
            Vec3 centre = new Vec3(this.getX(), this.getY() + 1.0D, this.getZ());
            for (int i = 0; i < ECLIPSE_SKULLS; i++) {
                Vec3 way = BossZones.turn(this.aim, 360.0D * (i + (cast & 1) * 0.5D) / ECLIPSE_SKULLS);
                skull(centre.add(way.scale(1.2D)), way.scale(ECLIPSE_SKULL_SPEED), 8.0F);
            }
            this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 1.5F, 0.6F + 0.06F * cast);
            this.stage.shake(1.2F, 26.0D);
        } else if (since % ECLIPSE_WARMUP_TICKS == ECLIPSE_WARMUP_TICKS / 2 && target != null) {
            Vec3 from = skullOrigin();
            skull(from, target.getEyePosition().subtract(0.0D, 0.5D, 0.0D).subtract(from).normalize().scale(SKULL_SPEED), 6.0F);
            this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 1.0F, 1.2F);
        }
    }

    /** It rises out of the void and shows its scythe; nobody can hurt or be hurt meanwhile. */
    private void tickEntrance(ServerLevel level, int tick) {
        takeAim();
        if (tick < ENTRANCE_BURST_TICK) {
            level.sendParticles(ParticleTypes.PORTAL, this.getX(), this.getY(0.2D), this.getZ(), 10, 0.8D, 0.3D, 0.8D, 0.5D);
            level.sendParticles(ModParticles.VOID_WISP.get(), this.getX(), this.getY() + 0.1D, this.getZ(), 3, 0.8D, 0.05D, 0.8D, 0.02D);
        } else if (tick == ENTRANCE_BURST_TICK) {
            level.sendParticles(ParticleTypes.REVERSE_PORTAL, this.getX(), this.getY(0.5D), this.getZ(), 120, 0.5D, 0.6D, 0.5D, 0.6D);
            this.playSound(ModSounds.VOID_REAPER_AMBIENT.get(), 1.8F, 0.55F);
            this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 1.4F, 0.6F);
            this.stage.shake(1.8F, 30.0D);
        }
    }

    private void tickPhase(ServerLevel level, int tick) {
        if (tick == 1) {
            this.stage.phase(this.phase);
        }
        if (tick < PHASE_BURST_TICK) {
            level.sendParticles(ParticleTypes.PORTAL, this.getX(), this.getY(0.6D), this.getZ(), 6, 0.6D, 0.8D, 0.6D, 0.6D);
        } else if (tick == PHASE_BURST_TICK) {
            for (LivingEntity victim : BossZones.inRing(level, this.position(), PHASE_RADIUS, 3.0D, this::isValidReaperTarget)) {
                victim.hurt(reaping(), reapingDamage(4.0F));
                BossZones.push(victim, this.position(), 1.3D, 0.4D);
            }
            level.sendParticles(ParticleTypes.REVERSE_PORTAL, this.getX(), this.getY(0.5D), this.getZ(), 120, 0.5D, 0.6D, 0.5D, 0.6D);
            level.sendParticles(ModParticles.CRIMSON_MOTE.get(), this.getX(), this.getY(0.5D), this.getZ(), 60, 1.8D, 0.8D, 1.8D, 0.08D);
            this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 1.6F, 0.55F);
            this.stage.shake(2.4F, 26.0D);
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
        this.eclipseSpent = false;
        this.stage.reset();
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
        if (!living.hurt(reaping(), reapingDamage((float) this.getAttributeValue(Attributes.ATTACK_DAMAGE)))) {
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
        if (!absolute && (running == Attack.PHASE || running == Attack.ENTRANCE)) {
            return false; // neither the entrance nor a change of phase can be skipped by a burst of damage
        }
        float before = this.getHealth();
        boolean hurt = super.hurt(source, !absolute && running == Attack.STAGGER ? amount * STAGGER_DAMAGE_FACTOR : amount);
        if (hurt && !this.level().isClientSide) {
            this.rest.disturbed();
            if ((running == Attack.SIPHON || running == Attack.ECLIPSE) && this.isAlive()) {
                this.channelDamage += before - this.getHealth();
                if (this.channelDamage >= this.getMaxHealth() * (running == Attack.SIPHON ? SIPHON_BREAK_SHARE : ECLIPSE_BREAK_SHARE)) {
                    startAttack(Attack.STAGGER);
                    this.stage.announce("broken");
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
    protected void tickDeath() {
        BossDeath.tick(this, this.stage, 0.0D, this::playDeath);
    }

    /** The souls it reaped break free, then the void it came from sucks it in. */
    private void playDeath(ServerLevel level, int tick) {
        double x = this.getX();
        double y = this.getY() + 0.9D;
        double z = this.getZ();
        if (tick <= 44) {
            if (tick % 2 == 0) {
                level.sendParticles(ParticleTypes.SOUL, x, y + 0.4D, z, 2, 0.4D, 0.6D, 0.4D, 0.06D);
            }
            if (tick % 9 == 1) {
                this.playSound(SoundEvents.SOUL_ESCAPE, 3.0F, 0.7F + tick * 0.01F);
            }
        }
        if (tick == 24) {
            this.playSound(ModSounds.VOID_REAPER_RIFT.get(), 1.8F, 0.5F);
        }
        if (tick >= 24 && tick < BossDeath.TICKS) { // portal dust flies towards the point it is sent to
            level.sendParticles(ParticleTypes.PORTAL, x, y, z, 6 + tick / 6, 0.1D, 0.1D, 0.1D, 1.6D);
            level.sendParticles(ParticleTypes.SQUID_INK, x, y, z, 1, 0.1D, 0.1D, 0.1D, 0.0D);
        } else if (tick == BossDeath.TICKS) {
            level.sendParticles(ParticleTypes.REVERSE_PORTAL, x, y, z, 60, 0.05D, 0.05D, 0.05D, 0.25D);
            level.sendParticles(ParticleTypes.SCULK_SOUL, x, y, z, 4, 0.1D, 0.1D, 0.1D, 0.03D);
            this.playSound(SoundEvents.ENDERMAN_TELEPORT, 2.0F, 0.4F);
        }
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        if (this.level() instanceof ServerLevel level) {
            this.bossEvent.setProgress(0.0F);
            this.minions.dismiss(level);
            this.stage.victory();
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
        tag.putBoolean("ReaperEclipseSpent", this.eclipseSpent);
        this.stage.save(tag);
        this.minions.save(tag);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.phase = Mth.clamp(tag.getInt("ReaperPhase"), 1, 3);
        this.eclipseSpent = tag.getBoolean("ReaperEclipseSpent");
        this.stage.load(tag);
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
        this.stage.joined(player);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        this.bossEvent.removePlayer(player);
    }

    // ------------------------------------------------------------------------------------ animation, sounds
    /** The thrown scythe flies far out of the hitbox and has to be drawn even when the reaper itself is off screen. */
    @Override
    public AABB getBoundingBoxForCulling() {
        AABB box = super.getBoundingBoxForCulling();
        return this.entityData.get(REAPER_ACTION) == Attack.SCYTHE_THROW.ordinal() + 1 ? box.inflate(THROW_LENGTH + 2.0D) : box;
    }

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
