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
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Sheep;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Woolly Sheep, the UMR rework of the vanilla sheep. A sheep that keeps grazing unshorn grows a thick winter fleece:
 * two to three blocks more at the next shearing, and it does not freeze. One in four is a ram with horns that butts
 * whatever attacks the flock.
 */
public class LivingSheepEntity extends Sheep implements UmrBlockbenchMob {
    /** Meals of grass in full fleece until the winter wool is grown. */
    public static final int MEALS_FOR_WINTER_WOOL = 3;
    public static final double FLOCK_RANGE = 12.0D;
    private static final BabyShape BABY = new BabyShape(1.45F, 1.0F, 0.9F, 0.86F, 12.0F, 1.0F);
    private static final int ANGER_TICKS = 160;
    private static final EntityDataAccessor<Boolean> DATA_THICK = SynchedEntityData.defineId(LivingSheepEntity.class, EntityDataSerializers.BOOLEAN);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int meals;
    private int anger;

    public LivingSheepEntity(EntityType<? extends Sheep> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Sheep.createAttributes().add(Attributes.ATTACK_DAMAGE, 3.0D).add(Attributes.ATTACK_KNOCKBACK, 1.2D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_THICK, false);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(0, new ButtGoal(this));
    }

    public boolean isRam() {
        return !this.isBaby() && FarmAnimals.oneInFour(this, 3);
    }

    // ------------------------------------------------------------------ winter wool

    public boolean hasWinterWool() {
        return this.entityData.get(DATA_THICK) && !this.isSheared();
    }

    public void setWinterWool(boolean thick) {
        this.entityData.set(DATA_THICK, thick);
        this.meals = thick ? MEALS_FOR_WINTER_WOOL : 0;
    }

    @Override
    public void ate() {
        boolean fullFleece = !this.isSheared() && !this.isBaby();
        super.ate();
        if (fullFleece && !this.hasWinterWool() && ++this.meals >= MEALS_FOR_WINTER_WOOL) {
            this.setWinterWool(true);
        }
    }

    /** Extra blocks a thick fleece gives. */
    private int takeWinterWool() {
        if (!this.hasWinterWool()) {
            return 0;
        }
        this.setWinterWool(false);
        return 2 + this.random.nextInt(2);
    }

    @Override
    public List<ItemStack> onSheared(@Nullable Player player, ItemStack item, Level level, BlockPos pos, int fortune) {
        int extra = level.isClientSide ? 0 : this.takeWinterWool();
        List<ItemStack> wool = new ArrayList<>(super.onSheared(player, item, level, pos, fortune));
        if (extra > 0 && !wool.isEmpty()) {
            wool.add(new ItemStack(wool.get(0).getItem(), extra));
            if (player != null) {
                CoreAdvancements.grant(player, CoreAdvancements.FARM_WINTER_WOOL);
            }
        }
        this.meals = 0;
        return wool;
    }

    @Override
    public boolean canFreeze() {
        return !this.hasWinterWool() && super.canFreeze();
    }

    // ------------------------------------------------------------------ rams

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt && !this.level().isClientSide && source.getEntity() instanceof LivingEntity attacker && attacker != this) {
            this.callRams(attacker);
        }
        return hurt;
    }

    /** Rams go for whatever attacks the flock; a player only draws the one ram he hits himself. */
    private void callRams(LivingEntity attacker) {
        if (this.isRam()) {
            this.angerAt(attacker);
        }
        if (attacker instanceof Player) {
            return;
        }
        for (LivingSheepEntity sheep : this.level().getEntitiesOfClass(LivingSheepEntity.class,
                this.getBoundingBox().inflate(FLOCK_RANGE, 5.0D, FLOCK_RANGE), other -> other != this && other.isRam())) {
            sheep.angerAt(attacker);
        }
    }

    private void angerAt(LivingEntity attacker) {
        if (attacker instanceof LivingSheepEntity || attacker instanceof Player player && (player.isCreative() || player.isSpectator())) {
            return;
        }
        this.setTarget(attacker);
        this.anger = ANGER_TICKS;
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit) {
            this.playSound(ModSounds.LIVING_SHEEP_BUTT.get(), 0.8F, 0.9F + this.random.nextFloat() * 0.2F);
            target.push(0.0D, 0.18D, 0.0D);
        }
        return hit;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!this.level().isClientSide && this.anger > 0 && --this.anger == 0) {
            this.setTarget(null);
        }
    }

    // ------------------------------------------------------------------ young, saving

    /** Vanilla mixes the parents' colours; only the kind of the lamb is ours. */
    @Nullable
    @Override
    public Sheep getBreedOffspring(ServerLevel level, AgeableMob partner) {
        Sheep vanilla = super.getBreedOffspring(level, partner);
        LivingSheepEntity lamb = FarmAnimals.young(ModEntities.LIVING_SHEEP, level);
        if (lamb != null && vanilla != null) {
            lamb.setColor(vanilla.getColor());
        }
        return lamb;
    }

    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        ServerPlayer breeder = FarmAnimals.breeder(this, partner);
        super.spawnChildFromBreeding(level, partner);
        FarmAnimals.countForTwoByTwo(breeder, "minecraft:sheep");
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("UmrWinterWool", this.entityData.get(DATA_THICK));
        tag.putInt("UmrMeals", this.meals);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.entityData.set(DATA_THICK, tag.getBoolean("UmrWinterWool"));
        this.meals = tag.getInt("UmrMeals");
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "living_sheep";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"graze"};
    }

    /** Client: vanilla's "eats grass" event plays the graze clip. */
    @Override
    public void handleEntityEvent(byte id) {
        super.handleEntityEvent(id);
        if (id == 10) {
            this.triggerAnim(UmrBlockbenchMob.ACTION, "graze");
        }
    }

    @Override
    public boolean umrHasOptionalBones() {
        return true;
    }

    /** The bones that carry wool are drawn by the renderer in the wool colour, see {@link #umrShowFleece}. */
    @Override
    public boolean umrShowBone(String bone) {
        return !isFleece(bone) && (!bone.startsWith("horn_") || this.isRam());
    }

    public static boolean isFleece(String bone) {
        return bone.endsWith("_fleece");
    }

    public boolean umrShowFleece(String bone) {
        return isFleece(bone) && !this.isSheared() && (!bone.equals("thick_fleece") || this.hasWinterWool());
    }

    /** Client: wool colour, vanilla's rainbow for jeb_ included. */
    public float[] umrFleeceColour(float partialTick) {
        if (!this.hasCustomName() || !"jeb_".equals(this.getName().getString())) {
            // vanilla greys white wool down to 90 %; ours is painted with its own shadows and stays white
            return this.getColor() == DyeColor.WHITE ? new float[] {1.0F, 1.0F, 1.0F} : Sheep.getColorArray(this.getColor());
        }
        int step = this.tickCount / 25 + this.getId();
        int colours = DyeColor.values().length;
        float[] from = Sheep.getColorArray(DyeColor.byId(step % colours));
        float[] to = Sheep.getColorArray(DyeColor.byId((step + 1) % colours));
        float part = (this.tickCount % 25 + partialTick) / 25.0F;
        return new float[] {Mth.lerp(part, from[0], to[0]), Mth.lerp(part, from[1], to[1]), Mth.lerp(part, from[2], to[2])};
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 2.1D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 0.849D : "run".equals(clip) ? 3.581D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return 0.8F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "shear" -> this.setSheared(true);
            case "thick" -> this.setWinterWool(true);
            case "colour_white" -> this.setColor(DyeColor.WHITE);
            case "colour_blue" -> this.setColor(DyeColor.LIGHT_BLUE);
            case "colour_black" -> this.setColor(DyeColor.BLACK);
            default -> {
                return false;
            }
        }
        return true;
    }

    /** Lamb. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    /** Above panic: an angry ram charges instead of running away. */
    static final class ButtGoal extends MeleeAttackGoal {
        private final LivingSheepEntity ram;

        ButtGoal(LivingSheepEntity ram) {
            super(ram, 1.7D, true);
            this.ram = ram;
            this.setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            return this.ram.anger > 0 && this.ram.isRam() && super.canUse();
        }

        @Override
        public boolean canContinueToUse() {
            return this.ram.anger > 0 && super.canContinueToUse();
        }
    }
}
