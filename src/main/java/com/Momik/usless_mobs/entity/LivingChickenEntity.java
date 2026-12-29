package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.List;
import javax.annotation.Nullable;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Chicken;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Farm Chicken, the UMR rework of the vanilla chicken: chicks that look like chicks, plumage by climate, hens that peck
 * silverfish and endermites. One in four is a rooster; he lays no eggs, greets the morning, and at night his alarm
 * weakens the undead that come near the coop.
 */
public class LivingChickenEntity extends Chicken implements UmrBlockbenchMob {
    public static final TagKey<EntityType<?>> PREY = TagKey.create(Registries.ENTITY_TYPE, ResourceLocation.tryBuild(Usless_mobs.MODID, "chicken_prey"));
    public static final double ALARM_RANGE = 10.0D;
    public static final double CROW_RANGE = 16.0D;
    public static final int ALARM_COOLDOWN = 1200;
    public static final int WEAKNESS_TICKS = 300;
    private static final EntityDataAccessor<Integer> DATA_COAT = SynchedEntityData.defineId(LivingChickenEntity.class, EntityDataSerializers.INT);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private long lastMorning = -1L;
    private int alarmRest;

    public LivingChickenEntity(EntityType<? extends Chicken> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Chicken.createAttributes().add(Attributes.MAX_HEALTH, 6.0D).add(Attributes.ATTACK_DAMAGE, 3.0D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_COAT, FarmAnimals.UNSET);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(1, new MeleeAttackGoal(this, 1.4D, false) {
            @Override
            protected double getAttackReachSqr(LivingEntity target) {
                return 1.2D + target.getBbWidth();
            }
        });
        this.targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, Mob.class, 10, true, false,
                prey -> prey.getType().is(PREY) && !this.isBaby()));
    }

    public int getCoat() {
        return this.entityData.get(DATA_COAT);
    }

    public void setCoat(int coat) {
        this.entityData.set(DATA_COAT, coat);
    }

    public boolean isRooster() {
        return !this.isBaby() && FarmAnimals.oneInFour(this, 7);
    }

    // ------------------------------------------------------------------ rooster

    @Override
    public void aiStep() {
        if (!this.level().isClientSide && this.isRooster()) {
            this.eggTime = Math.max(this.eggTime, 600); // roosters lay no eggs
        }
        super.aiStep();
        if (!(this.level() instanceof ServerLevel level) || !this.isAlive()) {
            return;
        }
        if (this.getCoat() == FarmAnimals.UNSET) {
            this.setCoat(FarmAnimals.climateAt(level, this.blockPosition()));
        }
        if (this.alarmRest > 0) {
            this.alarmRest--;
        }
        if (this.tickCount % 20 == 0 && this.isRooster()) {
            long day = level.getDayTime() / 24000L;
            long time = level.getDayTime() % 24000L;
            if (time < 1200L && day != this.lastMorning && level.dimensionType().hasSkyLight() && this.random.nextInt(8) == 0) {
                this.lastMorning = day;
                this.crow();
            } else if (this.alarmRest == 0 && !this.undead(ALARM_RANGE, true).isEmpty()) {
                this.alarmRest = ALARM_COOLDOWN;
                if (this.crow() > 0) {
                    for (Player player : level.getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(24.0D))) {
                        CoreAdvancements.grant(player, CoreAdvancements.FARM_ROOSTER);
                    }
                }
            }
        }
    }

    private List<Mob> undead(double range, boolean seen) {
        return this.level().getEntitiesOfClass(Mob.class, this.getBoundingBox().inflate(range, range * 0.5D, range),
                mob -> mob.isAlive() && mob.getMobType() == MobType.UNDEAD && mob instanceof net.minecraft.world.entity.monster.Enemy
                        && (!seen || this.hasLineOfSight(mob)));
    }

    /** Server: the cock-a-doodle-doo; undead that hear it are weak and slow for a while. Returns how many heard it. */
    public int crow() {
        this.triggerAnim(UmrBlockbenchMob.ACTION, "crow");
        this.getNavigation().stop();
        this.playSound(ModSounds.LIVING_CHICKEN_CROW.get(), 1.4F, 0.94F + this.random.nextFloat() * 0.12F);
        List<Mob> heard = this.undead(CROW_RANGE, false);
        for (Mob mob : heard) {
            mob.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, WEAKNESS_TICKS, 0), this);
            mob.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, WEAKNESS_TICKS, 0), this);
        }
        return heard.size();
    }

    // ------------------------------------------------------------------ young, saving

    @Nullable
    @Override
    public Chicken getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingChickenEntity chick = FarmAnimals.young(ModEntities.LIVING_CHICKEN, level);
        if (chick != null) {
            chick.setCoat(partner instanceof LivingChickenEntity other && this.random.nextBoolean() ? other.getCoat() : this.getCoat());
        }
        return chick;
    }

    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        ServerPlayer breeder = FarmAnimals.breeder(this, partner);
        super.spawnChildFromBreeding(level, partner);
        FarmAnimals.countForTwoByTwo(breeder, "minecraft:chicken");
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrCoat", this.getCoat());
        tag.putLong("UmrMorning", this.lastMorning);
        tag.putInt("UmrAlarmRest", this.alarmRest);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.setCoat(tag.contains("UmrCoat") ? tag.getInt("UmrCoat") : FarmAnimals.UNSET);
        this.lastMorning = tag.contains("UmrMorning") ? tag.getLong("UmrMorning") : -1L;
        this.alarmRest = tag.getInt("UmrAlarmRest");
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "living_chicken";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"crow"};
    }

    @Override
    public String umrTextureVariant() {
        return FarmAnimals.climateSuffix(this.getCoat());
    }

    @Override
    public boolean umrHasOptionalBones() {
        return true;
    }

    /** A chick shows its own round body on the hen's legs; comb, hackle and sickle tail belong to the rooster. */
    @Override
    public boolean umrShowBone(String bone) {
        if (this.isBaby()) {
            return bone.startsWith("chick_") || bone.startsWith("leg_");
        }
        return !bone.startsWith("chick_") && (this.isRooster() || !bone.startsWith("rooster_"));
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        // the client learns onGround late for an animal that just came into view, so also look below its feet
        if (!this.onGround() && !this.isInWater() && !this.isPassenger()
                && this.level().noCollision(this, this.getBoundingBox().move(0.0D, -0.2D, 0.0D))) {
            return "flap";
        }
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 1.8D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 0.776D : "run".equals(clip) ? 2.222D : 0.0D;
    }

    @Override
    public double umrLocomotionSpeed(String clip, float limbSwingAmount) {
        return "flap".equals(clip) ? 1.0D : UmrBlockbenchMob.super.umrLocomotionSpeed(clip, limbSwingAmount);
    }

    @Override
    public float umrHeadLook() {
        return 0.8F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "rooster", "hen" -> {
                while (this.isRooster() != action.equals("rooster")) {
                    this.setUUID(java.util.UUID.randomUUID());
                }
                if (this.level() instanceof ServerLevel level) { // the client keeps the old UUID until it sees the animal anew
                    level.getChunkSource().removeEntity(this);
                    level.getChunkSource().addEntity(this);
                }
            }
            case "coat_warm" -> this.setCoat(FarmAnimals.WARM);
            case "coat_cold" -> this.setCoat(FarmAnimals.COLD);
            case "coat_temperate" -> this.setCoat(FarmAnimals.TEMPERATE);
            default -> {
                return false;
            }
        }
        return true;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
