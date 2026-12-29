package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.ArrayList;
import java.util.List;
import javax.annotation.Nullable;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.ai.util.DefaultRandomPos;
import net.minecraft.world.entity.monster.Illusioner;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Mirror Mage, the UMR rework of the illusioner. His images are entities of their own: they walk, aim and shoot arrows
 * of smoke, and burst at the first blow, while he changes places with them. Only the real mage casts a shadow.
 *
 * <p>Now and then he walks the land disguised as a Caravan Trader ({@link #disguise}). Whoever looks closely sees through
 * him: no llamas, no word, no shadow, and animals keep away from him. Whoever strikes first catches him off guard;
 * whoever wants to trade, or stays near him, finds himself among five illusioners.</p>
 */
public class MirrorMageEntity extends Illusioner implements UmrBlockbenchMob {
    public static final int IMAGES = 4;
    public static final int IMAGE_LIFE = 400;
    public static final int BLINDNESS_TICKS = 80;
    public static final double IMAGE_RANGE = 48.0D;
    private static final int MIRROR_INTERVAL = 460;
    private static final int BLIND_INTERVAL = 260;
    private static final EntityDataAccessor<Boolean> DATA_IMAGE = SynchedEntityData.defineId(MirrorMageEntity.class, EntityDataSerializers.BOOLEAN);

    private static final EntityDataAccessor<Boolean> DATA_DISGUISED = SynchedEntityData.defineId(MirrorMageEntity.class, EntityDataSerializers.BOOLEAN);
    /** Ticks a disguised mage walks the land, as long as a trader stays. */
    public static final int DISGUISE_LIFE = 48000;
    /** How near and how long a player may stand by before he drops the disguise himself. */
    public static final double PATIENCE_RANGE = 4.0D;
    public static final int PATIENCE = 80;
    public static final double SHY_RANGE = 7.0D;
    public static final float CAUGHT_DAMAGE = 2.0F;
    private static final int CAUGHT_DELAY = 100;

    private AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private MirrorGoal mirrorGoal;
    private int disguiseLife;
    private int stared;
    /** Only for images: whose they are and how long they last. */
    @Nullable
    private MirrorMageEntity original;
    private int imageLife;

    public MirrorMageEntity(EntityType<? extends Illusioner> type, Level level) {
        super(type, level);
        this.xpReward = 10;
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_IMAGE, false);
        this.entityData.define(DATA_DISGUISED, false);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.removeAllGoals(goal -> goal instanceof SpellcasterUseSpellGoal);
        this.mirrorGoal = new MirrorGoal();
        this.goalSelector.addGoal(4, this.mirrorGoal);
        this.goalSelector.addGoal(5, new BlindGoal());
    }

    public boolean isImage() {
        return this.entityData.get(DATA_IMAGE);
    }

    // ------------------------------------------------------------------ disguise

    public boolean isDisguised() {
        return this.entityData.get(DATA_DISGUISED);
    }

    public void disguise() {
        this.setItemSlot(EquipmentSlot.MAINHAND, ItemStack.EMPTY);
        this.setCanJoinRaid(false);
        this.setTarget(null);
        this.disguiseLife = DISGUISE_LIFE;
        this.stared = 0;
        this.entityData.set(DATA_DISGUISED, true);
    }

    /** Drops the disguise in a cloud of smoke. With {@code victim} he stands there five times at once. */
    public void reveal(@Nullable LivingEntity victim, boolean caught) {
        if (!this.isDisguised() || !(this.level() instanceof ServerLevel level)) {
            return;
        }
        this.entityData.set(DATA_DISGUISED, false);
        this.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.BOW));
        this.getNavigation().stop();
        level.sendParticles(ParticleTypes.LARGE_SMOKE, this.getX(), this.getY(0.5D), this.getZ(), 40, 0.4D, 0.8D, 0.4D, 0.03D);
        this.puff(level);
        this.playSound(ModSounds.MIRROR_MAGE_PREPARE.get(), 1.0F, 1.0F);
        if (victim != null && this.canAttack(victim)) {
            this.setTarget(victim);
        }
        if (caught) {
            this.mirrorGoal.delay(CAUGHT_DELAY);
        } else {
            this.mirrorGoal.delay(MIRROR_INTERVAL);
            this.castImages(level);
        }
    }

    private void tickDisguise(ServerLevel level) {
        if (--this.disguiseLife <= 0) {
            this.puff(level);
            this.discard();
            return;
        }
        if (this.tickCount % 10 != 0) {
            return;
        }
        Player near = level.getNearestPlayer(this.getX(), this.getY(), this.getZ(), PATIENCE_RANGE, true);
        this.stared = near != null && this.hasLineOfSight(near) ? this.stared + 10 : 0;
        if (this.stared >= PATIENCE) {
            this.reveal(near, false);
            return;
        }
        for (Animal animal : level.getEntitiesOfClass(Animal.class, this.getBoundingBox().inflate(SHY_RANGE), animal -> !animal.isLeashed() && !animal.isVehicle())) {
            if (animal.getNavigation().isDone()) {
                Vec3 away = DefaultRandomPos.getPosAway(animal, 10, 5, this.position());
                if (away != null && away.distanceToSqr(this.position()) > animal.distanceToSqr(this)) {
                    animal.getNavigation().moveTo(away.x, away.y, away.z, 1.3D);
                }
            }
        }
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (!this.isDisguised()) {
            return super.mobInteract(player, hand);
        }
        this.reveal(player, false);
        return InteractionResult.sidedSuccess(this.level().isClientSide);
    }

    @Override
    public void setTarget(@Nullable LivingEntity target) {
        super.setTarget(this.isDisguised() ? null : target);
    }

    @Nullable
    @Override
    protected SoundEvent getAmbientSound() {
        return this.isDisguised() ? null : super.getAmbientSound();
    }

    @Override
    protected Component getTypeName() {
        return this.isDisguised() ? ModEntities.CARAVAN_TRADER.get().getDescription() : super.getTypeName();
    }

    @Override
    public boolean requiresCustomPersistence() {
        return this.isDisguised() || super.requiresCustomPersistence();
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (this.isDisguised()) {
            tag.putInt("Disguise", this.disguiseLife);
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains("Disguise")) {
            this.disguise();
            this.disguiseLife = tag.getInt("Disguise");
        }
    }

    /** The two looks have different bones and clips, so the client starts over with fresh animation data. */
    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (DATA_DISGUISED.equals(key)) {
            this.geoCache = GeckoLibUtil.createInstanceCache(this);
        }
    }

    // ------------------------------------------------------------------ images

    public List<MirrorMageEntity> images() {
        return this.level().getEntitiesOfClass(MirrorMageEntity.class, this.getBoundingBox().inflate(IMAGE_RANGE),
                mage -> mage.isAlive() && mage.original == this);
    }

    /** Puts the images in a ring around him and hides him among them. Returns how many found room. */
    public int castImages(ServerLevel level) {
        List<MirrorMageEntity> made = new ArrayList<>();
        float start = this.random.nextFloat() * Mth.TWO_PI;
        for (int i = 0; i < IMAGES; i++) {
            float angle = start + Mth.TWO_PI * i / IMAGES;
            Vec3 place = this.freePlace(level, Mth.cos(angle), Mth.sin(angle));
            MirrorMageEntity image = place == null ? null : ModEntities.MIRROR_MAGE.get().create(level);
            if (image == null) {
                continue;
            }
            image.becomeImageOf(this);
            image.moveTo(place.x, place.y, place.z, this.getYRot(), this.getXRot());
            image.setYHeadRot(this.getYHeadRot());
            level.addFreshEntity(image);
            image.puff(level);
            made.add(image);
        }
        if (!made.isEmpty()) {
            this.swapWith(level, made.get(this.random.nextInt(made.size())));
        }
        return made.size();
    }

    private void becomeImageOf(MirrorMageEntity mage) {
        this.entityData.set(DATA_IMAGE, true);
        this.original = mage;
        this.imageLife = IMAGE_LIFE;
        this.xpReward = 0;
        this.setCanJoinRaid(false);
        this.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.BOW));
        this.setCustomName(mage.getCustomName());
        this.setTarget(mage.getTarget());
    }

    /** Ground with room for him three blocks off in this direction, or nearer. */
    @Nullable
    private Vec3 freePlace(ServerLevel level, float dx, float dz) {
        for (double distance = 3.5D; distance > 1.0D; distance -= 1.0D) {
            for (int dy : new int[] {0, 1, -1, 2, -2}) {
                Vec3 at = new Vec3(this.getX() + dx * distance, Mth.floor(this.getY()) + dy, this.getZ() + dz * distance);
                if (level.noCollision(this, this.getBoundingBox().move(at.subtract(this.position())))
                        && !level.noCollision(this, this.getBoundingBox().move(at.subtract(this.position())).move(0.0D, -0.6D, 0.0D))) {
                    return at;
                }
            }
        }
        return null;
    }

    private void swapWith(ServerLevel level, MirrorMageEntity image) {
        Vec3 mine = this.position();
        float yaw = this.getYRot();
        this.puff(level);
        this.moveTo(image.getX(), image.getY(), image.getZ(), image.getYRot(), this.getXRot());
        image.moveTo(mine.x, mine.y, mine.z, yaw, image.getXRot());
        this.getNavigation().stop();
        this.puff(level);
        this.playSound(ModSounds.MIRROR_MAGE_SWAP.get(), 1.0F, 1.0F);
    }

    private void puff(ServerLevel level) {
        level.sendParticles(ParticleTypes.CLOUD, this.getX(), this.getY(0.5D), this.getZ(), 14, 0.3D, 0.6D, 0.3D, 0.02D);
    }

    /** An image ends in smoke and splinters. */
    public void burst() {
        if (this.level() instanceof ServerLevel level && !this.isRemoved()) {
            this.puff(level);
            this.playSound(ModSounds.MIRROR_MAGE_BURST.get(), 1.0F, 1.1F + this.random.nextFloat() * 0.2F);
            this.discard();
        }
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level() instanceof ServerLevel level && this.isDisguised() && this.isAlive()) {
            this.tickDisguise(level);
        }
        if (!this.level().isClientSide && this.isImage()
                && (--this.imageLife <= 0 || this.original == null || !this.original.isAlive() || this.original.level() != this.level())) {
            this.burst();
        }
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (!(this.level() instanceof ServerLevel level) || this.isInvulnerableTo(source)) {
            return super.hurt(source, amount);
        }
        if (this.isImage()) {
            this.burst();
            return true;
        }
        if (this.isDisguised() && source.getEntity() != null) {
            this.reveal(source.getEntity() instanceof LivingEntity attacker ? attacker : null, true);
            amount *= CAUGHT_DAMAGE;
            if (source.getEntity() instanceof Player player) {
                CoreAdvancements.grant(player, CoreAdvancements.MIRROR_MAGE_UNMASKED);
            }
        }
        boolean hurt = super.hurt(source, amount);
        if (hurt && this.isAlive()) {
            List<MirrorMageEntity> images = this.images();
            if (!images.isEmpty()) {
                if (source.getEntity() instanceof Player player) {
                    CoreAdvancements.grant(player, CoreAdvancements.MIRROR_MAGE_FOUND);
                }
                this.swapWith(level, images.get(this.random.nextInt(images.size())));
            }
        }
        return hurt;
    }

    @Override
    public void die(DamageSource source) {
        this.images().forEach(MirrorMageEntity::burst);
        super.die(source);
    }

    @Override
    public boolean shouldBeSaved() {
        return !this.isImage() && super.shouldBeSaved();
    }

    /** The banner of a patrol leader would not show on his hood. */
    @Override
    public boolean canBeLeader() {
        return false;
    }

    // ------------------------------------------------------------------ bow

    @Override
    public void performRangedAttack(LivingEntity target, float power) {
        if (!this.isImage()) {
            super.performRangedAttack(target, power);
            return;
        }
        SmokeArrow arrow = new SmokeArrow(this.level(), this);
        double x = target.getX() - this.getX();
        double z = target.getZ() - this.getZ();
        arrow.shoot(x, target.getY(1.0D / 3.0D) - arrow.getY() + Math.sqrt(x * x + z * z) * 0.2D, z, 1.6F, 10.0F);
        this.playSound(ModSounds.MIRROR_MAGE_SHOOT.get(), 1.0F, 1.0F);
        this.level().addFreshEntity(arrow);
    }

    /** Looks like any arrow and dissolves where it hits. Server side only. */
    private static final class SmokeArrow extends Arrow {
        SmokeArrow(Level level, LivingEntity shooter) {
            super(level, shooter);
            this.pickup = AbstractArrow.Pickup.DISALLOWED;
        }

        private void dissolve() {
            if (this.level() instanceof ServerLevel level) {
                level.sendParticles(ParticleTypes.CLOUD, this.getX(), this.getY(), this.getZ(), 5, 0.1D, 0.1D, 0.1D, 0.01D);
            }
            this.discard();
        }

        @Override
        protected void onHitEntity(EntityHitResult result) {
            this.dissolve();
        }

        @Override
        protected void onHitBlock(BlockHitResult result) {
            this.dissolve();
        }

        @Override
        public boolean shouldBeSaved() {
            return false;
        }
    }

    @Override
    public void startUsingItem(InteractionHand hand) {
        super.startUsingItem(hand);
        if (!this.level().isClientSide) {
            this.triggerAnim(ACTION, "draw");
        }
    }

    // ------------------------------------------------------------------ spells

    private final class MirrorGoal extends SpellcasterUseSpellGoal {
        void delay(int ticks) {
            this.nextAttackTickCount = MirrorMageEntity.this.tickCount + ticks;
        }

        @Override
        public boolean canUse() {
            return !MirrorMageEntity.this.isImage() && super.canUse() && MirrorMageEntity.this.images().isEmpty();
        }

        @Override
        public void start() {
            super.start();
            MirrorMageEntity.this.triggerAnim(ACTION, "cast");
        }

        @Override
        protected void performSpellCasting() {
            MirrorMageEntity.this.castImages((ServerLevel) MirrorMageEntity.this.level());
        }

        @Override
        protected int getCastingTime() {
            return 20;
        }

        @Override
        protected int getCastingInterval() {
            return MIRROR_INTERVAL;
        }

        @Override
        protected SoundEvent getSpellPrepareSound() {
            return ModSounds.MIRROR_MAGE_PREPARE.get();
        }

        @Override
        protected IllagerSpell getSpell() {
            return IllagerSpell.DISAPPEAR;
        }
    }

    /** Vanilla blinds for twenty seconds; four are enough to lose sight of the right one. */
    private final class BlindGoal extends SpellcasterUseSpellGoal {
        @Override
        public boolean canUse() {
            MirrorMageEntity mage = MirrorMageEntity.this;
            LivingEntity target = mage.getTarget();
            return !mage.isImage() && super.canUse() && target != null && !target.hasEffect(MobEffects.BLINDNESS) && mage.hasLineOfSight(target)
                    && mage.level().getDifficulty().getId() >= Difficulty.NORMAL.getId() && !mage.images().isEmpty();
        }

        @Override
        public void start() {
            super.start();
            MirrorMageEntity.this.triggerAnim(ACTION, "cast");
        }

        @Override
        protected void performSpellCasting() {
            LivingEntity target = MirrorMageEntity.this.getTarget();
            if (target != null) {
                target.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, BLINDNESS_TICKS), MirrorMageEntity.this);
            }
        }

        @Override
        protected int getCastingTime() {
            return 20;
        }

        @Override
        protected int getCastingInterval() {
            return BLIND_INTERVAL;
        }

        @Override
        protected SoundEvent getSpellPrepareSound() {
            return ModSounds.MIRROR_MAGE_BLIND.get();
        }

        @Override
        protected IllagerSpell getSpell() {
            return IllagerSpell.BLINDNESS;
        }
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return this.isDisguised() ? "caravan_trader" : "mirror_mage";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"draw", "cast"};
    }

    @Override
    public boolean umrAutoAttackAnimation() {
        return false;
    }

    /** The one thing that gives him away. */
    @Override
    public boolean umrCastsShadow() {
        return !this.isImage() && !this.isDisguised();
    }

    /** Core's illusioner stands with crossed arms until he fights, like every vanilla illager. */
    private boolean showsArms() {
        return this.isAggressive() || this.isCastingSpell() || this.isUsingItem();
    }

    @Override
    public boolean umrHasOptionalBones() {
        return !UmrEdition.COMPLETE && !this.isDisguised();
    }

    @Override
    public boolean umrShowBone(String bone) {
        return bone.equals("arms_crossed") ? !this.showsArms() : !bone.startsWith("arm_") || this.showsArms();
    }

    @Override
    public HeldItemAnchor umrHeldItemAnchor() {
        return this.isDisguised() || !UmrEdition.COMPLETE && !this.showsArms() ? null : HeldItemAnchor.fist("hand_right");
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 2.4D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 1.140D : "run".equals(clip) ? 3.690D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return 0.9F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        if ("disguise".equals(action)) {
            this.disguise();
            return true;
        }
        if ("reveal".equals(action)) {
            this.reveal(null, false);
            return true;
        }
        return "images".equals(action) && this.level() instanceof ServerLevel level && this.castImages(level) > 0;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
