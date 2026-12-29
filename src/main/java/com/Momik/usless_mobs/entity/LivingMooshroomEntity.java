package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.ArrayList;
import java.util.List;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.MushroomCow;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraftforge.event.ForgeEventFactory;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Myceling Cow, the UMR rework of the mooshroom. Shears take her mushrooms, not her kind: they grow back in three
 * stages, twice as fast on mycelium and at once with bone meal, and now and then she plants a mushroom where she grazes.
 */
public class LivingMooshroomEntity extends MushroomCow implements UmrBlockbenchMob {
    /** Mushrooms in full growth; 0 = freshly shorn. */
    public static final int GROWN = 3;
    public static final int TICKS_PER_STAGE = 2400;
    public static final int MUSHROOMS = 5;
    private static final int PLANT_CHANCE = 3600;
    private static final int PLANT_RANGE = 5;
    private static final int PLANT_LIMIT = 4;
    private static final int MUTATION_CHANCE = 1024;
    private static final BabyShape BABY = new BabyShape(1.35F, 1.0F, 0.9F, 0.84F, 12.5F, 2.5F);
    private static final EntityDataAccessor<Integer> DATA_STAGE = SynchedEntityData.defineId(LivingMooshroomEntity.class, EntityDataSerializers.INT);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int growth;

    public LivingMooshroomEntity(EntityType<? extends MushroomCow> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_STAGE, GROWN);
    }

    public int getStage() {
        return this.entityData.get(DATA_STAGE);
    }

    public void setStage(int stage) {
        this.entityData.set(DATA_STAGE, Math.max(0, Math.min(GROWN, stage)));
        this.growth = 0;
    }

    private Block mushroom() {
        return this.getVariant() == MushroomType.BROWN ? Blocks.BROWN_MUSHROOM : Blocks.RED_MUSHROOM;
    }

    // ------------------------------------------------------------------ shearing, growth

    @Override
    public boolean readyForShearing() {
        return super.readyForShearing() && this.getStage() == GROWN;
    }

    @Override
    public List<ItemStack> onSheared(@Nullable Player player, ItemStack shears, Level level, BlockPos pos, int fortune) {
        this.gameEvent(GameEvent.SHEAR, player);
        return this.takeMushrooms(player == null ? SoundSource.BLOCKS : SoundSource.PLAYERS);
    }

    @Override
    public void shear(SoundSource source) {
        for (ItemStack stack : this.takeMushrooms(source)) {
            this.level().addFreshEntity(new ItemEntity(this.level(), this.getX(), this.getY(1.0D), this.getZ(), stack));
        }
    }

    private List<ItemStack> takeMushrooms(SoundSource source) {
        this.level().playSound(null, this, ModSounds.MYCELING_COW_SHEAR.get(), source, 1.0F, 1.0F);
        List<ItemStack> mushrooms = new ArrayList<>();
        if (!this.level().isClientSide) {
            this.setStage(0);
            for (int i = 0; i < MUSHROOMS; i++) {
                mushrooms.add(new ItemStack(this.mushroom()));
            }
        }
        return mushrooms;
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (stack.is(Items.BONE_MEAL) && !this.isBaby() && this.getStage() < GROWN) {
            if (this.level() instanceof ServerLevel level) {
                this.grow(level);
                if (!player.getAbilities().instabuild) {
                    stack.shrink(1);
                }
                if (this.getStage() == GROWN) {
                    CoreAdvancements.grant(player, CoreAdvancements.MYCELING_COW_REGROWN);
                }
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    /** Server: one stage further. */
    public void grow(ServerLevel level) {
        this.setStage(this.getStage() + 1);
        this.playSound(ModSounds.MYCELING_COW_GROW.get(), 0.6F, 0.9F + this.random.nextFloat() * 0.2F);
        level.sendParticles(ParticleTypes.HAPPY_VILLAGER, this.getX(), this.getY(1.0D), this.getZ(), 8, 0.4D, 0.2D, 0.4D, 0.0D);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!(this.level() instanceof ServerLevel level) || !this.isAlive() || this.isBaby()) {
            return;
        }
        if (this.getStage() < GROWN) {
            this.growth += level.getBlockState(this.getOnPos()).is(Blocks.MYCELIUM) ? 2 : 1;
            if (this.growth >= TICKS_PER_STAGE) {
                this.grow(level);
            }
        } else if (this.random.nextInt(PLANT_CHANCE) == 0 && this.plant(level)) {
            this.triggerAnim(ACTION, "graze");
        }
    }

    /** Server: plants a mushroom at her feet if few grow around and the ground carries one in daylight. */
    public boolean plant(ServerLevel level) {
        BlockPos at = this.blockPosition();
        BlockState ground = level.getBlockState(at.below());
        BlockState mushroom = this.mushroom().defaultBlockState();
        if (!ground.is(Blocks.MYCELIUM) && !ground.is(Blocks.PODZOL) || !level.isEmptyBlock(at) || !mushroom.canSurvive(level, at)
                || !ForgeEventFactory.getMobGriefingEvent(level, this)) {
            return false;
        }
        int around = 0;
        for (BlockPos pos : BlockPos.betweenClosed(at.offset(-PLANT_RANGE, -2, -PLANT_RANGE), at.offset(PLANT_RANGE, 2, PLANT_RANGE))) {
            BlockState state = level.getBlockState(pos);
            if ((state.is(Blocks.RED_MUSHROOM) || state.is(Blocks.BROWN_MUSHROOM)) && ++around >= PLANT_LIMIT) {
                return false;
            }
        }
        level.setBlockAndUpdate(at, mushroom);
        return true;
    }

    // ------------------------------------------------------------------ young, saving

    @Nullable
    @Override
    public MushroomCow getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingMooshroomEntity calf = FarmAnimals.young(ModEntities.LIVING_MOOSHROOM, level);
        if (calf != null && partner instanceof MushroomCow other) {
            MushroomType type = this.random.nextBoolean() ? this.getVariant() : other.getVariant();
            if (this.getVariant() == other.getVariant() && this.random.nextInt(MUTATION_CHANCE) == 0) {
                type = type == MushroomType.BROWN ? MushroomType.RED : MushroomType.BROWN;
            }
            calf.setVariant(type);
        }
        return calf;
    }

    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        ServerPlayer breeder = FarmAnimals.breeder(this, partner);
        super.spawnChildFromBreeding(level, partner);
        FarmAnimals.countForTwoByTwo(breeder, "minecraft:mooshroom");
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrStage", this.getStage());
        tag.putInt("UmrGrowth", this.growth);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.setStage(tag.contains("UmrStage") ? tag.getInt("UmrStage") : GROWN);
        this.growth = tag.getInt("UmrGrowth");
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "living_mooshroom";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"graze"};
    }

    @Override
    public String umrTextureVariant() {
        return this.getVariant() == MushroomType.BROWN ? "_brown" : "";
    }

    @Override
    public boolean umrHasOptionalBones() {
        return true;
    }

    /** The calf carries buds. */
    @Override
    public boolean umrShowBone(String bone) {
        if (bone.startsWith("shroom_")) {
            return bone.startsWith("shroom_" + (this.isBaby() ? 1 : this.getStage()));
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
            case "brown" -> this.setVariant(MushroomType.BROWN);
            case "shear" -> this.setStage(0);
            case "stage_1" -> this.setStage(1);
            case "stage_2" -> this.setStage(2);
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
}
