package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.advancements.Advancement;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.target.TargetGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.horse.Llama;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.npc.WanderingTrader;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.ShearsItem;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.IForgeShearable;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Caravan Llama, the UMR Core replacement of the vanilla llama: a real pack animal.
 * <ul>
 *   <li>Always the full 15 chest slots; a tamed llama with a chest collects items lying near it into the chest
 *       (a bell toggles it).</li>
 *   <li>A tamed llama wearing a carpet can be ridden and steered; the carpet also gives it armour. Sure-footed:
 *       climbs one block, takes (and passes on to its rider) fall damage only from 11 blocks instead of 7, walks on
 *       powder snow.</li>
 *   <li>While its owner rides a Caravan Llama, the owner's other tamed llamas follow in a caravan without leads.</li>
 *   <li>Its spit stings and slows (LlamaSpitHandler); a tamed llama spits at monsters that hurt its owner or that
 *       the owner attacks.</li>
 *   <li>Shearable: 1-2 wool of its coat colour, the fleece regrows in 5 minutes or at once with wheat or hay.</li>
 * </ul>
 */
public class LivingLlamaEntity extends Llama implements UmrBlockbenchMob, IForgeShearable {
    // ---- own sounds (tools/sounds/generate_umr_sounds.py) instead of the vanilla ones
    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.LIVING_LLAMA_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.LIVING_LLAMA_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.LIVING_LLAMA_DEATH.get();
    }

    public static final int CHEST_COLUMNS = 5;
    public static final int REGROW_TICKS = 6000;
    public static final float SAFE_FALL = 4.0F;
    public static final double RIDDEN_SPEED_FACTOR = 1.2D;
    public static final double COLLECT_RADIUS = 2.5D;
    public static final int COLLECT_MIN_ITEM_AGE = 40;
    public static final double CARAVAN_RANGE = 24.0D;
    public static final int MAX_CARAVAN = 8;
    private static final BabyShape BABY = new BabyShape(1.5F, 0.78F, 0.85F, 1.1F, 13.0F, 0.0F);
    private static final UUID CARPET_ARMOR_ID = UUID.fromString("8f1d8c5e-1c1b-4f0b-9b0e-0d6c3c8b4a11");
    private static final ResourceLocation BRED_ALL_ANIMALS = ResourceLocation.tryBuild("minecraft", "husbandry/bred_all_animals");
    private static final EntityDataAccessor<Boolean> DATA_SHORN = SynchedEntityData.defineId(LivingLlamaEntity.class, EntityDataSerializers.BOOLEAN);

    private static final EntityDataAccessor<Boolean> DATA_TRADER = SynchedEntityData.defineId(LivingLlamaEntity.class, EntityDataSerializers.BOOLEAN);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int regrowTicks;
    private boolean collecting = true;
    /** Ticks until a trader's pack llama leaves with him; 0 = an ordinary llama. */
    private int traderDelay;

    public LivingLlamaEntity(EntityType<? extends Llama> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Llama.createAttributes().add(Attributes.FOLLOW_RANGE, 24.0D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_SHORN, false);
        this.entityData.define(DATA_TRADER, false);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(1, new FollowRiderCaravanGoal(this));
        this.targetSelector.addGoal(1, new DefendOwnerGoal(this));
    }

    // ------------------------------------------------------------------ pack animal

    /** Every caravan llama carries the most a llama can: 15 slots with a chest. */
    @Override
    public int getInventoryColumns() {
        return this.hasChest() ? CHEST_COLUMNS : 0;
    }

    public boolean isCollecting() {
        return this.collecting;
    }

    public void setCollecting(boolean collecting) {
        this.collecting = collecting;
    }

    /** Server: moves items lying near the llama into its chest; returns how many items it took. */
    public int collectNearbyItems() {
        if (!this.isTamed() || !this.hasChest() || !this.collecting || this.isBaby() || this.level().isClientSide) {
            return 0;
        }
        int taken = 0;
        List<ItemEntity> items = this.level().getEntitiesOfClass(ItemEntity.class,
                this.getBoundingBox().inflate(COLLECT_RADIUS, 1.0D, COLLECT_RADIUS),
                item -> item.isAlive() && !item.hasPickUpDelay() && item.getAge() >= COLLECT_MIN_ITEM_AGE);
        for (ItemEntity item : items) {
            ItemStack stack = item.getItem();
            int before = stack.getCount();
            ItemStack rest = this.storeInChest(stack.copy());
            int moved = before - rest.getCount();
            if (moved > 0) {
                taken += moved;
                if (rest.isEmpty()) {
                    item.discard();
                } else {
                    item.setItem(rest);
                }
            }
        }
        if (taken > 0) {
            this.playSound(ModSounds.CARAVAN_LLAMA_COLLECT.get(), 0.6F, 0.9F + this.random.nextFloat() * 0.2F);
            Player owner = this.ownerPlayer();
            if (owner != null) {
                CoreAdvancements.grant(owner, CoreAdvancements.LLAMA_PACK);
            }
        }
        return taken;
    }

    /** Puts a stack into the chest slots (2..), merging first; returns what did not fit. */
    public ItemStack storeInChest(ItemStack stack) {
        int size = this.inventory.getContainerSize();
        for (int pass = 0; pass < 2 && !stack.isEmpty(); pass++) {
            for (int slot = 2; slot < size && !stack.isEmpty(); slot++) {
                ItemStack held = this.inventory.getItem(slot);
                if (pass == 0 && !held.isEmpty() && ItemStack.isSameItemSameTags(held, stack)) {
                    int room = Math.min(held.getMaxStackSize(), this.inventory.getMaxStackSize()) - held.getCount();
                    int move = Math.min(room, stack.getCount());
                    if (move > 0) {
                        held.grow(move);
                        stack.shrink(move);
                        this.inventory.setItem(slot, held);
                    }
                } else if (pass == 1 && held.isEmpty()) {
                    this.inventory.setItem(slot, stack.copy());
                    stack.setCount(0);
                }
            }
        }
        return stack;
    }

    // ------------------------------------------------------------------ riding

    /** Tamed and wearing a carpet: the carpet works as a saddle blanket. */
    public boolean isSteerable() {
        return this.isTamed() && this.getSwag() != null && !this.isBaby();
    }

    @Nullable
    @Override
    public LivingEntity getControllingPassenger() {
        if (this.isSteerable() && this.getFirstPassenger() instanceof Player rider) {
            return rider;
        }
        return super.getControllingPassenger();
    }

    @Override
    protected float getRiddenSpeed(Player rider) {
        return (float) (this.getAttributeValue(Attributes.MOVEMENT_SPEED) * RIDDEN_SPEED_FACTOR);
    }

    @Override
    protected void tickRidden(Player rider, Vec3 input) {
        super.tickRidden(rider, input);
        if (!this.level().isClientSide && this.tickCount % 40 == 0) {
            CoreAdvancements.grant(rider, CoreAdvancements.LLAMA_RIDE);
        }
    }

    @Override
    public boolean canJump() {
        return this.isSteerable();
    }

    @Override
    public void onPlayerJump(int power) {
        if (!this.isSteerable()) {
            return;
        }
        this.playerJumpPendingScale = power >= 90 ? 1.0F : 0.4F + 0.4F * Math.max(0, power) / 90.0F;
    }

    @Override
    public void handleStartJump(int power) {
        // no rearing: a llama simply hops
    }

    /** Sure-footed mountain animal: 4 blocks more of a fall cost nothing (safe up to 10 blocks, the rider too). */
    @Override
    protected int calculateFallDamage(float distance, float multiplier) {
        return super.calculateFallDamage(Math.max(0.0F, distance - SAFE_FALL), multiplier);
    }

    @Override
    protected void updateContainerEquipment() {
        super.updateContainerEquipment();
        if (this.level().isClientSide) {
            return;
        }
        AttributeInstance armor = this.getAttribute(Attributes.ARMOR);
        if (armor == null) {
            return;
        }
        armor.removeModifier(CARPET_ARMOR_ID);
        if (this.isWearingArmor()) {
            armor.addTransientModifier(new AttributeModifier(CARPET_ARMOR_ID, "Caravan blanket", 4.0D, AttributeModifier.Operation.ADDITION));
        }
    }

    // ------------------------------------------------------------------ wool

    public boolean isShorn() {
        return this.entityData.get(DATA_SHORN);
    }

    public void setShorn(boolean shorn) {
        this.entityData.set(DATA_SHORN, shorn);
        this.regrowTicks = shorn ? REGROW_TICKS : 0;
    }

    @Override
    public boolean isShearable(ItemStack item, Level level, BlockPos pos) {
        return this.isAlive() && !this.isShorn() && !this.isBaby();
    }

    @Override
    public List<ItemStack> onSheared(@Nullable Player player, ItemStack item, Level level, BlockPos pos, int fortune) {
        level.playSound(null, this, ModSounds.CARAVAN_LLAMA_SHEAR.get(), player == null ? SoundSource.BLOCKS : SoundSource.PLAYERS, 1.0F, 1.0F);
        this.gameEvent(GameEvent.SHEAR, player);
        if (level.isClientSide) {
            return List.of();
        }
        this.setShorn(true);
        List<ItemStack> wool = new ArrayList<>();
        wool.add(new ItemStack(this.woolItem(), 1 + this.random.nextInt(2)));
        return wool;
    }

    /** Wool of the coat colour. */
    public Item woolItem() {
        return switch (this.getVariant()) {
            case BROWN -> Items.BROWN_WOOL;
            case GRAY -> Items.LIGHT_GRAY_WOOL;
            default -> Items.WHITE_WOOL;
        };
    }

    @Override
    protected boolean handleEating(Player player, ItemStack stack) {
        boolean ate = super.handleEating(player, stack);
        if (this.isShorn() && (stack.is(Items.WHEAT) || stack.is(Items.HAY_BLOCK))) {
            this.setShorn(false);
            ate = true;
        }
        return ate;
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        if (!this.isShorn() && !this.isBaby()) {
            this.spawnAtLocation(new ItemStack(this.woolItem(), 1 + this.random.nextInt(1 + looting)));
        }
    }

    // ------------------------------------------------------------------ interaction, ticking

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (stack.getItem() instanceof ShearsItem) {
            // before vanilla: an untamed llama would otherwise rear up at any non-food item
            InteractionResult sheared = stack.interactLivingEntity(player, this, hand);
            if (sheared.consumesAction()) {
                return sheared;
            }
        }
        if (stack.is(Items.BELL) && this.isTamed() && player.getUUID().equals(this.getOwnerUUID())) {
            if (!this.level().isClientSide) {
                this.collecting = !this.collecting;
                this.playSound(ModSounds.CARAVAN_LLAMA_BELL.get(), 0.8F, this.collecting ? 1.2F : 0.8F);
                player.displayClientMessage(Component.translatable(this.collecting
                        ? "message.usless_mobs.living_llama.collect_on" : "message.usless_mobs.living_llama.collect_off"), true);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide) {
            return;
        }
        if (this.isShorn() && --this.regrowTicks <= 0) {
            this.setShorn(false);
        }
        if (this.tickCount % 10 == 0 && this.ownerPlayer() != null) {
            this.collectNearbyItems();
        }
        if (this.traderDelay > 0) {
            this.tickTraderLlama();
        }
    }

    /** Makes this the pack llama of a Caravan Trader: it wears his blue blanket, carries his wares and leaves with him. */
    public void joinTrader(WanderingTrader trader, int delay) {
        this.setTraderDelay(Math.max(1, delay));
        if (!this.isBaby()) {
            this.inventory.setItem(1, new ItemStack(Items.BLUE_CARPET));
            this.updateContainerEquipment();
        }
        this.setLeashedTo(trader, true);
    }

    public boolean isTraderLlama() {
        return this.traderDelay > 0;
    }

    private void setTraderDelay(int delay) {
        this.traderDelay = delay;
        this.entityData.set(DATA_TRADER, delay > 0);
    }

    /** Rolled rugs, sacks and a lantern (client side); they belong to the trader and are gone once the llama is tamed. */
    public boolean showsTraderPack() {
        return this.entityData.get(DATA_TRADER) && !this.isBaby() && !this.hasChest();
    }

    /** Like vanilla's trader llama: whoever tames, leads away or rides it keeps it. */
    private void tickTraderLlama() {
        Entity holder = this.getLeashHolder();
        if (this.isTamed() || holder != null && !(holder instanceof WanderingTrader) || this.hasExactlyOnePlayerPassenger()) {
            if (this.isTamed()) {
                this.setTraderDelay(0);
            }
            return;
        }
        if (holder instanceof WanderingTrader trader) {
            if (trader.getDespawnDelay() <= 0) {
                return; // a trader without a departure (spawn egg, command) stays, and so do his llamas
            }
            this.setTraderDelay(Math.max(0, trader.getDespawnDelay() - 1));
        } else {
            this.setTraderDelay(this.traderDelay - 1);
        }
        if (this.traderDelay <= 0) {
            this.dropLeash(true, false);
            this.discard();
        }
    }

    @Override
    public void performRangedAttack(LivingEntity target, float power) {
        super.performRangedAttack(target, power);
        if (!this.isSilent()) { // a wet accent over the vanilla spit (Llama#spit is private)
            this.playSound(ModSounds.LIVING_LLAMA_SPIT.get(), 0.7F, 0.9F + this.random.nextFloat() * 0.2F);
        }
        this.triggerAnim(UmrBlockbenchMob.ACTION, "attack");
    }

    @Override
    protected Llama makeNewLlama() {
        Llama baby = ModEntities.LIVING_LLAMA.get().create(this.level());
        return baby != null ? baby : super.makeNewLlama();
    }

    /** Vanilla's "Two by Two" waits for minecraft:llama; a Caravan Llama foal counts for it. */
    @Override
    public void spawnChildFromBreeding(ServerLevel level, Animal partner) {
        ServerPlayer breeder = this.getLoveCause();
        if (breeder == null && partner != null) {
            breeder = partner.getLoveCause();
        }
        super.spawnChildFromBreeding(level, partner);
        if (breeder != null) {
            Advancement twoByTwo = breeder.server.getAdvancements().getAdvancement(BRED_ALL_ANIMALS);
            if (twoByTwo != null) {
                breeder.getAdvancements().award(twoByTwo, "minecraft:llama");
            }
        }
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("UmrShorn", this.isShorn());
        tag.putInt("UmrRegrow", this.regrowTicks);
        tag.putBoolean("UmrCollect", this.collecting);
        tag.putInt("UmrTraderDelay", this.traderDelay);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.entityData.set(DATA_SHORN, tag.getBoolean("UmrShorn"));
        this.regrowTicks = tag.getInt("UmrRegrow");
        this.setTraderDelay(tag.getInt("UmrTraderDelay"));
        this.collecting = !tag.contains("UmrCollect") || tag.getBoolean("UmrCollect");
    }

    @Nullable
    Player ownerPlayer() {
        UUID owner = this.getOwnerUUID();
        if (!this.isTamed() || owner == null || !(this.level() instanceof ServerLevel level)) {
            return null;
        }
        Player player = level.getPlayerByUUID(owner);
        return player != null && player.distanceToSqr(this) < CARAVAN_RANGE * CARAVAN_RANGE ? player : null;
    }

    /** A monster that hurt the owner, or that the owner is fighting, close enough to spit at. */
    @Nullable
    static LivingEntity ownerAttacker(LivingEntity llamaEntity) {
        if (!(llamaEntity instanceof LivingLlamaEntity llama)) {
            return null;
        }
        if (llama.getLeashHolder() instanceof WanderingTrader trader) {
            LivingEntity attacker = trader.getLastHurtByMob();
            return isFoe(attacker, llama) && trader.tickCount - trader.getLastHurtByMobTimestamp() < 100 ? attacker : null;
        }
        Player player = llama.ownerPlayer();
        if (player == null || player.distanceToSqr(llama) > 20.0D * 20.0D) {
            return null;
        }
        LivingEntity attacker = player.getLastHurtByMob();
        if (isFoe(attacker, llama) && player.tickCount - player.getLastHurtByMobTimestamp() < 100) {
            return attacker;
        }
        LivingEntity fought = player.getLastHurtMob();
        return isFoe(fought, llama) && player.tickCount - player.getLastHurtMobTimestamp() < 100 ? fought : null;
    }

    private static boolean isFoe(@Nullable LivingEntity entity, LivingLlamaEntity llama) {
        return entity instanceof Enemy && entity.isAlive() && entity.distanceToSqr(llama) < 16.0D * 16.0D;
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "living_llama";
    }

    /** Ground speed (blocks/s) above which the llama gallops instead of pacing: ridden fast or fleeing. */
    static final double RUN_SPEED = 2.8D;

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (!moving) {
            return "idle";
        }
        return UmrGait.groundSpeed(this, 0.0F) > RUN_SPEED ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 1.157D : "run".equals(clip) ? 4.51D : 0.0D;
    }

    @Override
    public double[] umrLocomotionRateLimits(String clip) {
        return "run".equals(clip) ? new double[] {0.6D, 2.2D} : new double[] {0.5D, 2.5D};
    }

    @Override
    public String umrTextureVariant() {
        return switch (this.getVariant()) {
            case WHITE -> "_white";
            case BROWN -> "_brown";
            case GRAY -> "_gray";
            default -> "";
        };
    }

    /** Development QA (BlockbenchMobQa): dress the llama the way play would. */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "pack" -> {
                this.setTamed(true);
                this.setChest(true);
                this.createInventory();
                this.inventory.setItem(1, new ItemStack(Items.RED_CARPET));
            }
            case "carpet_blue" -> this.inventory.setItem(1, new ItemStack(Items.BLUE_CARPET));
            case "trader" -> {
                this.setTraderDelay(48000);
                this.inventory.setItem(1, new ItemStack(Items.BLUE_CARPET));
            }
            case "shear" -> this.setShorn(true);
            case "regrow" -> this.setShorn(false);
            case "variant_white" -> this.setVariant(Variant.WHITE);
            case "variant_brown" -> this.setVariant(Variant.BROWN);
            case "variant_gray" -> this.setVariant(Variant.GRAY);
            case "variant_creamy" -> this.setVariant(Variant.CREAMY);
            case "baby" -> this.setAge(-24000);
            default -> {
                return false;
            }
        }
        return true;
    }

    @Override
    public boolean umrAutoAttackAnimation() {
        return false; // the spit triggers "attack" itself
    }

    /** Cria: all legs, the neck still short. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    // ------------------------------------------------------------------ goals

    private static final class DefendOwnerGoal extends TargetGoal {
        private final LivingLlamaEntity llama;
        private LivingEntity attacker;

        DefendOwnerGoal(LivingLlamaEntity llama) {
            super(llama, false);
            this.llama = llama;
            this.setFlags(EnumSet.of(Flag.TARGET));
        }

        @Override
        public boolean canUse() {
            this.attacker = ownerAttacker(this.llama);
            return this.attacker != null;
        }

        @Override
        public void start() {
            this.llama.setTarget(this.attacker);
            super.start();
        }
    }

    /**
     * While the owner rides a Caravan Llama, the owner's other tamed llamas line up behind it (vanilla's caravan
     * only follows a leashed head) and walk after it; one that falls far behind catches up.
     */
    static final class FollowRiderCaravanGoal extends Goal {
        private final LivingLlamaEntity llama;
        @Nullable
        private LivingLlamaEntity lead;

        FollowRiderCaravanGoal(LivingLlamaEntity llama) {
            this.llama = llama;
            this.setFlags(EnumSet.of(Flag.MOVE));
        }

        @Nullable
        private LivingLlamaEntity riddenLead() {
            if (!this.llama.isTamed() || this.llama.isBaby() || this.llama.isLeashed() || this.llama.isVehicle()) {
                return null;
            }
            Player owner = this.llama.ownerPlayer();
            if (owner != null && owner.getVehicle() instanceof LivingLlamaEntity ridden && ridden != this.llama
                    && owner.getUUID().equals(ridden.getOwnerUUID())) {
                return ridden;
            }
            return null;
        }

        @Override
        public boolean canUse() {
            this.lead = this.riddenLead();
            return this.lead != null;
        }

        @Override
        public boolean canContinueToUse() {
            return this.lead != null && this.lead == this.riddenLead() && this.lead.isAlive();
        }

        @Override
        public void start() {
            this.joinBehind(this.lead);
        }

        void joinBehind(LivingLlamaEntity head) {
            joinRiderCaravan(this.llama, head);
        }

        private boolean isInChainOf(LivingLlamaEntity head) {
            return inChainOf(this.llama, head);
        }

        @Override
        public void tick() {
            if (this.lead == null) {
                return;
            }
            if (!this.isInChainOf(this.lead)) {
                this.joinBehind(this.lead);
            }
            Llama ahead = this.llama.getCaravanHead() != null ? this.llama.getCaravanHead() : this.lead;
            double distance = this.llama.distanceTo(ahead);
            if (distance > 20.0D) {
                Vec3 back = ahead.position().subtract(Vec3.directionFromRotation(0.0F, ahead.getYRot()).scale(2.5D));
                this.llama.randomTeleport(back.x, ahead.getY(), back.z, false);
                this.llama.getNavigation().stop();
            } else if (distance > 3.0D) {
                this.llama.getNavigation().moveTo(ahead, distance > 8.0D ? 2.4D : 1.8D);
            } else {
                this.llama.getNavigation().stop();
            }
        }

        @Override
        public void stop() {
            this.llama.leaveCaravan();
            this.llama.getNavigation().stop();
            this.lead = null;
        }
    }

    /** Joins ``follower`` to the end of the caravan behind the ridden ``head`` (or leaves it where it already is). */
    public static void joinRiderCaravan(LivingLlamaEntity follower, LivingLlamaEntity head) {
        if (inChainOf(follower, head)) {
            return;
        }
        follower.leaveCaravan();
        Llama end = head;
        int length = 1;
        while (end.hasCaravanTail() && length < MAX_CARAVAN) {
            Llama next = tailOf(end);
            if (next == null || next == follower) {
                break;
            }
            end = next;
            length++;
        }
        if (length < MAX_CARAVAN && !end.hasCaravanTail()) {
            follower.joinCaravan(end);
            length++;
        }
        if (length >= 4 && head.getControllingPassenger() instanceof Player rider) {
            CoreAdvancements.grant(rider, CoreAdvancements.LLAMA_CARAVAN);
        }
    }

    /** True when ``follower`` walks somewhere in the caravan behind ``head``. */
    public static boolean inChainOf(Llama follower, Llama head) {
        Llama step = follower.getCaravanHead();
        for (int i = 0; step != null && i < MAX_CARAVAN; i++) {
            if (step == head) {
                return true;
            }
            step = step.getCaravanHead();
        }
        return false;
    }

    /** The llama behind ``head`` in its caravan (vanilla keeps the tail private). */
    @Nullable
    static Llama tailOf(Llama head) {
        if (!(head.level() instanceof ServerLevel level) || !head.hasCaravanTail()) {
            return null;
        }
        for (Llama other : level.getEntitiesOfClass(Llama.class, head.getBoundingBox().inflate(32.0D))) {
            if (other.getCaravanHead() == head) {
                return other;
            }
        }
        return null;
    }
}
