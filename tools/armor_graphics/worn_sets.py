"""The four worn sets: what each of them looks like. Kit in worn_smith.py, materials in worn_materials.py.

Few large shapes that read at a glance: one eye-catcher, two different shoulders, one stone on the breast, and one colour
family that runs from the boots to the helmet. Right and left are the wearer's.

    Void       dragon's head with teeth and swept-back horns, scales, bat wings, crystals on the right shoulder
    Celestial  winged helmet under a halo, chain mail and blue cloth, feather wings that end in fire
    Living     antlers and a wooden jaw, leaf cloak, a tree stump with mushrooms on the right shoulder
    Balance    knight's visor, ivory day and starry night in one suit, sun and moon on the shoulders
"""
from __future__ import annotations

import math

import worn_materials as M
from worn_materials import Flow, Halves, ramp
from worn_smith import THIN, Smith

ARM, LEG = "right_arm", "right_leg"

# ---------------------------------------------------------------------------------------------- colours
GOLD = Flow(ramp("4a1e04", "8a4408", "c47a10", "eeb224", "fdd44a", "ffec90", "fffce0"))
OBSIDIAN = Flow(ramp("04061a", "0a1034", "121c54", "1e2f7c", "3049a8", "5c7ee0", "c4d8ff"),
                ramp("090418", "150a34", "261254", "3b1e7a", "5a32a8", "9560e4", "ecd2ff"),
                ramp("10041e", "240a3a", "3c125a", "5a1e7e", "8034a8", "c46cdc", "ffe4fc"))
DUSK = Flow(ramp("02030e", "070a20", "0c1236", "141f54", "223482", "4a68c4", "b4ccff"),
            ramp("05020c", "0d0620", "180a36", "28124e", "44207c", "8048cc", "ecd2ff"),
            ramp("0a0212", "1a0626", "2a0a3c", "401258", "662284", "b04cc0", "ffe4fc"))
AMETHYST = Flow(ramp("0c1238", "1f2c74", "3a52b4", "5e7ee2", "92b0ff", "cfdeff", "ffffff"),
                ramp("1c0c40", "3c1c80", "6638be", "9460ec", "be94ff", "e4d0ff", "ffffff"),
                ramp("40063c", "7c1274", "bc2eac", "ec5cd8", "ff98ec", "ffd0f8", "ffffff"))
VOID_HIDE = Flow(ramp("060612", "0e1026", "1a1c40", "2a2c5e", "404482", "646cae"),
                 ramp("0c0618", "1a0e30", "2c1a4c", "42286c", "5e3e92", "8a68c0"),
                 ramp("160618", "2c0e32", "481a50", "682a72", "904498", "c074c4"))
FANG = Flow(ramp("6a5c78", "a498b4", "d2c8dc", "f0eaf4", "ffffff", "ffffff"))
MAGENTA = Flow(ramp("3c0644", "7c1088", "bc24c4", "ee50ec", "ff92f8", "ffd4fc", "ffffff"))
HORN = Flow(ramp("0a0716", "181030", "2c2050", "463676", "6a589c", "a494cc", "e8defc"),
            ramp("1e0a36", "3a1666", "5e289c", "8a46cc", "b678ee", "dcb4ff", "fbf0ff"),
            ramp("4a0850", "8a168e", "cc34c8", "f468ea", "ffa0f4", "ffd4fa", "ffffff"))
WING = Flow(ramp("080820", "10103a", "1c1c5c", "2e2c84", "4a48b0", "7c7ade", "c4c4ff"),
            ramp("180a34", "2e1460", "4c2292", "7038c4", "9a60e8", "c498ff", "ecdcff"),
            ramp("3e0a48", "74187c", "b030ae", "e254d6", "ff8cee", "ffc0f8", "fff0ff"))

HOLY = Flow(ramp("3c5284", "6c8cc0", "9cb8e0", "c4d8f2", "e0edfc", "f8fcff", "ffffff"),
            ramp("4a6498", "7c9cce", "aac6ea", "d0e2f8", "eaf4ff", "ffffff", "ffffff"))
PLUME = Flow(ramp("7a1c06", "b83408", "e45a0c", "fb8420", "ffb048", "ffd884", "fff4d0"),
             ramp("b86414", "e09428", "f8bc48", "ffd878", "ffeca8", "fff8dc", "ffffff"),
             ramp("a88850", "d4bc88", "f0e2bc", "faf4e2", "fffdf6", "ffffff", "ffffff"),
             ramp("7488b8", "a4b6da", "d0dcf2", "eef3fc", "fbfdff", "ffffff", "ffffff"))
FIRE = Flow(ramp("8a2006", "d44a0c", "fa8a1e", "ffc048", "ffe48a", "fff6cc", "ffffff"))
CEL_MAIL = Flow(ramp("1e2840", "34415f", "4e5f82", "6e82a6", "98aecb", "cfe0f2"))
CEL_CLOTH = Flow(ramp("0e2050", "18357e", "2450ac", "3a70d0", "68a0ec", "a8d0ff"))

VERDANT = Flow(ramp("0c2412", "164020", "24602c", "36843a", "58ac4a", "92d468", "dcf8a8"),
               ramp("0a2c1a", "144e28", "207434", "329a3e", "56c04e", "94e26e", "e2ffb4"))
BARK = Flow(ramp("120806", "28130a", "442210", "64381c", "885430", "b4804e", "e0b888"),
            ramp("1a0e06", "38200c", "5c3a18", "845a2a", "ae8044", "d4ac70", "f4dcac"),
            ramp("14180a", "2a3414", "485624", "6c7c3a", "96a45a", "c0cc88", "ecf2c4"))
ANTLER = Flow(ramp("3a2412", "684628", "9a7448", "c4a070", "e2c89c", "f8ecd0"),
              ramp("4a5a22", "74883a", "a0b45c", "c8d68c", "e6eebc", "fafbe6"))
LEAF = Flow(ramp("3c1806", "743408", "ac5a0e", "dc8a1e", "f6ba44", "ffe290"),
            ramp("2e3006", "566008", "869410", "b6c028", "dce054", "f8f8a0"),
            ramp("0c3410", "1a5c18", "34881e", "5ab42e", "90da4c", "d4fa94"),
            ramp("0a3a1c", "167028", "2ea634", "5cd048", "98f068", "dcffae"), lo=0.2, hi=0.98)
MOSS = Flow(ramp("1c2a08", "38500e", "58781a", "80a02c", "acc850", "dcee94"),
            ramp("0c3010", "1c5418", "347c22", "54a432", "84cc50", "c8f494"))
LIFE = Flow(ramp("04402e", "0c7c50", "20bc78", "56eca0", "a2ffc8", "dcfff0", "ffffff"))
CAP = Flow(ramp("4a0a08", "8a1610", "c4281a", "ea4a2e", "ff8060", "ffc4ac"))
CREAM = Flow(ramp("6a5438", "a08a64", "ccb890", "eadcb8", "fbf4dc", "ffffff"))

IVORY = Flow(ramp("7e6c4a", "ac9a72", "d4c49c", "eee2c4", "fbf5e2", "fffdf4", "ffffff"),
             ramp("8a8474", "b6b0a0", "dcd8cc", "f4f2ea", "fefdfa", "ffffff", "ffffff"))
ONYX = Flow(ramp("030308", "0a0a14", "141424", "222238", "383854", "64648c", "acacd4"),
            ramp("040616", "0c1030", "181e54", "28327c", "4450ac", "7a88dc", "c8d2ff"),
            ramp("0a0a30", "18185c", "2a2a90", "4444c4", "6c6cec", "a4a4ff", "e4e4ff"))
DAY = Flow(ramp("8a5210", "bc7e22", "e2aa42", "f6cc70", "ffe6a4", "fff6d6"),
           ramp("a89878", "ccbc98", "e8dcbc", "f8f0da", "fffaf0", "ffffff"), lo=0.18, hi=0.6)
NIGHT = Flow(ramp("02020a", "060818", "0c1030", "16204e", "263674", "4a60a8"),
             ramp("0a0a34", "161660", "262690", "3c3cbc", "5e5ee0", "9494ff"), lo=0.18, hi=0.75)
STAR = Flow(ramp("4a60c0", "8ea8f4", "d6e4ff", "ffffff"))
IV_MAIL = Flow(ramp("2e281e", "4a4234", "6a604c", "8e8268", "b4a88a", "dcd2b6"))
ON_HIDE = Flow(ramp("07070f", "10101e", "1c1c32", "2c2c4a", "44446c", "70709c"))
SKY = Flow(ramp("0e2a56", "1f5296", "2f78c0", "4a9ad8", "68b4ee", "a6dcfe", "f4fcff"))
SUN = Flow(ramp("a04808", "e08014", "ffb834", "ffe070", "fff4b8", "ffffff"))
MOON = Flow(ramp("2434a0", "4c68dc", "88a8ff", "c0d4ff", "eaf2ff", "ffffff"))


# ---------------------------------------------------------------------------------------------- shared shapes
def by_part(fn):
    """Marks a skin that depends on the number of the part (see Smith.branch)."""
    fn.by_part = True
    return fn


def reach(at, length: float, degrees: float):
    """End of a bone of this length that starts at ``at`` and points up, turned by ``degrees``."""
    a = math.radians(degrees)
    return at[0] + math.sin(a) * length, at[1] - math.cos(a) * length


WING_POSES: dict[str, tuple] = {}        # part without _right/_left -> (x, y, turn) folded and open


def wing(s: Smith, label, a, b, skin, folded, opened, **more):
    """Pair of wing parts that turn about their own joint. folded/opened = ((x, y), angle in degrees), given for the
    wearer's right wing. Modelled folded; WornTruePathArmorModel.poseWings blends the two."""
    (at, turn_), (at2, turn2) = folded, opened
    joint = (at[0], at[1], 0.0)
    a, b = (tuple(v[k] + joint[k] for k in range(3)) for v in (a, b))
    s.box(label, "body", a, b, skin, (0, 0, turn_), joint, both="right", shaded=False, **more)
    name = s.cubes[-1].name.rsplit("_", 1)[0]
    WING_POSES[name] = tuple((round(x, 4), round(y, 4), round(math.radians(w), 6)) for (x, y), w in (folded, opened))


def armoury(flow, style, inlay, **more):
    """The plates of one set by the part of the body they cover."""
    return {part: M.harness(flow, style, inlay, part=part, **more) for part in ("chest", "breast", "lames", "panel", "cop")}


def suit(s: Smith, hide, plates, rim, skirt):
    """What every set has: a broad breastplate over a narrow waist, plates on forearms, thighs, knees and feet with the dark
    hide showing between them, and a skirt of six panels that swing with the legs."""
    s.slot = "CHESTPLATE"
    s.box("sleeve", ARM, (-3.25, -2.25, -2.25), (1.25, 7.5, 2.25), hide, both=True)
    s.box("bracer", ARM, (-3.5, 4.0, -2.5), (1.4, 8.25, 2.5), plates["lames"], both=True)
    s.box("bracer_cuff", ARM, (-3.85, 3.5, -2.85), (1.5, 4.6, 2.85), rim, both=True)
    s.box("elbow", ARM, (-4.5, 2.6, -1.4), (-3.4, 5.6, 1.4), plates["cop"], (0, 0, 14), (-3.6, 5.4, 0), both=True)
    s.box("gauntlet", ARM, (-3.85, 7.75, -2.3), (-2.7, 10.4, 2.3), plates["lames"], (0, 0, 5), (-3.5, 8, 0), both=True)
    s.box("breastplate", "body", (-4.75, -0.25, -3.1), (4.75, 6, 3.1), plates["chest"])
    s.box("breast", "body", (0.12, 0.3, -3.85), (4.5, 4.9, -2.9), plates["breast"], (0, 0, -7), (0, 3, -3), both=True, without="s")
    s.box("belly", "body", (-4.35, 5.5, -2.55), (4.35, 11.75, 2.55), plates["lames"])
    s.box("waist", "body", (-4.7, 9.3, -2.95), (4.7, 10.6, 2.95), rim)
    s.box("buckle", "body", (-1, 9, -3.4), (1, 11, -2.8), plates["cop"], without="s")
    s.slot = "LEGGINGS"
    s.box("greave", LEG, (-2.35, -0.2, -2.35), (1.87, 9, 2.35), hide, both=True, without="d")
    # the wearer's own leg is wider than the shells there: covers that show while the legs are apart
    s.box("inseam", LEG, (1.5, -0.1, -2.3), (2.3, 9, 2.3), hide, both=True, without="wud")
    s.box("belt", "body", (-4.6, 9.7, -2.7), (4.6, 12.1, 2.7), hide)
    s.box("knee", LEG, (-2.1, 4.5, -3.1), (1.6, 7, -2.2), plates["cop"], both=True, without="s")
    for side, p, w in (("n", (-0.3, -0.9, -2.75), 4.3), ("s", (-0.3, -0.9, 2.75), 4.3), ("w", (-2.75, -0.9, 0), 5.3)):
        s.flat("skirt", LEG, p, side, w, 6.7, skirt, 9, both=True)
    s.box("tasset", LEG, (-3.2, -0.7, -2.1), (-2.3, 3.6, 2.1), plates["lames"], (0, 0, 9), (-2.6, -0.6, 0), both=True, without="e")
    s.slot = "BOOTS"
    s.box("sabaton", LEG, (-2.5, 7, -2.5), (1.88, 12.1, 2.5), plates["lames"], both=True)
    s.box("shin", LEG, (-1.95, 6.3, -3.3), (1.5, 10.4, -2.4), plates["panel"], both=True, without="s")
    s.box("sabaton_inside", LEG, (1.5, 7.1, -2.32), (2.32, 12, 2.32), hide, both=True, without="wud")
    s.box("toe", LEG, (-2.7, 10.2, -3.9), (1.86, 12.1, 0.4), plates["lames"], both=True, without="s")
    s.box("toe_cap", LEG, (-2.2, 11.0, -4.7), (1.5, 12.05, -3.8), rim, both=True, without="s")
    s.box("cuff", LEG, (-2.85, 6.75, -2.85), (1.87, 7.75, 2.85), rim, both=True)


SHOULDER = ((4.4, 1.7, 2.75, 2.0), (4.9, -0.5, 3.1, 2.4), (5.3, -3.1, 3.4, 2.8))       # three lames, the lowest first


def helm(s: Smith, skin, rim):
    """Helmet that leaves the face free. Above the brow it stays slim, a crown closes round it there."""
    s.slot = "HELMET"
    s.box("helm", "head", (-4.7, -8.75, -4.7), (4.7, -5.9, 4.7), skin)
    s.box("helm_back", "head", (-4.65, -6, -1.4), (4.65, -0.2, 4.65), skin)
    # with the head bent down one looks under it from behind, down to the hat layer of the skin
    s.box("neck_guard", "head", (-4.55, -0.4, 0.2), (4.55, 0.62, 4.55), skin, without="u")
    s.box("brow", "head", (-5, -6.75, -5), (5, -5.5, 5), rim)
    s.box("cheek", "head", (4.35, -5.7, -4.85), (5.0, -1, -1.2), skin, both=True)


# ---------------------------------------------------------------------------------------------- Void
def void() -> Smith:
    s = Smith("void")
    plates, rim = armoury(OBSIDIAN, "shard", AMETHYST, seam=MAGENTA), M.steel(AMETHYST)
    obs = plates["lames"]                                        # bright plates on shoulders and breast, dark ones round them
    plates["lames"] = dusk = armoury(DUSK, "shard", AMETHYST, seam=MAGENTA)["lames"]
    hide = M.scales(VOID_HIDE)
    gem, glowing = M.jewel(MAGENTA), M.ember(MAGENTA)
    suit(s, hide, plates, rim, M.drape(VOID_HIDE, AMETHYST, "torn"))

    # helmet: horns that curl up beside the crown, spikes on the comb
    helm(s, dusk, rim)
    # a dragon's head: snout over the brow, jaw under the chin, teeth between them, horns swept back
    tooth, eye = M.horn(FANG), M.ember(MAGENTA)
    s.box("snout", "head", (-3.75, -6.5, -7.6), (3.75, -4.75, -4.5), plates["cop"], (-9, 0, 0), (0, -5.5, -4.5))
    s.box("snout_tip", "head", (-2.75, -6.1, -9.1), (2.75, -4.75, -7.3), plates["cop"], (-9, 0, 0), (0, -5.5, -4.5))
    s.box("dragon_eye", "head", (3.4, -6.5, -6.6), (4.1, -5.7, -5.2), eye, (-9, 0, 0), (0, -5.5, -4.5), both=True)
    for x, z, l in ((2.3, -8.7, 1.6), (3.2, -7.2, 1.3), (3.35, -5.7, 1.0)):
        s.box("fang", "head", (x - 0.33, -4.9, z - 0.33), (x + 0.33, -4.9 + l, z + 0.33), tooth, (-9, 0, 0), (0, -5.5, -4.5), both=True)
    s.box("jaw", "head", (-3.6, -1.5, -7.0), (3.6, 0.2, -4.4), plates["cop"], (-5, 0, 0), (0, -0.5, -4.5))
    for x, z in ((2.9, -6.5), (3.1, -5.2)):
        s.box("jaw_fang", "head", (x - 0.33, -2.6, z - 0.33), (x + 0.33, -1.2, z + 0.33), tooth, both=True)
    horn = by_part(lambda k, n: M.horn(HORN, k / n, (k + 1) / n))
    ends = s.branch("horn", "head", (4.2, -5.6, 0.6), ((3.8, 2.4, -50, 58), (3.6, 1.75, -44, 40), (3.4, 1.25, -26, 16)), horn, both=True)
    s.branch("horn_tip", "head", ends[-1], ((1.6, 0.75, -14, 2),), glowing, both=True)
    s.branch("low_horn", "head", (4.4, -2.6, 1.0), ((3.0, 1.5, -78, 26), (2.4, 1.0, -62, 14)), horn, both=True)
    for z, l in ((-3, 2.25), (0, 3), (3, 2.25)):
        s.box("crest", "head", (-0.75, -8.6 - l, z - 0.75), (0.75, -8.5, z + 0.75), M.crystal(OBSIDIAN, MAGENTA, glow=0.6), (-18, 0, 0), (0, -8.6, z), crest=True)

    # chest: two plates under a stone
    s.slot = "CHESTPLATE"
    s.stone("heart", "body", (0, 3, -4), 1.25, rim, gem)
    s.box("spine", "body", (-2, 1.5, 2.6), (2, 8.25, 4.4), dusk)

    # right shoulder: crystals. left shoulder: a horn
    s.steps("pauldron", ARM, SHOULDER, obs, rim)
    grow = by_part(lambda k, n: M.crystal(OBSIDIAN, MAGENTA, k / n, (k + 1) / n, 0.5))
    for p, r, l, a, b in (((-2.75, -2.75, 0.2), 2.25, 6.0, 4, -22), ((-1.2, -2.75, -1.5), 1.5, 3.5, 20, -4), ((-4.2, -1.8, 1.2), 1.5, 4.0, -20, -56)):
        s.branch("crystal", ARM, p, ((l * 0.55, r, a, b), (l * 0.5, r * 0.6, a, b)), grow)
    left = "left_arm"
    s.steps("spaulder", left, SHOULDER, obs, rim)
    s.branch("spike", left, (4.0, -1.8, 0), ((2.4, 2.0, 0, 62), (2.4, 1.5, 0, 32), (2.0, 1.0, 0, 4)), horn)

    # bat wings: arm, claw at the wrist, three fingers and the skin between them
    bone = M.horn(HORN.within(0.0, 1.6))
    root, arm = (-2.0, 4.0), (-40, -56)
    wrist = [reach(root, 8, a) for a in arm]
    wing(s, "wing_arm", (-1, -8.5, 5.2), (1, 0.5, 7.2), bone, (root, arm[0]), (root, arm[1]), span=(0.5, -8.5))
    wing(s, "wing_claw", (-0.5, -4, 5.7), (0.5, -0.5, 6.7), glowing, (wrist[0], -8), (wrist[1], -28))
    fingers = ((16, -194, -84), (15, -189, -114), (12.5, -184, -144))
    for i, (l, fold, spread) in enumerate(fingers):
        for a, b, r in ((0, 0.6, 0.5), (0.55, 1.0, 0.25)):
            wing(s, "wing_finger", (-r, -l * b, 6.0 + 0.3 * i - r), (r, -l * a, 6.0 + 0.3 * i + r), M.horn(HORN, a, b), (wrist[0], fold), (wrist[1], spread))
    for i, (l, fold, spread, wide) in enumerate((*((*f, 31) for f in fingers), (9.5, -181, -172, 30))):
        z = 5.4 + 0.3 * i
        wing(s, "wing_skin", (-l * math.sin(math.radians(wide)) - 0.3, -l, z), (0, 0, z + THIN), M.membrane(WING, l, wide), (wrist[0], fold), (wrist[1], spread),
             only="ns", hollow=True, span=(1.0, -l))

    # legs and boots: splinters under the belt, claws
    s.slot = "BOOTS"
    for x in (-1.6, 0.8):
        s.box("claw", LEG, (x - 0.5, 10.75, -5.5), (x + 0.5, 11.9, -3.6), M.horn(HORN, 0.6, 1.0), both=True, without="s")
    return s


# ---------------------------------------------------------------------------------------------- Celestial
def celestial() -> Smith:
    s = Smith("celestial")
    plates, gold = armoury(HOLY, "feather", GOLD), M.steel(GOLD)
    white = plates["lames"]
    hide = M.mail(CEL_MAIL)
    gem, flame = M.jewel(SKY), M.ember(FIRE)
    suit(s, hide, plates, gold, M.drape(CEL_CLOTH, GOLD))

    # helmet: halo with rays behind the head, two feathers at each temple
    helm(s, white, gold)
    m = (0, -8.2, 6.25)
    s.ring("halo", "head", m, 5.5, [45 * k for k in range(8)], 1.25, 0.75, gold)
    for a, l in ((-90, 2), (-45, 2), (0, 3.5), (45, 2), (90, 2)):
        s.box("ray", "head", (-0.5, m[1] - 6 - l, m[2] - 0.25), (0.5, m[1] - 5.9, m[2] + 0.25), flame, (0, 0, a), m)
    s.box("halo_arm", "head", (-0.5, -5.9, 4.6), (0.5, -4.9, 6.2), gold)
    for i, (l, a, y, z) in enumerate(((10, -34, -4.6, -2.4), (9, -52, -4.2, -2.0), (7.5, -70, -3.7, -1.7), (5.5, -90, -3.2, -1.4))):
        x = 5.9 - 0.27 * i
        s.box("plume", "head", (x, y, z - 1.25), (x + THIN, y + l, z + 1.25), M.feather(PLUME.within(-0.2, 0.75), FIRE), (a + 180, 0, -5), (x, y, z), both=True, only="we", hollow=True, span=(l, 0), shaded=False)
    s.box("nasal", "head", (-0.67, -5.7, -5.6), (0.67, -2.6, -4.6), gold, without="s")
    s.box("cheek_plate", "head", (2.2, -2.9, -5.3), (5.0, 0.3, -4.4), white, both=True)
    s.box("plume_boss", "head", (4.8, -5.25, -3.25), (6.2, -2.75, -0.75), gold, both=True)
    s.box("comb", "head", (-0.75, -9.75, -4.5), (0.75, -8.6, 4.5), gold, crest=True)

    # chest: white plates in gold, the sun on the breast
    s.slot = "CHESTPLATE"
    s.box("collar", "body", (-4.6, -0.75, -3.4), (4.6, 0.5, 3.4), gold)
    s.stone("sun", "body", (0, 3.0, -4), 1.25, gold, gem)

    # right shoulder: a sun. left shoulder: feathers
    s.steps("pauldron", ARM, SHOULDER, white, gold)
    c = (-5.4, -0.6, 0)
    for a in (0, 45):
        s.box("disc", ARM, (c[0] - 0.5 - a / 180, c[1] - 1.75, -1.75), (c[0] + 0.5, c[1] + 1.75, 1.75), gold, (a, 0, 0), c)
    s.box("disc_core", ARM, (c[0] - 1.25, c[1] - 0.75, -0.75), (c[0] + 0.5, c[1] + 0.75, 0.75), gem, (45, 0, 0), c)
    left = "left_arm"
    s.steps("spaulder", left, ((5.0, -3.0, 3.25, 3.25),), white, gold)
    for r, (y, l, n) in enumerate(((-2, 5, 3), (-0.25, 5.25, 3))):
        for k in range(n):
            z = (k - (n - 1) / 2) * 2.1
            s.flat("fan", left, (4.9 - 0.4 * r, y, z), "e", 2.5, l, M.feather(PLUME.within(0.4, 0.95)), 22 - 9 * r, -z * 5)

    # feather wings: arm and hand with two layers of feathers that end in fire
    root, arm, hand = (-2.0, 4.0), (-38, -58), (-178, -84)
    wrist = [reach(root, 7, a) for a in arm]
    s.box("wing_mount", "body", (-3, 2.5, 2.6), (3, 8, 4.75), gold)
    wing(s, "wing_arm", (-1, -7.5, 5.2), (1, 0.5, 7), gold, (root, arm[0]), (root, arm[1]))
    wing(s, "wing_hand", (-0.9, -6.6, 5.3), (0.9, 0.5, 6.9), gold, (wrist[0], hand[0]), (wrist[1], hand[1]))
    flight = (("hand", 6, 12, -4, 80), ("hand", 4.4, 14, -6, 62), ("hand", 2.8, 14.5, -8, 46), ("hand", 1.0, 13.5, -10, 32),
              ("arm", 5.4, 11.5, -11, 18), ("arm", 3, 9.5, -9, 8), ("arm", 0.6, 7.5, -6, 0))
    middle = (("hand", 5, 7, -5, 68), ("hand", 2.8, 7, -8, 48), ("hand", 0.6, 7, -10, 30), ("arm", 4.2, 6, -9, 12), ("arm", 1.8, 5, -7, 4))
    for feathers, z, w, low, glow in ((flight, 5.0, 4.0, 0.0, FIRE), (middle, 7.1, 3.5, 0.45, None)):
        for i, (bone, t, l, fold, spread) in enumerate(feathers):
            at = [reach(root, t, arm[k]) if bone == "arm" else reach(wrist[k], t, hand[k]) for k in (0, 1)]
            zz = z + 0.27 * i
            wing(s, "wing_feather", (-w / 2, 0, zz), (w / 2, l, zz + THIN), M.feather(PLUME.within(-low / (1 - low), 1.0), glow), (at[0], fold), (at[1], spread),
                 only="ns", hollow=True, span=(l, 0))

    return s


# ---------------------------------------------------------------------------------------------- Living
def living() -> Smith:
    s = Smith("living")
    wood, old, moss = M.bark(BARK), M.bark(BARK, -1), M.moss(MOSS)
    hide = M.bark(BARK, -1)
    pale, gem = M.bark(ANTLER), M.jewel(LIFE)
    plates = armoury(VERDANT, "leaf", ANTLER)
    suit(s, hide, plates, wood, M.drape(LEAF.within(0.3, 0.75), None, "leaf"))

    # helmet: moss, antlers with a leaf, a life crystal on the brow
    helm(s, plates["lames"], wood)
    for r, z in enumerate((2.4, 0, -2.4)):
        for x in (-3, 0, 3) if r % 2 else (-2, 2):
            s.box("cap", "head", (x - 1.75, -9.1 - 0.3 * r, z - 1.2), (x + 1.75, -9.1 - 0.3 * r + THIN, z + 2.8), M.leaf(LEAF), (-8, 0, 0), (x, -9, z), only="u", hollow=True, crest=True)
    # wooden jaw with roots that grow over the cheeks
    s.box("jaw", "head", (-4.9, -2.0, -5.4), (4.9, 0.3, -4.4), wood)
    for x, l, a in ((4.2, 3.2, 8), (2.4, 1.6, -14)):
        s.box("tusk", "head", (x - 0.5, -1.5 - l, -5.9), (x + 0.5, -1.0, -4.9), pale, (0, 0, a), (x, -1.2, -5.4), both=True)
    s.stone("brow_stone", "head", (0, -6.1, -5), 0.75, wood, gem)
    s.box("antler_root", "head", (4.5, -6.25, -1.75), (5.75, -3.75, 1.25), wood, both=True)
    ends = s.branch("antler", "head", (5.0, -5.0, -0.2), ((3.0, 1.75, 0, 66), (4.0, 1.5, -6, 22), (3.5, 1.0, 0, -12)), pale, both=True)
    s.branch("tine", "head", ends[0], ((3.0, 1.0, 40, 26),), pale, both=True)
    s.branch("tine", "head", ends[1], ((3.0, 1.0, -30, 40),), pale, both=True)
    s.flat("sprig", "head", (ends[1][0], ends[1][1] + 0.4, ends[1][2] - 0.9), "n", 2.25, 3, M.leaf(LEAF), 12, 12, both=True)

    # chest: bark, roots round the glowing heart
    s.slot = "CHESTPLATE"
    for side in (1, -1):
        for y, l, a in ((0.5, 5, 125), (5.2, 5, 60)):
            s.box("root", "body", (side * 4.4 - 0.5, y - l, -4 - 0.3 * (side > 0)), (side * 4.4 + 0.5, y, -3.1), wood, (0, 0, -side * a), (side * 4.4, y, -3.6), without="s")
    s.stone("heart", "body", (0, 2.9, -4.4), 1.25, wood, gem)
    s.box("collar", "body", (-4.6, -0.75, -3.4), (4.6, 0.75, 3.2), moss)

    # right shoulder: a stump with mushrooms. left shoulder: big leaves
    o = dict(rot=(0, 0, -10), about=(-1, -1, 0))
    s.box("stump", ARM, (-5.25, -3.25, -3.0), (0.3, 1.75, 3.0), wood, **o)
    s.box("stump_moss", ARM, (-5.5, 1.0, -3.25), (0.4, 2.25, 3.25), moss, **o)
    for (x, z, h, w) in ((-3.5, -0.5, 2.25, 3), (-1.5, 1.5, 1, 2)):
        s.box("stalk", ARM, (x - 0.5, -3.5 - h, z - 0.5), (x + 0.5, -3.2, z + 0.5), M.smooth(CREAM), **o)
        s.box("mushroom", ARM, (x - w / 2, -4.5 - h, z - w / 2), (x + w / 2, -3.2 - h, z + w / 2), M.smooth(CAP, 0, CREAM), **o)
    left = "left_arm"
    s.box("bough", left, (-0.6, -3.0, -2.75), (4.25, 0.5, 2.75), moss, (0, 0, 8), (1, -1, 0))

    def shoulder(p, side, w, l, lean, tilt, row):
        s.flat("shoulder", left, p, side, 3, l, M.leaf(LEAF), lean + 8, tilt / 2)
    s.rows(2.5, 2.9, -2.7, 2, 4, shoulder, "nse", 2.6, 12, middle=(1.8, 0), seed=8)

    # cloak: rows of leaves from green to autumn
    cloak(s, (M.moss(LEAF, -1),) * 2, lambda p, w, l, lean, hang: s.flat("leaf", "body", p, "s", w, l, M.leaf(LEAF), lean, hang=hang), 4.4)

    s.slot = "BOOTS"
    for x in (-1.6, 0.8):
        s.box("root_toe", LEG, (x - 0.5, 10.75, -5.5), (x + 0.5, 11.95, -3.6), old, both=True, without="s")
    return s


CLOAK_JOINTS, CLOAK_BACK = (0.2, 8.8), 3.6        # height of the two hinges, and how far behind the spine they are


def cloak(s: Smith, lining, piece, half, rows=2):
    """Cloak of two swinging lengths that hang from the shoulders. piece(point, width, length, lean, hang) lays one tile."""
    for i, (y, l, b) in enumerate(((CLOAK_JOINTS[0], 8.6, half), (CLOAK_JOINTS[1], 8.2, half + 0.3))):
        hang = ("cloak", i)
        s.box("cloak", "body", (-b, y, CLOAK_BACK), (b, y + l + 0.2, CLOAK_BACK + 0.4), lining[i], only="nswe" + "d" * i, hang=hang)
        for r in range(rows if piece else 0):
            n = 3 + r % 2
            q = 2 * b / 3.4
            for k in range(n):
                x = (k - (n - 1) / 2) * q
                piece((min(b - 0.9, max(0.9 - b, x)), y - 0.2 + r * l / rows, 4.25 + 0.6 * (rows - 1 - r) + 0.3 * (k % 2)), 3.25, 5.5, 5, hang)


# ---------------------------------------------------------------------------------------------- Balance
def balance() -> Smith:
    s = Smith("balance")
    gold = M.steel(GOLD)
    days, nights = armoury(IVORY, "bow", GOLD), armoury(ONYX, "bow", GOLD, stars=STAR)
    plates = {part: Halves(days[part], nights[part], GOLD) for part in days}
    day, night, plate = days["lames"], nights["lames"], plates["lames"]
    hide = Halves(M.mail(IV_MAIL), M.mail(ON_HIDE))
    sun, moon = M.ember(SUN), M.ember(MOON)
    suit(s, hide, plates, gold, Halves(M.drape(DAY, GOLD), M.drape(NIGHT, GOLD, stars=STAR)))

    # helmet: scales on the comb, sun at the right temple, moon at the left
    helm(s, plate, gold)
    s.box("comb", "head", (-0.75, -9.75, -4.5), (0.75, -8.6, 4.5), gold, crest=True)
    # knight's visor: a cross of gold between two cheek plates leaves the eyes free
    s.box("visor", "head", (0.9, -2.8, -5.5), (5.0, 0.3, -4.4), plate, both=True)
    s.box("visor_bar", "head", (-0.67, -5.7, -5.8), (0.67, 0.4, -4.6), gold, without="s")
    s.box("scale_post", "head", (-0.5, -13.5, -0.5), (0.5, -9.6, 0.5), gold, crest=True)
    s.box("scale_beam", "head", (-6, -13.75, -0.4), (6, -12.75, 0.4), gold, crest=True)
    for g in (1, -1):
        s.box("scale_chain", "head", (g * 5.5 - 0.25, -12.8, -0.25), (g * 5.5 + 0.25, -10.5, 0.25), gold, crest=True)
        s.box("scale_pan", "head", (g * 5.5 - 1.5, -10.75, -1.5), (g * 5.5 + 1.5, -10, 1.5), gold, crest=True)
        s.box("scale_load", "head", (g * 5.5 - 0.75, -12, -0.75), (g * 5.5 + 0.75, -10.6, 0.75), Halves(sun, moon), crest=True)
    for a, l in ((-40, 3.5), (-75, 4.5), (-110, 3.5)):
        s.box("sun_ray", "head", (-5.75, -4.2 - l, -2.25), (-5.25, -4.2, -1.25), sun, (a + 20, 0, 0), (-5.5, -4.2, -1.75))
    s.box("sun_boss", "head", (-6.2, -5.4, -3), (-4.8, -2.9, -0.5), gold)
    s.box("moon", "head", (5.2, -8.75, 1.75), (5.95, -4, 3.25), moon)
    s.box("moon_low", "head", (5.1, -4.5, -0.5), (6.0, -3, 2.5), moon)
    s.box("moon_high", "head", (5.1, -9.75, 0.5), (6.0, -8.25, 2.5), moon)
    s.box("moon_boss", "head", (4.8, -5.4, -3), (6.2, -2.9, -0.5), gold)

    # chest: both halves meet in a gold line, taiji on the breast
    s.slot = "CHESTPLATE"
    s.box("emblem", "body", (-2.5, 0.4, -4.3), (2.5, 5.4, -4.3 + THIN), M.taiji(IVORY.at(0.7), ONYX.at(0.5), GOLD), only="n", hollow=True)
    s.box("collar", "body", (-4.6, -0.75, -3.4), (4.6, 0.5, 3.4), gold)

    # shoulders: sun wheel and moon crescent
    s.steps("pauldron", ARM, SHOULDER, day, gold)
    s.steps("spaulder", "left_arm", SHOULDER, night, gold)
    c = (-5.4, -0.6, 0)
    for a in (0, 45):
        s.box("wheel", ARM, (c[0] - 0.5 - a / 180, c[1] - 2, -2), (c[0] + 0.5, c[1] + 2, 2), gold, (a, 0, 0), c)
    s.box("wheel_core", ARM, (c[0] - 1.25, c[1] - 1, -1), (c[0] + 0.5, c[1] + 1, 1), M.jewel(SUN), (45, 0, 0), c)
    s.box("crescent", "left_arm", (4.8, -2.4, 1), (5.9, 1.2, 2.5), moon)
    s.box("crescent_low", "left_arm", (4.7, 0.6, -1.5), (6.0, 2.1, 1.75), moon)
    s.box("crescent_high", "left_arm", (4.7, -3.3, -1.5), (6.0, -1.8, 1.75), moon)
    s.box("star", "left_arm", (4.9, -1.1, -1.4), (5.9, -0.1, -0.4), moon, (45, 0, 0))

    # cloak: day and night with one medallion
    cloak(s, [Halves(M.cloth(DAY, hem=hem), M.cloth(NIGHT, hem=hem, stars=STAR), GOLD) for hem in (None, GOLD)], None, 4.4)
    s.box("medallion", "body", (-2.5, 2.5, 4.3), (2.5, 7.5, 4.3 + THIN), M.taiji(IVORY.at(0.7), ONYX.at(0.5), GOLD), only="s", hollow=True, hang=("cloak", 0))

    return s


def crown() -> Smith:
    """The balanced crown worn without a helmet (true_crown / royal_balance_crown)."""
    s = Smith("crown")
    s.slot = "CROWN"
    gold, fine = M.steel(GOLD), M.steel(GOLD, 1)
    s.box("band", "head", (-4.3, -10.3, -4.3), (4.3, -6.7, 4.3), gold)
    s.box("point_front", "head", (-1, -13.2, -4.3), (1, -10.2, -3.3), fine)
    s.box("point_front_tip", "head", (-0.5, -14.2, -4.3), (0.5, -13.2, -3.3), fine)
    s.box("point_corner", "head", (3.3, -12.2, -4.3), (4.3, -10.2, -3.3), fine, both=True)
    s.box("point_side", "head", (3.3, -12.7, -0.5), (4.3, -10.2, 0.5), fine, both=True)
    s.box("point_back", "head", (-1, -12.2, 3.3), (1, -10.2, 4.3), fine)
    s.box("point_back_corner", "head", (3.3, -11.2, 3.3), (4.3, -10.2, 4.3), fine, both=True)
    s.stone("gem", "head", (0, -8.5, -4.3), 0.9, fine, Halves(M.jewel(IVORY.at(0.9)), M.jewel(ONYX.at(0.6))), 0.2, turned=False)
    return s


SETS = {"balance": balance, "celestial": celestial, "living": living, "void": void}
