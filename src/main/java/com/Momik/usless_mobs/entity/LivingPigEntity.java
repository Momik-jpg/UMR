package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BiomeTags;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Truffle Pig, the UMR rework of the vanilla pig. A fed adult pig in a forest noses up a truffle (then rests its nose
 * for five minutes), a sow has a litter of two or three, and the coat follows the climate it was born in.
 */
public class LivingPigEntity extends Pig implements UmrBlockbenchMob {
    public static final int DIG_TICKS = 44;
    public static final int NOSE_REST_TICKS = 6000;
    /** How long a fed pig keeps looking for good soil. */
    public static final int SCENT_TICKS = 2400;
    private static final BabyShape BABY = new BabyShape(1.25F, 1.0F, 0.85F, 0.8F, 6.5F, 2.25F);
    private static final EntityDataAccessor<Integer> DATA_COAT = SynchedEntityData.defineId(LivingPigEntity.class, EntityDataSerializers.INT);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int scentTicks;
    private int noseRest;
    private int digging;
    @Nullable
    private UUID feeder;

    public LivingPigEntity(EntityType<? extends Pig> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_COAT, FarmAnimals.UNSET);
    }

    public int getCoat() {
        return this.entityData.get(DATA_COAT);
    }

    public void setCoat(int coat) {
        this.entityData.set(DATA_COAT, coat);
    }

    // ------------------------------------------------------------------ truffles

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        boolean food = this.isFood(player.getItemInHand(hand));
        InteractionResult result = super.mobInteract(player, hand);
        if (food && result.consumesAction() && !this.level().isClientSide && !this.isBaby()) {
            this.smellTruffles(player);
        }
        return result;
    }

    /** Server: a fed pig starts looking for truffles unless its nose still rests. */
    public boolean smellTruffles(@Nullable Player player) {
        if (this.noseRest > 0 || this.scentTicks > 0) {
            return false;
        }
        this.scentTicks = SCENT_TICKS;
        this.feeder = player == null ? null : player.getUUID();
        return true;
    }

    public boolean isDigging() {
        return this.digging > 0;
    }

    /** Truffles grow in the ground of forests, or right beside a tree. */
    public boolean isTruffleSoil(BlockPos ground) {
        if (!this.level().getBlockState(ground).is(BlockTags.DIRT)) {
            return false;
        }
        if (this.level().getBiome(ground).is(BiomeTags.IS_FOREST)) {
            return true;
        }
        for (BlockPos near : BlockPos.betweenClosed(ground.offset(-3, 1, -3), ground.offset(3, 2, 3))) {
            if (this.level().getBlockState(near).is(BlockTags.LOGS)) {
                return true;
            }
        }
        return false;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!(this.level() instanceof ServerLevel level) || !this.isAlive()) {
            return;
        }
        if (this.getCoat() == FarmAnimals.UNSET) {
            this.setCoat(FarmAnimals.climateAt(level, this.blockPosition()));
        }
        if (this.noseRest > 0) {
            this.noseRest--;
        }
        if (this.digging > 0) {
            this.tickDigging(level);
        } else if (this.scentTicks > 0) {
            this.scentTicks--;
            if (this.scentTicks % 20 == 0 && this.scentTicks < SCENT_TICKS - 60 && this.onGround() && !this.isVehicle() && !this.isInLove()
                    && this.getLastHurtByMob() == null && this.isTruffleSoil(this.getOnPos())) {
                this.digging = DIG_TICKS;
                this.triggerAnim(UmrBlockbenchMob.ACTION, "dig");
            }
        }
    }

    private void tickDigging(ServerLevel level) {
        this.getNavigation().stop();
        this.digging--;
        BlockPos ground = this.getOnPos();
        BlockState soil = level.getBlockState(ground);
        double rad = Math.toRadians(this.yBodyRot);
        double x = this.getX() - Math.sin(rad) * 0.9D;
        double z = this.getZ() + Math.cos(rad) * 0.9D;
        if (this.digging % 6 == 0 && !soil.isAir()) {
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, soil), x, this.getY() + 0.1D, z, 6, 0.12D, 0.02D, 0.12D, 0.05D);
            this.playSound(ModSounds.FARM_DIG.get(), 0.5F, 0.8F + this.random.nextFloat() * 0.3F);
        }
        if (this.digging == 6) {
            this.spawnAtLocation(new ItemStack(ModItems.TRUFFLE.get()), 0.2F);
            this.scentTicks = 0;
            this.noseRest = NOSE_REST_TICKS;
            Player player = this.feeder == null ? null : level.getPlayerByUUID(this.feeder);
            if (player != null) {
                CoreAdvancements.grant(player, CoreAdvancements.FARM_TRUFFLE);
            }
        }
    }

    // ------------------------------------------------------------------ litters

    @Nullable
    @Override
    public Pig getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingPigEntity piglet = FarmAnimals.young(ModEntities.LIVING_PIG, level);
        if (piglet != null) {
            piglet.setCoat(partner instanceof LivingPigEntity other && this.random.nextBoolean() ? other.getCoat() : this.getCoat());
        }
        return piglet;
    }

    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        ServerPlayer breeder = FarmAnimals.breeder(this, partner);
        super.spawnChildFromBreeding(level, partner);
        FarmAnimals.countForTwoByTwo(breeder, "minecraft:pig");
        for (int extra = 1 + this.random.nextInt(2); extra > 0; extra--) {
            Pig piglet = this.getBreedOffspring(level, partner);
            if (piglet != null) {
                piglet.setBaby(true);
                piglet.moveTo(this.getX() + this.random.nextDouble() - 0.5D, this.getY(), this.getZ() + this.random.nextDouble() - 0.5D, this.getYRot(), 0.0F);
                level.addFreshEntityWithPassengers(piglet);
            }
        }
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrCoat", this.getCoat());
        tag.putInt("UmrScent", this.scentTicks);
        tag.putInt("UmrNoseRest", this.noseRest);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.setCoat(tag.contains("UmrCoat") ? tag.getInt("UmrCoat") : FarmAnimals.UNSET);
        this.scentTicks = tag.getInt("UmrScent");
        this.noseRest = tag.getInt("UmrNoseRest");
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "living_pig";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"dig"};
    }

    @Override
    public String umrTextureVariant() {
        return FarmAnimals.climateSuffix(this.getCoat());
    }

    @Override
    public boolean umrHasOptionalBones() {
        return true;
    }

    @Override
    public boolean umrShowBone(String bone) {
        return !bone.equals("saddle") || this.isSaddled();
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 1.9D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 0.792D : "run".equals(clip) ? 2.834D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return this.isDigging() ? 0.0F : 0.8F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "saddle" -> this.equipSaddle(null);
            case "coat_warm" -> this.setCoat(FarmAnimals.WARM);
            case "coat_cold" -> this.setCoat(FarmAnimals.COLD);
            case "coat_temperate" -> this.setCoat(FarmAnimals.TEMPERATE);
            default -> {
                return false;
            }
        }
        return true;
    }

    /** Piglet. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
