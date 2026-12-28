package com.Momik.usless_mobs.compat.curios;

import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.server.level.ServerPlayer;
import java.util.UUID;
import com.google.common.collect.Multimap;
import com.google.common.collect.LinkedHashMultimap;
import com.Momik.usless_mobs.item.UmrAttributes;
import com.Momik.usless_mobs.armor.PathCrownPower;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.item.PathCrownItem;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import top.theillusivec4.curios.api.SlotContext;
import top.theillusivec4.curios.api.type.capability.ICurio;

public class PathCrownCurio implements ICurio {
    private final ItemStack stack;
    private final PathCrownItem.Path path;

    public PathCrownCurio(ItemStack stack, PathCrownItem.Path path) {
        this.stack = stack;
        this.path = path;
    }

    @Override
    public ItemStack getStack() {
        return stack;
    }

    @Override
    public void curioTick(SlotContext slotContext) {
        if (!(slotContext.entity() instanceof Player player)) {
            return;
        }
        if (SlimePowerToggle.areEffectsDisabled(player)) {
            return;
        }
        if (!AllegianceUtil.hasPath(player, path.allegiance)) {
            // Mismatched allegiance: a tiny visual foil only, no buffs.
            return;
        }

        PathCrownPower.mark(player, path.allegiance);
        if (player.level().isClientSide) {
            return;
        }
        if (player.tickCount % 60 == 0) {
            player.removeEffect(MobEffects.DARKNESS);
            player.removeEffect(MobEffects.WITHER);
            if (path == PathCrownItem.Path.LIVING) {
                player.removeEffect(MobEffects.POISON);
            }
        }
        if (path == PathCrownItem.Path.LIVING && player.tickCount % 80 == 0 && player.getHealth() < player.getMaxHealth()) {
            player.heal(1.0F);
        }
        sendCrownParticles(player);
    }

    /** What the crown gives besides faster armour: Void hits 10 % harder, Celestial walks 10 % faster. */
    @Override
    public Multimap<Attribute, AttributeModifier> getAttributeModifiers(SlotContext slotContext, UUID uuid) {
        Multimap<Attribute, AttributeModifier> modifiers = LinkedHashMultimap.create();
        if (slotContext.entity() instanceof Player player && !AllegianceUtil.hasPath(player, path.allegiance)) {
            return modifiers;
        }
        if (path == PathCrownItem.Path.VOID) {
            modifiers.put(Attributes.ATTACK_DAMAGE, UmrAttributes.multiplyTotal(uuid, "Void crown edge", 0.10D));
        } else if (path == PathCrownItem.Path.CELESTIAL) {
            modifiers.put(Attributes.MOVEMENT_SPEED, UmrAttributes.multiplyTotal(uuid, "Celestial crown stride", 0.10D));
        }
        return modifiers;
    }

    /** A rare spark for the others, none for the wearer. */
    private void sendCrownParticles(Player player) {
        if (!(player.level() instanceof ServerLevel serverLevel) || player.tickCount % 40 != 20) {
            return;
        }
        ParticleOptions particle = switch (path) {
            case VOID -> ParticleTypes.PORTAL;
            case CELESTIAL -> ParticleTypes.END_ROD;
            case LIVING -> ParticleTypes.COMPOSTER;
        };
        for (ServerPlayer viewer : serverLevel.players()) {
            if (viewer != player && viewer.distanceToSqr(player) < 32.0D * 32.0D) {
                serverLevel.sendParticles(viewer, particle, false, player.getX(), player.getY(1.1D), player.getZ(),
                        2, 0.25D, 0.1D, 0.25D, 0.01D);
            }
        }
    }

    @Override
    public boolean canEquipFromUse(SlotContext slotContext) {
        return true;
    }

    @Override
    public DropRule getDropRule(SlotContext slotContext, DamageSource source,
                                int lootingLevel, boolean recentlyHit) {
        return DropRule.DEFAULT;
    }
}
