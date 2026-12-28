package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.entity.boss.BossDifficultyProfile;
import com.Momik.usless_mobs.entity.boss.BossDeath;
import com.Momik.usless_mobs.entity.boss.BossMinions;
import com.Momik.usless_mobs.entity.boss.BossMoves;
import com.Momik.usless_mobs.entity.boss.BossRest;
import com.Momik.usless_mobs.entity.boss.BossSpike;
import com.Momik.usless_mobs.entity.boss.BossSpikes;
import com.Momik.usless_mobs.entity.boss.BossStage;
import com.Momik.usless_mobs.entity.boss.BossWaves;
import com.Momik.usless_mobs.entity.boss.BossZones;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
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
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Ravager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.mysith.registry.ModParticles;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

import java.util.EnumMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Living Warden, the boss of the Living path: a giant stag of living wood with three phases (100 / 66 / 33 % health).
 * It awakens when the first player comes close. One attack at a time, announced by its pose and by what comes out of the ground,
 * never by a mark.
 * <ul>
 * <li>Phase 1: antler thrust, antler sweep (there and back), root wave (rows of spikes, the gaps are safe), root cage
 * round the target, a gust that blows everybody away, antler charge. If the charge ends at a wall the warden staggers and takes more
 * damage.</li>
 * <li>Phase 2: the ground rupture (roots chase the target), three stomps whose waves have to be jumped over, and web cave spiders.</li>
 * <li>Phase 3: root spirits whose threads heal the warden until they are destroyed.</li>
 * <li>Last stand at 15 %: the wrath of the forest, five times rows of roots through the whole arena, each time
 * turned a little further. Enough damage breaks it off; either way the warden is exhausted afterwards.</li>
 * </ul>
 * Players of the Living path are left alone.
 */
public class LivingBossEntity extends Ravager implements UmrBlockbenchMob, BossDeath.Dying {
    /** The attacks with their length, cooldown and clip. */
    public enum Attack implements BossMoves.Move {
        ROOT_WAVE(44, 170, "root_wave"),
        RUPTURE(48, 220, "rupture"),
        ROOT_CAGE(36, 155, "root_cage"),
        PULSE(32, 150, "pulse"),
        CHARGE(54, 210, "charge"),
        CALL(40, 420, "roar"),
        SWEEP(48, 130, "sweep"),
        TRAMPLE(84, 340, "trample"),
        WRATH(172, 0, "wrath"),
        ENTRANCE(60, 0, "awaken"),
        PHASE(40, 0, "roar"),
        STAGGER(48, 0, "stagger");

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

    public static final int ROOT_WAVE_WARMUP_TICKS = 32;
    public static final int GROUND_RUPTURE_WARMUP_TICKS = 24;
    public static final int ROOT_CAGE_WARMUP_TICKS = 26;
    /** From this tick on the cage stays where it is, so a step aside avoids it. */
    public static final int ROOT_CAGE_LOCK_TICK = 12;
    public static final int PULSE_WARMUP_TICKS = 20;
    public static final int CHARGE_WARMUP_TICKS = 24;
    public static final int SWEEP_WARMUP_TICKS = 22;
    /** The antlers come back the other way. */
    public static final int SWEEP_RETURN_TICK = 36;
    public static final int TRAMPLE_WARMUP_TICKS = 24;
    /** Ticks between two of the three stomps. */
    public static final int TRAMPLE_INTERVAL = 16;
    public static final int WRATH_WARMUP_TICKS = 28;
    public static final int WRATH_FIRST_TICK = 20;
    public static final int WRATH_ERUPTIONS = 5;
    /** From here on roots reach for the dead warden. */
    private static final int DEATH_ROOTS_TICK = 42;
    private static final int PHASE_BURST_TICK = 24;

    /** Rows of root spikes in a root wave; the gaps between them are safe. */
    public static final int ROOT_ROWS = 8;
    private static final double ROW_START = 2.6D;
    private static final double ROW_SPACING = 1.25D;
    private static final int SPIKE_WARN_TICKS = 9;
    private static final int RUPTURE_FIRST_TICK = 12;
    private static final int RUPTURE_INTERVAL = 6;
    private static final double CAGE_RADIUS = 1.8D;
    private static final double PULSE_RADIUS = 6.5D;
    private static final double CHARGE_LENGTH = 22.0D;
    private static final double CHARGE_SPEED = 0.85D;
    private static final double SWEEP_RADIUS = 6.5D;
    private static final double SWEEP_HALF_ANGLE = 75.0D;
    private static final double WAVE_START = 2.0D;
    private static final double WAVE_REACH = 14.0D;
    private static final int WAVE_TICKS = 28;
    private static final double WRATH_RADIUS = 14.0D;
    public static final int WRATH_ROWS = 10;
    private static final int WRATH_SPIKE_WARN_TICKS = 14;
    private static final float WRATH_HEALTH = 0.15F;
    /** Losing this share of its health during the wrath breaks it off. */
    private static final float WRATH_BREAK_SHARE = 0.06F;
    private static final double SPIRIT_THREAD_RANGE = 24.0D;
    private static final int THORN_COUNTER_COOLDOWN = 75;
    private static final int MINION_LIFE_TICKS = 20 * 30;
    private static final float STAGGER_DAMAGE_FACTOR = 1.25F;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private final ServerBossEvent bossEvent = new ServerBossEvent(
            Component.translatable("entity.usless_mobs.living_boss"),
            BossEvent.BossBarColor.GREEN,
            BossEvent.BossBarOverlay.NOTCHED_6);
    private final BossMoves<Attack> moves = new BossMoves<>(Attack.class);
    private final BossMinions minions = new BossMinions();
    private final BossRest rest = new BossRest();
    private final BossStage stage = new BossStage(this, this.bossEvent, "living_boss");

    private int phase = 1;
    private int thornCounterCooldown;
    private Vec3 mark = Vec3.ZERO;
    private Vec3 aim = new Vec3(0.0D, 0.0D, 1.0D);
    private final Set<UUID> rammed = new HashSet<>();
    private final BossWaves waves = new BossWaves();
    private boolean wrathSpent;
    private float wrathHealth;

    public LivingBossEntity(EntityType<? extends Ravager> entityType, Level level) {
        super(entityType, level);
        this.xpReward = 90;
        this.setPersistenceRequired();
        this.moves.delay(Attack.ROOT_WAVE, 100);
        this.moves.delay(Attack.ROOT_CAGE, 60);
        this.moves.delay(Attack.CHARGE, 50);
        this.moves.delay(Attack.PULSE, 60);
        this.moves.delay(Attack.TRAMPLE, 60);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Ravager.createAttributes()
                .add(Attributes.MAX_HEALTH, 220.0D)
                .add(Attributes.ATTACK_DAMAGE, 15.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.31D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.85D)
                .add(Attributes.FOLLOW_RANGE, 42.0D);
    }

    private BossDifficultyProfile difficultyProfile() {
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
        this.stage.showHealth();
        this.moves.tick();
        if (this.thornCounterCooldown > 0) {
            this.thornCounterCooldown--;
        }
        if (this.tickCount % 20 == 1) {
            syncDifficultyAttackDamage();
        }
        if (this.getTarget() instanceof Player player && AllegianceUtil.hasPath(player, AllegiancePath.LIVING)) {
            this.setTarget(null);
            player.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 80, 0, true, false, true));
        }
        if (this.rest.tick(this)) {
            startOver(level);
        }
        if (this.stage.tick()) {
            startAttack(Attack.ENTRANCE);
            this.stage.fillBar(Attack.ENTRANCE.length());
        }
        if (this.tickCount % 20 == 0) {
            level.sendParticles(ModParticles.MOSS_SPORE.get(), this.getX(), this.getY(0.9D), this.getZ(),
                    2, 0.8D, 0.5D, 0.8D, 0.0D);
            tickMinions(level);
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
        if (this.phase == 3 && !this.wrathSpent && this.getHealth() <= this.getMaxHealth() * WRATH_HEALTH) {
            startAttack(Attack.WRATH);
            return;
        }
        LivingEntity target = this.getTarget();
        if (target != null && target.isAlive() && this.moves.free() && this.hasLineOfSight(target)) {
            Attack next = this.moves.choose(offers(level, target), this.random);
            if (next != null) {
                startAttack(next);
            }
        }
    }

    private Map<Attack, Integer> offers(ServerLevel level, LivingEntity target) {
        Map<Attack, Integer> offers = new EnumMap<>(Attack.class);
        double distance = this.distanceTo(target);
        boolean even = Math.abs(target.getY() - this.getY()) < 2.5D;
        if (distance <= 12.0D && even) {
            offers.put(Attack.ROOT_WAVE, 3);
        }
        if (distance <= 16.0D) {
            offers.put(Attack.ROOT_CAGE, 3);
        }
        if (distance <= PULSE_RADIUS) {
            offers.put(Attack.PULSE, 3);
        }
        if (distance <= SWEEP_RADIUS && even) {
            offers.put(Attack.SWEEP, 5);
        }
        if (distance > 6.0D && distance <= CHARGE_LENGTH && even) {
            offers.put(Attack.CHARGE, 5);
        }
        if (this.phase >= 2 && distance <= WAVE_REACH && even) {
            offers.put(Attack.TRAMPLE, 4);
        }
        if (this.phase >= 2 && distance <= 20.0D) {
            offers.put(Attack.RUPTURE, 3);
            if (this.minions.alive(level).size() < difficultyProfile().livingSummonCap() / 2.0F) {
                offers.put(Attack.CALL, 3);
            }
        }
        return offers;
    }

    /** Begins an attack now (AI, GameTests and visual QA). */
    public void startAttack(Attack attack) {
        this.moves.start(attack, difficultyProfile());
        LivingEntity target = this.getTarget();
        if (target != null) {
            this.aim = BossZones.direction(this.position(), target.position(), this.getLookAngle());
        } else {
            this.aim = BossZones.direction(Vec3.ZERO, this.getLookAngle(), new Vec3(0.0D, 0.0D, 1.0D));
        }
        if (attack != Attack.STAGGER) {
            faceAim();
        }
        this.mark = attack == Attack.ROOT_WAVE || target == null ? this.position() : target.position();
        this.rammed.clear();
        this.waves.clear();
        this.triggerAnim(ACTION, attack.clip);
        switch (attack) {
            case ROOT_WAVE -> this.playSound(ModSounds.LIVING_BOSS_ROAR.get(), 1.3F, 0.62F);
            case RUPTURE -> this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.3F, 0.4F);
            case ROOT_CAGE -> this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.1F, 0.55F);
            case PULSE -> this.playSound(ModSounds.LIVING_BOSS_PULSE.get(), 0.9F, 0.65F);
            case CHARGE -> this.playSound(ModSounds.LIVING_BOSS_AMBIENT.get(), 1.4F, 0.6F);
            case SWEEP -> this.playSound(ModSounds.LIVING_BOSS_AMBIENT.get(), 1.3F, 0.8F);
            case TRAMPLE -> this.playSound(ModSounds.LIVING_BOSS_ROAR.get(), 1.3F, 0.8F);
            case WRATH -> {
                this.wrathSpent = true;
                this.wrathHealth = this.getHealth();
                this.stage.finale();
                this.playSound(ModSounds.LIVING_BOSS_ROAR.get(), 1.8F, 0.42F);
            }
            case ENTRANCE -> this.playSound(ModSounds.LIVING_BOSS_AMBIENT.get(), 1.4F, 0.5F);
            case CALL, PHASE -> this.playSound(ModSounds.LIVING_BOSS_ROAR.get(), 1.5F, attack == Attack.PHASE ? 0.5F : 0.65F);
            case STAGGER -> this.playSound(ModSounds.LIVING_BOSS_HURT.get(), 1.5F, 0.6F);
        }
    }

    private void finish(Attack attack) {
        if (attack == Attack.WRATH) {
            startAttack(Attack.STAGGER); // its last strength is spent
            return;
        }
        this.moves.end(attack == Attack.PHASE || attack == Attack.STAGGER ? 10 : 24);
    }

    private void faceAim() {
        float yaw = (float) (Mth.atan2(this.aim.z, this.aim.x) * Mth.RAD_TO_DEG) - 90.0F;
        this.setYRot(yaw);
        this.yBodyRot = yaw;
        this.yHeadRot = yaw;
    }

    private void tickAttack(ServerLevel level, Attack attack, int tick) {
        switch (attack) {
            case ROOT_WAVE -> tickRootWave(level, tick);
            case RUPTURE -> tickGroundRupture(level, tick);
            case ROOT_CAGE -> tickRootCage(level, tick);
            case PULSE -> tickPulse(level, tick);
            case CHARGE -> tickCharge(level, tick);
            case CALL -> {
                if (tick == 12) {
                    callMinions(level);
                }
            }
            case SWEEP -> tickSweep(level, tick);
            case TRAMPLE -> tickTrample(level, tick);
            case WRATH -> tickWrath(level, tick);
            case ENTRANCE -> tickEntrance(level, tick);
            case PHASE -> tickPhase(level, tick);
            case STAGGER -> {
                if (tick % 6 == 0) {
                    level.sendParticles(ParticleTypes.CRIT, this.getX() + this.aim.x * 2.0D, this.getY(1.0D),
                            this.getZ() + this.aim.z * 2.0D, 4, 0.5D, 0.2D, 0.5D, 0.05D);
                }
            }
        }
    }

    private void syncDifficultyAttackDamage() {
        var attackDamage = this.getAttribute(Attributes.ATTACK_DAMAGE);
        double scaledDamage = 15.0D * difficultyProfile().damageMultiplier();
        if (attackDamage != null && Math.abs(attackDamage.getBaseValue() - scaledDamage) > 0.001D) {
            attackDamage.setBaseValue(scaledDamage);
        }
    }

    // ------------------------------------------------------------------------------------ attacks
    /** The spikes of one root attack; everybody is hit by them at most once. */
    private BossSpikes roots(int warn, float damage, MobEffectInstance effect) {
        Vec3 centre = this.position();
        return new BossSpikes(this, BossSpike.Kind.ROOT, warn, this::isLivingBossTarget, living -> {
            living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(damage));
            living.addEffect(new MobEffectInstance(effect), this);
            BossZones.push(living, centre, 0.35D, 0.45D);
        });
    }

    /** The stomp sends rows of root spikes outwards; from phase 2 on a second set follows through the gaps. */
    private void tickRootWave(ServerLevel level, int tick) {
        if (tick == ROOT_WAVE_WARMUP_TICKS - SPIKE_WARN_TICKS) {
            double reach = this.phase >= 2 ? 12.0D : 9.5D;
            MobEffectInstance slowed = new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 50, 1);
            for (int set = 0; set < (this.phase >= 2 ? 2 : 1); set++) {
                BossSpikes spikes = roots(SPIKE_WARN_TICKS, 7.0F, slowed);
                for (int row = 0; row < ROOT_ROWS; row++) {
                    spikes.row(this.position(), BossZones.turn(this.aim, 360.0D * (row + set * 0.5D) / ROOT_ROWS),
                            ROW_START, reach, ROW_SPACING, SPIKE_WARN_TICKS + set * 16, 1.1D);
                }
            }
        } else if (tick == ROOT_WAVE_WARMUP_TICKS) {
            burst(level, this.position().add(this.aim.scale(2.0D)), 1.0D, 50);
            this.stage.shake(2.4F, 24.0D);
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.45F, 0.5F);
        }
    }

    /** With its antlers in the ground it lets roots break out under its prey again and again: keep running. */
    private void tickGroundRupture(ServerLevel level, int tick) {
        LivingEntity target = this.getTarget();
        int since = tick - RUPTURE_FIRST_TICK;
        if (since >= 0 && since % RUPTURE_INTERVAL == 0 && tick <= 36 && target != null) {
            int strike = GROUND_RUPTURE_WARMUP_TICKS - RUPTURE_FIRST_TICK;
            Vec3 at = target.position();
            roots(strike, 6.0F, new MobEffectInstance(MobEffects.POISON, 60, 0))
                    .one(at, strike, 1.35F, 8)
                    .ring(at, 1.15D, 4, strike + 1, 0.8F, 8);
        }
        if (since == 0) {
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.4F, 0.55F);
            this.stage.shake(1.6F, 24.0D);
            burst(level, this.position().add(this.aim.scale(2.6D)), 0.8D, 40);
        }
    }

    /** Roots grow in a circle round the place where the target stood on tick 12 and close over it on tick 26. */
    private void tickRootCage(ServerLevel level, int tick) {
        LivingEntity target = this.getTarget();
        if (tick < ROOT_CAGE_LOCK_TICK && target != null) {
            this.mark = target.position();
        } else if (tick == ROOT_CAGE_LOCK_TICK) {
            new BossSpikes(this, BossSpike.Kind.ROOT, 4, living -> false, living -> { }).ring(this.mark, CAGE_RADIUS + 0.4D, 9, 5, 1.0F, 24);
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.0F, 0.8F);
        } else if (tick == ROOT_CAGE_WARMUP_TICKS - 6) {
            new BossSpikes(this, BossSpike.Kind.ROOT, 6, living -> false, living -> { }).one(this.mark, 6, 1.4F, 10).ring(this.mark, 0.9D, 4, 6, 1.0F, 10);
        } else if (tick == ROOT_CAGE_WARMUP_TICKS) {
            for (LivingEntity living : BossZones.inRing(level, this.mark, CAGE_RADIUS, 2.0D, this::isLivingBossTarget)) {
                living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(5.5F));
                living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, this.phase >= 2 ? 80 : 60, 3), this);
            }
            burst(level, this.mark, 0.8D, 40);
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.35F, 0.5F);
        }
    }

    /** It breathes in and blows everybody near it away; each hit feeds it. */
    private void tickPulse(ServerLevel level, int tick) {
        if (tick < PULSE_WARMUP_TICKS) {
            for (int i = 0; i < 4; i++) { // it draws a deep breath
                double angle = this.random.nextDouble() * Math.PI * 2.0D;
                Vec3 out = new Vec3(Math.cos(angle), 0.1D, Math.sin(angle));
                level.sendParticles(ModParticles.MOSS_SPORE.get(), this.getX() + out.x * 5.0D, this.getY(0.6D), this.getZ() + out.z * 5.0D,
                        0, -out.x, 0.0D, -out.z, 0.3D);
            }
        } else if (tick == PULSE_WARMUP_TICKS) {
            for (LivingEntity living : BossZones.inRing(level, this.position(), PULSE_RADIUS, 2.0D, this::isLivingBossTarget)) {
                if (living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(5.0F))) {
                    this.heal(3.0F);
                }
                living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 50, 1), this);
                BossZones.push(living, this.position(), 0.7D, 0.25D);
            }
            gust(level, PULSE_RADIUS);
            this.stage.shake(1.4F, 16.0D);
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.3F, 0.6F);
        }
    }

    /** A wall of dust and leaves that flies away from the body. */
    private void gust(ServerLevel level, double reach) {
        for (int i = 0; i < 40; i++) {
            double angle = Math.PI * 2.0D * i / 40;
            level.sendParticles(i % 2 == 0 ? ParticleTypes.CLOUD : ModParticles.MOSS_SPORE.get(), this.getX() + Math.cos(angle) * 2.0D, this.getY(0.3D),
                    this.getZ() + Math.sin(angle) * 2.0D, 0, Math.cos(angle), 0.05D, Math.sin(angle), reach * 0.09D);
        }
    }

    /** Antlers down, it scrapes the ground, then it runs. A wall at the end of the lane stuns it. */
    private void tickCharge(ServerLevel level, int tick) {
        LivingEntity target = this.getTarget();
        if (tick < CHARGE_WARMUP_TICKS) {
            if (tick <= CHARGE_WARMUP_TICKS / 2 && target != null) {
                this.aim = BossZones.direction(this.position(), target.position(), this.aim);
            }
            faceAim();
            if (tick == 6 || tick == 12 || tick == 18) { // the hoof throws the ground up behind it
                Vec3 hoof = this.position().add(this.aim.scale(1.2D));
                BlockState ground = level.getBlockState(this.blockPosition().below());
                level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), hoof.x, hoof.y + 0.2D, hoof.z, 14, 0.3D, 0.1D, 0.3D, 0.2D);
                this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 0.6F, 1.4F);
            }
            return;
        }
        faceAim();
        if (this.horizontalCollision && tick > CHARGE_WARMUP_TICKS + 2) {
            this.setDeltaMovement(this.aim.scale(-0.35D).add(0.0D, 0.2D, 0.0D));
            burst(level, this.position().add(this.aim.scale(2.0D)), 1.2D, 50);
            this.stage.shake(2.8F, 28.0D);
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.6F, 0.7F);
            startAttack(Attack.STAGGER);
            return;
        }
        if (tick == this.moves.current().length()) {
            this.triggerAnim(ACTION, "attack"); // it ends the run with a toss of the antlers
            return;
        }
        this.setDeltaMovement(this.aim.x * CHARGE_SPEED, this.getDeltaMovement().y, this.aim.z * CHARGE_SPEED);
        this.hasImpulse = true;
        for (LivingEntity living : level.getEntitiesOfClass(LivingEntity.class,
                this.getBoundingBox().move(this.aim.scale(0.8D)).inflate(0.2D), this::isLivingBossTarget)) {
            if (this.rammed.add(living.getUUID())) {
                living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(12.0F));
                BossZones.push(living, this.position().subtract(this.aim.scale(2.0D)), 1.4D, 0.5D);
            }
        }
        if (tick % 3 == 0) {
            level.sendParticles(ModParticles.MOSS_SPORE.get(), this.getX(), this.getY() + 0.2D, this.getZ(), 6, 1.0D, 0.1D, 1.0D, 0.02D);
        }
        if (tick % 6 == 0) {
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 0.8F, 1.1F);
        }
    }

    /** The antlers mow through everything in front, first from one side, then back from the other. */
    private void tickSweep(ServerLevel level, int tick) {
        if (tick != SWEEP_WARMUP_TICKS && tick != SWEEP_RETURN_TICK) {
            return;
        }
        int side = tick == SWEEP_WARMUP_TICKS ? 1 : -1;
        for (LivingEntity living : BossZones.inRing(level, this.position(), SWEEP_RADIUS, 2.5D, this::isLivingBossTarget)) {
            if (BossZones.inSector(living, this.position(), this.aim, SWEEP_HALF_ANGLE)) {
                living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(7.0F));
                Vec3 along = BossZones.turn(this.aim, 90.0D * side);
                living.push(along.x * 0.8D + this.aim.x * 0.4D, 0.3D, along.z * 0.8D + this.aim.z * 0.4D);
                living.hurtMarked = true;
            }
        }
        for (int i = -3; i <= 3; i++) {
            Vec3 at = this.position().add(BossZones.turn(this.aim, i * SWEEP_HALF_ANGLE / 3.0D).scale(SWEEP_RADIUS * 0.7D));
            level.sendParticles(ParticleTypes.SWEEP_ATTACK, at.x, at.y + 1.0D, at.z, 1, 0.0D, 0.0D, 0.0D, 0.0D);
            burst(level, at, 0.4D, 8);
        }
        this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.1F, 1.2F);
        this.stage.shake(1.0F, 14.0D);
    }

    /** Three stomps, and each sends a wave through the ground that has to be jumped over. */
    private void tickTrample(ServerLevel level, int tick) {
        int stomp = tick - TRAMPLE_WARMUP_TICKS;
        if (stomp >= 0 && stomp % TRAMPLE_INTERVAL == 0 && stomp / TRAMPLE_INTERVAL < 3) {
            this.waves.send(this.position(), WAVE_START, WAVE_REACH, WAVE_TICKS);
            burst(level, this.position().add(this.aim.scale(2.0D)), 1.2D, 40);
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.5F, 0.6F + 0.1F * stomp / TRAMPLE_INTERVAL);
            this.stage.shake(1.8F, 22.0D);
        }
        this.waves.tick(level, this::isLivingBossTarget, caught -> {
            caught.living().hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(6.0F));
            BossZones.push(caught.living(), caught.centre(), 0.5D, 0.45D);
        });
    }

    /** The last stand: five times rows of roots break out through the whole arena, turned a little further every time. */
    private void tickWrath(ServerLevel level, int tick) {
        if (this.wrathHealth - this.getHealth() >= this.getMaxHealth() * WRATH_BREAK_SHARE) {
            this.playSound(ModSounds.LIVING_BOSS_HURT.get(), 1.8F, 0.5F);
            startAttack(Attack.STAGGER);
            this.stage.announce("broken");
            return;
        }
        int since = tick - WRATH_FIRST_TICK;
        if (since < 0) {
            return;
        }
        int eruption = since / WRATH_WARMUP_TICKS;
        if (since % WRATH_WARMUP_TICKS == 0 && eruption < WRATH_ERUPTIONS) {
            LivingEntity target = this.getTarget();
            if (target != null) { // one row always runs at its prey
                this.aim = BossZones.direction(this.position(), target.position(), this.aim);
                faceAim();
            }
            BossSpikes spikes = roots(WRATH_SPIKE_WARN_TICKS, 8.0F, new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 30, 0));
            for (int row = 0; row < WRATH_ROWS; row++) {
                spikes.row(this.position(), BossZones.turn(this.aim, 360.0D * row / WRATH_ROWS), ROW_START, WRATH_RADIUS, ROW_SPACING,
                        WRATH_SPIKE_WARN_TICKS, 1.4D);
            }
        }
        if (since % WRATH_WARMUP_TICKS == WRATH_SPIKE_WARN_TICKS && eruption < WRATH_ERUPTIONS) {
            burst(level, this.position(), 2.0D, 60);
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.7F, 0.5F + 0.05F * eruption);
            this.stage.shake(2.6F, 26.0D);
        }
    }

    /** It rises from its sleep among the roots and bellows; nobody can hurt or be hurt meanwhile. */
    private void tickEntrance(ServerLevel level, int tick) {
        LivingEntity target = this.getTarget();
        if (target != null) {
            this.aim = BossZones.direction(this.position(), target.position(), this.aim);
            faceAim();
        }
        if (tick % 4 == 1 && tick < 30) {
            burst(level, this.position(), 1.6D, 14);
            if (tick == 13) { // the forest rises with it
                new BossSpikes(this, BossSpike.Kind.ROOT, 6, living -> false, living -> { }).ring(this.position(), 3.0D, 10, 8, 1.2F, 14);
            }
        } else if (tick == 34) {
            this.playSound(ModSounds.LIVING_BOSS_ROAR.get(), 1.8F, 0.55F);
            this.stage.shake(2.2F, 30.0D);
            burst(level, this.position(), 3.0D, 120);
        }
    }

    private void tickPhase(ServerLevel level, int tick) {
        if (tick == 1) {
            this.stage.phase(this.phase);
        } else if (tick == PHASE_BURST_TICK) {
            for (LivingEntity living : BossZones.inRing(level, this.position(), PULSE_RADIUS, 3.0D, this::isLivingBossTarget)) {
                living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(4.0F));
                BossZones.push(living, this.position(), 1.4D, 0.45D);
            }
            gust(level, PULSE_RADIUS);
            burst(level, this.position().add(0.0D, 1.5D, 0.0D), 1.2D, 80);
            this.stage.shake(2.6F, 28.0D);
            this.playSound(ModSounds.LIVING_BOSS_PULSE.get(), 1.6F, 0.5F);
            this.bossEvent.setColor(barColor());
            callMinions(level);
        }
    }

    private BossEvent.BossBarColor barColor() {
        return this.phase >= 3 ? BossEvent.BossBarColor.RED : this.phase == 2 ? BossEvent.BossBarColor.YELLOW : BossEvent.BossBarColor.GREEN;
    }

    // ------------------------------------------------------------------------------------ helpers of the warden
    /** Web cave spiders in phase 2, root spirits in phase 3; both wither away after 30 seconds. */
    private void callMinions(ServerLevel level) {
        int cap = difficultyProfile().livingSummonCap();
        int count = Math.min(Math.max(1, cap / 2), cap - this.minions.alive(level).size());
        for (int i = 0; i < count; i++) {
            Mob minion = this.phase >= 3 ? ModEntities.ROOT_SPIRIT.get().create(level) : ModEntities.WEB_CAVE_SPIDER.get().create(level);
            if (minion == null) {
                return;
            }
            Vec3 at = this.position().add(BossZones.turn(this.aim, 60.0D + 360.0D * i / count).scale(3.2D));
            minion.moveTo(at.x, at.y + 0.4D, at.z, this.random.nextFloat() * 360.0F, 0.0F);
            if (!level.noCollision(minion)) {
                minion.moveTo(this.getX(), this.getY() + 0.4D, this.getZ(), minion.getYRot(), 0.0F);
            }
            if (this.phase >= 3) {
                minion.getPersistentData().putBoolean(WitchBossEntity.ROOT_SPIRIT_KEY, true);
                minion.getPersistentData().putInt(WitchBossEntity.ROOT_SPIRIT_TICKS_KEY, MINION_LIFE_TICKS);
            }
            minion.setTarget(this.getTarget());
            this.minions.spawn(level, minion);
            burst(level, minion.position(), 0.4D, 14);
        }
    }

    /** Once per second: old spiders wither, and every root spirit near the warden heals it along a visible thread. */
    private void tickMinions(ServerLevel level) {
        for (Entity minion : this.minions.alive(level)) {
            if (!(minion instanceof RootSpiritEntity)) {
                if (minion.tickCount > MINION_LIFE_TICKS) {
                    minion.discard();
                }
                continue;
            }
            if (this.getHealth() < this.getMaxHealth() && minion.distanceTo(this) <= SPIRIT_THREAD_RANGE) {
                this.heal(1.0F);
                Vec3 heart = this.position().add(0.0D, this.getBbHeight() * 0.5D, 0.0D);
                Vec3 spirit = minion.position().add(0.0D, 0.4D, 0.0D);
                int links = Math.max(4, (int) (heart.distanceTo(spirit) * 2.0D));
                for (int i = 0; i <= links; i++) {
                    Vec3 at = heart.lerp(spirit, i / (double) links);
                    level.sendParticles(ParticleTypes.HAPPY_VILLAGER, at.x, at.y, at.z, 1, 0.02D, 0.02D, 0.02D, 0.0D);
                }
            }
        }
    }

    private void startOver(ServerLevel level) {
        this.phase = 1;
        this.wrathSpent = false;
        this.stage.reset();
        this.bossEvent.setColor(barColor());
        this.minions.dismiss(level);
    }

    private void burst(ServerLevel level, Vec3 centre, double spread, int count) {
        level.sendParticles(ModParticles.ROOT_SPLINTER.get(), centre.x, centre.y + 0.2D, centre.z, count / 2, spread, 0.25D, spread, 0.07D);
        level.sendParticles(ModParticles.MOSS_SPORE.get(), centre.x, centre.y + 0.2D, centre.z, count / 2, spread, 0.25D, spread, 0.05D);
    }

    private boolean isLivingBossTarget(LivingEntity living) {
        if (living == this || !living.isAlive() || living instanceof LivingBossEntity) {
            return false;
        }
        if (living instanceof Player player) {
            return !player.isCreative() && !player.isSpectator() && !AllegianceUtil.hasPath(player, AllegiancePath.LIVING);
        }
        return living == this.getTarget();
    }

    @Override
    public boolean canAttack(LivingEntity target) {
        return super.canAttack(target) && !(target instanceof Player player && AllegianceUtil.hasPath(player, AllegiancePath.LIVING));
    }

    // ------------------------------------------------------------------------------------ damage
    /** The antler thrust: only between two attacks. */
    @Override
    public boolean doHurtTarget(Entity target) {
        if (this.moves.busy()) {
            return false;
        }
        boolean hit = super.doHurtTarget(target);
        if (hit && !this.level().isClientSide) {
            this.triggerAnim(ACTION, "attack");
        }
        return hit;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean absolute = source.is(DamageTypeTags.BYPASSES_INVULNERABILITY);
        if (!absolute && (this.moves.current() == Attack.PHASE || this.moves.current() == Attack.ENTRANCE)) {
            return false; // neither the entrance nor a change of phase can be skipped by a burst of damage
        }
        boolean hurt = super.hurt(source, !absolute && this.moves.current() == Attack.STAGGER ? amount * STAGGER_DAMAGE_FACTOR : amount);
        if (hurt && !this.level().isClientSide) {
            this.rest.disturbed();
            if (this.moves.current() != Attack.STAGGER) {
                thornCounter(source);
            }
        }
        return hurt;
    }

    /** Bark splinters hit whoever strikes it with a hand weapon, at most every few seconds. */
    private void thornCounter(DamageSource source) {
        if (this.thornCounterCooldown > 0 || !(source.getDirectEntity() instanceof LivingEntity attacker)
                || !isLivingBossTarget(attacker) || attacker.distanceToSqr(this) > 49.0D) {
            return;
        }
        this.thornCounterCooldown = difficultyProfile().cooldown(THORN_COUNTER_COOLDOWN);
        attacker.hurt(this.damageSources().thorns(this), difficultyProfile().damage(3.0F));
        attacker.addEffect(new MobEffectInstance(MobEffects.POISON, 50, 0), this);
        ((ServerLevel) this.level()).sendParticles(ModParticles.ROOT_SPLINTER.get(),
                attacker.getX(), attacker.getY(0.7D), attacker.getZ(), 16, 0.35D, 0.35D, 0.35D, 0.02D);
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }

    @Override
    protected void tickDeath() {
        BossDeath.tick(this, this.stage, 0.0D, this::playDeath);
    }

    /** It kneels and lies down; the forest takes it back: roots close over it and pull it into the ground. */
    private void playDeath(ServerLevel level, int tick) {
        double x = this.getX();
        double y = this.getY();
        double z = this.getZ();
        if (tick == 16 || tick == 30) { // the forelegs give way, then the hind legs
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 1.2F, 0.6F);
            burst(level, this.position(), 1.2D, 30);
        } else if (tick == DEATH_ROOTS_TICK) {
            new BossSpikes(this, BossSpike.Kind.ROOT, 8, living -> false, living -> { })
                    .grip(this.position(), this.getBbWidth() * 0.75D, 9, 8, 1.5F, BossDeath.TICKS, 32.0F);
        } else if (tick == DEATH_ROOTS_TICK + 8) {
            this.playSound(ModSounds.LIVING_BOSS_STOMP.get(), 2.0F, 0.6F);
        } else if (tick == BossDeath.TICKS) {
            level.sendParticles(ParticleTypes.CHERRY_LEAVES, x, y + 1.5D, z, 60, 1.6D, 0.8D, 1.6D, 0.0D);
            level.sendParticles(ParticleTypes.HAPPY_VILLAGER, x, y + 0.6D, z, 40, 1.6D, 0.4D, 1.6D, 0.0D);
            this.playSound(ModSounds.LIVING_BOSS_PULSE.get(), 2.0F, 1.3F);
        }
        if (tick > 20 && tick % 3 == 0) {
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.OAK_LEAVES.defaultBlockState()),
                    x, y + 1.6D, z, 6, 1.2D, 0.6D, 1.2D, 0.02D);
        }
        if (tick > DEATH_ROOTS_TICK + 16 && tick % 4 == 0) {
            burst(level, this.position(), 1.4D, 16);
            if (tick % 12 == 0) {
                this.playSound(ModSounds.LIVING_BOSS_AMBIENT.get(), 1.0F, 0.6F);
            }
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

    // ------------------------------------------------------------------------------------ saving, boss bar
    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("WardenPhase", this.phase);
        tag.putBoolean("WardenWrathSpent", this.wrathSpent);
        this.stage.save(tag);
        this.minions.save(tag);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.phase = Mth.clamp(tag.getInt("WardenPhase"), 1, 3);
        this.wrathSpent = tag.getBoolean("WardenWrathSpent");
        this.stage.load(tag);
        this.minions.load(tag);
        this.bossEvent.setColor(barColor());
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

    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        int safeLooting = Math.min(5, Math.max(0, looting));
        int rewardTier = difficultyProfile().rewardTier();
        this.spawnAtLocation(EditionRegister.stack(ModItems.LIVING_CORE));
        this.spawnAtLocation(new ItemStack(ModItems.LIVING_TISSUE.get(),
                4 + rewardTier * 2 + this.random.nextInt(3 + safeLooting)));
        if (this.random.nextFloat() < Math.min(0.90F, 0.25F + rewardTier * 0.20F + safeLooting * 0.08F)) {
            this.spawnAtLocation(EditionRegister.stack(ModItems.NATURE_CRYSTAL, 1 + rewardTier / 2));
        }
        if (this.random.nextFloat() < Math.min(0.55F, 0.08F + rewardTier * 0.16F + (0.03F * safeLooting))) {
            this.spawnAtLocation(EditionRegister.stack(ModItems.LIVING_TALISMAN));
        }
        if (this.random.nextFloat() < Math.min(0.35F, 0.04F + rewardTier * 0.11F + (0.01F * safeLooting))) {
            this.spawnAtLocation(new ItemStack(ModItems.LIVING_CRYSTAL_BLOCK_ITEM.get(),
                    1 + this.random.nextInt(2)));
        }
    }

    // ------------------------------------------------------------------------------------ animation, sounds
    @Override
    public String umrAssetId() {
        return "living_boss";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"pulse", "roar", "root_wave", "rupture", "root_cage", "charge", "stagger", "sweep", "trample", "wrath", "awaken"};
    }

    /** The charge scrapes the ground first and then gallops for as long as the run lasts. */
    @Override
    public RawAnimation umrAbilityAnimation(String ability) {
        if ("charge".equals(ability)) {
            return RawAnimation.begin().thenPlay("animation.living_boss.charge_intro").thenLoop("animation.living_boss.charge");
        }
        return UmrBlockbenchMob.super.umrAbilityAnimation(ability);
    }

    @Override
    public boolean umrAutoAttackAnimation() {
        return false; // every root attack is mobAttack too; only the antler thrust plays "attack"
    }

    @Override
    public boolean umrHurtAnimation() {
        return !this.moves.busy(); // a hit never cuts off the warning of an attack
    }

    @Override
    public boolean umrQaAction(String action) {
        for (Attack attack : Attack.values()) {
            if (attack.clip.equals(action)) {
                startAttack(attack);
                return true;
            }
        }
        return false;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.LIVING_BOSS_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.LIVING_BOSS_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.LIVING_BOSS_DEATH.get();
    }
}
