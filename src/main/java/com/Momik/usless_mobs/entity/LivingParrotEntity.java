package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.ParrotCompanion;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.Set;
import javax.annotation.Nullable;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.BreedGoal;
import net.minecraft.world.entity.ai.goal.TemptGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Lookout Parrot, the UMR rework of the parrot. Seeds heal him and melon breeds him; on the shoulder he stays through
 * jumps, falls, water and blows until his owner drops crouching, warns of whatever comes from behind and pecks attackers
 * ({@link ParrotCompanion}).
 */
public class LivingParrotEntity extends Parrot implements UmrBlockbenchMob {
    public static final float SEED_HEAL = 3.0F;
    private static final Set<Item> SEEDS = Set.of(Items.WHEAT_SEEDS, Items.MELON_SEEDS, Items.PUMPKIN_SEEDS, Items.BEETROOT_SEEDS,
            Items.TORCHFLOWER_SEEDS, Items.PITCHER_POD);
    private static final BabyShape BABY = new BabyShape(1.35F, 1.0F, 0.9F, 0.9F, 3.0F, 0.0F);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    /** Client only: a stand-in drawn on a player's shoulder. */
    private boolean perched;

    public LivingParrotEntity(EntityType<? extends Parrot> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Parrot.createAttributes().add(Attributes.MAX_HEALTH, 14.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(1, new BreedGoal(this, 1.0D));
        this.goalSelector.addGoal(2, new TemptGoal(this, 1.0D, Ingredient.of(Items.MELON_SLICE), false));
    }

    // ------------------------------------------------------------------ care, young

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (this.isTame() && SEEDS.contains(stack.getItem()) && this.getHealth() < this.getMaxHealth()) {
            if (!this.level().isClientSide) {
                this.heal(SEED_HEAL);
                this.eat(player, hand, stack);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        if (this.isTame() && this.isFood(stack) && (this.isBaby() || this.getAge() == 0 && this.canFallInLove())) {
            if (!this.level().isClientSide) {
                if (this.isBaby()) {
                    this.ageUp(getSpeedUpSecondsWhenFeeding(-this.getAge()), true);
                } else {
                    this.setInLove(player);
                }
                this.eat(player, hand, stack);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    private void eat(Player player, InteractionHand hand, ItemStack stack) {
        this.usePlayerItem(player, hand, stack);
        this.playSound(ModSounds.LOOKOUT_PARROT_EAT.get(), 0.8F, 0.9F + this.random.nextFloat() * 0.2F);
    }

    @Override
    public boolean isFood(ItemStack stack) {
        return stack.is(Items.MELON_SLICE);
    }

    /** Vanilla parrots are never young. */
    @Override
    public boolean isBaby() {
        return this.getAge() < 0;
    }

    @Override
    public boolean canMate(Animal partner) {
        return partner != this && partner instanceof LivingParrotEntity other && this.isTame() && other.isTame() && !this.isInSittingPose()
                && !other.isInSittingPose() && this.isInLove() && other.isInLove();
    }

    @Nullable
    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingParrotEntity chick = FarmAnimals.young(ModEntities.LIVING_PARROT, level);
        if (chick != null) {
            chick.setVariant(partner instanceof Parrot other && this.random.nextBoolean() ? other.getVariant() : this.getVariant());
            if (this.getOwnerUUID() != null) {
                chick.setOwnerUUID(this.getOwnerUUID());
                chick.setTame(true);
            }
        }
        return chick;
    }

    /** Chicks are not yet steady enough for a shoulder. */
    @Override
    public boolean canSitOnShoulder() {
        return !this.isBaby() && super.canSitOnShoulder();
    }

    // ------------------------------------------------------------------ lookout

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.tickCount % ParrotCompanion.WATCH_INTERVAL == 0 && this.isTame() && !this.isBaby() && this.getOwner() instanceof ServerPlayer owner
                && owner.level() == this.level() && owner.distanceToSqr(this) < ParrotCompanion.PARROT_RANGE * ParrotCompanion.PARROT_RANGE
                && ParrotCompanion.warn(owner)) {
            this.triggerAnim(ACTION, "alarm");
        }
    }

    // ------------------------------------------------------------------ GeckoLib

    public void setPerched(boolean perched) {
        this.perched = perched;
    }

    @Override
    public String umrAssetId() {
        return "living_parrot";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"alarm"};
    }

    @Override
    public String umrTextureVariant() {
        return switch (this.getVariant()) {
            case RED_BLUE -> "";
            case BLUE -> "_blue";
            case GREEN -> "_green";
            case YELLOW_BLUE -> "_yellow";
            case GRAY -> "_grey";
        };
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return this.perched ? "idle" : this.isPartyParrot() ? "dance" : this.isInSittingPose() ? "sit" : this.isFlying() ? "fly" : moving ? "walk" : "idle";
    }

    @Override
    public double umrLocomotionSpeed(String clip, float limbSwingAmount) {
        return "walk".equals(clip) ? UmrBlockbenchMob.super.umrLocomotionSpeed(clip, limbSwingAmount) : 1.0D;
    }

    @Override
    public float umrHeadLook() {
        return this.perched ? 0.0F : 0.8F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "blue" -> this.setVariant(Variant.BLUE);
            case "green" -> this.setVariant(Variant.GREEN);
            case "yellow" -> this.setVariant(Variant.YELLOW_BLUE);
            case "grey" -> this.setVariant(Variant.GRAY);
            case "red" -> this.setVariant(Variant.RED_BLUE);
            case "sit_down" -> this.setInSittingPose(true);
            default -> {
                return false;
            }
        }
        return true;
    }

    /** Chick. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
