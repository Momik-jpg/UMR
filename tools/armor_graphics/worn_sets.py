"""The four worn sets: what each of them looks like. Kit in worn_smith.py, materials in worn_materials.py.

Every set has one eye-catcher, two different shoulders, a leather or cloth suit under its plates and one colour family
that runs from the boots to the helmet. Right and left are the wearer's.

    Void       horns, bat wings, crystals that break out of the right shoulder
    Celestial  halo with rays, feather wings that end in fire, a feather fan on the left shoulder
    Living     antlers, leaf hood and leaf cloak, a tree stump with mushrooms on the right shoulder
    Balance    ivory day and starry night in one suit, scales on the helmet, sun and moon on the shoulders
"""
from __future__ import annotations

import math

import worn_materials as M
from worn_materials import Flow, Halves, ramp
from worn_smith import THIN, Smith

ARM, LEG = "right_arm", "right_leg"

# ---------------------------------------------------------------------------------------------- colours
GOLD = Flow(ramp("3a1c06", "6e3a0c", "a8661a", "d6982c", "f2c448", "ffe486", "fff8d2"))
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
            ramp("7a6444", "aa9268", "d2be94", "ece0c0", "faf4e0", "fffcf2", "ffffff"),
            ramp("7e7a96", "aaa8c2", "cfcfe2", "eaeaf4", "f8f8fd", "ffffff", "ffffff"))
PLUME = Flow(ramp("7a1c06", "b83408", "e45a0c", "fb8420", "ffb048", "ffd884", "fff4d0"),
             ramp("8a5010", "c27c1c", "e8a430", "fac858", "ffe28e", "fff2c4", "ffffff"),
             ramp("8a86a2", "b4b2ca", "d8d8e8", "f0f0f8", "fbfbff", "ffffff", "ffffff"))
FIRE = Flow(ramp("8a2006", "d44a0c", "fa8a1e", "ffc048", "ffe48a", "fff6cc", "ffffff"))
CEL_HIDE = Flow(ramp("3a0e04", "661c06", "94340a", "c05814", "e2863a", "f8bc7c"),
                ramp("6a3a10", "96601e", "c08a38", "dcb05e", "f0d08e", "fcecc4"),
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
IV_HIDE = Flow(ramp("4a2c10", "74501f", "a07a3c", "c8a466", "e6cc98", "faeccc"))
ON_HIDE = Flow(ramp("07070f", "10101e", "1c1c32", "2c2c4a", "44446c", "70709c"))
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
    s.box("sleeve", ARM, (-3.3, -2.2, -2.35), (1.3, 5.3, 2.35), hide, both=True)
    s.box("bracer", ARM, (-3.42, 5, -2.5), (1.42, 9, 2.5), dark, both=True)
    s.round("waist", "body", 4.4, 2.65, 5.8, 10.6, dark)
    s.slot = "LEGGINGS"
    s.box("greave", LEG, (-2.35, -0.2, -2.35), (1.87, 9, 2.35), hide, both=True, without="d")
    # the wearer's own leg is wider than the shells there: covers that show while the legs are apart
    s.box("inseam", LEG, (1.5, -0.1, -2.3), (2.3, 9, 2.3), hide, both=True, without="wud")
    s.round("belt", "body", 4.75, 2.9, 9.7, 11.2, dark, 0.35)
    s.box("buckle", "body", (-1.5, 9.4, -3.5), (1.5, 11.5, -2.6), buckle, without="s")
    s.box("buckle_stone", "body", (-0.9, 9.9, -3.9), (0.9, 11, -3.3), stone, without="s")
    s.slot = "BOOTS"
    s.box("sabaton", LEG, (-2.6, 7, -2.6), (1.88, 11.3, 2.6), dark, both=True)
    s.box("sabaton_inside", LEG, (1.5, 7.1, -2.32), (2.32, 11.3, 2.32), dark, both=True, without="wud")
    s.box("toe", LEG, (-2.5, 9.9, -3.7), (1.86, 11.4, -2.4), hide, both=True, without="s")
    s.box("sole", LEG, (-2.75, 11.2, -4.2), (1.89, 12.12, 2.8), sole, both=True)


def helm(s: Smith, skin, rim, cheek=None):
    """Close helmet that leaves the face free. Above the brow it stays slim, a crown closes round it there."""
    s.slot = "HELMET"
    s.box("helm", "head", (-4.7, -8.75, -4.7), (4.7, -5.9, 4.7), skin)
    s.box("helm_back", "head", (-4.65, -6, -1.4), (4.65, -0.2, 4.65), skin)
    # with the head bent down one looks under it from behind, down to the hat layer of the skin
    s.box("neck_guard", "head", (-4.55, -0.4, 0.2), (4.55, 0.62, 4.55), skin, without="u")
    s.box("brow", "head", (-4.95, -6.5, -5.05), (4.95, -5.6, -4.3), rim)
    s.box("temple", "head", (4.4, -6.5, -4.6), (4.95, -5.6, 4.9), rim, both=True)
    s.box("nape", "head", (-4.95, -6.5, 4.3), (4.95, -5.6, 4.95), rim)
    s.box("cheek", "head", (4.35, -5.7, -4.85), (5.0, -1.3, -1.2), cheek or skin, both=True)
    s.box("cheek_rim", "head", (4.3, -1.7, -4.95), (5.1, -1.1, -1.1), rim, both=True)


def plates(s: Smith, steel, rim, hip=3):
    """Hip lames, knee cops, shin and forearm plates in the steel of the set."""
    s.slot = "LEGGINGS"
    lean = dict(rot=(0, 0, 7), about=(-2.3, -0.6, 0), both=True)
    for k in range(hip):
        y, h = 3.1 - 1.95 * k, 2.2
        s.box("hip", LEG, (-2.95 - 0.22 * k, y, -2.45 - 0.12 * k), (-2.1, y + h, 2.45 + 0.12 * k), steel, **lean)
        s.box("hip_rim", LEG, (-3.12 - 0.22 * k, y + h - 0.42, -2.6 - 0.12 * k), (-2.1, y + h, 2.6 + 0.12 * k), rim, **lean)
    s.box("thigh", LEG, (-1.8, 0.7, -2.95), (1.3, 3.8, -2.2), steel, (-4, 0, 0), (0, 0, -2.5), both=True, without="s")
    s.box("knee_strap", LEG, (-2.5, 4.75, -2.5), (1.8, 5.55, 2.5), rim, both=True)
    s.box("knee", LEG, (-1.9, 3.95, -3.15), (1.45, 6.3, -2.2), steel, both=True, without="s")
    s.slot = "BOOTS"
    s.box("cuff", LEG, (-2.8, 6.7, -2.8), (1.87, 7.5, 2.8), rim, both=True)
    s.box("shin", LEG, (-1.7, 7.4, -3.15), (1.25, 10.4, -2.5), steel, both=True, without="s")
    s.box("instep", LEG, (-2.2, 10.4, -4.05), (1.6, 11.35, -3.2), steel, both=True, without="s")
    s.box("ankle", LEG, (-2.72, 9.35, -2.72), (1.87, 10, 2.72), rim, both=True)
    s.slot = "CHESTPLATE"
    s.box("vambrace", ARM, (-4.0, 4.9, -1.9), (-3.2, 9.1, 1.9), steel, both=True)
    s.box("wrist", ARM, (-3.6, 8.5, -2.68), (1.55, 9.2, 2.68), rim, both=True)
    s.box("elbow", ARM, (-3.6, 4.75, -2.68), (1.55, 5.4, 2.68), rim, both=True)


# ---------------------------------------------------------------------------------------------- Void
def void() -> Smith:
    s = Smith("void")
    obs, dull, rim = M.steel(OBSIDIAN, -0.2, shine=1.2, sign="rune", inlay=AMETHYST), M.steel(OBSIDIAN, -1.0), M.steel(AMETHYST, 0.1, False, 0.8, 0, band="teeth")
    hide, dark = M.leather(VOID_HIDE, thread=(196, 120, 232), quilt=True), M.leather(VOID_HIDE, -0.7, thread=(170, 96, 210))
    gem, glowing = M.jewel(MAGENTA), M.ember(MAGENTA)
    suit(s, hide, dark, M.smooth(OBSIDIAN, -1.5), rim, gem)

    # helmet: horns that curl up beside the crown, burning eyes in the brow, a neck guard of splinters
    helm(s, M.steel(OBSIDIAN, -0.2, shine=1.2), rim, dull)
    s.box("eye", "head", (1.0, -6.3, -5.3), (3.2, -5.85, -4.9), glowing, (0, 0, -6), both=True, without="s")
    horn = by_part(lambda k, n: M.horn(HORN, k / n, (k + 1) / n))
    s.box("horn_root", "head", (4.5, -6.3, -1.7), (5.6, -3.4, 1.5), rim, both=True)
    ends = s.branch("horn", "head", (4.9, -4.9, 0), ((2.5, 2.5, 0, 78), (2.5, 2.3, -4, 50), (2.5, 2.0, -8, 22), (2.4, 1.65, -10, -4),
                                                  (2.2, 1.25, -8, -28), (1.7, 0.85, 0, -46)), horn, both=True)
    s.branch("horn_tip", "head", ends[-1], ((1.4, 0.5, 8, -56),), glowing, both=True)
    for z, l in ((-3.2, 2.6), (-0.4, 3.2), (2.4, 2.4)):
        s.branch("crest", "head", (0, -8.6, z), ((l * 0.55, 1.3, -24, 0), (l * 0.6, 0.7, -40, 0)),
                 by_part(lambda k, n: M.crystal(OBSIDIAN, MAGENTA, k / n, (k + 1) / n, 0.7)), crest=True)

    def splinter(p, side, w, l, lean, tilt, row):
        s.flat("splinter", "head", p, side, w, l, M.shard(OBSIDIAN if row else AMETHYST), lean, tilt)
    s.rows(4.6, 4.7, -4.6, 3, 2.3, splinter, "s", 1.9, 9, seed=3)
    s.rows(4.7, 2.0, -4.2, 2, 2.3, splinter, "we", 2.0, 9, middle=(0, 2.4), seed=4)

    # chest: obsidian chevrons round the stone, collar of splinters
    s.slot = "CHESTPLATE"
    s.round("breastplate", "body", 4.75, 2.85, -0.2, 6.3, dull)
    for k, (y, w) in enumerate(((0.3, 4.6), (2.3, 4.1), (4.3, 3.3))):
        z = -3.75 + 0.22 * k
        s.box("chevron", "body", (0.05, y, z), (w, y + 1.9, -2.7), obs, (0, 0, -14), (0, y + 1, -3), both=True, without="s")
        s.box("chevron_rim", "body", (0.0, y + 1.7, z - 0.18), (w + 0.1, y + 2.15, -2.7), rim, (0, 0, -14), (0, y + 1, -3), both=True, without="s")
    s.stone("heart", "body", (0, 3.1, -3.9), 1.15, rim, gem)
    s.box("spine", "body", (-2, 1.4, 2.6), (2, 8.4, 4.4), obs)
    s.box("spine_rim", "body", (-0.5, 1.0, 4.2), (0.5, 8.8, 4.9), rim)
    for r in range(3):
        for x in (-2.6, -0.87, 0.87, 2.6) if r % 2 == 0 else (-1.75, 0, 1.75):
            s.box("scale", "body", (x - 0.85, 5.9 + r * 1.15, -3.0 - 0.12 * (2 - r)), (x + 0.85, 7.5 + r * 1.15, -2.4), obs if (r + int(x * 3)) % 2 else dull,
                  (-7, 0, 0), (x, 5.9 + r * 1.15, -2.6), without="su")

    def collar(p, side, w, l, lean, tilt, row):
        s.flat("collar", "body", p, side, w, l, M.shard(AMETHYST if row == 0 else OBSIDIAN), lean + 14, tilt)
    s.rows(4.6, 2.9, -0.7, 2, 2.3, collar, "nswe", 1.9, 10, seed=5)

    # right shoulder: crystals break out of the lames. left shoulder: a horned lame with a fringe of splinters
    o = s.steps("pauldron", ARM, ((5.3, 1.6, 3.0, 1.8), (5.5, -0.1, 3.3, 1.9), (5.1, -2.0, 3.4, 2.1), (4.2, -3.2, 2.7, 1.4)), [dull, obs, obs, dull], rim)
    grow = by_part(lambda k, n: M.crystal(OBSIDIAN, MAGENTA, k / n, (k + 1) / n, 0.62))
    for p, r, l, a, b in (((-2.9, -3.0, 0.2), 2.3, 6.6, 4, -24), ((-1.2, -3.0, -1.5), 1.5, 3.9, 24, -8), ((-1.4, -3.0, 1.7), 1.6, 4.6, -26, -12),
                          ((-4.3, -2.0, -1.3), 1.4, 3.8, 16, -58), ((-4.5, -1.4, 1.5), 1.1, 2.8, -18, -72)):
        s.branch("crystal", ARM, p, ((l * 0.42, r, a, b), (l * 0.36, r * 0.74, a, b), (l * 0.3, r * 0.42, a, b)), grow)
    left = "left_arm"
    o = s.steps("spaulder", left, ((5.0, 1.0, 2.9, 1.8), (5.3, -0.9, 3.2, 2.1), (4.6, -2.9, 3.2, 2.2)), [obs, dull, obs], rim)
    for z, l in ((-1.7, 0.8), (1.6, 0.8), (0, 1.15)):
        s.branch("spike", left, (3.9, -1.8, z), ((1.9 * l, 1.6 * l, 0, 60), (1.7 * l, 1.15 * l, 0, 34), (1.6 * l, 0.7 * l, 0, 10)), horn)

    def fringe(p, side, w, l, lean, tilt, row):
        s.flat("fringe", left, p, side, w, l, M.shard(AMETHYST), lean, tilt)
    s.rows(2.6, 2.8, 2.4, 1, 2.6, fringe, "nse", 1.6, 10, middle=(1.9, 0), seed=8)

    # bat wings: arm, claw at the wrist, three fingers and the skin between them
    bone = M.horn(HORN.within(0.0, 1.6))
    root, arm = (-2.0, 4.0), (-40, -56)
    wrist = [reach(root, 8, a) for a in arm]
    wing(s, "wing_arm", (-1, -8.5, 5.2), (1, 0.5, 7.2), bone, (root, arm[0]), (root, arm[1]), span=(0.5, -8.5))
    wing(s, "wing_knuckle", (-1.15, -1.15, 5.1), (1.15, 1.15, 7.3), M.horn(HORN.at(0.3), rings=False), (wrist[0], 20), (wrist[1], 10))
    wing(s, "wing_claw", (-0.5, -4.4, 5.6), (0.5, -1, 6.6), glowing, (wrist[0], -8), (wrist[1], -28))
    fingers = ((16, -194, -84), (15, -189, -114), (12.5, -184, -144))
    for i, (l, fold, spread) in enumerate(fingers):
        for a, b, r in ((0, 0.55, 0.55), (0.5, 0.85, 0.4), (0.82, 1.0, 0.26)):
            wing(s, "wing_finger", (-r, -l * b, 6.0 + 0.16 * i - r / 2), (r, -l * a, 6.0 + 0.16 * i + r), M.horn(HORN, a, b), (wrist[0], fold), (wrist[1], spread))
    for i, (l, fold, spread, wide) in enumerate((*((*f, 31) for f in fingers), (9.5, -181, -172, 30))):
        z = 5.45 + 0.17 * i
        wing(s, "wing_skin", (-l * math.sin(math.radians(wide)) - 0.3, -l, z), (0, 0, z + THIN), M.membrane(WING, l, wide), (wrist[0], fold), (wrist[1], spread),
             only="ns", hollow=True, span=(1.0, -l))

    # legs and boots: lames, splinters behind the belt, claws
    plates(s, obs, rim)
    s.slot = "LEGGINGS"
    for x, l in ((-3.3, 3.4), (-2.2, 4.6), (2.2, 4.6), (3.3, 3.4)):
        s.flat("tasset", "body", (x, 10.8, -3.15), "n", 1.9, l, M.shard(AMETHYST), 6, -x * 2)
    s.flat("tasset", "body", (0, 11.2, -3.3), "n", 2.6, 5.6, M.shard(OBSIDIAN), 4)
    s.stone("knee_stone", LEG, (-0.22, 5.1, -3.2), 0.6, rim, gem, 0.3, both=True)
    s.slot = "BOOTS"
    for x in (-1.75, -0.4, 0.95):
        s.box("claw", LEG, (x - 0.42, 10.7, -5.0), (x + 0.42, 11.9, -4.0), M.horn(HORN, 0.2, 0.6, False), both=True, without="s")
        s.box("claw_tip", LEG, (x - 0.22, 11.3, -5.8), (x + 0.22, 11.95, -4.9), glowing, both=True, without="s")
    s.branch("heel", LEG, (-2.5, 8.6, 1.2), ((1.6, 1.1, 0, -50), (1.4, 0.6, 0, -30)), horn, both=True)
    return s


# ---------------------------------------------------------------------------------------------- Celestial
def celestial() -> Smith:
    s = Smith("celestial")
    white, soft, gold, fine = M.steel(HOLY, -0.5, sign="sun", inlay=GOLD), M.steel(HOLY, -1.0, shine=0.8), M.steel(GOLD, 0.2, sign="scroll"), M.steel(GOLD, 0.3, False, 0.9, 0, band="rope")
    hide, dark = M.leather(CEL_HIDE, 0.6, thread=(255, 214, 120), quilt=True), M.leather(CEL_HIDE, -0.6, thread=(250, 196, 96))
    gem, flame = M.jewel(FIRE), M.ember(FIRE)
    suit(s, hide, dark, M.leather(CEL_HIDE, -1.4, False), gold, gem)
    s.slot = "CHESTPLATE"

    # helmet: halo with rays behind the head, a fan of feathers at each temple
    plain = M.steel(HOLY, -0.5)
    bright = M.steel(GOLD, 0.3, False, 0.9, 0)
    helm(s, plain, fine, plain)
    m = (0, -8.2, 6.3)
    s.ring("halo", "head", m, 5.6, [22.5 * k for k in range(16)], 1.1, 0.7, gold)
    s.ring("halo_inner", "head", m, 4.6, [22.5 * k for k in range(16)], 0.4, 0.9, flame)
    for k in range(16):
        a, long = 22.5 * k, k % 2 == 0
        if 100 < a < 260:                                   # no rays towards the neck
            continue
        s.box("ray", "head", (-0.45, m[1] - 7.6 - long, m[2] - 0.3), (0.45, m[1] - 6.0, m[2] + 0.3), bright, (0, 0, a), m)
        s.box("ray_tip", "head", (-0.3, m[1] - 8.4 - 1.6 * long, m[2] - 0.22), (0.3, m[1] - 7.5 - long, m[2] + 0.22), flame, (0, 0, a), m)
    s.box("halo_arm", "head", (-0.5, -5.9, 4.6), (0.5, -4.9, 6.2), bright)
    for i, (l, a, y, z) in enumerate(((7.4, -58, -5.0, -2.2), (6.6, -82, -4.2, -1.8), (5.4, -106, -3.4, -1.4))):
        x = 5.35 + 0.16 * (2 - i)
        s.box("plume", "head", (x, y, z - 1.15), (x + THIN, y + l, z + 1.15), M.feather(PLUME, glow=FIRE), (a + 180, 0, -5), (x, y, z), both=True, only="we", hollow=True, span=(l, 0))
    s.box("plume_boss", "head", (4.8, -5.4, -3.3), (6.1, -2.8, -1.2), gold, both=True)
    s.box("plume_stone", "head", (5.9, -4.8, -2.8), (6.4, -3.4, -1.7), gem, both=True)
    s.box("comb", "head", (-0.6, -9.8, -4.6), (0.6, -8.6, 4.4), gold, crest=True)
    s.stone("brow_stone", "head", (0, -6.1, -5.1), 0.75, bright, gem, 0.3)

    # chest: white plates in gold, the sun on the breast, a mantle of feathers
    s.slot = "CHESTPLATE"
    s.round("breastplate", "body", 4.75, 2.85, -0.2, 6.3, soft)
    s.box("breast", "body", (0.25, 0.9, -3.6), (4.35, 5.2, -2.7), plain, (4, -6, 0), (2.2, 3, -3), both=True, without="s")
    s.box("breast_rim", "body", (0.1, 4.9, -3.75), (4.5, 5.4, -2.7), fine, (4, -6, 0), (2.2, 3, -3), both=True, without="s")
    s.box("keel", "body", (-0.45, 0.4, -3.85), (0.45, 6.6, -2.7), gold, without="s")
    s.round("chest_band", "body", 4.85, 2.98, 5.7, 6.4, fine)
    s.box("belly", "body", (-2.6, 6.5, -3.05), (2.6, 9.4, -2.5), white, without="s")
    for a in range(0, 360, 45):
        s.box("sun_ray", "body", (-0.35, 0.5, -4.25), (0.35, 1.7, -3.7), bright, (0, 0, a), (0, 3, -4), without="s")
    s.stone("sun", "body", (0, 3.0, -4.05), 1.15, gold, gem, 0.45)

    def mantle(p, side, w, l, lean, tilt, row):
        s.flat("mantle", "body", p, side, w, l, M.feather(HOLY if row < 1 else PLUME.within(0.45, 0.8)), lean + 12, tilt)
    s.rows(4.6, 2.9, -0.8, 2, 2.5, mantle, "nswe", 1.8, 10, seed=2)

    # right shoulder: gold in steps with a small sun. left shoulder: a fan of feathers
    s.steps("pauldron", ARM, ((5.2, 1.5, 3.0, 1.8), (5.4, -0.3, 3.3, 2.0), (4.9, -2.3, 3.4, 2.2), (3.9, -3.4, 2.6, 1.3)), [white, gold, white, gold], fine)
    c = (-5.6, -0.6, 0)
    s.ring("disc", ARM, c, 1.9, [45 * k for k in range(8)], 0.7, 0.8, gold, 0)
    for a in range(0, 360, 45):
        s.box("disc_ray", ARM, (c[0] - 0.25, c[1] - 3.3, -0.3), (c[0] + 0.25, c[1] - 2.0, 0.3), flame, (a + 22.5, 0, 0), c)
    s.box("disc_core", ARM, (c[0] - 0.5, c[1] - 1.0, -1.0), (c[0] + 0.5, c[1] + 1.0, 1.0), gem, (45, 0, 0), c)
    left = "left_arm"
    s.steps("spaulder", left, ((4.6, -1.0, 2.9, 1.9), (4.2, -2.9, 2.9, 2.1)), [white, gold], fine)
    for r, (y, l, n) in enumerate(((-2.6, 4.2, 4), (-1.2, 4.6, 5), (0.4, 4.6, 4))):
        for k in range(n):
            z = (k - (n - 1) / 2) * 1.45
            s.flat("fan", left, (4.7 - 0.25 * r, y, z), "e", 1.9, l, M.feather(PLUME.within(0.4, 0.95)), 30 - 9 * r, -z * 7)
    s.box("fan_boss", left, (4.1, -3.1, -1.2), (5.2, -1.4, 1.2), gold)

    # feather wings: arm and hand with three layers of feathers that end in fire
    root, arm, hand = (-2.0, 4.0), (-38, -58), (-178, -84)
    wrist = [reach(root, 7, a) for a in arm]
    s.box("wing_mount", "body", (-3, 2.4, 2.6), (3, 8, 4.9), gold)
    s.box("wing_mount_stone", "body", (-1, 4.2, 4.6), (1, 6.2, 5.3), gem, (0, 0, 45))
    wing(s, "wing_arm", (-1, -7.5, 5.2), (1, 0.5, 7), bright, (root, arm[0]), (root, arm[1]))
    wing(s, "wing_hand", (-0.9, -6.6, 5.3), (0.9, 0.5, 6.9), bright, (wrist[0], hand[0]), (wrist[1], hand[1]))
    flight = (("hand", 6, 12, -4, 80), ("hand", 4.8, 14, -6, 66), ("hand", 3.6, 14.5, -8, 53), ("hand", 2.4, 14, -9, 41), ("hand", 1.0, 13, -11, 30),
              ("arm", 6, 12, -12, 20), ("arm", 4.2, 10.5, -10, 12), ("arm", 2.4, 9, -8, 5), ("arm", 0.6, 7.5, -6, 0))
    middle = (("hand", 5.4, 8, -5, 72), ("hand", 3.6, 8.4, -7, 55), ("hand", 1.8, 8, -9, 38), ("hand", 0.2, 7.6, -11, 25), ("arm", 4.6, 6.8, -10, 13), ("arm", 2.4, 6, -8, 5))
    short = (("hand", 5.8, 4.4, -5, 74), ("hand", 4.2, 4.6, -7, 60), ("hand", 2.6, 4.6, -9, 45), ("hand", 1.0, 4.4, -11, 31), ("arm", 5.4, 4.2, -11, 16), ("arm", 3.6, 4, -9, 9),
             ("arm", 1.8, 3.8, -7, 3))
    layers = ((flight, 5.35, 3.4, 0.0, 1.0, FIRE), (middle, 6.45, 3.0, 0.35, 1.0, None), (short, 7.2, 2.4, 0.6, 1.0, None))
    for feathers, z, w, low, high, glow in layers:
        for i, (bone, t, l, fold, spread) in enumerate(feathers):
            at = [reach(root, t, arm[k]) if bone == "arm" else reach(wrist[k], t, hand[k]) for k in (0, 1)]
            zz = z + 0.1 * i
            wing(s, "wing_feather", (-w / 2, 0, zz), (w / 2, l, zz + THIN), M.feather(PLUME.within(-low / (1 - low), 1.0), 0.24, 0.62, glow), (at[0], fold), (at[1], spread),
                 only="ns", hollow=True, span=(l, 0))

    # legs and boots: tabard with an embroidered hem, small wings at the heels
    plates(s, white, fine)
    s.slot = "LEGGINGS"
    s.box("tabard", "body", (-1.8, 11.1, -3.35), (1.8, 17.2, -3.0), M.cloth(CEL_CLOTH, hem=GOLD), without="u")
    s.box("tabard_rim", "body", (-1.95, 10.9, -3.5), (1.95, 11.5, -2.9), fine)
    s.box("tail", "body", (-2.6, 11.0, 3.0), (2.6, 17.6, 3.35), M.cloth(CEL_CLOTH, hem=GOLD), without="u")
    s.stone("knee_stone", LEG, (-0.22, 5.1, -3.2), 0.6, bright, gem, 0.3, both=True)
    s.slot = "BOOTS"
    for i, (l, a) in enumerate(((3.6, 148), (3.2, 122), (2.6, 96))):
        x = -2.85 - 0.12 * (2 - i)
        s.box("heel_wing", LEG, (x, 8.9, 0.0), (x + THIN, 8.9 + l, 1.5), M.feather(PLUME), (a, 0, 8), (x, 8.9, 0.75), both=True, only="we", hollow=True, span=(l, 0))
    s.box("heel_boss", LEG, (-3.2, 8.3, 0), (-2.5, 9.5, 1.4), gold, both=True)
    return s


# ---------------------------------------------------------------------------------------------- Living
def living() -> Smith:
    s = Smith("living")
    wood, old, moss = M.bark(BARK, 0.5), M.bark(BARK, -0.4), M.moss(MOSS)
    hide, dark = M.leather(LIV_HIDE, 0.2, thread=(214, 190, 110), quilt=True), M.leather(LIV_HIDE, -0.6, thread=(190, 160, 90))
    pale, gem = M.bark(ANTLER, 0.8), M.jewel(LIFE)
    suit(s, hide, dark, M.bark(BARK, -1.0), wood, gem)

    # helmet: hood of moss and leaves, antlers with young leaves, a life crystal on the brow
    helm(s, moss, wood, moss)

    def hood(p, side, w, l, lean, tilt, row):
        s.flat("hood", "head", p, side, w, l, M.leaf(LEAF), lean, tilt)
    s.rows(4.65, 4.7, -5.8, 3, 2.7, hood, "s", 2.2, 10, seed=1)
    s.rows(4.75, 3.0, -5.8, 3, 2.6, hood, "we", 2.1, 10, middle=(0, 1.4), seed=2)
    for r, (z, l) in enumerate(((2.8, 3.0), (0.8, 3.0), (-1.2, 3.0), (-3.2, 2.8))):
        for x in (-3.4, -1.15, 1.15, 3.4) if r % 2 else (-2.3, 0, 2.3):
            s.box("cap", "head", (x - 1.3, -9.0 - 0.12 * r, z - 0.8), (x + 1.3, -9.0 - 0.12 * r + THIN, z - 0.8 + l), M.leaf(LEAF), (-8, 0, 0), (x, -9, z), only="u", hollow=True, crest=True)
    s.stone("brow_stone", "head", (0, -6.0, -5.1), 0.95, wood, gem, 0.35)
    s.box("antler_root", "head", (4.5, -6.2, -1.6), (5.7, -3.8, 1.2), wood, both=True)
    ends = s.branch("antler", "head", (5.0, -5.0, -0.2), ((2.0, 1.7, 0, 74), (2.8, 1.5, -6, 40), (3.2, 1.3, -10, 14), (2.8, 1.05, -6, -8), (2.0, 0.7, 6, -22)), pale, both=True)
    s.branch("tine", "head", ends[1], ((2.0, 0.95, 34, 34), (1.6, 0.6, 14, 18)), pale, both=True)
    s.branch("tine", "head", ends[2], ((2.2, 0.85, -30, 34), (1.5, 0.5, -10, 16)), pale, both=True)
    s.branch("tine", "head", ends[3], ((1.6, 0.6, 24, 30),), pale, both=True)
    for (x, y, z), side, t in ((ends[1], "n", 20), (ends[2], "e", -8), (ends[3], "n", -14)):
        s.flat("sprig", "head", (x, y - 0.1, z + (0.7 if side == "s" else -0.7 if side == "n" else 0)), side, 1.5, 2.4, M.leaf(LEAF), 12, t, both=True)
        s.rivet("bud", "head", (x, y, z), moss, 0.62, both=True)

    # chest: bark breastplate, roots cross round the glowing heart, collar of leaves
    s.slot = "CHESTPLATE"
    s.round("breastplate", "body", 4.75, 2.85, -0.2, 6.3, old)
    s.box("trunk", "body", (-2.6, 0.2, -3.5), (2.6, 6.2, -2.7), wood, without="s")
    s.stone("heart", "body", (0, 2.7, -4.1), 1.35, wood, gem)
    for side in (1, -1):
        for y, w, l, a in ((0.2, 1.2, 4.6, 128), (4.7, 1.1, 4.4, 62), (3.4, 0.8, 4.0, 96)):
            s.box("root", "body", (side * 4.4 - w / 2, y - l, -4.15 - 0.1 * (side > 0)), (side * 4.4 + w / 2, y, -3.1), wood if w > 1 else old, (0, 0, -side * a if a > 90 else -side * a), (side * 4.4, y, -3.6), without="s")

    def collar(p, side, w, l, lean, tilt, row):
        s.flat("collar", "body", p, side, w, l, M.leaf(LEAF), lean + 14, tilt)
    s.rows(4.6, 2.9, -0.8, 2, 2.6, collar, "nwe", 2.0, 10, seed=5)
    for x in (-2.7, -0.9, 0.9, 2.7):
        s.box("strip", "body", (x - 0.75, 6.4, -3.05), (x + 0.75, 9.6, -2.55), wood, without="s")

    # right shoulder: a stump with mushrooms. left shoulder: big leaves with a life crystal
    o = dict(rot=(0, 0, -10), about=(-1, -1, 0))
    s.box("stump", ARM, (-5.6, -3.2, -3.2), (0.3, 1.8, 3.2), wood, **o)
    s.box("stump_top", ARM, (-5.2, -3.6, -2.8), (-0.1, -3.1, 2.8), pale, **o)
    s.box("stump_moss", ARM, (-5.8, 1.0, -3.4), (0.4, 2.1, 3.4), moss, **o)
    s.box("stump_moss", ARM, (-5.85, -2.6, 1.0), (-2.6, -0.4, 3.45), moss, **o)
    for (x, z, h, w) in ((-3.6, -0.6, 2.6, 2.6), (-1.8, 1.4, 1.7, 1.9), (-4.7, 1.7, 1.2, 1.6), (-1.9, -1.8, 1.0, 1.5)):
        s.box("stalk", ARM, (x - 0.35 * w / 2, -3.5 - h, z - 0.35 * w / 2), (x + 0.35 * w / 2, -3.4, z + 0.35 * w / 2), M.smooth(CREAM), **o)
        s.box("mushroom", ARM, (x - w / 2, -4.2 - h, z - w / 2), (x + w / 2, -3.3 - h, z + w / 2), M.smooth(CAP, 0, CREAM), **o)
        s.box("mushroom_top", ARM, (x - w * 0.34, -4.7 - h, z - w * 0.34), (x + w * 0.34, -4.1 - h, z + w * 0.34), M.smooth(CAP, 0.6, CREAM), **o)
    s.box("bracket", ARM, (-6.6, -0.9, -2.4), (-5.3, -0.4, 0.4), M.smooth(CAP, -0.3, CREAM), **o)
    left = "left_arm"
    s.box("bough", left, (-0.6, -3.0, -2.8), (4.2, 0.6, 2.8), moss, (0, 0, 8), (1, -1, 0))

    def shoulder(p, side, w, l, lean, tilt, row):
        s.flat("shoulder", left, p, side, w, l, M.leaf(LEAF), lean + 8, tilt)
    s.rows(2.5, 2.9, -2.9, 3, 3.2, shoulder, "nse", 2.2, 14, middle=(1.8, 0), seed=8)
    grow = by_part(lambda k, n: M.crystal(MOSS, LIFE, k / n, (k + 1) / n, 0.5))
    for p, r, l, a, b in (((2.4, -2.8, 0.1), 1.8, 4.8, -4, 16), ((1.0, -2.8, -1.2), 1.2, 3.0, 20, -6), ((3.4, -2.4, 1.4), 1.2, 3.2, -20, 40)):
        s.branch("crystal", left, p, ((l * 0.45, r, a, b), (l * 0.36, r * 0.72, a, b), (l * 0.28, r * 0.4, a, b)), grow)

    # cloak: rows of leaves from green to autumn
    cloak(s, (M.moss(LEAF, -1.0),) * 2, lambda p, w, l, lean, hang: s.flat("leaf", "body", p, "s", w, l, M.leaf(LEAF), lean, hang=hang), 4.4)

    # legs and boots: bark lames, leaf skirt, roots over the feet
    plates(s, wood, moss)
    s.slot = "LEGGINGS"
    for x, l in ((-3.5, 3.6), (-2.1, 4.6), (-0.7, 5.2), (0.7, 5.0), (2.1, 4.6), (3.5, 3.6)):
        s.flat("skirt", "body", (x, 10.9, -3.05 - 0.09 * (int(abs(x) * 3) % 2)), "n", 1.9, l, M.leaf(LEAF.within(0.3, 0.75)), 7, -x * 1.5)
    s.slot = "BOOTS"

    def cuff(p, side, w, l, lean, tilt, row):
        s.flat("cuff_leaf", LEG, p, side, w, l, M.leaf(LEAF.within(0.05, 0.6)), lean, tilt, both=True)
    s.rows(2.2, 2.7, 7.3, 1, 2.1, cuff, "nsw", 1.5, 10, middle=(-0.45, 0), seed=9)
    for x, l in ((-1.8, 1.5), (-0.4, 1.9), (1.0, 1.4)):
        s.box("root_toe", LEG, (x - 0.45, 10.9, -3.9 - l), (x + 0.45, 11.95, -3.6), old, both=True, without="s")
    return s


CLOAK_JOINTS, CLOAK_BACK = (0.2, 8.8), 3.3        # height of the two hinges, and how far behind the spine they are


def cloak(s: Smith, lining, piece, half, rows=3):
    """Cloak of two swinging lengths that hang from the shoulders. piece(point, width, length, lean, hang) lays one tile."""
    for i, (y, l, b) in enumerate(((CLOAK_JOINTS[0], 8.6, half), (CLOAK_JOINTS[1], 8.2, half + 0.3))):
        hang = ("cloak", i)
        s.box("cloak", "body", (-b, y, CLOAK_BACK), (b, y + l + 0.2, CLOAK_BACK + 0.4), lining[i], only="nswe" + "d" * i, hang=hang)
        for r in range(rows if piece else 0):
            n = 5 + r % 2
            for k in range(n):
                q = 2 * b / 5
                x = min(b - 0.5, max(0.5 - b, -b + (k + 0.5 - 0.5 * (r % 2)) * q))
                w = [float(M.chance(k + 7 * r, i, 11 + j)) for j in range(3)]
                piece((x, y - 0.2 + r * l / rows, 3.75 + 0.16 * (rows - 1 - r) + 0.05 * (k % 2)), q * 1.25, 3.9 * (0.9 + 0.3 * w[0]), 4 + 5 * w[1], hang)


# ---------------------------------------------------------------------------------------------- Balance
def balance() -> Smith:
    s = Smith("balance")
    gold, fine = M.steel(GOLD, 0.1, sign="scroll"), M.steel(GOLD, 0.25, False, 0.9, 0, band="rope")
    day, night = M.steel(IVORY, -0.3, shine=0.9, sign="sun", inlay=GOLD), M.steel(ONYX, 0.2, shine=1.2, sign="moon", inlay=GOLD)
    plate = Halves(day, night, GOLD)
    dull = Halves(M.steel(IVORY, -0.6, shine=0.6), M.steel(ONYX, -0.5), GOLD)
    hide = Halves(M.leather(IV_HIDE, 0.6, thread=(255, 236, 180), quilt=True), M.leather(ON_HIDE, 0.4, thread=(170, 180, 255), quilt=True), GOLD)
    dark = Halves(M.leather(IV_HIDE, -0.3, thread=(255, 226, 160)), M.leather(ON_HIDE, -0.3, thread=(150, 160, 240)), GOLD)
    sun, moon = M.ember(SUN), M.ember(MOON)
    suit(s, hide, dark, Halves(M.leather(IV_HIDE, -1.4, False), M.leather(ON_HIDE, -1.2, False)), gold, Halves(M.jewel(SUN), M.jewel(MOON), GOLD))

    # helmet: a band of gold over the brow, scales on the comb, sun ray and moon horn at the temples
    # sun and moon only on the broad back of the helmet: the ornaments at the temples would cover them
    plain = Halves(M.steel(IVORY, -0.3, shine=0.9), M.steel(ONYX, 0.2, shine=1.2), GOLD)
    bright = M.steel(GOLD, 0.25, False, 0.9, 0)
    helm(s, M.by_width(plain.both, plate.both, 100), fine, plain)
    s.box("comb", "head", (-0.7, -9.9, -4.5), (0.7, -8.6, 4.5), gold, crest=True)
    s.box("scale_post", "head", (-0.4, -13.4, -0.4), (0.4, -9.8, 0.4), bright, crest=True)
    s.box("scale_beam", "head", (-6.2, -13.6, -0.45), (6.2, -12.8, 0.45), bright, crest=True)
    s.box("scale_finial", "head", (-0.8, -15.0, -0.8), (0.8, -13.4, 0.8), Halves(sun, moon), (0, 0, 45), crest=True)
    for g in (1, -1):
        s.box("scale_chain", "head", (g * 5.8 - 0.16, -12.8, -0.16), (g * 5.8 + 0.16, -10.6, 0.16), bright, crest=True)
        s.box("scale_pan", "head", (g * 5.8 - 1.7, -10.7, -1.7), (g * 5.8 + 1.7, -10.0, 1.7), gold, crest=True)
        s.box("scale_load", "head", (g * 5.8 - 0.8, -11.5, -0.8), (g * 5.8 + 0.8, -10.6, 0.8), Halves(sun, moon), crest=True)
    for k, (a, l) in enumerate(((-62, 4.4), (-84, 5.0), (-106, 4.4), (-128, 3.4))):
        s.box("sun_ray", "head", (-5.55, -4.4 - l, -2.4), (-5.05, -4.2, -1.5), bright, (a + 30, 0, 0), (-5.3, -4.3, -1.8))
        s.box("sun_ray_tip", "head", (-5.45, -5.4 - l, -2.2), (-5.15, -4.2 - l, -1.7), sun, (a + 30, 0, 0), (-5.3, -4.3, -1.8))
    s.box("sun_boss", "head", (-6.0, -5.5, -3.0), (-4.8, -3.1, -0.6), gold)
    s.box("sun_eye", "head", (-6.3, -4.9, -2.4), (-5.8, -3.7, -1.2), M.jewel(SUN))
    s.ring("moon", "head", (5.4, -5.2, 0.6), 0, [-150 + 20 * k for k in range(10)], lambda t: 0.35 + 1.5 * math.sin(math.pi * min(1, max(0, t))), 0.6,
           M.arc(MOON, (0, -5.2, 0.6), 3.4, 1.9), 0, outer=3.4)
    s.box("moon_boss", "head", (4.8, -5.5, -3.0), (6.0, -3.1, -0.6), gold)
    s.box("moon_eye", "head", (5.8, -4.9, -2.4), (6.3, -3.7, -1.2), M.jewel(MOON))

    # chest: both halves meet in a gold line, taiji on the breast
    s.slot = "CHESTPLATE"
    s.round("breastplate", "body", 4.75, 2.85, -0.2, 6.3, dull)
    s.box("breast", "body", (0.2, 0.9, -3.55), (4.4, 5.4, -2.7), plate, (4, -6, 0), (2.2, 3, -3), both=True, without="s")
    s.box("breast_rim", "body", (0.1, 5.1, -3.7), (4.5, 5.6, -2.7), fine, (4, -6, 0), (2.2, 3, -3), both=True, without="s")
    s.round("chest_band", "body", 4.85, 2.98, 5.8, 6.5, fine)
    s.box("emblem_back", "body", (-1.9, 1.0, -4.1), (1.9, 4.8, -3.2), gold, (0, 0, 45), (0, 2.9, -3.7), without="s")
    s.box("emblem", "body", (-2.4, 0.5, -4.3), (2.4, 5.3, -4.3 + THIN), M.taiji(IVORY.at(0.7), ONYX.at(0.45), GOLD), only="n", hollow=True)
    for r in range(3):
        for x in (-2.6, -0.87, 0.87, 2.6) if r % 2 == 0 else (-1.75, 1.75):
            s.box("scale", "body", (x - 0.85, 6.4 + r * 1.05, -3.0 - 0.12 * (2 - r)), (x + 0.85, 7.9 + r * 1.05, -2.4), plate, (-7, 0, 0), (x, 6.4 + r, -2.6), without="su")
    s.box("collar", "body", (-4.6, -1.0, -3.0), (4.6, 0.4, 3.2), Halves(M.cloth(DAY, 3), M.cloth(NIGHT, 3), GOLD))
    s.box("collar_rim", "body", (-4.75, 0.2, -3.15), (4.75, 0.75, 3.35), fine)

    # shoulders: sun wheel and moon crescent
    s.steps("pauldron", ARM, ((5.1, 1.5, 3.0, 1.8), (5.3, -0.4, 3.3, 2.1), (4.7, -2.5, 3.3, 2.3), (3.7, -3.5, 2.5, 1.2)), [day, day, day, gold], fine)
    s.steps("spaulder", "left_arm", ((5.1, 1.5, 3.0, 1.8), (5.3, -0.4, 3.3, 2.1), (4.7, -2.5, 3.3, 2.3), (3.7, -3.5, 2.5, 1.2)), [night, night, night, gold], fine)
    c = (-5.7, -0.4, 0)
    s.ring("wheel", ARM, c, 2.2, [45 * k for k in range(8)], 0.75, 0.8, gold, 0)
    for a in range(0, 360, 45):
        s.box("wheel_ray", ARM, (c[0] - 0.28, c[1] - 3.9, -0.35), (c[0] + 0.28, c[1] - 2.4, 0.35), sun, (a, 0, 0), c)
    s.box("wheel_core", ARM, (c[0] - 0.5, c[1] - 1.1, -1.1), (c[0] + 0.5, c[1] + 1.1, 1.1), M.jewel(SUN), (45, 0, 0), c)
    s.ring("crescent", "left_arm", (5.7, -0.4, 0), 0, [20 + 25 * k for k in range(10)], lambda t: 0.5 + 1.9 * math.sin(math.pi * t), 0.8, M.arc(MOON, (0, -0.4, 0), 3.4, 2.4), 0, outer=3.4)
    for y, z in ((-1.4, -1.1), (0.6, -1.9), (-0.3, -0.2)):
        s.box("star", "left_arm", (5.42, y - 0.35, z - 0.35), (6.22, y + 0.35, z + 0.35), moon, (45, 0, 0))

    # cloak: day and night with one medallion
    cloak(s, [Halves(M.cloth(DAY, 1.7, hem=hem), M.cloth(NIGHT, 1.7, hem=hem, stars=STAR), GOLD) for hem in (None, GOLD)], None, 4.4)
    hang = ("cloak", 0)
    s.box("medallion", "body", (-2.3, 2.6, 3.9), (2.3, 7.2, 3.9 + THIN), M.taiji(IVORY.at(0.7), ONYX.at(0.5), GOLD), only="s", hollow=True, hang=hang)

    # legs and boots
    plates(s, plate, fine)
    s.slot = "LEGGINGS"
    s.box("tabard", "body", (-2.1, 11.1, -3.35), (2.1, 17.0, -3.0), Halves(M.cloth(DAY, hem=GOLD), M.cloth(NIGHT, hem=GOLD, stars=STAR), GOLD), without="u")
    s.box("tabard_rim", "body", (-2.25, 10.9, -3.5), (2.25, 11.5, -2.9), fine)
    s.stone("knee_stone", LEG, (-0.22, 5.1, -3.2), 0.6, bright, Halves(M.jewel(SUN), M.jewel(MOON)), 0.3, both=True)
    return s


def crown() -> Smith:
    """The balanced crown worn without a helmet (true_crown / royal_balance_crown)."""
    s = Smith("crown")
    s.slot = "CROWN"
    gold, fine = M.steel(GOLD, 0.2), M.steel(GOLD, 0.4, False, 0.9, 0)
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
