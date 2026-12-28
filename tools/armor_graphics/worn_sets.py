"""The four worn sets: what each of them looks like. Kit in worn_smith.py, materials in worn_materials.py.

Few large shapes that read at a glance: one eye-catcher, two different shoulders, one stone on the breast, and one colour
family that runs from the boots to the helmet. Right and left are the wearer's.

    Void       horns, bat wings, crystals that break out of the right shoulder
    Celestial  halo with rays, feather wings that end in fire, feathers on the left shoulder
    Living     antlers, leaf cloak, a tree stump with mushrooms on the right shoulder
    Balance    ivory day and starry night in one suit, scales on the helmet, sun and moon on the shoulders
"""
from __future__ import annotations

import math

import worn_materials as M
from worn_materials import Flow, Halves, ramp
from worn_smith import THIN, Smith

ARM, LEG = "right_arm", "right_leg"

# ---------------------------------------------------------------------------------------------- colours
GOLD = Flow(ramp("4a1e04", "8a4408", "c47a10", "eeb224", "fdd44a", "ffec90", "fffce0"))
OBSIDIAN = Flow(ramp("02030c", "070b28", "0e1646", "1a2a72", "2f49a8", "5f80dc", "b4ccff"),
                ramp("06020f", "10062a", "210d47", "3a1874", "602cae", "9a5cec", "ecd2ff"),
                ramp("12031a", "2c0838", "500f5e", "7e1f88", "b03ab0", "e672e0", "ffe4fc"))
AMETHYST = Flow(ramp("0c1238", "1f2c74", "3a52b4", "5e7ee2", "92b0ff", "cfdeff", "ffffff"),
                ramp("1c0c40", "3c1c80", "6638be", "9460ec", "be94ff", "e4d0ff", "ffffff"),
                ramp("40063c", "7c1274", "bc2eac", "ec5cd8", "ff98ec", "ffd0f8", "ffffff"))
VOID_HIDE = Flow(ramp("060612", "0e1026", "1a1c40", "2a2c5e", "404482", "646cae"),
                 ramp("0c0618", "1a0e30", "2c1a4c", "42286c", "5e3e92", "8a68c0"),
                 ramp("160618", "2c0e32", "481a50", "682a72", "904498", "c074c4"))
MAGENTA = Flow(ramp("3c0644", "7c1088", "bc24c4", "ee50ec", "ff92f8", "ffd4fc", "ffffff"))
HORN = Flow(ramp("0a0716", "181030", "2c2050", "463676", "6a589c", "a494cc", "e8defc"),
            ramp("1e0a36", "3a1666", "5e289c", "8a46cc", "b678ee", "dcb4ff", "fbf0ff"),
            ramp("4a0850", "8a168e", "cc34c8", "f468ea", "ffa0f4", "ffd4fa", "ffffff"))
WING = Flow(ramp("080820", "10103a", "1c1c5c", "2e2c84", "4a48b0", "7c7ade", "c4c4ff"),
            ramp("180a34", "2e1460", "4c2292", "7038c4", "9a60e8", "c498ff", "ecdcff"),
            ramp("3e0a48", "74187c", "b030ae", "e254d6", "ff8cee", "ffc0f8", "fff0ff"))

HOLY = Flow(ramp("5e3410", "966020", "c88e34", "e8ba58", "f8dc8c", "fff2c4", "ffffff"),
            ramp("6c6a78", "a09ca6", "c8c6cc", "e6e4e4", "f6f4f0", "ffffff", "ffffff"),
            ramp("5a6c94", "8ea2c8", "b4c6e2", "d6e2f2", "edf4fd", "ffffff", "ffffff"))
PLUME = Flow(ramp("7a1c06", "b83408", "e45a0c", "fb8420", "ffb048", "ffd884", "fff4d0"),
             ramp("8a5010", "c27c1c", "e8a430", "fac858", "ffe28e", "fff2c4", "ffffff"),
             ramp("8a86a2", "b4b2ca", "d8d8e8", "f0f0f8", "fbfbff", "ffffff", "ffffff"))
FIRE = Flow(ramp("8a2006", "d44a0c", "fa8a1e", "ffc048", "ffe48a", "fff6cc", "ffffff"))
CEL_HIDE = Flow(ramp("3a0e04", "661c06", "94340a", "c05814", "e2863a", "f8bc7c"),
                ramp("6a4420", "a07438", "d0a05c", "ecc88c", "f8e0b4", "fff4dc"),
                ramp("7a6448", "a68e6a", "ccb894", "e6d8ba", "f6eed8", "fffaee"))
CEL_CLOTH = Flow(ramp("7a2a08", "b04a10", "de7a20", "f6a844", "ffd080", "ffeabc"),
                 ramp("a07830", "cca24c", "ecc874", "fbe2a2", "fff2cc", "fffbea"), lo=0.28, hi=0.56)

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
LIV_HIDE = Flow(ramp("160a06", "2c160c", "482616", "683c24", "8c5a3a", "bc8a62"),
                ramp("20180a", "3a2e14", "5a4a22", "7c6a36", "a29054", "ccbc86"))
LIFE = Flow(ramp("04402e", "0c7c50", "20bc78", "56eca0", "a2ffc8", "dcfff0", "ffffff"))
CAP = Flow(ramp("4a0a08", "8a1610", "c4281a", "ea4a2e", "ff8060", "ffc4ac"))
CREAM = Flow(ramp("6a5438", "a08a64", "ccb890", "eadcb8", "fbf4dc", "ffffff"))

IVORY = Flow(ramp("6a4412", "a2701e", "d09c38", "ecc464", "fae29a", "fff4cc", "ffffff"),
             ramp("7e6c4a", "ac9a72", "d4c49c", "eee2c4", "fbf5e2", "fffdf4", "ffffff"),
             ramp("8a8474", "b6b0a0", "dcd8cc", "f4f2ea", "fefdfa", "ffffff", "ffffff"))
ONYX = Flow(ramp("030308", "0a0a14", "141424", "222238", "383854", "64648c", "acacd4"),
            ramp("040616", "0c1030", "181e54", "28327c", "4450ac", "7a88dc", "c8d2ff"),
            ramp("0a0a30", "18185c", "2a2a90", "4444c4", "6c6cec", "a4a4ff", "e4e4ff"))
DAY = Flow(ramp("8a5210", "bc7e22", "e2aa42", "f6cc70", "ffe6a4", "fff6d6"),
           ramp("a89878", "ccbc98", "e8dcbc", "f8f0da", "fffaf0", "ffffff"), lo=0.18, hi=0.6)
NIGHT = Flow(ramp("02020a", "060818", "0c1030", "16204e", "263674", "4a60a8"),
             ramp("0a0a34", "161660", "262690", "3c3cbc", "5e5ee0", "9494ff"), lo=0.18, hi=0.75)
STAR = Flow(ramp("4a60c0", "8ea8f4", "d6e4ff", "ffffff"))
IV_HIDE = Flow(ramp("5a3c1c", "8c6a3c", "bc9862", "dcc090", "f0dcb8", "fdf2dc"))
ON_HIDE = Flow(ramp("07070f", "10101e", "1c1c32", "2c2c4a", "44446c", "70709c"))
SKY = Flow(ramp("0e2a56", "1f5296", "2f78c0", "4a9ad8", "68b4ee", "a6dcfe", "f4fcff"))
SPACE = Flow(ramp("040208", "0a0514", "160c26", "241440"))
TEAL = Flow(ramp("0b2a30", "155a5c", "2ea89c", "7ee8d4", "c0fff0"))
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


def suit(s: Smith, hide, dark, sole, buckle, stone):
    """Leather worn under the plates: sleeves, waist, trousers, belt and boots."""
    s.slot = "CHESTPLATE"
    s.box("sleeve", ARM, (-3.25, -2.25, -2.25), (1.25, 5.25, 2.25), hide, both=True)
    s.box("bracer", ARM, (-3.5, 5, -2.5), (1.5, 9.25, 2.5), dark, both=True)
    s.box("waist", "body", (-4.25, 5.75, -2.5), (4.25, 10.5, 2.5), dark)
    s.slot = "LEGGINGS"
    s.box("greave", LEG, (-2.35, -0.2, -2.35), (1.87, 9, 2.35), hide, both=True, without="d")
    # the wearer's own leg is wider than the shells there: covers that show while the legs are apart
    s.box("inseam", LEG, (1.5, -0.1, -2.3), (2.3, 9, 2.3), hide, both=True, without="wud")
    s.box("belt", "body", (-4.75, 9.5, -2.85), (4.75, 11.25, 2.85), dark)
    s.box("buckle", "body", (-1.5, 9.25, -3.5), (1.5, 11.5, -2.6), buckle, without="s")
    s.box("buckle_stone", "body", (-0.75, 9.75, -3.9), (0.75, 11, -3.3), stone, without="s")
    s.slot = "BOOTS"
    s.box("sabaton", LEG, (-2.6, 7, -2.6), (1.88, 11.3, 2.6), dark, both=True)
    s.box("sabaton_inside", LEG, (1.5, 7.1, -2.32), (2.32, 11.3, 2.32), dark, both=True, without="wud")
    s.box("toe", LEG, (-2.5, 9.5, -4), (1.86, 11.4, -2.4), dark, both=True, without="s")
    s.box("sole", LEG, (-2.75, 11.2, -4.25), (1.89, 12.12, 2.8), sole, both=True)


def helm(s: Smith, skin, rim):
    """Helmet that leaves the face free. Above the brow it stays slim, a crown closes round it there."""
    s.slot = "HELMET"
    s.box("helm", "head", (-4.7, -8.75, -4.7), (4.7, -5.9, 4.7), skin)
    s.box("helm_back", "head", (-4.65, -6, -1.4), (4.65, -0.2, 4.65), skin)
    # with the head bent down one looks under it from behind, down to the hat layer of the skin
    s.box("neck_guard", "head", (-4.55, -0.4, 0.2), (4.55, 0.62, 4.55), skin, without="u")
    s.box("brow", "head", (-5, -6.75, -5), (5, -5.5, 5), rim)
    s.box("cheek", "head", (4.35, -5.7, -4.85), (5.0, -1, -1.2), skin, both=True)


def plates(s: Smith, steel, rim):
    """Hip, knee, shin and forearm plates in the steel of the set."""
    s.slot = "LEGGINGS"
    lean = dict(rot=(0, 0, 7), about=(-2.3, -0.6, 0), both=True)
    s.box("hip", LEG, (-3.25, -0.5, -2.75), (-2.1, 4, 2.75), steel, **lean)
    s.box("hip_rim", LEG, (-3.5, 3.5, -3), (-2.1, 4.25, 3), rim, **lean)
    s.box("knee", LEG, (-2, 4, -3.2), (1.5, 6.5, -2.2), steel, both=True, without="s")
    s.slot = "BOOTS"
    s.box("cuff", LEG, (-2.9, 6.75, -2.9), (1.87, 7.75, 2.9), rim, both=True)
    s.slot = "CHESTPLATE"
    s.box("vambrace", ARM, (-4, 5.25, -2), (-3.2, 8.5, 2), steel, both=True)
    s.box("wrist", ARM, (-3.75, 8.4, -2.75), (1.6, 9.4, 2.75), rim, both=True)


# ---------------------------------------------------------------------------------------------- Void
def void() -> Smith:
    s = Smith("void")
    obs, dull, rim = M.steel(OBSIDIAN, stars=(SPACE, MAGENTA, TEAL)), M.steel(OBSIDIAN, -1), M.steel(AMETHYST)
    hide, dark = M.leather(VOID_HIDE, 0, MAGENTA), M.leather(VOID_HIDE, -1)
    gem, glowing = M.jewel(MAGENTA), M.ember(MAGENTA)
    suit(s, hide, dark, M.smooth(OBSIDIAN, -2), rim, gem)

    # helmet: horns that curl up beside the crown, spikes on the comb
    helm(s, obs, rim)
    horn = by_part(lambda k, n: M.horn(HORN, k / n, (k + 1) / n))
    s.box("horn_root", "head", (4.5, -6.5, -1.75), (5.75, -3.25, 1.75), rim, both=True)
    ends = s.branch("horn", "head", (5.0, -4.9, 0), ((3.2, 2.5, 0, 70), (3.4, 2.0, -6, 30), (3.2, 1.5, -8, -8)), horn, both=True)
    s.branch("horn_tip", "head", ends[-1], ((2.2, 1.0, 0, -44),), glowing, both=True)
    for z, l in ((-3, 2.25), (0, 3), (3, 2.25)):
        s.box("crest", "head", (-0.75, -8.6 - l, z - 0.75), (0.75, -8.5, z + 0.75), M.crystal(OBSIDIAN, MAGENTA, glow=0.6), (-18, 0, 0), (0, -8.6, z), crest=True)

    # chest: two plates under a stone
    s.slot = "CHESTPLATE"
    s.box("breastplate", "body", (-4.75, -0.25, -2.85), (4.75, 6.25, 2.85), dull)
    s.box("breast", "body", (0, 0.5, -3.75), (4.5, 4.75, -2.7), obs, (0, 0, -12), (0, 3, -3), both=True, without="s")
    s.box("breast_rim", "body", (0, 4.5, -4), (4.5, 5.25, -2.7), rim, (0, 0, -12), (0, 3, -3), both=True, without="s")
    s.stone("heart", "body", (0, 3, -4), 1.25, rim, gem)
    s.box("spine", "body", (-2, 1.5, 2.6), (2, 8.25, 4.4), obs)

    # right shoulder: crystals. left shoulder: a horn
    s.steps("pauldron", ARM, ((5.0, 0.0, 3.25, 2.5), (4.6, -3.0, 3.0, 3.25)), obs, rim)
    grow = by_part(lambda k, n: M.crystal(OBSIDIAN, MAGENTA, k / n, (k + 1) / n, 0.5))
    for p, r, l, a, b in (((-2.75, -2.75, 0.2), 2.25, 6.0, 4, -22), ((-1.2, -2.75, -1.5), 1.5, 3.5, 20, -4), ((-4.2, -1.8, 1.2), 1.5, 4.0, -20, -56)):
        s.branch("crystal", ARM, p, ((l * 0.55, r, a, b), (l * 0.5, r * 0.6, a, b)), grow)
    left = "left_arm"
    s.steps("spaulder", left, ((5.0, 0.0, 3.25, 2.5), (4.6, -3.0, 3.0, 3.25)), obs, rim)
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
    plates(s, obs, rim)
    s.slot = "LEGGINGS"
    for x, l in ((-2.5, 4.5), (2.5, 4.5)):
        s.flat("tasset", "body", (x, 11, -3.1), "n", 2.75, l, M.shard(AMETHYST), 6, -x * 2)
    s.flat("tasset", "body", (0, 11.2, -3.4), "n", 3, 6, M.shard(OBSIDIAN), 4)
    s.slot = "BOOTS"
    for x in (-1.6, 0.8):
        s.box("claw", LEG, (x - 0.5, 10.75, -5.5), (x + 0.5, 11.9, -4), M.horn(HORN, 0.6, 1.0), both=True, without="s")
    return s


# ---------------------------------------------------------------------------------------------- Celestial
def celestial() -> Smith:
    s = Smith("celestial")
    white, soft, gold = M.steel(HOLY, facets=True, rays=GOLD), M.steel(HOLY), M.steel(GOLD)
    hide, dark = M.leather(CEL_HIDE, 0, GOLD), M.leather(CEL_HIDE, -1)
    gem, flame = M.jewel(SKY), M.ember(FIRE)
    suit(s, hide, dark, M.smooth(CEL_HIDE, -2), gold, gem)

    # helmet: halo with rays behind the head, two feathers at each temple
    helm(s, white, gold)
    m = (0, -8.2, 6.25)
    s.ring("halo", "head", m, 5.5, [45 * k for k in range(8)], 1.25, 0.75, gold)
    for a, l in ((-90, 2), (-45, 2), (0, 3.5), (45, 2), (90, 2)):
        s.box("ray", "head", (-0.5, m[1] - 6 - l, m[2] - 0.25), (0.5, m[1] - 5.9, m[2] + 0.25), flame, (0, 0, a), m)
    s.box("halo_arm", "head", (-0.5, -5.9, 4.6), (0.5, -4.9, 6.2), gold)
    for i, (l, a, y, z) in enumerate(((7.5, -58, -4.6, -2.2), (6, -88, -3.6, -1.6))):
        x = 5.6 - 0.3 * i
        s.box("plume", "head", (x, y, z - 1.25), (x + THIN, y + l, z + 1.25), M.feather(PLUME, FIRE), (a + 180, 0, -5), (x, y, z), both=True, only="we", hollow=True, span=(l, 0))
    s.box("plume_boss", "head", (4.8, -5.25, -3.25), (6.2, -2.75, -0.75), gold, both=True)
    s.box("comb", "head", (-0.75, -9.75, -4.5), (0.75, -8.6, 4.5), gold, crest=True)

    # chest: white plates in gold, the sun on the breast
    s.slot = "CHESTPLATE"
    s.box("breastplate", "body", (-4.75, -0.25, -2.85), (4.75, 6.25, 2.85), soft)
    s.box("breast", "body", (0.25, 0.75, -3.6), (4.4, 5, -2.7), white, both=True, without="s")
    s.box("chest_band", "body", (-5, 5, -3.9), (5, 6.25, 3.1), gold)
    s.box("collar", "body", (-4.6, -0.75, -3.4), (4.6, 0.5, 3.4), gold)
    s.stone("sun", "body", (0, 3.0, -4), 1.25, gold, gem)

    # right shoulder: a sun. left shoulder: feathers
    s.steps("pauldron", ARM, ((5.0, 0.0, 3.25, 2.5), (4.6, -3.0, 3.0, 3.25)), white, gold)
    c = (-5.4, -0.6, 0)
    for a in (0, 45):
        s.box("disc", ARM, (c[0] - 0.5 - a / 180, c[1] - 1.75, -1.75), (c[0] + 0.5, c[1] + 1.75, 1.75), gold, (a, 0, 0), c)
    s.box("disc_core", ARM, (c[0] - 1.25, c[1] - 0.75, -0.75), (c[0] + 0.5, c[1] + 0.75, 0.75), gem, (45, 0, 0), c)
    left = "left_arm"
    s.steps("spaulder", left, ((4.6, -3.0, 3.0, 3.25),), white, gold)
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

    # legs and boots: tabard with a golden hem
    plates(s, white, gold)
    s.slot = "LEGGINGS"
    s.box("tabard", "body", (-1.75, 11.1, -3.35), (1.75, 17.25, -3.0), M.cloth(CEL_CLOTH, hem=GOLD), without="u")
    s.box("tail", "body", (-2.5, 11.0, 3.0), (2.5, 17.5, 3.35), M.cloth(CEL_CLOTH, hem=GOLD), without="u")
    return s


# ---------------------------------------------------------------------------------------------- Living
def living() -> Smith:
    s = Smith("living")
    wood, old, moss = M.bark(BARK), M.bark(BARK, -1), M.moss(MOSS)
    hide, dark = M.leather(LIV_HIDE, 0, MOSS), M.leather(LIV_HIDE, -1)
    pale, gem = M.bark(ANTLER), M.jewel(LIFE)
    suit(s, hide, dark, M.bark(BARK, -2), wood, gem)

    # helmet: moss, antlers with a leaf, a life crystal on the brow
    helm(s, moss, wood)
    for r, z in enumerate((2.4, 0, -2.4)):
        for x in (-3, 0, 3) if r % 2 else (-2, 2):
            s.box("cap", "head", (x - 1.75, -9.1 - 0.3 * r, z - 1.2), (x + 1.75, -9.1 - 0.3 * r + THIN, z + 2.8), M.leaf(LEAF), (-8, 0, 0), (x, -9, z), only="u", hollow=True, crest=True)
    s.stone("brow_stone", "head", (0, -6.1, -5), 0.75, wood, gem)
    s.box("antler_root", "head", (4.5, -6.25, -1.75), (5.75, -3.75, 1.25), wood, both=True)
    ends = s.branch("antler", "head", (5.0, -5.0, -0.2), ((3.0, 1.75, 0, 66), (4.0, 1.5, -6, 22), (3.5, 1.0, 0, -12)), pale, both=True)
    s.branch("tine", "head", ends[0], ((3.0, 1.0, 40, 26),), pale, both=True)
    s.branch("tine", "head", ends[1], ((3.0, 1.0, -30, 40),), pale, both=True)
    s.flat("sprig", "head", (ends[1][0], ends[1][1] + 0.4, ends[1][2] - 0.9), "n", 2.25, 3, M.leaf(LEAF), 12, 12, both=True)

    # chest: bark, roots round the glowing heart
    s.slot = "CHESTPLATE"
    s.box("breastplate", "body", (-4.75, -0.25, -2.85), (4.75, 6.25, 2.85), old)
    s.box("trunk", "body", (-2.75, 0.25, -3.5), (2.75, 6, -2.7), wood, without="s")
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

    # legs and boots: bark plates, leaf skirt, roots over the feet
    plates(s, wood, moss)
    s.slot = "LEGGINGS"
    for x, l in ((-3, 4), (0, 5.5), (3, 4)):
        s.flat("skirt", "body", (x, 11, -3.1 - 0.3 * (x == 0)), "n", 3, l, M.leaf(LEAF.within(0.3, 0.75)), 7, -x * 1.5)
    s.slot = "BOOTS"
    for x in (-1.6, 0.8):
        s.box("root_toe", LEG, (x - 0.5, 10.75, -5.5), (x + 0.5, 11.95, -3.9), old, both=True, without="s")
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
    day, night = M.steel(IVORY, facets=True), M.steel(ONYX, facets=True)
    plate = Halves(day, night, GOLD)
    dull = Halves(M.steel(IVORY, -1), M.steel(ONYX, -1), GOLD)
    hide = Halves(M.leather(IV_HIDE, 0, GOLD), M.leather(ON_HIDE, 0, MOON), GOLD)
    dark = Halves(M.leather(IV_HIDE, -1), M.leather(ON_HIDE, -1), GOLD)
    sun, moon = M.ember(SUN), M.ember(MOON)
    suit(s, hide, dark, Halves(M.smooth(IV_HIDE, -2), M.smooth(ON_HIDE, -2)), gold, Halves(M.jewel(SUN), M.jewel(MOON)))

    # helmet: scales on the comb, sun at the right temple, moon at the left
    helm(s, plate, gold)
    s.box("comb", "head", (-0.75, -9.75, -4.5), (0.75, -8.6, 4.5), gold, crest=True)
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
    s.box("breastplate", "body", (-4.75, -0.25, -2.85), (4.75, 6.25, 2.85), dull)
    s.box("breast", "body", (0.25, 0.75, -3.6), (4.4, 5, -2.7), plate, both=True, without="s")
    s.box("chest_band", "body", (-5, 5, -3.9), (5, 6.25, 3.1), gold)
    s.box("emblem", "body", (-2.5, 0.4, -4.3), (2.5, 5.4, -4.3 + THIN), M.taiji(IVORY.at(0.7), ONYX.at(0.5), GOLD), only="n", hollow=True)
    s.box("collar", "body", (-4.6, -0.75, -3.4), (4.6, 0.5, 3.4), gold)

    # shoulders: sun wheel and moon crescent
    layers = ((5.0, 0.0, 3.25, 2.5), (4.6, -3.0, 3.0, 3.25))
    s.steps("pauldron", ARM, layers, day, gold)
    s.steps("spaulder", "left_arm", layers, night, gold)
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

    # legs and boots
    plates(s, plate, gold)
    s.slot = "LEGGINGS"
    s.box("tabard", "body", (-2, 11.1, -3.35), (2, 17.0, -3.0), Halves(M.cloth(DAY, hem=GOLD), M.cloth(NIGHT, hem=GOLD, stars=STAR), GOLD), without="u")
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
