from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
JAVA = ROOT / "src/main/java/com/Momik/usless_mobs"


def test_living_bat_owns_its_venom_echo_attack():
    entity = (JAVA / "entity/LivingBatEntity.java").read_text(encoding="utf-8")
    handler = (JAVA / "event/LivingMobReworkHandler.java").read_text(encoding="utf-8")

    # it replaces every bat in UMR Core: neutral (bites only an attacker), tameable, echo ping reveals monsters
    assert "static final int BITE_COOLDOWN_TICKS = 40;" in entity
    assert "public void aiStep()" in entity
    assert "MobEffects.POISON" in entity
    assert "Difficulty.PEACEFUL" in entity
    assert "MobEffects.GLOWING" in entity
    assert "Items.GLOW_BERRIES" in entity
    assert "getNearestPlayer" not in entity  # no unprovoked proximity bite any more
    assert "ModParticles.ECHO_RING.get()" in entity  # own echo rings instead of vanilla sculk souls
    assert "instanceof Bat bat" not in handler
    assert "tickBat(" not in handler


def test_rooted_husk_owns_its_rooting_strike():
    entity = (JAVA / "entity/RootedHuskEntity.java").read_text(encoding="utf-8")
    handler = (JAVA / "event/LivingCombatHandler.java").read_text(encoding="utf-8")

    assert "public boolean doHurtTarget(Entity target)" in entity
    assert "MobEffects.HUNGER" in entity
    assert "MobEffects.MOVEMENT_SLOWDOWN" in entity
    assert "ModParticles.ROOT_SPLINTER.get()" in entity  # own root splinters instead of spore blossoms
    assert "ModSounds.ROOTED_HUSK_CHOP.get()" in entity  # own chop sound instead of vanilla rooted dirt
    assert "source instanceof Husk" not in handler
