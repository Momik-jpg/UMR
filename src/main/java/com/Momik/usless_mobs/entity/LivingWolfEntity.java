package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.EnumSet;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BiomeTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.target.NonTameRandomTargetGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Wolf;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.DyeableLeatherItem;
import net.minecraft.world.item.HorseArmorItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraftforge.common.Tags;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Pack Wolf, the UMR rework of the vanilla wolf. Tamed he has 40 health, food heals twice as much and he wears horse
 * armour. He keeps off lava, fire and cliffs, comes back to his owner when he falls or burns, breaks off a fight that
 * would kill him, recovers slowly and fetches the arrows his owner has shot.
 */
public class LivingWolfEntity extends Wolf implements UmrBlockbenchMob {
    public static final double TAME_HEALTH = 40.0D;
    public static final int FOOD_FACTOR = 2;
    /** Below the first share of his health he breaks off, at the second he fights again. */
    public static final float RETREAT_HEALTH = 0.3F;
    public static final float RETURN_HEALTH = 0.5F;
    /** Ticks without a wound until he recovers, and the ticks per health point. */
    public static final int REST_BEFORE_HEALING = 200;
    public static final int HEAL_INTERVAL = 60;
    public static final double FETCH_RANGE = 24.0D;
    private static final int RESCUE_COOLDOWN = 40;
    private static final double RESCUE_FALL = 5.0D;
    private static final int BLACK = 3;
    private static final UUID ARMOR_ID = UUID.fromString("0f4d3f2b-93a1-4c5e-8a55-7a7d5c1ab0c4");
    private static final BabyShape BABY = new BabyShape(1.32F, 1.05F, 0.9F, 0.86F, 8.5F, 1.5F);
    private static final EntityDataAccessor<Integer> DATA_COAT = SynchedEntityData.defineId(LivingWolfEntity.class, EntityDataSerializers.INT);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int lastWound;
    private int rescueCooldown;
    private boolean weary;
    private boolean shook;

    public LivingWolfEntity(EntityType<? extends Wolf> type, Level level) {
        super(type, level);
        this.setPathfindingMalus(BlockPathTypes.LAVA, -1.0F);
        this.setPathfindingMalus(BlockPathTypes.DAMAGE_FIRE, -1.0F);
        this.setPathfindingMalus(BlockPathTypes.DANGER_FIRE, 16.0F);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Wolf.createAttributes();
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_COAT, FarmAnimals.UNSET);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(3, new RetreatGoal(this));
        this.goalSelector.addGoal(6, new FetchArrowGoal(this));
        // vanilla names its prey by entity type, so ours would be safe from wild wolves
        this.targetSelector.addGoal(5, new NonTameRandomTargetGoal<>(this, Animal.class, false,
                prey -> prey instanceof LivingSheepEntity || prey instanceof LivingRabbitEntity));
    }

    public int getCoat() {
        return this.entityData.get(DATA_COAT);
    }

    public void setCoat(int coat) {
        this.entityData.set(DATA_COAT, coat);
    }

    // ------------------------------------------------------------------ health

    @Override
    public void setTame(boolean tame) {
        super.setTame(tame);
        if (tame) {
            this.getAttribute(Attributes.MAX_HEALTH).setBaseValue(TAME_HEALTH);
            this.setHealth((float) TAME_HEALTH);
        }
    }

    /** True while he is too badly hurt to fight. */
    public boolean isWeary() {
        return this.weary;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt) {
            this.lastWound = this.tickCount;
        }
        return hurt;
    }

    @Override
    public boolean wantsToAttack(LivingEntity target, LivingEntity owner) {
        return !this.weary && super.wantsToAttack(target, owner);
    }

    /** A tamed wolf does not jump where he would be hurt, whatever he hunts. */
    @Override
    public int getMaxFallDistance() {
        return this.isTame() ? 3 : super.getMaxFallDistance();
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!(this.level() instanceof ServerLevel level) || !this.isAlive()) {
            return;
        }
        if (this.getCoat() == FarmAnimals.UNSET) {
            this.setCoat(this.coatAt(level, this.blockPosition()));
        }
        if (!this.isTame()) {
            return;
        }
        float share = this.getHealth() / this.getMaxHealth();
        this.weary = share < (this.weary ? RETURN_HEALTH : RETREAT_HEALTH);
        if (this.weary && this.getTarget() != null) {
            this.setTarget(null);
        }
        if (this.getHealth() < this.getMaxHealth() && this.tickCount - this.lastWound > REST_BEFORE_HEALING && this.tickCount % HEAL_INTERVAL == 0) {
            this.heal(1.0F);
        }
        if (this.rescueCooldown > 0) {
            this.rescueCooldown--;
        } else if (this.isInLava() || this.fallDistance > RESCUE_FALL) {
            this.returnToOwner();
        }
    }

    /** Server: out of lava or a fall back to the owner's side, if he stands safely in the same world. */
    public boolean returnToOwner() {
        LivingEntity owner = this.getOwner();
        if (owner == null || owner.level() != this.level() || this.isLeashed() || this.isPassenger() || owner.isSpectator()
                || !owner.onGround() || owner.isInLava()) {
            return false;
        }
        this.rescueCooldown = RESCUE_COOLDOWN;
        this.fallDistance = 0.0F;
        this.setDeltaMovement(0.0D, 0.0D, 0.0D);
        this.teleportTo(owner.getX(), owner.getY(), owner.getZ());
        this.clearFire();
        this.getNavigation().stop();
        return true;
    }

    // ------------------------------------------------------------------ armour, food

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (this.isTame() && this.isOwnedBy(player)) {
            if (stack.getItem() instanceof HorseArmorItem && !this.isBaby() && this.getArmor().isEmpty()) {
                if (!this.level().isClientSide) {
                    this.setArmor(stack.copyWithCount(1));
                    this.playSound(ModSounds.PACK_WOLF_ARMOR.get(), 0.7F, 1.1F);
                    if (!player.getAbilities().instabuild) {
                        stack.shrink(1);
                    }
                    CoreAdvancements.grant(player, CoreAdvancements.PACK_WOLF_ARMOR);
                }
                return InteractionResult.sidedSuccess(this.level().isClientSide);
            }
            if (stack.is(Tags.Items.SHEARS) && !this.getArmor().isEmpty()) {
                if (!this.level().isClientSide) {
                    this.spawnAtLocation(this.getArmor().copy(), 0.6F);
                    this.setArmor(ItemStack.EMPTY);
                    this.playSound(ModSounds.PACK_WOLF_ARMOR.get(), 0.7F, 0.8F);
                    stack.hurtAndBreak(1, player, p -> p.broadcastBreakEvent(hand));
                }
                return InteractionResult.sidedSuccess(this.level().isClientSide);
            }
        }
        if (!this.level().isClientSide && this.isTame() && this.isFood(stack) && this.getHealth() < this.getMaxHealth()) {
            this.heal(FOOD_FACTOR * stack.getFoodProperties(this).getNutrition());
            this.usePlayerItem(player, hand, stack);
            this.gameEvent(net.minecraft.world.level.gameevent.GameEvent.EAT, this);
            return InteractionResult.SUCCESS;
        }
        return super.mobInteract(player, hand);
    }

    public ItemStack getArmor() {
        return this.getItemBySlot(EquipmentSlot.CHEST);
    }

    public void setArmor(ItemStack stack) {
        this.setItemSlot(EquipmentSlot.CHEST, stack);
        this.setGuaranteedDrop(EquipmentSlot.CHEST);
        this.updateArmor();
    }

    private void updateArmor() {
        AttributeInstance armor = this.getAttribute(Attributes.ARMOR);
        armor.removeModifier(ARMOR_ID);
        if (this.getArmor().getItem() instanceof HorseArmorItem item) {
            armor.addTransientModifier(new AttributeModifier(ARMOR_ID, "UMR wolf armour", item.getProtection(), AttributeModifier.Operation.ADDITION));
        }
    }

    /** The bones that show the armour he wears; modded armour looks like iron. */
    private String armorMaterial() {
        ItemStack stack = this.getArmor();
        return stack.isEmpty() ? "" : stack.is(Items.LEATHER_HORSE_ARMOR) ? "leather" : stack.is(Items.GOLDEN_HORSE_ARMOR) ? "gold"
                : stack.is(Items.DIAMOND_HORSE_ARMOR) ? "diamond" : "iron";
    }

    // ------------------------------------------------------------------ coat, young, saving

    /** White where snow lies, black in dark and old woods, sandy in warm land; here and there a black one among the grey. */
    private int coatAt(ServerLevel level, BlockPos pos) {
        var biome = level.getBiome(pos);
        Biome value = biome.value();
        if (value.getBaseTemperature() < 0.15F) {
            return FarmAnimals.COLD;
        }
        if (value.getBaseTemperature() >= 0.95F) {
            return FarmAnimals.WARM;
        }
        boolean old = biome.is(net.minecraft.world.level.biome.Biomes.OLD_GROWTH_PINE_TAIGA)
                || biome.is(net.minecraft.world.level.biome.Biomes.OLD_GROWTH_SPRUCE_TAIGA) || biome.is(net.minecraft.world.level.biome.Biomes.DARK_FOREST);
        return old || biome.is(BiomeTags.IS_FOREST) && this.random.nextInt(4) == 0 ? BLACK : FarmAnimals.TEMPERATE;
    }

    @Nullable
    @Override
    public Wolf getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingWolfEntity pup = FarmAnimals.young(ModEntities.LIVING_WOLF, level);
        if (pup != null) {
            pup.setCoat(partner instanceof LivingWolfEntity other && this.random.nextBoolean() ? other.getCoat() : this.getCoat());
            if (this.getOwnerUUID() != null) {
                pup.setOwnerUUID(this.getOwnerUUID());
                pup.setTame(true);
            }
        }
        return pup;
    }

    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        ServerPlayer breeder = FarmAnimals.breeder(this, partner);
        super.spawnChildFromBreeding(level, partner);
        FarmAnimals.countForTwoByTwo(breeder, "minecraft:wolf");
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrCoat", this.getCoat());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.setCoat(tag.contains("UmrCoat") ? tag.getInt("UmrCoat") : FarmAnimals.UNSET);
        this.updateArmor();
        if (this.isTame() && tag.contains("Health", 99)) {
            this.setHealth(tag.getFloat("Health")); // vanilla fills it up whenever the owner is read
        }
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide) {
            boolean shaking = this.getBodyRollAngle(0.0F, 0.0F) != 0.0F;
            if (shaking && !this.shook) {
                this.triggerAnim(ACTION, "shake");
            }
            this.shook = shaking || this.shook && this.isWet();
        }
    }

    @Override
    public String umrAssetId() {
        return "living_wolf";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"shake"};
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
        if (bone.startsWith("collar")) {
            return this.isTame();
        }
        if (bone.startsWith("armor_") || bone.startsWith("helmet_")) {
            return bone.substring(bone.indexOf('_') + 1).equals(this.armorMaterial());
        }
        return !bone.equals("angry") || this.isAngry();
    }

    @Override
    public int umrBoneTint(String bone) {
        if (bone.equals("collar")) {
            float[] colour = this.getCollarColor().getTextureDiffuseColors();
            return (int) (colour[0] * 255.0F) << 16 | (int) (colour[1] * 255.0F) << 8 | (int) (colour[2] * 255.0F);
        }
        if (bone.endsWith("_leather") && this.getArmor().getItem() instanceof DyeableLeatherItem dyeable && dyeable.hasCustomColor(this.getArmor())) {
            return dyeable.getColor(this.getArmor());
        }
        return -1;
    }

    /** A wet coat is darker, as in vanilla. */
    @Override
    public int umrRenderTint(float partialTick) {
        if (!this.isWet()) {
            return 0xFFFFFFFF;
        }
        int shade = (int) (this.getWetShade(partialTick) * 255.0F);
        return 0xFF000000 | shade << 16 | shade << 8 | shade;
    }

    /** As in vanilla the tail of a tamed wolf shows how he is doing; angry he holds it straight out. */
    @Override
    public float umrTailLift() {
        if (this.isInSittingPose()) {
            return 0.0F;
        }
        float lift = this.isAngry() ? 46.0F : this.isTame() ? 62.0F * this.getHealth() / this.getMaxHealth() - 22.0F : 0.0F;
        return UmrGait.groundSpeed(this, 0.0F) > 2.6D ? lift * 0.3F : lift;
    }

    @Override
    public float umrHeadRoll(float partialTick) {
        return this.getHeadRollAngle(partialTick) * 57.3F;
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return this.isInSittingPose() ? "sit" : !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 2.6D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 1.210D : "run".equals(clip) ? 4.890D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return 0.8F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "tame" -> this.setTame(true);
            case "sit_down" -> this.setInSittingPose(true);
            case "angry" -> this.setRemainingPersistentAngerTime(2000);
            case "coat_warm" -> this.setCoat(FarmAnimals.WARM);
            case "coat_cold" -> this.setCoat(FarmAnimals.COLD);
            case "coat_black" -> this.setCoat(BLACK);
            case "coat_temperate" -> this.setCoat(FarmAnimals.TEMPERATE);
            case "armor_iron" -> this.setArmor(new ItemStack(Items.IRON_HORSE_ARMOR));
            case "armor_gold" -> this.setArmor(new ItemStack(Items.GOLDEN_HORSE_ARMOR));
            case "armor_diamond" -> this.setArmor(new ItemStack(Items.DIAMOND_HORSE_ARMOR));
            case "armor_leather" -> this.setArmor(new ItemStack(Items.LEATHER_HORSE_ARMOR));
            default -> {
                return false;
            }
        }
        return true;
    }

    /** Pup. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    /** Badly hurt he runs to his owner and stays there. */
    static final class RetreatGoal extends Goal {
        private final LivingWolfEntity wolf;
        private int repath;

        RetreatGoal(LivingWolfEntity wolf) {
            this.wolf = wolf;
            this.setFlags(EnumSet.of(Flag.MOVE));
        }

        @Override
        public boolean canUse() {
            LivingEntity owner = this.wolf.getOwner();
            return this.wolf.weary && !this.wolf.isOrderedToSit() && !this.wolf.isLeashed() && owner != null && !owner.isSpectator()
                    && owner.distanceToSqr(this.wolf) > 6.0D;
        }

        @Override
        public void start() {
            this.repath = 0;
        }

        @Override
        public void tick() {
            LivingEntity owner = this.wolf.getOwner();
            if (owner != null && --this.repath <= 0) {
                this.repath = 10;
                if (owner.distanceToSqr(this.wolf) > 576.0D) {
                    this.wolf.returnToOwner();
                } else {
                    this.wolf.getNavigation().moveTo(owner, 1.4D);
                }
            }
        }

        @Override
        public void stop() {
            this.wolf.getNavigation().stop();
        }
    }

    /** Runs to arrows of his owner that stick in the ground and brings them in. */
    static final class FetchArrowGoal extends Goal {
        private final LivingWolfEntity wolf;
        @Nullable
        private AbstractArrow arrow;
        private int search;
        private int patience;

        FetchArrowGoal(LivingWolfEntity wolf) {
            this.wolf = wolf;
            this.setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        private boolean wanted(AbstractArrow candidate, Player owner) {
            return candidate.isAlive() && candidate.pickup == AbstractArrow.Pickup.ALLOWED && candidate.getOwner() == owner && candidate.tickCount > 20
                    && candidate.getX() == candidate.xo && candidate.getY() == candidate.yo && candidate.getZ() == candidate.zo;
        }

        @Override
        public boolean canUse() {
            if (--this.search > 0) {
                return false;
            }
            this.search = 20 + this.wolf.random.nextInt(10);
            if (!this.wolf.isTame() || this.wolf.isBaby() || this.wolf.isOrderedToSit() || this.wolf.isLeashed() || this.wolf.getTarget() != null
                    || !(this.wolf.getOwner() instanceof Player owner) || owner.distanceToSqr(this.wolf) > FETCH_RANGE * FETCH_RANGE) {
                return false;
            }
            this.arrow = null;
            double closest = Double.MAX_VALUE;
            for (AbstractArrow candidate : this.wolf.level().getEntitiesOfClass(AbstractArrow.class, this.wolf.getBoundingBox().inflate(FETCH_RANGE, 8.0D, FETCH_RANGE), a -> this.wanted(a, owner))) {
                double distance = candidate.distanceToSqr(this.wolf);
                if (distance < closest) {
                    closest = distance;
                    this.arrow = candidate;
                }
            }
            if (this.arrow == null) {
                return false;
            }
            Path path = this.wolf.getNavigation().createPath(this.arrow.blockPosition(), 1);
            if (path == null || !path.canReach()) {
                this.search = 100;
                return false;
            }
            return this.wolf.getNavigation().moveTo(path, 1.25D);
        }

        @Override
        public boolean canContinueToUse() {
            return this.arrow != null && this.arrow.isAlive() && this.patience > 0 && this.wolf.getTarget() == null && !this.wolf.isOrderedToSit()
                    && this.wolf.getOwner() instanceof Player;
        }

        @Override
        public void start() {
            this.patience = 200;
        }

        @Override
        public void tick() {
            this.patience--;
            if (this.arrow == null || !(this.wolf.getOwner() instanceof Player owner)) {
                return;
            }
            this.wolf.getLookControl().setLookAt(this.arrow);
            if (this.arrow.distanceToSqr(this.wolf) < 4.0D) {
                this.arrow.shakeTime = 0;
                this.arrow.playerTouch(owner);
                if (this.arrow.isAlive()) { // no room in his bags
                    this.search = 200;
                } else {
                    this.search = 0;
                    this.wolf.playSound(ModSounds.PACK_WOLF_FETCH.get(), 0.5F, 1.1F);
                    CoreAdvancements.grant(owner, CoreAdvancements.PACK_WOLF_FETCH);
                }
                this.arrow = null;
            } else if (this.wolf.getNavigation().isDone()) {
                this.wolf.getNavigation().moveTo(this.arrow, 1.25D);
            }
        }

        @Override
        public void stop() {
            this.arrow = null;
            this.wolf.getNavigation().stop();
        }
    }
}
