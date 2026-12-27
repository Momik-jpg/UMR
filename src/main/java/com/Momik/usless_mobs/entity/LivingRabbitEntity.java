package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.EnumSet;
import java.util.List;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.AvoidEntityGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.MoveToBlockGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Rabbit;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Watchful Rabbit, the UMR rework of the vanilla rabbit. It no longer dies from its own hops. A third of the carrots or
 * dandelions fed to it make a friend for life: it follows, leaves the carrot beds alone, drums an alarm when monsters
 * are near (they glow for a few seconds) and now and then digs something up.
 */
public class LivingRabbitEntity extends Rabbit implements UmrBlockbenchMob {
    public static final ResourceLocation DIG_LOOT = ResourceLocation.tryBuild(Usless_mobs.MODID, "gameplay/rabbit_dig");
    /** Blocks of a fall that cost nothing on top of the usual three. */
    public static final float SOFT_LANDING = 4.0F;
    public static final double HEARING = 16.0D;
    public static final int THUMP_COOLDOWN = 300;
    public static final int GLOW_TICKS = 120;
    public static final int DIG_TICKS = 32;
    private static final BabyShape BABY = new BabyShape(1.4F, 1.0F, 0.65F, 1.0F, 0.0F, 0.0F);
    private static final double OWNER_RANGE = 20.0D;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    @Nullable
    private UUID friend;
    private boolean staying;
    private int thumpRest;
    private int digRest = 2400;
    private int digging;

    public LivingRabbitEntity(EntityType<? extends Rabbit> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Rabbit.createAttributes().add(Attributes.MAX_HEALTH, 8.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(3, new FollowFriendGoal(this));
    }

    // ------------------------------------------------------------------ friendship

    public boolean isFriendly() {
        return this.friend != null;
    }

    public boolean isStaying() {
        return this.staying;
    }

    @Nullable
    public Player friendNearby() {
        if (this.friend == null || !(this.level() instanceof ServerLevel level)) {
            return null;
        }
        Player player = level.getPlayerByUUID(this.friend);
        return player != null && player.isAlive() && !player.isSpectator() && player.distanceToSqr(this) < OWNER_RANGE * OWNER_RANGE ? player : null;
    }

    public void befriend(Player player) {
        this.friend = player.getUUID();
        this.staying = false;
        this.setPersistenceRequired();
        this.calmDown();
        this.level().broadcastEntityEvent(this, (byte) 18); // hearts
        CoreAdvancements.grant(player, CoreAdvancements.FARM_RABBIT_FRIEND);
    }

    /** Friends neither run from people and dogs nor raid the vegetable garden. */
    private void calmDown() {
        this.goalSelector.removeAllGoals(goal -> goal instanceof AvoidEntityGoal<?> || goal instanceof MoveToBlockGoal);
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (this.isFriendly() && stack.isEmpty() && hand == InteractionHand.MAIN_HAND && player.getUUID().equals(this.friend)) {
            if (!this.level().isClientSide) {
                this.staying = !this.staying;
                this.getNavigation().stop();
                player.displayClientMessage(Component.translatable(this.staying
                        ? "message.usless_mobs.living_rabbit.stay" : "message.usless_mobs.living_rabbit.follow"), true);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        boolean food = this.isFood(stack) && this.getVariant() != Variant.EVIL;
        InteractionResult result = super.mobInteract(player, hand);
        if (food && result.consumesAction() && !this.level().isClientSide && !this.isFriendly() && this.random.nextInt(3) == 0) {
            this.befriend(player);
        }
        return result;
    }

    // ------------------------------------------------------------------ alarm and digging

    @Override
    protected int calculateFallDamage(float distance, float multiplier) {
        return super.calculateFallDamage(Math.max(0.0F, distance - SOFT_LANDING), multiplier);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!(this.level() instanceof ServerLevel level) || !this.isAlive()) {
            return;
        }
        if (this.thumpRest > 0) {
            this.thumpRest--;
        }
        if (this.digging > 0) {
            this.tickDigging(level);
            return;
        }
        if (this.tickCount % 20 != 0 || !this.isFriendly() || this.isBaby()) {
            return;
        }
        Player player = this.friendNearby();
        if (player == null) {
            return;
        }
        if (this.thumpRest == 0 && this.thump(level) > 0) {
            this.thumpRest = THUMP_COOLDOWN;
            return;
        }
        this.digRest -= 20;
        if (this.digRest <= 0 && this.onGround() && level.getBlockState(this.getOnPos()).is(BlockTags.DIRT)) {
            this.digRest = 4800 + this.random.nextInt(4800);
            this.digging = DIG_TICKS;
            this.triggerAnim(UmrBlockbenchMob.ACTION, "dig");
        }
    }

    /** Server: drums with a hind foot if monsters are about; they glow for a moment, walls or not. Returns how many. */
    public int thump(ServerLevel level) {
        List<Monster> monsters = level.getEntitiesOfClass(Monster.class, this.getBoundingBox().inflate(HEARING, 6.0D, HEARING), Monster::isAlive);
        if (monsters.isEmpty()) {
            return 0;
        }
        this.getNavigation().stop();
        this.triggerAnim(UmrBlockbenchMob.ACTION, "thump");
        this.playSound(ModSounds.LIVING_RABBIT_THUMP.get(), 1.0F, 0.95F + this.random.nextFloat() * 0.1F);
        for (Monster monster : monsters) {
            monster.addEffect(new MobEffectInstance(MobEffects.GLOWING, GLOW_TICKS, 0, false, false), this);
        }
        return monsters.size();
    }

    private void tickDigging(ServerLevel level) {
        this.getNavigation().stop();
        this.digging--;
        if (this.digging % 6 == 0) {
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, level.getBlockState(this.getOnPos())),
                    this.getX(), this.getY() + 0.1D, this.getZ(), 5, 0.15D, 0.02D, 0.15D, 0.05D);
            this.playSound(ModSounds.FARM_DIG.get(), 0.35F, 1.2F + this.random.nextFloat() * 0.3F);
        }
        if (this.digging == 4) {
            this.dropDugItem(level);
        }
    }

    public void dropDugItem(ServerLevel level) {
        LootTable table = level.getServer().getLootData().getLootTable(DIG_LOOT);
        LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, this.position())
                .withParameter(LootContextParams.THIS_ENTITY, this).create(LootContextParamSets.GIFT);
        table.getRandomItems(params).forEach(stack -> this.spawnAtLocation(stack, 0.1F));
    }

    // ------------------------------------------------------------------ young, saving

    @Nullable
    @Override
    public Rabbit getBreedOffspring(ServerLevel level, AgeableMob partner) {
        Rabbit vanilla = super.getBreedOffspring(level, partner);
        LivingRabbitEntity kit = FarmAnimals.young(ModEntities.LIVING_RABBIT, level);
        if (kit != null && vanilla != null) {
            kit.setVariant(vanilla.getVariant());
        }
        return kit;
    }

    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        ServerPlayer breeder = FarmAnimals.breeder(this, partner);
        super.spawnChildFromBreeding(level, partner);
        FarmAnimals.countForTwoByTwo(breeder, "minecraft:rabbit");
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (this.friend != null) {
            tag.putUUID("UmrFriend", this.friend);
        }
        tag.putBoolean("UmrStay", this.staying);
        tag.putInt("UmrDigRest", this.digRest);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.friend = tag.hasUUID("UmrFriend") ? tag.getUUID("UmrFriend") : null;
        this.staying = tag.getBoolean("UmrStay");
        this.digRest = tag.contains("UmrDigRest") ? tag.getInt("UmrDigRest") : 2400;
        if (this.isFriendly()) {
            this.calmDown();
        }
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "living_rabbit";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"thump", "dig"};
    }

    @Override
    public String umrTextureVariant() {
        if ("Toast".equals(net.minecraft.ChatFormatting.stripFormatting(this.getName().getString()))) {
            return "_toast";
        }
        return switch (this.getVariant()) {
            case WHITE -> "_white";
            case BLACK -> "_black";
            case WHITE_SPLOTCHED -> "_white_splotched";
            case GOLD -> "_gold";
            case SALT -> "_salt";
            case EVIL -> "_caerbannog";
            default -> "";
        };
    }

    /** One hop clip per hop: vanilla tells the client when a jump starts, and a jump lasts exactly the clip. */
    @Override
    public String umrLocomotionClip(boolean moving) {
        return this.getJumpCompletion(0.0F) > 0.0F ? "walk" : "idle";
    }

    @Override
    public double umrLocomotionSpeed(String clip, float limbSwingAmount) {
        return 1.0D;
    }

    @Override
    public float umrHeadLook() {
        return this.digging > 0 ? 0.0F : 0.7F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        if (!action.startsWith("coat_")) {
            return false;
        }
        for (Variant variant : Variant.values()) {
            if (action.equals("coat_" + variant.getSerializedName())) {
                this.setVariant(variant);
                return true;
            }
        }
        return false;
    }

    /** Kit: the ears still have to grow. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    /** Hops after its friend, unless told to stay. */
    static final class FollowFriendGoal extends Goal {
        private final LivingRabbitEntity rabbit;
        @Nullable
        private Player player;
        private int repath;

        FollowFriendGoal(LivingRabbitEntity rabbit) {
            this.rabbit = rabbit;
            this.setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            if (this.rabbit.staying || this.rabbit.isLeashed() || this.rabbit.digging > 0) {
                return false;
            }
            this.player = this.rabbit.friendNearby();
            return this.player != null && this.player.distanceToSqr(this.rabbit) > 36.0D;
        }

        @Override
        public boolean canContinueToUse() {
            return this.player != null && this.player.isAlive() && !this.rabbit.staying && this.player.distanceToSqr(this.rabbit) > 9.0D
                    && this.player.distanceToSqr(this.rabbit) < 32.0D * 32.0D;
        }

        @Override
        public void start() {
            this.repath = 0;
        }

        @Override
        public void tick() {
            if (this.player == null) {
                return;
            }
            this.rabbit.getLookControl().setLookAt(this.player, 10.0F, this.rabbit.getMaxHeadXRot());
            if (--this.repath <= 0) {
                this.repath = 10;
                this.rabbit.getNavigation().moveTo(this.player, 1.6D);
            }
        }

        @Override
        public void stop() {
            this.player = null;
            this.rabbit.getNavigation().stop();
        }
    }
}
