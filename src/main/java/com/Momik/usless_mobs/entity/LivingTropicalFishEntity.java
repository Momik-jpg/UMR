package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.tags.StructureTags;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.AvoidEntityGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.animal.AbstractSchoolingFish;
import net.minecraft.world.entity.animal.TropicalFish;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.DyeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Riff-Fisch: the tropical fish with a use, in all 3072 vanilla looks (shape, pattern, base and pattern colour).
 * <ul>
 *   <li><b>Riff-Lotse:</b> fed seagrass in the water, it swims ahead of the player to the nearest buried treasure
 *   (like a treasure map: every guide finds a treasure no map or fish has found before), waits when the player falls
 *   behind and circles over the spot with a column of bubbles. Its school follows it.</li>
 *   <li><b>Putzerfisch:</b> reef fish are curious instead of shy. They swim to a swimming player who carries
 *   Poison, Hunger or Mining Fatigue and nibble; a school of {@link #CLEANER_SCHOOL} cleans off Poison and Hunger and
 *   weakens the elder guardian's Mining Fatigue to level I (event/TropicalFishHandler).</li>
 *   <li><b>Bunte Schuppen:</b> killed by a player it often leaves a dye of its base colour.</li>
 * </ul>
 * Own Blockbench models (one per vanilla shape), vanilla voice and vanilla loot.
 */
public class LivingTropicalFishEntity extends TropicalFish implements UmrBlockbenchMob {
    // ---- own sounds (tools/sounds/generate_umr_sounds.py) instead of the vanilla ones
    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_TROPICAL_FISH_HURT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_TROPICAL_FISH_DEATH.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getFlopSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_TROPICAL_FISH_FLOP.get();
    }

    public static final int CLEANER_SCHOOL = 3;
    public static final double CLEANER_RANGE = 4.0D;
    public static final float DYE_CHANCE = 0.33F;
    /** Treasure search radius in chunks (treasure maps use 50). */
    public static final int GUIDE_RADIUS = 50;
    public static final int GUIDE_TIME = 20 * 60 * 3;
    public static final int GUIDE_COOLDOWN = 20 * 60;
    public static final double ARRIVED = 4.0D;
    public static final double WAIT_DISTANCE = 14.0D;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    @Nullable
    private BlockPos guideTarget;
    @Nullable
    private UUID guidePlayer;
    /** The player object itself while loaded (also covers players the level does not list, e.g. fake players). */
    @Nullable
    private Player guideHandle;
    private int guideTicks;
    private int guideCooldown;
    private int arrivedTicks;

    public LivingTropicalFishEntity(EntityType<? extends TropicalFish> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return TropicalFish.createAttributes().add(Attributes.MAX_HEALTH, 4.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        // reef fish are curious: no fleeing from players (the panic goal still runs when one hurts them)
        this.goalSelector.removeAllGoals(goal -> goal instanceof AvoidEntityGoal<?>);
        this.goalSelector.addGoal(0, new GuideGoal(this));
        this.goalSelector.addGoal(3, new CleanerGoal(this));
    }

    // ------------------------------------------------------------------ Riff-Lotse

    public boolean isGuiding() {
        return this.guideTarget != null;
    }

    @Nullable
    public BlockPos guideTarget() {
        return this.guideTarget;
    }

    public int guideCooldown() {
        return this.guideCooldown;
    }

    /** Starts guiding {@code player} to {@code target}; the fish leaves its school and leads it instead. */
    public void startGuiding(Player player, BlockPos target) {
        this.guideTarget = target.immutable();
        this.guidePlayer = player.getUUID();
        this.guideHandle = player;
        this.guideTicks = GUIDE_TIME;
        this.arrivedTicks = 0;
        if (this.isFollower()) {
            this.stopFollowing();
        }
        this.triggerAnim(ACTION, "guide");
    }

    private void stopGuiding() {
        this.guideTarget = null;
        this.guidePlayer = null;
        this.guideHandle = null;
        this.guideTicks = 0;
        this.arrivedTicks = 0;
        this.guideCooldown = GUIDE_COOLDOWN;
        this.getNavigation().stop();
    }

    @Override
    public AbstractSchoolingFish startFollowing(AbstractSchoolingFish leader) {
        // a guide leads, it does not join another school on the way
        return this.isGuiding() ? leader : super.startFollowing(leader);
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (!stack.is(Items.SEAGRASS)) {
            return super.mobInteract(player, hand);
        }
        if (!this.isInWater() || this.isGuiding() || this.guideCooldown > 0) {
            return InteractionResult.PASS;
        }
        if (!(this.level() instanceof ServerLevel server)) {
            return InteractionResult.SUCCESS;
        }
        BlockPos treasure = server.findNearestMapStructure(StructureTags.ON_TREASURE_MAPS, this.blockPosition(), GUIDE_RADIUS, true);
        if (treasure == null) {
            player.displayClientMessage(Component.translatable("message.usless_mobs.reef_guide.nothing"), true);
            this.triggerAnim(ACTION, "hurt");  // a shake of the head
            return InteractionResult.CONSUME;
        }
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        startGuiding(player, treasure);
        server.sendParticles(ParticleTypes.HAPPY_VILLAGER, this.getX(), this.getY() + 0.3D, this.getZ(), 5, 0.3D, 0.2D, 0.3D, 0.0D);
        this.playSound(SoundEvents.DOLPHIN_PLAY, 0.6F, 1.6F);
        return InteractionResult.CONSUME;
    }

    @Nullable
    private Player guidedPlayer() {
        if (this.guidePlayer == null) {
            return null;
        }
        if (this.guideHandle != null && !this.guideHandle.isRemoved()) {
            return this.guideHandle;
        }
        this.guideHandle = this.level().getPlayerByUUID(this.guidePlayer);
        return this.guideHandle;
    }

    private double horizontalDistanceTo(BlockPos pos) {
        double dx = pos.getX() + 0.5D - this.getX();
        double dz = pos.getZ() + 0.5D - this.getZ();
        return Math.sqrt(dx * dx + dz * dz);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide) {
            return;
        }
        if (this.guideCooldown > 0) {
            this.guideCooldown--;
        }
        if (this.isGuiding() && this.level() instanceof ServerLevel server) {
            Player player = guidedPlayer();
            if (--this.guideTicks <= 0 || player == null || !player.isAlive() || player.distanceToSqr(this) > 64.0D * 64.0D) {
                stopGuiding();
                return;
            }
            if (this.tickCount % 4 == 0) {  // the trail the player follows
                server.sendParticles(ParticleTypes.BUBBLE, this.getX(), this.getY() + 0.2D, this.getZ(), 2, 0.1D, 0.1D, 0.1D, 0.0D);
            }
            if (this.tickCount % 20 == 0) {
                server.sendParticles(ParticleTypes.DOLPHIN, this.getX(), this.getY() + 0.3D, this.getZ(), 6, 0.2D, 0.2D, 0.2D, 0.0D);
            }
        }
    }

    /** Called by the guide goal once the fish is over the treasure. */
    void arrive(Player player) {
        if (!(this.level() instanceof ServerLevel server) || this.guideTarget == null) {
            return;
        }
        if (this.arrivedTicks == 0) {
            CoreAdvancements.grant(player, CoreAdvancements.REEF_GUIDE);
            this.playSound(SoundEvents.PLAYER_LEVELUP, 0.4F, 1.8F);
            this.triggerAnim(ACTION, "guide");
        }
        this.arrivedTicks++;
        if (this.arrivedTicks % 10 == 0) {
            // a column of bubbles from the fish down to the floor marks the spot
            double x = this.guideTarget.getX() + 0.5D;
            double z = this.guideTarget.getZ() + 0.5D;
            for (double y = this.getY(); y > this.getY() - 12.0D; y -= 0.5D) {
                BlockPos at = BlockPos.containing(x, y, z);
                if (!this.level().getFluidState(at).is(FluidTags.WATER) && !this.level().getBlockState(at).isAir()) {
                    server.sendParticles(ParticleTypes.HAPPY_VILLAGER, x, y + 1.0D, z, 4, 0.3D, 0.1D, 0.3D, 0.0D);
                    break;
                }
                server.sendParticles(ParticleTypes.BUBBLE_COLUMN_UP, x, y, z, 1, 0.15D, 0.0D, 0.15D, 0.0D);
            }
        }
        if (this.arrivedTicks > 20 * 20) {
            stopGuiding();
        }
    }

    // ------------------------------------------------------------------ Putzerfisch

    /** Whether this player carries something the cleaners take care of. */
    public static boolean needsCleaning(Player player) {
        return player.hasEffect(net.minecraft.world.effect.MobEffects.POISON)
                || player.hasEffect(net.minecraft.world.effect.MobEffects.HUNGER)
                || (player.hasEffect(net.minecraft.world.effect.MobEffects.DIG_SLOWDOWN)
                && player.getEffect(net.minecraft.world.effect.MobEffects.DIG_SLOWDOWN).getAmplifier() > 0);
    }

    /** Nibble animation (the handler calls it when the school cleans). */
    public void nibble() {
        this.triggerAnim(ACTION, "nibble");
    }

    // ------------------------------------------------------------------ loot, bucket, save

    @Override
    protected ResourceLocation getDefaultLootTable() {
        return EntityType.TROPICAL_FISH.getDefaultLootTable();
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        int safeLooting = Math.max(0, looting);
        if (recentlyHit && this.random.nextFloat() < DYE_CHANCE + 0.1F * safeLooting) {
            this.spawnAtLocation(new ItemStack(DyeItem.byColor(this.getBaseColor())));
        }
    }

    @Override
    public ItemStack getBucketItemStack() {
        return new ItemStack(ModItems.LIVING_TROPICAL_FISH_BUCKET.get());
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrGuideCooldown", this.guideCooldown);
        if (this.guideTarget != null && this.guidePlayer != null) {
            tag.put("UmrGuideTarget", NbtUtils.writeBlockPos(this.guideTarget));
            tag.putUUID("UmrGuidePlayer", this.guidePlayer);
            tag.putInt("UmrGuideTicks", this.guideTicks);
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.guideCooldown = tag.getInt("UmrGuideCooldown");
        if (tag.contains("UmrGuideTarget") && tag.hasUUID("UmrGuidePlayer")) {
            this.guideTarget = NbtUtils.readBlockPos(tag.getCompound("UmrGuideTarget"));
            this.guidePlayer = tag.getUUID("UmrGuidePlayer");
            this.guideTicks = tag.getInt("UmrGuideTicks");
        }
    }

    // ------------------------------------------------------------------ model

    /** The vanilla shape decides the model: shape B (flopper ... clayfish) is the tall one. */
    public static String assetFor(Pattern pattern) {
        return pattern.base() == Base.LARGE ? "living_tropical_fish_large" : "living_tropical_fish";
    }

    /** Clip names (animation.living_tropical_fish.*) are the same for both shapes, so a fish can change its look. */
    @Override
    public String umrAssetId() {
        return "living_tropical_fish";
    }

    /**
     * The 22 named vanilla looks ({@link TropicalFish#COMMON_VARIANTS}, same order) each have their own species
     * model with its true colours (tools/blockbench/mobs/reef_<species>.py); they make up most natural spawns.
     */
    public static final List<String> SPECIES = List.of(
            "anemone", "black_tang", "blue_tang", "butterflyfish", "cichlid", "clownfish", "cotton_candy_betta",
            "dottyback", "emperor_red_snapper", "goatfish", "moorish_idol", "ornate_butterflyfish", "parrotfish",
            "queen_angelfish", "red_cichlid", "red_lipped_blenny", "red_snapper", "threadfin", "tomato_clownfish",
            "triggerfish", "yellowtail_parrotfish", "yellow_tang");
    private static final Map<Integer, String> SPECIES_BY_LOOK = new HashMap<>();

    static {
        for (int i = 0; i < COMMON_VARIANTS.size() && i < SPECIES.size(); i++) {
            SPECIES_BY_LOOK.put(COMMON_VARIANTS.get(i).getPackedId(), SPECIES.get(i));
        }
    }

    /** The species of a named vanilla look (e.g. "clownfish"), or null for every other pattern / colour mix. */
    @Nullable
    public static String speciesFor(Variant look) {
        return SPECIES_BY_LOOK.get(look.getPackedId());
    }

    @Nullable
    public String umrSpecies() {
        return speciesFor(new Variant(this.getVariant(), this.getBaseColor(), this.getPatternColor()));
    }

    /** Model, animation file and textures: the species model for a named look, else the tinted model of its shape. */
    public String umrShapeAsset() {
        String species = this.umrSpecies();
        return species != null ? "reef_" + species : assetFor(this.getVariant());
    }

    /** QA: {@code look-<pattern>-<base colour>-<pattern colour>}, e.g. {@code look-stripey-orange-white}, changes the look. */
    @Override
    public boolean umrQaAction(String action) {
        String[] parts = action.split("-");
        if (parts.length != 4 || !"look".equals(parts[0])) {
            return false;
        }
        Pattern pattern = Pattern.valueOf(parts[1].toUpperCase(java.util.Locale.ROOT));
        setLook(new Variant(pattern, net.minecraft.world.item.DyeColor.byName(parts[2], net.minecraft.world.item.DyeColor.WHITE),
                net.minecraft.world.item.DyeColor.byName(parts[3], net.minecraft.world.item.DyeColor.WHITE)));
        return true;
    }

    /** Sets shape, pattern and both colours (vanilla keeps the packed setter private; its save tag is public). */
    public void setLook(Variant look) {
        CompoundTag tag = new CompoundTag();
        this.addAdditionalSaveData(tag);
        tag.putInt("Variant", look.getPackedId());
        this.readAdditionalSaveData(tag);
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"guide", "nibble"};
    }

    @Override
    public boolean umrIsMoving(boolean geckoMoving) {
        double dx = this.getX() - this.xo;
        double dz = this.getZ() - this.zo;
        double dy = this.getY() - this.yo;
        return dx * dx + dy * dy + dz * dz > 2.5E-4D;
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (!this.isInWater()) {
            return "flop";
        }
        return moving ? "walk" : "idle";
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    // ------------------------------------------------------------------ goals

    /** Leads the player to the treasure in steps through the water; waits when the player falls behind. */
    static final class GuideGoal extends Goal {
        private final LivingTropicalFishEntity fish;
        private int recheck;

        GuideGoal(LivingTropicalFishEntity fish) {
            this.fish = fish;
            this.setFlags(EnumSet.of(Goal.Flag.MOVE, Goal.Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            return this.fish.isGuiding() && this.fish.isInWater();
        }

        @Override
        public void start() {
            this.recheck = 0;
        }

        @Override
        public void stop() {
            this.fish.getNavigation().stop();
        }

        @Override
        public void tick() {
            Player player = this.fish.guidedPlayer();
            BlockPos target = this.fish.guideTarget();
            if (player == null || target == null) {
                return;
            }
            if (--this.recheck > 0) {
                return;
            }
            this.recheck = 10;
            double left = this.fish.horizontalDistanceTo(target);
            if (left < ARRIVED) {
                this.fish.arrive(player);
                circle(target.getX() + 0.5D, this.fish.getY(), target.getZ() + 0.5D, 1.2D);
                return;
            }
            if (player.distanceTo(this.fish) > WAIT_DISTANCE) {
                // wait for the player: swim back a little towards them and turn around
                Vec3 back = player.position().subtract(this.fish.position()).normalize().scale(2.0D).add(this.fish.position());
                BlockPos water = findWater(back.x, this.fish.getY(), back.z);
                if (water != null) {
                    this.fish.getNavigation().moveTo(water.getX() + 0.5D, water.getY() + 0.5D, water.getZ() + 0.5D, 0.8D);
                }
                this.fish.getLookControl().setLookAt(player, 30.0F, 30.0F);
                if (this.fish.random.nextInt(4) == 0) {
                    this.fish.triggerAnim(ACTION, "guide");
                }
                return;
            }
            Vec3 dir = new Vec3(target.getX() + 0.5D - this.fish.getX(), 0.0D, target.getZ() + 0.5D - this.fish.getZ()).normalize();
            for (double step : new double[] {7.0D, 4.0D, 2.0D}) {
                double reach = Math.min(step, left);
                BlockPos water = findWater(this.fish.getX() + dir.x * reach, this.fish.getY(), this.fish.getZ() + dir.z * reach);
                if (water != null) {
                    this.fish.getNavigation().moveTo(water.getX() + 0.5D, water.getY() + 0.5D, water.getZ() + 0.5D, 1.4D);
                    return;
                }
            }
            // the water ends here (the treasure lies on the beach): show the way from the shore
            if (left < 20.0D) {
                this.fish.arrive(player);
            }
            circle(this.fish.getX() + dir.x, this.fish.getY(), this.fish.getZ() + dir.z, 1.0D);
        }

        private void circle(double x, double y, double z, double radius) {
            double angle = (this.fish.tickCount * 0.15D + this.fish.getId()) % (Math.PI * 2.0D);
            BlockPos water = findWater(x + Math.cos(angle) * radius, y, z + Math.sin(angle) * radius);
            if (water != null) {
                this.fish.getNavigation().moveTo(water.getX() + 0.5D, water.getY() + 0.5D, water.getZ() + 0.5D, 1.0D);
            }
        }

        /** A water block at (x, z) near height y, preferring the fish's own depth. */
        @Nullable
        private BlockPos findWater(double x, double y, double z) {
            BlockPos base = BlockPos.containing(x, y, z);
            for (int dy : new int[] {0, -1, 1, -2, 2, -3, 3, -4, 4}) {
                BlockPos at = base.above(dy);
                if (this.fish.level().getFluidState(at).is(FluidTags.WATER)) {
                    return at;
                }
            }
            return null;
        }
    }

    /** Curious reef fish: swim to a swimming player who carries an effect the school can clean. */
    static final class CleanerGoal extends Goal {
        private final LivingTropicalFishEntity fish;
        @Nullable
        private Player patient;
        private int recheck;

        CleanerGoal(LivingTropicalFishEntity fish) {
            this.fish = fish;
            this.setFlags(EnumSet.of(Goal.Flag.MOVE));
        }

        @Override
        public boolean canUse() {
            if (this.fish.isGuiding() || !this.fish.isInWater() || this.fish.random.nextInt(20) != 0
                    || this.fish.getLastHurtByMob() instanceof Player) {
                return false;
            }
            this.patient = this.fish.level().getNearestPlayer(this.fish.getX(), this.fish.getY(), this.fish.getZ(), 10.0D,
                    p -> p instanceof Player pl && pl.isInWater() && !pl.isSpectator() && needsCleaning(pl));
            return this.patient != null;
        }

        @Override
        public boolean canContinueToUse() {
            return this.patient != null && this.patient.isAlive() && this.patient.isInWater() && needsCleaning(this.patient)
                    && this.patient.distanceToSqr(this.fish) < 12.0D * 12.0D && !this.fish.isGuiding();
        }

        @Override
        public void start() {
            this.recheck = 0;
        }

        @Override
        public void stop() {
            this.patient = null;
            this.fish.getNavigation().stop();
        }

        @Override
        public void tick() {
            if (this.patient == null || --this.recheck > 0) {
                return;
            }
            this.recheck = 10;
            double angle = (this.fish.getId() * 2.1D + this.fish.tickCount * 0.1D) % (Math.PI * 2.0D);
            double x = this.patient.getX() + Math.cos(angle) * 1.2D;
            double z = this.patient.getZ() + Math.sin(angle) * 1.2D;
            double y = this.patient.getY() + 0.4D + 0.5D * Mth.sin((float) angle);
            this.fish.getNavigation().moveTo(x, y, z, 1.2D);
            this.fish.getLookControl().setLookAt(this.patient, 30.0F, 30.0F);
        }
    }

    /** Plays the school's cleaning sound at the patient. */
    public static void cleanSound(Player player) {
        player.level().playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.BUBBLE_COLUMN_BUBBLE_POP, SoundSource.NEUTRAL, 0.8F, 1.4F);
    }
}
