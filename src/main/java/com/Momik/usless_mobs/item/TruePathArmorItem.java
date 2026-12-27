package com.Momik.usless_mobs.item;

import net.minecraftforge.common.ForgeMod;
import com.Momik.usless_mobs.armor.HeartTheme;
import com.Momik.usless_mobs.armor.HeartArmor;
import com.Momik.usless_mobs.armor.ArmorStats;
import com.Momik.usless_mobs.armor.ArmorSet;
import com.Momik.usless_mobs.armor.ArmorGuards;
import com.google.common.collect.ImmutableMultimap;
import com.google.common.collect.Multimap;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.client.WornTruePathArmorModel;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.world.TrueCrownTracker;
import java.util.function.Consumer;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterials;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;
import org.jetbrains.annotations.Nullable;

public class TruePathArmorItem extends ArmorItem implements HeartArmor {
    private static final String NEXT_GUARD_KEY = "UslessMobs_TruePathHelmet_NextGuard";

    public enum Path {
        VOID(ChatFormatting.DARK_PURPLE,    "true_void"),
        CELESTIAL(ChatFormatting.AQUA,      "true_celestial"),
        LIVING(ChatFormatting.GREEN,        "true_living");

        public final ChatFormatting color;
        public final String key;

        Path(ChatFormatting color, String key) {
            this.color = color;
            this.key = key;
        }
    }

    private final Path path;
    private final Multimap<Attribute, AttributeModifier> attributes;

    public TruePathArmorItem(Path path, Type type, Properties properties) {
        super(ArmorMaterials.NETHERITE, type, properties.durability(ArmorStats.durability(type, ArmorStats.TRUE_PATH)));
        this.path = path;
        this.attributes = buildAttributes(path, type);
    }

    public Path getPath() {
        return path;
    }

    @Override
    public HeartTheme heartTheme() {
        return switch (path) {
            case VOID -> HeartTheme.VOID;
            case CELESTIAL -> HeartTheme.CELESTIAL;
            case LIVING -> HeartTheme.LIVING;
        };
    }

    private static Multimap<Attribute, AttributeModifier> buildAttributes(Path path, Type type) {
        ImmutableMultimap.Builder<Attribute, AttributeModifier> b = ImmutableMultimap.builder();
        String ns = path.key;
        EquipmentSlot slot = type.getSlot();

        b.put(Attributes.ARMOR,                UmrAttributes.addition(ns, slot, "armor", "True path armor", armorValue(path, type)));
        b.put(Attributes.ARMOR_TOUGHNESS,      UmrAttributes.addition(ns, slot, "tough", "True path tough", toughnessValue(path, type)));
        b.put(Attributes.KNOCKBACK_RESISTANCE, UmrAttributes.addition(ns, slot, "kb",    "True path poise", knockbackValue(path, type)));

        double hp = bonusHealth(path, type);
        if (hp > 0.0D) {
            b.put(Attributes.MAX_HEALTH, UmrAttributes.addition(ns, slot, "hp", "True path vitality", hp));
        }
        double speed = bonusSpeed(path, type);
        if (speed > 0.0D) {
            b.put(Attributes.MOVEMENT_SPEED, UmrAttributes.multiplyTotal(ns, slot, "speed", "True path stride", speed));
        }
        double atk = bonusAttack(path, type);
        if (atk > 0.0D) {
            b.put(Attributes.ATTACK_DAMAGE, UmrAttributes.multiplyTotal(ns, slot, "atk", "True path edge", atk));
        }
        if (path == Path.CELESTIAL && type == Type.BOOTS) {
            b.put(ForgeMod.STEP_HEIGHT_ADDITION.get(), UmrAttributes.addition(ns, slot, "step", "True path light step", 0.5D));
        }
        return b.build();
    }

    // ---------- per-path / per-slot stat tables ----------
    // The game counts at most 30 armor and 20 toughness (netherite set: 20 and 12). Every full True set adds 20
    // health; what differs is the rest: Void hits harder, Celestial is faster, Living reaches both caps.

    private static double armorValue(Path path, Type type) {
        return switch (path) {
            case VOID      -> switch (type) { case HELMET -> 4.0D; case CHESTPLATE -> 9.0D;  case LEGGINGS -> 7.0D; case BOOTS -> 4.0D; };
            case CELESTIAL -> switch (type) { case HELMET -> 4.0D; case CHESTPLATE -> 10.0D; case LEGGINGS -> 8.0D; case BOOTS -> 4.0D; };
            case LIVING    -> switch (type) { case HELMET -> 5.0D; case CHESTPLATE -> 11.0D; case LEGGINGS -> 9.0D; case BOOTS -> 5.0D; };
        };
    }

    private static double toughnessValue(Path path, Type type) {
        return switch (path) {
            case VOID      -> 4.0D;
            case CELESTIAL -> 4.5D;
            case LIVING    -> 5.0D;
        };
    }

    private static double knockbackValue(Path path, Type type) {
        return switch (path) {
            case VOID      -> 0.10D;
            case CELESTIAL -> type == Type.CHESTPLATE ? 0.20D : 0.15D;
            case LIVING    -> type == Type.CHESTPLATE ? 0.25D : 0.20D;
        };
    }

    /** 20 health for the full set: ten special hearts, each with twice the health ({@link HeartArmor}). */
    private static double bonusHealth(Path path, Type type) {
        return switch (type) { case HELMET -> 4.0D; case CHESTPLATE -> 8.0D; case LEGGINGS -> 6.0D; case BOOTS -> 2.0D; };
    }

    private static double bonusSpeed(Path path, Type type) {
        if (path != Path.CELESTIAL && !(path == Path.LIVING && type == Type.BOOTS)) {
            return 0.0D;
        }
        return switch (path) {
            case CELESTIAL -> switch (type) { case CHESTPLATE, LEGGINGS, BOOTS -> 0.05D; default -> 0.0D; };
            case LIVING    -> type == Type.BOOTS ? 0.03D : 0.0D;
            default        -> 0.0D;
        };
    }

    private static double bonusAttack(Path path, Type type) {
        if (path != Path.VOID) {
            return 0.0D;
        }
        return switch (type) { case HELMET -> 0.05D; case CHESTPLATE -> 0.10D; case LEGGINGS -> 0.05D; case BOOTS -> 0.05D; };
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getDefaultAttributeModifiers(EquipmentSlot slot) {
        return slot == getType().getSlot() ? attributes : super.getDefaultAttributeModifiers(slot);
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        // Glint only when really enchanted: a forced glint smeared purple over the painted 3D model.
        return super.isFoil(stack);
    }

    @Override
    public @Nullable String getArmorTexture(ItemStack stack, Entity entity, EquipmentSlot slot, String type) {
        String layer = getType() == Type.LEGGINGS ? "_layer_2.png" : "_layer_1.png";
        if (path == Path.VOID && getType() == Type.CHESTPLATE) {
            return Usless_mobs.MODID + ":textures/models/armor/true_void_chestplate_layer_1.png";
        }
        return Usless_mobs.MODID + ":textures/models/armor/" + path.key + layer;
    }

    @Override
    public void initializeClient(Consumer<IClientItemExtensions> consumer) {
        consumer.accept(new IClientItemExtensions() {
            private HumanoidModel<?> model;

            @Override
            @SuppressWarnings({"rawtypes", "unchecked"})
            public HumanoidModel<?> getHumanoidArmorModel(LivingEntity entity, ItemStack stack, EquipmentSlot slot, HumanoidModel<?> original) {
                if (slot != getType().getSlot()) {
                    return original;
                }
                if (model == null) {
                    model = WornTruePathArmorModel.create(path, getType());
                }
                ((HumanoidModel) original).copyPropertiesTo((HumanoidModel) model);
                WornTruePathArmorModel.showForType(model, getType());
                WornTruePathArmorModel.showCrest(model, getType(), entity);
                return model;
            }
        });
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        super.inventoryTick(stack, level, entity, slot, selected);
        if (!(entity instanceof Player player) || player.getItemBySlot(getType().getSlot()) != stack) {
            return;
        }
        if (SlimePowerToggle.areEffectsDisabled(player)) {
            return;
        }
        if (level.isClientSide) {
            return;
        }
        if (getType() == Type.HELMET) {
            if (player instanceof ServerPlayer serverPlayer && !claimOrValidatePath(serverPlayer)) {
                return;
            }
            if (path == Path.VOID && level.getMaxLocalRawBrightness(player.blockPosition()) < 8) {
                SlimePowerToggle.applyFiltered(player, MobEffects.NIGHT_VISION, 260, 0);
            }
            clearPathDebuffs(player);
            applyEmergencyGuard(player);
            sendCrownParticles(level, player);
        }
        // Quiet recovery of the full set, counted once by the chestplate. Void lives from its hits (TruePathSetBonusHandler).
        if (getType() == Type.CHESTPLATE && hasFullSet(player, path) && player.getHealth() < player.getMaxHealth()) {
            if (path == Path.LIVING && player.tickCount % 60 == 0) {
                player.heal(1.0F);
            } else if (path == Path.CELESTIAL && player.tickCount % 120 == 0) {
                player.heal(1.0F);
            }
        }
    }

    /** The Void and Celestial chestplates have wings; the full set can glide with them. */
    public boolean hasWings() {
        return getType() == Type.CHESTPLATE && path != Path.LIVING;
    }

    @Override
    public boolean canElytraFly(ItemStack stack, LivingEntity entity) {
        return hasWings() && stack.getDamageValue() < stack.getMaxDamage() - 1
                && entity instanceof Player player && hasFullSet(player, path);
    }

    /** Costs one durability a second like an elytra. */
    @Override
    public boolean elytraFlightTick(ItemStack stack, LivingEntity entity, int flightTicks) {
        int next = flightTicks + 1;
        if (!entity.level().isClientSide && next % 10 == 0) {
            if (next % 20 == 0) {
                stack.hurtAndBreak(1, entity, wearer -> wearer.broadcastBreakEvent(EquipmentSlot.CHEST));
            }
            entity.gameEvent(GameEvent.ELYTRA_GLIDE);
        }
        return true;
    }

    /** Whether the player may wear the crown helmet of this path; the first wearer claims it. */
    public boolean claimOrValidatePath(ServerPlayer player) {
        AllegiancePath allegiancePath = toAllegiancePath();
        MinecraftServer server = player.getServer();
        if (server == null) {
            return false;
        }
        return AllegianceUtil.setIfUnset(player, allegiancePath)
                && TrueCrownTracker.get(server).claimFinalPath(allegiancePath, player.getUUID(), player.getGameProfile().getName());
    }

    private AllegiancePath toAllegiancePath() {
        return switch (path) {
            case VOID -> AllegiancePath.VOID;
            case CELESTIAL -> AllegiancePath.CELESTIAL;
            case LIVING -> AllegiancePath.LIVING;
        };
    }

    private void clearPathDebuffs(Player player) {
        if (player.tickCount % 60 != 0) {
            return;
        }
        player.removeEffect(MobEffects.DARKNESS);
        player.removeEffect(MobEffects.WITHER);
        if (path == Path.LIVING) {
            player.removeEffect(MobEffects.POISON);
        }
    }

    /** Below 35 % health the helmet answers once a minute with the guard of its path. */
    private void applyEmergencyGuard(Player player) {
        if (!ArmorGuards.trigger(player, NEXT_GUARD_KEY + "_" + path.name(), 0.35F, 1200, toAllegiancePath())) {
            return;
        }
        switch (path) {
            case VOID -> ArmorGuards.shadowForm(player, 120);
            case CELESTIAL -> ArmorGuards.starShield(player, 300);
            case LIVING -> {
                ArmorGuards.barkSkin(player, 140);
                SlimePowerToggle.applyFiltered(player, MobEffects.REGENERATION, 120, 1);
            }
        }
    }

    /** A rare spark for the others; the wearer gets none, so nothing drifts in front of the camera. */
    private void sendCrownParticles(Level level, Player player) {
        if (!(level instanceof ServerLevel serverLevel) || player.tickCount % 40 != 0) {
            return;
        }
        ParticleOptions particle = switch (path) {
            case VOID -> ParticleTypes.PORTAL;
            case CELESTIAL -> ParticleTypes.END_ROD;
            case LIVING -> ParticleTypes.COMPOSTER;
        };
        for (ServerPlayer viewer : serverLevel.players()) {
            if (viewer != player && viewer.distanceToSqr(player) < 32.0D * 32.0D) {
                serverLevel.sendParticles(viewer, particle, false, player.getX(), player.getY(0.9D), player.getZ(),
                        2, 0.35D, 0.45D, 0.35D, 0.01D);
            }
        }
    }

    private static boolean hasFullSet(Player player, Path path) {
        return matches(player, EquipmentSlot.HEAD, path)
                && matches(player, EquipmentSlot.CHEST, path)
                && matches(player, EquipmentSlot.LEGS, path)
                && matches(player, EquipmentSlot.FEET, path);
    }

    private static boolean matches(Player player, EquipmentSlot slot, Path path) {
        ItemStack stack = player.getItemBySlot(slot);
        return stack.getItem() instanceof TruePathArmorItem armor && armor.path == path;
    }

    public static @Nullable Path getWornFullSetPath(Player player) {
        ItemStack head = player.getItemBySlot(EquipmentSlot.HEAD);
        if (!(head.getItem() instanceof TruePathArmorItem armor)) {
            return null;
        }
        return hasFullSet(player, armor.path) ? armor.path : null;
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("item.usless_mobs.true_path." + path.key + ".tooltip").withStyle(path.color));
        tooltip.add(Component.translatable("item.usless_mobs.true_path." + path.key + ".set_bonus").withStyle(ChatFormatting.GOLD));
        tooltip.add(switch (path) {
            case VOID -> ArmorSet.VOID.abilityTooltip();
            case CELESTIAL -> ArmorSet.CELESTIAL.abilityTooltip();
            case LIVING -> ArmorSet.LIVING.abilityTooltip();
        });
        if (hasWings()) {
            tooltip.add(Component.translatable("item.usless_mobs.true_path.wings").withStyle(ChatFormatting.GOLD));
        }
        if (getType() == Type.HELMET) {
            tooltip.add(Component.translatable("item.usless_mobs.true_path." + path.key + ".crown").withStyle(path.color));
            tooltip.add(Component.translatable("item.usless_mobs.true_path." + path.key + ".guard").withStyle(ChatFormatting.GOLD));
        }
    }

}
