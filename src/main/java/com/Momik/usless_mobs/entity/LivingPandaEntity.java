package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.EnumSet;
import java.util.List;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.AreaEffectCloud;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.TargetGoal;
import net.minecraft.world.entity.animal.Panda;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Living Panda (Core replaces every vanilla panda with it). Fed bamboo by a player it becomes that player's
 * friend, sneezes out a gift a few seconds later and defends the friend against monsters. Its personality (the
 * vanilla gene) decides how else it helps the friend nearby:
 * <ul>
 *   <li>normal: steady gifts;</li>
 *   <li>lazy: cuddle break - Regeneration while the friend crouches next to the resting panda;</li>
 *   <li>worried: lookout - monsters near the friend glow;</li>
 *   <li>playful: treasure hunter - gifts twice as often, emeralds twice as likely;</li>
 *   <li>aggressive: bodyguard - also attacks what the friend attacks, its blows slow and knock back;</li>
 *   <li>weak: healing sneeze - when the friend drops to half health it sneezes a regeneration cloud;</li>
 *   <li>brown: lucky charm - rare gifts and Luck with each gift.</li>
 * </ul>
 * Blockbench cuboid model with one texture per gene (tools/blockbench/mobs/living_panda.py).
 */
public class LivingPandaEntity extends Panda implements UmrBlockbenchMob {
    // ---- own sounds (tools/sounds/generate_umr_sounds.py) instead of the vanilla ones
    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.LIVING_PANDA_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.LIVING_PANDA_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.LIVING_PANDA_DEATH.get();
    }

    @Override
    public void playSound(SoundEvent sound, float volume, float pitch) {
        super.playSound(UmrSoundSwap.swap(sound), volume, pitch);
    }

    public static final String FRIEND_KEY = "UmrPandaFriend";
    private static final BabyShape BABY = new BabyShape(1.3F, 1.0F, 1.1F, 0.84F, 14.0F, 2.5F);
    private static final String NEXT_GIFT_KEY = "UmrPandaNextGift";
    private static final String NEXT_HEAL_KEY = "UmrPandaNextHeal";
    /** Bitmask of befriended genes in the player's persisted data (advancement "seven characters"). */
    public static final String PLAYER_GENES_KEY = "UmrPandaGenes";
    public static final int GIFT_DELAY_TICKS = 60;
    public static final long GIFT_COOLDOWN_TICKS = 20L * 60L * 5L;
    public static final long PLAYFUL_GIFT_COOLDOWN_TICKS = 20L * 60L * 2L + 20L * 30L;
    public static final long HEAL_COOLDOWN_TICKS = 20L * 90L;
    public static final double FRIEND_RANGE = 16.0D;
    public static final double LOOKOUT_RANGE = 16.0D;
    private static final double WALK_GROUND_SPEED = 0.86D; // blocks/s the walk clip's planted paws sweep at rate 1
    private static final double RUN_GROUND_SPEED = 5.0D;
    private static final double RUN_FROM_SPEED = 2.4D;
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int giftTimer;

    public LivingPandaEntity(EntityType<? extends Panda> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Panda.createAttributes()
                .add(Attributes.MAX_HEALTH, 30.0D)
                .add(Attributes.ATTACK_DAMAGE, 7.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.targetSelector.addGoal(1, new DefendFriendGoal(this));
    }

    /** Vanilla panda loot (bamboo): our entity id has no loot table of its own. */
    @Override
    protected ResourceLocation getDefaultLootTable() {
        return EntityType.PANDA.getDefaultLootTable();
    }

    // ------------------------------------------------------------------ friendship and gifts
    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        boolean bamboo = stack.is(Items.BAMBOO) && !this.isBaby();
        InteractionResult result = super.mobInteract(player, hand);
        if (bamboo && result.consumesAction() && this.level() instanceof ServerLevel level) {
            befriend(player);
            if (this.getPersistentData().getLong(NEXT_GIFT_KEY) <= level.getGameTime()) {
                this.getPersistentData().putLong(NEXT_GIFT_KEY, level.getGameTime() + giftCooldown());
                this.giftTimer = GIFT_DELAY_TICKS;
            }
        }
        return result;
    }

    /** Remembers the friend and records this panda's gene for the "seven characters" advancement. */
    public void befriend(Player player) {
        this.getPersistentData().putUUID(FRIEND_KEY, player.getUUID());
        CompoundTag kept = player.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG);
        int genes = kept.getInt(PLAYER_GENES_KEY) | (1 << this.getVariant().ordinal());
        kept.putInt(PLAYER_GENES_KEY, genes);
        player.getPersistentData().put(Player.PERSISTED_NBT_TAG, kept);
        if (Integer.bitCount(genes) >= Gene.values().length) {
            CoreAdvancements.grant(player, CoreAdvancements.PANDA_ALL_GENES);
        }
    }

    public long giftCooldown() {
        return this.getVariant() == Gene.PLAYFUL ? PLAYFUL_GIFT_COOLDOWN_TICKS : GIFT_COOLDOWN_TICKS;
    }

    public Player friend() {
        if (!this.getPersistentData().hasUUID(FRIEND_KEY) || !(this.level() instanceof ServerLevel level)) {
            return null;
        }
        Player player = level.getPlayerByUUID(this.getPersistentData().getUUID(FRIEND_KEY));
        return player != null && player.isAlive() && !player.isSpectator()
                && player.distanceToSqr(this) <= FRIEND_RANGE * FRIEND_RANGE ? player : null;
    }

    @Override
    public void sneeze(boolean sneezing) {
        if (sneezing && !this.isSneezing() && !this.level().isClientSide) {
            this.triggerAnim(UmrBlockbenchMob.ACTION, "sneeze");
        }
        super.sneeze(sneezing);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide) {
            return;
        }
        if (this.giftTimer > 0 && --this.giftTimer == 0) {
            giveGift();
        }
        if (this.tickCount % 20 == 0 && !this.isBaby()) {
            Player friend = friend();
            if (friend != null) {
                personalityTick(friend);
            }
        }
    }

    private void giveGift() {
        this.sneeze(true);
        this.spawnAtLocation(rollGift());
        Player friend = friend();
        if (friend != null) {
            CoreAdvancements.grant(friend, CoreAdvancements.PANDA_GIFT);
            if (this.getVariant() == Gene.BROWN) {
                friend.addEffect(new MobEffectInstance(MobEffects.LUCK, 20 * 120, 0));
                CoreAdvancements.grant(friend, CoreAdvancements.PANDA_PERSONALITY);
            } else if (this.getVariant() == Gene.PLAYFUL) {
                CoreAdvancements.grant(friend, CoreAdvancements.PANDA_PERSONALITY);
            }
        }
    }

    /**
     * Gifts by personality. Normal: mostly jungle things, rarely an emerald; playful: emeralds twice as often;
     * brown: a rarer table (golden carrots, honey, emeralds).
     */
    public ItemStack rollGift() {
        int roll = this.random.nextInt(100);
        if (this.getVariant() == Gene.BROWN) {
            if (roll < 15) return new ItemStack(Items.EMERALD, 2);
            if (roll < 35) return new ItemStack(Items.GOLDEN_CARROT, 2);
            if (roll < 55) return new ItemStack(Items.HONEY_BOTTLE);
            if (roll < 75) return new ItemStack(Items.COCOA_BEANS, 4);
            return new ItemStack(Items.GLOW_BERRIES, 4);
        }
        int emerald = this.getVariant() == Gene.PLAYFUL ? 14 : 7;
        if (roll < emerald) return new ItemStack(Items.EMERALD);
        if (roll < 35) return new ItemStack(Items.BAMBOO, 4);
        if (roll < 55) return new ItemStack(Items.COCOA_BEANS, 2);
        if (roll < 70) return new ItemStack(Items.GLOW_BERRIES, 2);
        if (roll < 85) return new ItemStack(Items.SLIME_BALL);
        return new ItemStack(Items.MELON_SLICE, 3);
    }

    // ------------------------------------------------------------------ personalities
    /** Once a second while the friend is within {@link #FRIEND_RANGE}. */
    public void personalityTick(Player friend) {
        ServerLevel level = (ServerLevel) this.level();
        switch (this.getVariant()) {
            case LAZY -> {
                boolean resting = this.isSitting() || this.isOnBack() || this.getDeltaMovement().horizontalDistanceSqr() < 1.0E-4D;
                if (resting && friend.isShiftKeyDown() && friend.distanceToSqr(this) <= 9.0D) {
                    friend.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 60, 0, true, true));
                    level.sendParticles(ParticleTypes.HEART, this.getX(), this.getY() + 1.4D, this.getZ(), 1, 0.3D, 0.2D, 0.3D, 0.0D);
                    CoreAdvancements.grant(friend, CoreAdvancements.PANDA_PERSONALITY);
                }
            }
            case WORRIED -> {
                if (this.tickCount % 40 != 0) {
                    return;
                }
                List<LivingEntity> threats = level.getEntitiesOfClass(LivingEntity.class,
                        friend.getBoundingBox().inflate(LOOKOUT_RANGE), e -> e instanceof Enemy && e.isAlive());
                for (LivingEntity threat : threats) {
                    threat.addEffect(new MobEffectInstance(MobEffects.GLOWING, 60, 0, false, false));
                }
                if (!threats.isEmpty()) {
                    CoreAdvancements.grant(friend, CoreAdvancements.PANDA_PERSONALITY);
                }
            }
            case WEAK -> {
                long now = level.getGameTime();
                if (friend.getHealth() <= friend.getMaxHealth() * 0.5F && friend.distanceToSqr(this) <= 64.0D
                        && this.getPersistentData().getLong(NEXT_HEAL_KEY) <= now) {
                    this.getPersistentData().putLong(NEXT_HEAL_KEY, now + HEAL_COOLDOWN_TICKS);
                    healingSneeze(friend);
                }
            }
            default -> {
            }
        }
    }

    /** Weak panda: sneezes a small cloud of Regeneration II between itself and the friend. */
    public void healingSneeze(Player friend) {
        this.sneeze(true);
        Vec3 at = this.position().add(friend.position()).scale(0.5D);
        AreaEffectCloud cloud = new AreaEffectCloud(this.level(), at.x, friend.getY(), at.z);
        cloud.setOwner(this);
        cloud.setRadius(2.5F);
        cloud.setRadiusPerTick(-0.01F);
        cloud.setDuration(120);
        cloud.setWaitTime(0);
        cloud.setFixedColor(0xA8DCEF);
        cloud.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 100, 1));
        this.level().addFreshEntity(cloud);
        friend.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 100, 1));
        this.level().playSound(null, this.blockPosition(), ModSounds.LIVING_PANDA_SNEEZE.get(), SoundSource.NEUTRAL, 1.0F, 1.2F);
        CoreAdvancements.grant(friend, CoreAdvancements.PANDA_PERSONALITY);
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit && this.getVariant() == Gene.AGGRESSIVE && target instanceof LivingEntity living) {
            living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1));
            living.knockback(0.8D, this.getX() - living.getX(), this.getZ() - living.getZ());
            Player friend = friend();
            if (friend != null && living instanceof Enemy) {
                CoreAdvancements.grant(friend, CoreAdvancements.PANDA_PERSONALITY);
            }
        }
        return hit;
    }

    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingPandaEntity baby = ModEntities.LIVING_PANDA.get().create(level);
        if (baby == null || !(partner instanceof Panda other)) {
            return super.getBreedOffspring(level, partner);
        }
        baby.setMainGene(this.random.nextBoolean() ? this.getMainGene() : other.getHiddenGene());
        baby.setHiddenGene(this.random.nextBoolean() ? this.getHiddenGene() : other.getMainGene());
        return baby;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrGiftTimer", this.giftTimer);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.giftTimer = tag.getInt("UmrGiftTimer");
    }

    // ------------------------------------------------------------------ model
    @Override
    public String umrAssetId() {
        return "living_panda";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"sneeze"};
    }

    /** One texture per gene: living_panda_lazy.png etc.; normal uses the base texture. */
    @Override
    public String umrTextureVariant() {
        Gene gene = this.getVariant();
        return gene == Gene.NORMAL ? "" : "_" + gene.getSerializedName();
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (this.isRolling()) {
            return "roll";
        }
        if (this.isOnBack()) {
            return "lie";
        }
        if (this.isSitting()) {
            return "sit";
        }
        if (this.isScared()) {
            return "scared";
        }
        if (!moving) {
            return "idle";
        }
        return UmrGait.groundSpeed(this, 0.0F) > RUN_FROM_SPEED ? "run" : "walk";
    }

    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? WALK_GROUND_SPEED : "run".equals(clip) ? RUN_GROUND_SPEED : 0.0D;
    }

    @Override
    public double[] umrLocomotionRateLimits(String clip) {
        return "walk".equals(clip) ? new double[] {0.6D, 2.8D} : new double[] {0.5D, 1.6D};
    }

    /** What the panda eats (bamboo, cake...) sits in its mouth. */
    @Override
    public HeldItemAnchor umrHeldItemAnchor() {
        return HeldItemAnchor.carried("snout", 0.0F, -1.5F, -2.0F, 0.75F);
    }

    @Override
    public float umrHeadLook() {
        return this.isRolling() || this.isOnBack() ? 0.0F : 0.8F;
    }

    /** Cub. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    // ------------------------------------------------------------------ goals
    /**
     * Targets monsters that hurt the friend; an aggressive panda also joins in on monsters the friend attacks.
     */
    private static final class DefendFriendGoal extends TargetGoal {
        private final LivingPandaEntity panda;
        private LivingEntity attacker;

        DefendFriendGoal(LivingPandaEntity panda) {
            super(panda, false);
            this.panda = panda;
            this.setFlags(EnumSet.of(Flag.TARGET));
        }

        @Override
        public boolean canUse() {
            if (this.panda.isBaby()) {
                return false;
            }
            Player player = this.panda.friend();
            if (player == null || player.distanceToSqr(this.panda) > 12.0D * 12.0D) {
                return false;
            }
            LivingEntity hurtBy = player.getLastHurtByMob();
            this.attacker = hurtBy instanceof Enemy && hurtBy.isAlive()
                    && player.tickCount - player.getLastHurtByMobTimestamp() < 100 ? hurtBy : null;
            if (this.attacker == null && this.panda.getVariant() == Gene.AGGRESSIVE) {
                LivingEntity hit = player.getLastHurtMob();
                this.attacker = hit instanceof Enemy && hit.isAlive()
                        && player.tickCount - player.getLastHurtMobTimestamp() < 100 ? hit : null;
            }
            return this.attacker != null;
        }

        @Override
        public void start() {
            this.panda.setTarget(this.attacker);
            super.start();
        }
    }
}
