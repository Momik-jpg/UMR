package net.mysith.silverfish;

import com.Momik.usless_mobs.entity.boss.BossDifficultyProfile;
import com.Momik.usless_mobs.entity.boss.BossDeath;
import com.Momik.usless_mobs.entity.boss.BossShot;
import com.Momik.usless_mobs.entity.boss.BossMinions;
import com.Momik.usless_mobs.entity.boss.BossMoves;
import com.Momik.usless_mobs.entity.boss.BossRest;
import com.Momik.usless_mobs.entity.boss.BossStage;
import com.Momik.usless_mobs.entity.boss.BossZones;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Silverfish;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.mysith.registry.ModParticles;
import net.mysith.registry.ModSounds;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;

import java.util.EnumMap;
import java.util.Map;

/**
 * Silberfisch-Königin: the mother of the corrupted brood, called with the Verderbter Lockruf. A crowned, much larger
 * corrupted silverfish with a boss bar.
 * <ul>
 * <li>Burrow: she digs in, follows her target below ground and breaks out under it. If the target walks
 * on she comes up under nothing and lies dazed for a moment.</li>
 * <li>Crystal rain: she spits crystals into the air that come down round her prey, one after the other.</li>
 * <li>Crystal volley: shards grow out of her back, hang above her and dart at her prey one after the other.</li>
 * <li>Brood: two corrupted silverfish hatch, up to {@link #BROOD_CAP} around her.</li>
 * <li>At half health her shell bursts: no more armour, but she and her brood become faster.</li>
 * </ul>
 * Her bite weakens, and her death always leaves 9 to 12 corrupted shards: the plannable source next to the 12 % drop
 * of ordinary corrupted silverfish.
 */
public class CorruptedSilverfishQueenEntity extends CorruptedSilverfishEntity implements BossDeath.Dying {
    /** The attacks with their length, cooldown and clip. */
    public enum Attack implements BossMoves.Move {
        BURROW(66, 220, "burrow"),
        VOLLEY(54, 130, "volley"),
        BROOD(24, 160, "brood"),
        RAIN(82, 200, "rain"),
        ENTRANCE(48, 0, "burrow"),
        FRENZY(38, 0, "frenzy"),
        STAGGER(36, 0, "stagger");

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

    public static final float SCALE = 2.4F;
    public static final int BROOD_CAP = 6;
    /** Below ground from here on. */
    public static final int BURROW_HIDDEN_TICK = 20;
    /** From this tick on the exit stays where it is, so walking on avoids it. */
    public static final int BURROW_LOCK_TICK = 34;
    public static final int BURROW_HIT_TICK = 52;
    /** The first shard darts off on this tick, the others follow every {@link #VOLLEY_INTERVAL} ticks. */
    public static final int VOLLEY_HIT_TICK = 24;
    private static final int VOLLEY_GROW_TICK = 5;
    private static final int VOLLEY_INTERVAL = 5;
    /** The first crystal flies on this tick, the others follow every {@link #RAIN_INTERVAL} ticks. */
    public static final int RAIN_FIRST_TICK = 12;
    public static final int RAIN_WARMUP_TICKS = 26;
    private static final int RAIN_INTERVAL = 5;
    private static final double RAIN_RADIUS = 1.8D;
    private static final double RAIN_SPREAD = 4.5D;
    private static final int ENTRANCE_BURST_TICK = 28;
    /** Without her shell she breaks out up to three times in a row. */
    private static final int ENRAGED_BURROWS = 3;
    private static final int BROOD_HATCH_TICK = 13;
    private static final int FRENZY_BURST_TICK = 21;
    private static final double BURROW_RADIUS = 2.6D;
    private static final double BURROW_RANGE = 40.0D;
    private static final double VOLLEY_RANGE = 16.0D;
    private static final double SHARD_SPEED = 1.0D;
    private static final double ARMOR = 6.0D;
    private static final double SPEED = 0.27D;
    private static final double ENRAGED_SPEED = 0.33D;
    private static final double BITE_DAMAGE = 7.0D;

    private final ServerBossEvent bossEvent = new ServerBossEvent(
            Component.translatable("entity.usless_mobs.corrupted_silverfish_queen"),
            BossEvent.BossBarColor.PURPLE, BossEvent.BossBarOverlay.NOTCHED_6);
    private final BossMoves<Attack> moves = new BossMoves<>(Attack.class);
    private final BossMinions brood = new BossMinions();
    private final BossRest rest = new BossRest();
    private final BossStage stage = new BossStage(this, this.bossEvent, "corrupted_silverfish_queen");
    private int burrows;
    private boolean enraged;
    private boolean missed;
    private Vec3 aim = new Vec3(0.0D, 0.0D, 1.0D);
    private Vec3 exit = Vec3.ZERO;

    public CorruptedSilverfishQueenEntity(EntityType<? extends Silverfish> type, Level level) {
        super(type, level);
        this.xpReward = 60;
        this.moves.delay(Attack.BROOD, 60);
        this.moves.delay(Attack.BURROW, 100);
        this.moves.delay(Attack.VOLLEY, 40);
        this.moves.delay(Attack.RAIN, 140);
    }

    public static AttributeSupplier.Builder createQueenAttributes() {
        return CorruptedSilverfishEntity.createAttributes()
                .add(Attributes.MAX_HEALTH, 130.0D)
                .add(Attributes.ATTACK_DAMAGE, BITE_DAMAGE)
                .add(Attributes.MOVEMENT_SPEED, SPEED)
                .add(Attributes.ARMOR, ARMOR)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.6D)
                .add(Attributes.FOLLOW_RANGE, 48.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        // the hop and the small nova of the brood are replaced by her own attacks
        this.goalSelector.removeAllGoals(goal -> goal instanceof CorruptedSilverfishAttackGoal);
    }

    @Override
    protected AABB makeBoundingBox() {
        double half = BODY_WIDTH * SCALE / 2.0D;
        return new AABB(getX() - half, getY(), getZ() - half, getX() + half, getY() + BODY_HEIGHT * SCALE, getZ() + half);
    }

    @Override
    public Component getTypeName() {
        return Component.translatable("entity.usless_mobs.corrupted_silverfish_queen");
    }

    private BossDifficultyProfile difficultyProfile() {
        return BossDifficultyProfile.forDifficulty(this.level().getDifficulty());
    }

    public boolean isEnraged() {
        return this.enraged;
    }

    /** The attack that is running, null while she only hunts. */
    public Attack currentAttack() {
        return this.moves.current();
    }

    /** Below ground nothing reaches her. */
    public boolean isBurrowed() {
        return this.moves.current() == Attack.BURROW
                && this.moves.elapsed() >= BURROW_HIDDEN_TICK && this.moves.elapsed() < BURROW_HIT_TICK;
    }

    // ------------------------------------------------------------------------------------ fight loop
    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        ServerLevel level = (ServerLevel) this.level();
        this.stage.showHealth();
        this.moves.tick();
        if (this.rest.tick(this)) {
            this.brood.dismiss(level);
            setEnraged(false);
            this.stage.reset();
        }
        if (this.stage.tick()) {
            startAttack(Attack.ENTRANCE);
            this.stage.fillBar(Attack.ENTRANCE.length());
        }
        Attack running = this.moves.current();
        if (running != null) {
            this.getNavigation().stop();
            tickAttack(level, running, this.moves.elapsed());
            if (this.moves.current() == running && this.moves.elapsed() >= running.length()) {
                this.moves.end(running == Attack.STAGGER || running == Attack.FRENZY ? 10 : this.enraged ? 16 : 30);
            }
            return;
        }
        if (!this.enraged && this.getHealth() <= this.getMaxHealth() * 0.5F) {
            startAttack(Attack.FRENZY);
            return;
        }
        LivingEntity target = this.getTarget();
        if (target != null && target.isAlive() && this.moves.free()) {
            Attack next = this.moves.choose(offers(level, target), this.random);
            if (next != null) {
                startAttack(next);
            }
        }
    }

    private Map<Attack, Integer> offers(ServerLevel level, LivingEntity target) {
        Map<Attack, Integer> offers = new EnumMap<>(Attack.class);
        double distance = this.distanceTo(target);
        if (this.onGround() && distance <= BURROW_RANGE) { // nobody shoots her from afar for free
            offers.put(Attack.BURROW, distance > 7.0D ? 6 : 2);
        }
        if (distance <= VOLLEY_RANGE && this.hasLineOfSight(target)) {
            offers.put(Attack.VOLLEY, 4);
        }
        if (distance <= 18.0D && this.hasLineOfSight(target)) {
            offers.put(Attack.RAIN, 4);
        }
        if (this.brood.alive(level).size() <= BROOD_CAP - 2) {
            offers.put(Attack.BROOD, 3);
        }
        return offers;
    }

    /** Begins an attack now (AI, GameTests and visual QA). */
    public void startAttack(Attack attack) {
        this.moves.start(attack, difficultyProfile());
        LivingEntity target = this.getTarget();
        Vec3 look = BossZones.direction(Vec3.ZERO, this.getLookAngle(), new Vec3(0.0D, 0.0D, 1.0D));
        this.aim = target == null ? look : BossZones.direction(this.position(), target.position(), look);
        this.exit = this.position();
        this.missed = false;
        this.burrows = attack == Attack.BURROW ? this.burrows + 1 : 0;
        this.triggerAnim("action", attack.clip);
        this.playSound(switch (attack) {
            case BURROW, ENTRANCE -> ModSounds.CORRUPTED_SILVERFISH_ESCAPE.get();
            case VOLLEY, RAIN -> ModSounds.CORRUPTED_SILVERFISH_CHARGE.get();
            case BROOD -> ModSounds.CORRUPTED_SILVERFISH_AMBIENT.get();
            case FRENZY -> ModSounds.CORRUPTED_SILVERFISH_PANIC.get();
            case STAGGER -> ModSounds.CORRUPTED_SILVERFISH_HURT.get();
        }, 1.6F, 0.6F);
    }

    private void tickAttack(ServerLevel level, Attack attack, int tick) {
        switch (attack) {
            case BURROW -> tickBurrow(level, tick);
            case VOLLEY -> tickVolley(level, tick);
            case BROOD -> {
                if (tick == BROOD_HATCH_TICK) {
                    hatchBrood(level);
                }
            }
            case RAIN -> tickRain(level, tick);
            case ENTRANCE -> tickEntrance(level, tick);
            case FRENZY -> tickFrenzy(level, tick);
            case STAGGER -> {
                if (tick % 6 == 0) {
                    level.sendParticles(ParticleTypes.CRIT, this.getX(), this.getY(1.2D), this.getZ(), 4, 0.5D, 0.1D, 0.5D, 0.05D);
                }
            }
        }
    }

    // ------------------------------------------------------------------------------------ attacks
    private void tickBurrow(ServerLevel level, int tick) {
        this.setDeltaMovement(0.0D, Math.min(0.0D, this.getDeltaMovement().y), 0.0D);
        LivingEntity target = this.getTarget();
        if (tick < BURROW_HIDDEN_TICK) {
            if (tick % 3 == 0) {
                dust(level, this.position(), 10, 0.7D);
            }
        } else if (tick <= BURROW_LOCK_TICK) {
            Vec3 floor = target == null ? null : floorBelow(level, target.position());
            if (floor != null) {
                // the dust runs from where she went in to where she will come out
                this.exit = this.exit.lerp(floor, tick == BURROW_LOCK_TICK ? 1.0D : 0.3D);
            }
            dust(level, this.exit, 6, 0.4D);
            if (tick == BURROW_LOCK_TICK) {
                this.teleportTo(this.exit.x, this.exit.y, this.exit.z);
                this.playSound(ModSounds.CORRUPTED_SILVERFISH_CHARGE.get(), 1.4F, 0.7F);
            }
        } else if (tick < BURROW_HIT_TICK) {
            // the ground heaves, more and more, where she is about to come up
            dust(level, this.exit, 4 + (tick - BURROW_LOCK_TICK), 0.9D);
            if (tick == BURROW_HIT_TICK - 2) {
                this.triggerAnim("action", "emerge");
            }
        } else if (tick == BURROW_HIT_TICK) {
            boolean hit = false;
            for (LivingEntity living : BossZones.inRing(level, this.exit, BURROW_RADIUS, 2.0D, this::isPrey)) {
                hit |= living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(9.0F));
                BossZones.push(living, this.exit, 0.5D, 0.7D);
            }
            dust(level, this.exit, 60, 1.2D);
            this.stage.shake(2.0F, 20.0D);
            this.emitCrystalEffect(CrystalEffect.NOVA, this.position().add(0.0D, 0.4D, 0.0D));
            this.missed = !hit;
        } else if (tick == BURROW_HIT_TICK + 12 && this.enraged && this.burrows < ENRAGED_BURROWS && target != null
                && floorBelow(level, target.position()) != null) {
            startAttack(Attack.BURROW);
        } else if (tick == BURROW_HIT_TICK + 12 && this.missed) {
            this.missed = false;
            startAttack(Attack.STAGGER);
        }
    }

    /** Her body slams down and three rows of crystal spikes run away from her. */
    private void tickVolley(ServerLevel level, int tick) {
        LivingEntity target = this.getTarget();
        if (target != null) {
            this.aim = BossZones.direction(this.position(), target.position(), this.aim);
        }
        faceAim();
        int count = this.enraged ? 6 : 4;
        if (tick >= VOLLEY_GROW_TICK && tick < VOLLEY_GROW_TICK + count * 2 && (tick - VOLLEY_GROW_TICK) % 2 == 0) {
            // a fan above her back, from one side to the other
            int index = (tick - VOLLEY_GROW_TICK) / 2;
            double angle = Math.PI * (0.12D + 0.76D * index / (count - 1));
            Vec3 side = new Vec3(-this.aim.z, 0.0D, this.aim.x).scale(Math.cos(angle) * 2.0D);
            Vec3 at = this.position().add(side).add(0.0D, 1.6D + Math.sin(angle) * 1.4D, 0.0D);
            BossShot.hovering(this, new ItemStack(Items.AMETHYST_SHARD), at, VOLLEY_HIT_TICK + index * VOLLEY_INTERVAL - tick, SHARD_SPEED,
                            () -> target == null || !target.isAlive() ? null : target.getEyePosition().subtract(0.0D, 0.5D, 0.0D))
                    .hits(0.9D, this::isPrey, living -> {
                        living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(4.5F));
                        living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 0), this);
                    })
                    .looks(ModParticles.SILVERFISH_SHARD.get(), SoundEvents.AMETHYST_CLUSTER_BREAK).launch();
            this.playSound(SoundEvents.AMETHYST_BLOCK_CHIME, 2.0F, 0.8F + 0.12F * index);
        }
    }

    /** She spits crystals high into the air; every second one comes down where her prey stood, the others beside it. */
    private void tickRain(ServerLevel level, int tick) {
        LivingEntity target = this.getTarget();
        int count = this.enraged ? 9 : 6;
        int since = tick - RAIN_FIRST_TICK;
        if (since < 0 || since % RAIN_INTERVAL != 0 || since / RAIN_INTERVAL >= count) {
            return;
        }
        int index = since / RAIN_INTERVAL;
        Vec3 at = target == null ? this.position() : target.position();
        if (index % 2 == 1) {
            double angle = this.random.nextDouble() * Math.PI * 2.0D;
            double away = 2.0D + this.random.nextDouble() * (RAIN_SPREAD - 2.0D);
            at = at.add(Math.cos(angle) * away, 0.0D, Math.sin(angle) * away);
        }
        Vec3 mouth = new Vec3(this.getX() + this.aim.x * 0.6D, this.getY(1.2D), this.getZ() + this.aim.z * 0.6D);
        BossShot.lobbed(this, new ItemStack(Items.AMETHYST_CLUSTER), mouth, at, RAIN_WARMUP_TICKS)
                .hits(RAIN_RADIUS, this::isPrey, living -> {
                    living.hurt(this.damageSources().mobAttack(this), difficultyProfile().damage(6.0F));
                    BossZones.push(living, this.position(), 0.3D, 0.3D);
                })
                .looks(ModParticles.SILVERFISH_SHARD.get(), ModSounds.CORRUPTED_SILVERFISH_NOVA.get()).launch();
        level.sendParticles(ModParticles.SILVERFISH_SHARD.get(), mouth.x, mouth.y, mouth.z, 8, 0.15D, 0.2D, 0.15D, 0.1D);
        this.playSound(ModSounds.CORRUPTED_SILVERFISH_CHARGE.get(), 0.9F, 1.2F + 0.05F * index);
    }

    /** She digs in at the sight of the player and breaks out again with a shriek. */
    private void tickEntrance(ServerLevel level, int tick) {
        if (tick < ENTRANCE_BURST_TICK) {
            if (tick % 2 == 0) {
                dust(level, this.position(), 14, 0.9D);
            }
            if (tick == ENTRANCE_BURST_TICK - 2) {
                this.triggerAnim("action", "emerge");
            }
        } else if (tick == ENTRANCE_BURST_TICK) {
            dust(level, this.position(), 80, 1.4D);
            this.emitCrystalEffect(CrystalEffect.NOVA, this.position().add(0.0D, 0.4D, 0.0D));
            this.playSound(ModSounds.CORRUPTED_SILVERFISH_PANIC.get(), 1.8F, 0.55F);
            this.stage.shake(2.2F, 28.0D);
        }
    }

    private void tickFrenzy(ServerLevel level, int tick) {
        if (tick == 1) {
            this.stage.phase(2);
        }
        if (tick < FRENZY_BURST_TICK) {
            if (tick % 4 == 0) {
                level.sendParticles(ModParticles.SILVERFISH_SPARK.get(), this.getX(), this.getY(0.6D), this.getZ(), 10, 0.7D, 0.3D, 0.7D, 0.03D);
            }
        } else if (tick == FRENZY_BURST_TICK) {
            level.sendParticles(ModParticles.SILVERFISH_SHARD.get(), this.getX(), this.getY(0.6D), this.getZ(), 70, 0.8D, 0.4D, 0.8D, 0.12D);
            for (LivingEntity living : BossZones.inRing(level, this.position(), 5.0D, 2.0D, this::isPrey)) {
                BossZones.push(living, this.position(), 1.1D, 0.35D);
            }
            this.playSound(ModSounds.CORRUPTED_SILVERFISH_DEATH.get(), 1.6F, 0.7F);
            setEnraged(true);
            hatchBrood(level);
            for (Entity young : this.brood.alive(level)) {
                stirUp((LivingEntity) young);
            }
        }
    }

    private void setEnraged(boolean value) {
        this.enraged = value;
        this.getAttribute(Attributes.ARMOR).setBaseValue(value ? 0.0D : ARMOR);
        this.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(value ? ENRAGED_SPEED : SPEED);
        this.bossEvent.setColor(value ? BossEvent.BossBarColor.RED : BossEvent.BossBarColor.PURPLE);
    }

    private static void stirUp(LivingEntity young) {
        young.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 20 * 20, 0));
        young.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 20 * 20, 0));
    }

    private void faceAim() {
        float yaw = (float) (Mth.atan2(this.aim.z, this.aim.x) * Mth.RAD_TO_DEG) - 90.0F;
        this.setYRot(yaw);
        this.yBodyRot = yaw;
        this.yHeadRot = yaw;
    }

    /** The floor at most four blocks below, where she fits; null over a pit or in a gap that is too tight. */
    private Vec3 floorBelow(ServerLevel level, Vec3 from) {
        BlockPos.MutableBlockPos pos = BlockPos.containing(from.x, from.y - 0.01D, from.z).mutable();
        for (int depth = 0; depth <= 4; depth++, pos.move(0, -1, 0)) {
            double top = level.getBlockState(pos).getCollisionShape(level, pos).max(Direction.Axis.Y);
            if (top > 0.0D) {
                Vec3 floor = new Vec3(from.x, pos.getY() + top, from.z);
                return level.noCollision(this, this.makeBoundingBox().move(floor.subtract(this.position())).deflate(0.05D)) ? floor : null;
            }
        }
        return null;
    }

    private void dust(ServerLevel level, Vec3 at, int count, double spread) {
        BlockState ground = level.getBlockState(BlockPos.containing(at.x, at.y - 0.2D, at.z));
        if (!ground.isAir()) {
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, ground), at.x, at.y + 0.1D, at.z,
                    count, spread, 0.1D, spread, 0.1D);
        }
        level.sendParticles(ModParticles.SILVERFISH_SPARK.get(), at.x, at.y + 0.1D, at.z, Math.max(1, count / 5), spread, 0.1D, spread, 0.02D);
    }

    private boolean isPrey(LivingEntity living) {
        if (living == this || !living.isAlive() || living instanceof Silverfish) {
            return false;
        }
        if (living instanceof Player player) {
            return !player.isCreative() && !player.isSpectator();
        }
        return living == this.getTarget();
    }

    @Override
    protected boolean belongsToBossFight() {
        return true;
    }

    /** Two corrupted silverfish hatch at her side, while fewer than {@link #BROOD_CAP} are around. */
    public int hatchBrood(ServerLevel level) {
        int around = level.getEntitiesOfClass(CorruptedSilverfishEntity.class, this.getBoundingBox().inflate(12.0D),
                e -> e != this && e.isAlive() && !(e instanceof CorruptedSilverfishQueenEntity)).size();
        int hatched = 0;
        for (int i = 0; i < 2 && around + hatched < BROOD_CAP; i++) {
            CorruptedSilverfishEntity young = ModEntities.CORRUPTED_SILVERFISH.get().create(level);
            if (young == null) {
                continue;
            }
            double angle = this.random.nextDouble() * Math.PI * 2.0D;
            young.moveTo(this.getX() + Math.cos(angle) * 1.6D, this.getY(), this.getZ() + Math.sin(angle) * 1.6D,
                    this.random.nextFloat() * 360.0F, 0.0F);
            young.setTarget(this.getTarget());
            if (this.enraged) {
                stirUp(young);
            }
            if (this.brood.spawn(level, young)) {
                hatched++;
                level.sendParticles(ParticleTypes.SCULK_SOUL, young.getX(), young.getY() + 0.3D, young.getZ(), 6, 0.2D, 0.2D, 0.2D, 0.02D);
            }
        }
        if (hatched > 0) {
            this.playSound(ModSounds.CORRUPTED_SILVERFISH_AMBIENT.get(), 1.6F, 0.6F);
        }
        return hatched;
    }

    /** Her bite saps the target's strength on top of the crystal attack of her kind (Weakness I, 4 s). */
    @Override
    public boolean doHurtTarget(Entity target) {
        if (this.moves.busy()) {
            return false;
        }
        boolean hit = super.doHurtTarget(target);
        if (hit && target instanceof LivingEntity living) {
            living.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0));
        }
        return hit;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean absolute = source.is(DamageTypeTags.BYPASSES_INVULNERABILITY);
        if (!absolute && (isBurrowed() || this.moves.current() == Attack.FRENZY || this.moves.current() == Attack.ENTRANCE)) {
            return false;
        }
        boolean hurt = super.hurt(source, !absolute && this.moves.current() == Attack.STAGGER ? amount * 1.25F : amount);
        if (hurt) {
            this.rest.disturbed();
        }
        return hurt;
    }

    @Override
    protected boolean flinches() {
        return !this.moves.busy();
    }

    @Override
    public boolean isPushable() {
        return !isBurrowed() && super.isPushable();
    }

    @Override
    protected void tickDeath() {
        BossDeath.tick(this, this.stage, 0.0D, this::playDeath);
    }

    /** She runs in circles, falls on her back like any beetle, and her crystal shell cracks and shatters. */
    private void playDeath(ServerLevel level, int tick) {
        double x = this.getX();
        double y = this.getY(0.5D);
        double z = this.getZ();
        if (tick < 24 && tick % 4 == 0) {
            dust(level, this.position(), 8, 1.0D);
        } else if (tick == 34) { // on her back
            dust(level, this.position(), 40, 1.2D);
            this.playSound(SoundEvents.AMETHYST_BLOCK_FALL, 2.0F, 0.5F);
        } else if (tick >= 50 && tick < BossDeath.TICKS && tick % 6 == 0) {
            level.sendParticles(ModParticles.SILVERFISH_SHARD.get(), x, y, z, 8, 0.8D, 0.3D, 0.8D, 0.05D);
            this.playSound(SoundEvents.AMETHYST_CLUSTER_BREAK, 1.6F, 0.6F + (tick - 50) * 0.02F);
        } else if (tick == BossDeath.TICKS) {
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.AMETHYST_BLOCK.defaultBlockState()), x, y, z, 120, 1.0D, 0.4D, 1.0D, 0.15D);
            level.sendParticles(new ItemParticleOption(ParticleTypes.ITEM, new ItemStack(Items.AMETHYST_SHARD)), x, y, z, 50, 0.7D, 0.3D, 0.7D, 0.25D);
            this.playSound(SoundEvents.GLASS_BREAK, 2.5F, 0.6F);
            this.playSound(SoundEvents.AMETHYST_BLOCK_BREAK, 2.5F, 0.6F);
        }
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        if (this.level() instanceof ServerLevel level) {
            this.bossEvent.setProgress(0.0F);
            this.brood.dismiss(level);
            this.stage.victory();
        }
    }

    // ------------------------------------------------------------------------------------ saving, animation
    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("QueenEnraged", this.enraged);
        this.stage.save(tag);
        this.brood.save(tag);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        setEnraged(tag.getBoolean("QueenEnraged"));
        this.stage.load(tag);
        this.brood.load(tag);
    }

    @Override
    protected AnimationController<CorruptedSilverfishEntity> registerActionClips(AnimationController<CorruptedSilverfishEntity> action) {
        super.registerActionClips(action);
        for (Attack attack : Attack.values()) {
            RawAnimation clip = RawAnimation.begin();
            String name = "animation.corrupted_silverfish." + attack.clip;
            action.triggerableAnim(attack.clip, attack.clip.equals("burrow") ? clip.thenPlayAndHold(name) : clip.thenPlay(name));
        }
        return action.triggerableAnim("emerge", RawAnimation.begin().thenPlay("animation.corrupted_silverfish.emerge"));
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        int safeLooting = Math.min(5, Math.max(0, looting));
        // One queen is always worth one corrupted crystal (9 shards).
        this.spawnAtLocation(EditionRegister.stack(ModItems.CORRUPTED_SHARD, 9 + this.random.nextInt(4 + safeLooting)));
        this.spawnAtLocation(new ItemStack(ModItems.SILVER_DUST.get(), 4 + this.random.nextInt(4)));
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
    public boolean removeWhenFarAway(double distance) {
        return false;
    }
}
