package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Alpine Cow, the UMR rework of the vanilla cow. Hang a bell round her neck and the herd follows her, so one lead moves
 * all of them; a fed cow manures the crops around her. Coats by climate, two of them in temperate land.
 */
public class LivingCowEntity extends Cow implements UmrBlockbenchMob {
    public static final int BLACK = 3;
    public static final double HERD_RANGE = 16.0D;
    /** Crop stages one feeding is good for, and the ticks between two of them. */
    public static final int MANURE_PER_FEEDING = 8;
    public static final int MANURE_INTERVAL = 60;
    private static final BabyShape BABY = new BabyShape(1.35F, 1.0F, 0.9F, 0.84F, 12.5F, 2.5F);
    private static final EntityDataAccessor<Integer> DATA_COAT = SynchedEntityData.defineId(LivingCowEntity.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Boolean> DATA_BELL = SynchedEntityData.defineId(LivingCowEntity.class, EntityDataSerializers.BOOLEAN);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int manure;
    private double bellWalk;

    public LivingCowEntity(EntityType<? extends Cow> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_COAT, FarmAnimals.UNSET);
        this.entityData.define(DATA_BELL, false);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(4, new FollowBellGoal(this));
    }

    public int getCoat() {
        return this.entityData.get(DATA_COAT);
    }

    public void setCoat(int coat) {
        this.entityData.set(DATA_COAT, coat);
    }

    public boolean hasBell() {
        return this.entityData.get(DATA_BELL);
    }

    public void setBell(boolean bell) {
        this.entityData.set(DATA_BELL, bell);
    }

    public int getManure() {
        return this.manure;
    }

    // ------------------------------------------------------------------ bell

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (stack.is(Items.BELL) && !this.hasBell() && !this.isBaby()) {
            if (!this.level().isClientSide) {
                this.setBell(true);
                if (!player.getAbilities().instabuild) {
                    stack.shrink(1);
                }
                this.ring(1.0F);
                if (!this.herd().isEmpty()) {
                    CoreAdvancements.grant(player, CoreAdvancements.FARM_LEAD_COW);
                }
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        if (stack.isEmpty() && hand == InteractionHand.MAIN_HAND && player.isSecondaryUseActive() && this.hasBell()) {
            if (!this.level().isClientSide) {
                this.setBell(false);
                player.setItemInHand(hand, new ItemStack(Items.BELL));
                this.ring(0.8F);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        boolean food = this.isFood(stack);
        InteractionResult result = super.mobInteract(player, hand);
        if (food && result.consumesAction() && !this.level().isClientSide && !this.isBaby()) {
            this.manure = MANURE_PER_FEEDING;
        }
        return result;
    }

    private void ring(float pitch) {
        this.playSound(ModSounds.ALPINE_COW_BELL.get(), 0.6F, pitch * (0.92F + this.random.nextFloat() * 0.16F));
    }

    /** The cows that would follow this one's bell. */
    public List<LivingCowEntity> herd() {
        return this.level().getEntitiesOfClass(LivingCowEntity.class, this.getBoundingBox().inflate(HERD_RANGE, 6.0D, HERD_RANGE),
                cow -> cow != this && cow.isAlive() && !cow.hasBell());
    }

    @Override
    protected void dropEquipment() {
        super.dropEquipment();
        if (this.hasBell()) {
            this.spawnAtLocation(Items.BELL);
        }
    }

    // ------------------------------------------------------------------ manure

    @Override
    public void aiStep() {
        super.aiStep();
        if (!(this.level() instanceof ServerLevel level) || !this.isAlive()) {
            return;
        }
        if (this.getCoat() == FarmAnimals.UNSET) {
            int climate = FarmAnimals.climateAt(level, this.blockPosition());
            this.setCoat(climate == FarmAnimals.TEMPERATE && this.random.nextInt(3) == 0 ? BLACK : climate);
        }
        if (this.hasBell()) {
            this.bellWalk += this.position().subtract(this.xo, this.yo, this.zo).horizontalDistance();
            if (this.bellWalk > 2.5D) {
                this.bellWalk = 0.0D;
                this.playSound(ModSounds.ALPINE_COW_BELL.get(), 0.18F, 0.9F + this.random.nextFloat() * 0.2F);
            }
        }
        if (this.manure > 0 && this.tickCount % MANURE_INTERVAL == 0) {
            this.manureCrops(level);
        }
        if (this.random.nextInt(900) == 0 && this.getNavigation().isDone() && level.getBlockState(this.getOnPos()).is(BlockTags.DIRT)) {
            this.triggerAnim(UmrBlockbenchMob.ACTION, "graze");
        }
    }

    /** Server: brings one unripe crop within three blocks a stage further; the manure lasts until it finds crops. */
    public boolean manureCrops(ServerLevel level) {
        List<BlockPos> crops = new ArrayList<>();
        BlockPos at = this.blockPosition();
        for (BlockPos pos : BlockPos.betweenClosed(at.offset(-3, -1, -3), at.offset(3, 1, 3))) {
            BlockState state = level.getBlockState(pos);
            if (state.getBlock() instanceof CropBlock crop && !crop.isMaxAge(state)) {
                crops.add(pos.immutable());
            }
        }
        if (crops.isEmpty()) {
            return false;
        }
        BlockPos pos = crops.get(this.random.nextInt(crops.size()));
        BlockState state = level.getBlockState(pos);
        CropBlock crop = (CropBlock) state.getBlock();
        level.setBlock(pos, crop.getStateForAge(crop.getAge(state) + 1), 2);
        level.levelEvent(1505, pos, 0);
        this.manure--;
        return true;
    }

    // ------------------------------------------------------------------ young, saving

    @Nullable
    @Override
    public Cow getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingCowEntity calf = FarmAnimals.young(ModEntities.LIVING_COW, level);
        if (calf != null) {
            calf.setCoat(partner instanceof LivingCowEntity other && this.random.nextBoolean() ? other.getCoat() : this.getCoat());
        }
        return calf;
    }

    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        ServerPlayer breeder = FarmAnimals.breeder(this, partner);
        super.spawnChildFromBreeding(level, partner);
        FarmAnimals.countForTwoByTwo(breeder, "minecraft:cow");
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrCoat", this.getCoat());
        tag.putBoolean("UmrBell", this.hasBell());
        tag.putInt("UmrManure", this.manure);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.setCoat(tag.contains("UmrCoat") ? tag.getInt("UmrCoat") : FarmAnimals.UNSET);
        this.setBell(tag.getBoolean("UmrBell"));
        this.manure = tag.getInt("UmrManure");
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "living_cow";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"graze"};
    }

    @Override
    public String umrTextureVariant() {
        return this.getCoat() == BLACK ? "_black" : FarmAnimals.climateSuffix(this.getCoat());
    }

    @Override
    public boolean umrHasOptionalBones() {
        return true;
    }

    @Override
    public boolean umrShowBone(String bone) {
        if (bone.equals("bell")) {
            return this.hasBell();
        }
        return !this.isBaby() || !bone.startsWith("horn_");
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 2.1D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 0.799D : "run".equals(clip) ? 3.906D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return 0.8F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "bell" -> this.setBell(true);
            case "coat_warm" -> this.setCoat(FarmAnimals.WARM);
            case "coat_cold" -> this.setCoat(FarmAnimals.COLD);
            case "coat_black" -> this.setCoat(BLACK);
            case "coat_temperate" -> this.setCoat(FarmAnimals.TEMPERATE);
            default -> {
                return false;
            }
        }
        return true;
    }

    /** Calf. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    /** Cows without a bell keep close to the one that wears it. */
    static final class FollowBellGoal extends Goal {
        private final LivingCowEntity cow;
        @Nullable
        private LivingCowEntity leader;
        private int repath;

        FollowBellGoal(LivingCowEntity cow) {
            this.cow = cow;
            this.setFlags(EnumSet.of(Flag.MOVE));
        }

        @Override
        public boolean canUse() {
            if (this.cow.hasBell() || this.cow.isLeashed() || this.cow.tickCount % 10 != 0) {
                return false;
            }
            this.leader = FarmAnimals.nearest(this.cow, LivingCowEntity.class, HERD_RANGE, LivingCowEntity::hasBell);
            return this.leader != null && this.leader.distanceToSqr(this.cow) > 36.0D;
        }

        @Override
        public boolean canContinueToUse() {
            return this.leader != null && this.leader.isAlive() && this.leader.hasBell()
                    && this.leader.distanceToSqr(this.cow) > 12.0D && this.leader.distanceToSqr(this.cow) < 24.0D * 24.0D;
        }

        @Override
        public void start() {
            this.repath = 0;
        }

        @Override
        public void tick() {
            if (--this.repath <= 0 && this.leader != null) {
                this.repath = 10;
                this.cow.getNavigation().moveTo(this.leader, this.leader.distanceToSqr(this.cow) > 100.0D ? 1.6D : 1.25D);
            }
        }

        @Override
        public void stop() {
            this.leader = null;
            this.cow.getNavigation().stop();
        }
    }
}
