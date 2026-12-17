package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.registry.ModEntities;
import java.util.List;
import javax.annotation.Nullable;
import net.minecraft.ChatFormatting;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.animal.TropicalFish;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.MobBucketItem;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.Fluids;

/** Bucket of a Riff-Fisch: like the vanilla tropical fish bucket it names the fish's look in its tooltip. */
public class LivingTropicalFishBucketItem extends MobBucketItem {
    public LivingTropicalFishBucketItem(Properties properties) {
        super(ModEntities.LIVING_TROPICAL_FISH, () -> Fluids.WATER, () -> SoundEvents.BUCKET_EMPTY_FISH, properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        super.appendHoverText(stack, level, tooltip, flag);
        CompoundTag tag = stack.getTag();
        if (tag == null || !tag.contains(TropicalFish.BUCKET_VARIANT_TAG, 3)) {
            return;
        }
        int packed = tag.getInt(TropicalFish.BUCKET_VARIANT_TAG);
        ChatFormatting[] style = {ChatFormatting.ITALIC, ChatFormatting.GRAY};
        for (int i = 0; i < TropicalFish.COMMON_VARIANTS.size(); i++) {
            if (packed == TropicalFish.COMMON_VARIANTS.get(i).getPackedId()) {
                tooltip.add(Component.translatable(TropicalFish.getPredefinedName(i)).withStyle(style));
                return;
            }
        }
        tooltip.add(TropicalFish.getPattern(packed).displayName().plainCopy().withStyle(style));
        DyeColor base = TropicalFish.getBaseColor(packed);
        DyeColor pattern = TropicalFish.getPatternColor(packed);
        MutableComponent colours = Component.translatable("color.minecraft." + base.getName());
        if (base != pattern) {
            colours.append(", ").append(Component.translatable("color.minecraft." + pattern.getName()));
        }
        tooltip.add(colours.withStyle(style));
    }
}
