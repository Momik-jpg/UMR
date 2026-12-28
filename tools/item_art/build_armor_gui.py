#!/usr/bin/env python3
"""Paints the GUI art of the endgame armour: special hearts, ability icons and the icons of the guard effects.

    python3 tools/item_art/build_armor_gui.py [--repo .] [--preview out.png]

textures/gui/armor_hearts.png      one row per HeartTheme (9 x 11 px a heart, the top 2 px are the ornament), columns:
                                   frame, frame while blinking, fill for 1 / 2 / 3 / 4 health, gleam, unused
textures/gui/armor_abilities.png   one 20 x 20 icon per ArmorSet
textures/mob_effect/<guard>.png    18 x 18
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

W, H, TOP = 9, 11, 2
COLUMNS = 8
OUTLINE = {(1, 0), (2, 0), (6, 0), (7, 0), (0, 1), (3, 1), (5, 1), (8, 1), (0, 2), (4, 2), (8, 2), (0, 3), (8, 3),
           (0, 4), (8, 4), (1, 5), (7, 5), (2, 6), (6, 6), (3, 7), (5, 7), (4, 8)}
INSIDE = ([(x, 1) for x in (1, 2, 6, 7)] + [(x, 2) for x in (1, 2, 3, 5, 6, 7)] + [(x, y) for y in (3, 4) for x in range(1, 8)]
          + [(x, 5) for x in range(2, 7)] + [(x, 6) for x in (3, 4, 5)] + [(4, 7)])
# the crack of a heart that lost one of its health points, right half (3 of 4) and left half (1 of 4)
CRACK_RIGHT = [(6, 2), (5, 3), (6, 4)]
CRACK_LEFT = [(2, 2), (3, 3), (2, 4)]

# light, body, shade, deep, crack | frame lit, frame, frame dark | empty inside
THEMES = {
    "void": dict(fill=("f7b8ff", "c04be0", "8a27b8", "5a1486"), crack="2a0a44", frame=("6a4a96", "38225a", "1c1030"), empty="150a22",
                 ornament={(4, -1): "ff9cf5", (4, 0): "d23fd8", (3, 0): "5a3a86", (5, 0): "38225a", (1, -1): "4d3378", (7, -1): "4d3378", (4, 1): "8a27b8"}),
    "celestial": dict(fill=("ffffff", "8fdcff", "49aeea", "2478c0"), crack="154a86", frame=("ffe98a", "e0ae35", "97691a"), empty="2b2413",
                      ornament={(3, -2): "ffe98a", (4, -2): "fff7c8", (5, -2): "ffe98a", (4, 0): "fff7c8", (4, 1): "e0ae35"}),
    "living": dict(fill=("d6ffa0", "6fd74a", "3aa63a", "1f7034"), crack="124222", frame=("9c6f42", "6a4526", "3d2614"), empty="21160c",
                   ornament={(4, 0): "3f8a2e", (4, 1): "3f8a2e", (3, -1): "8fe05a", (2, -1): "5cb83e", (5, -2): "a8f070", (5, -1): "5cb83e", (6, -2): "5cb83e"}),
    "balance": dict(fill=("ffffff", "efe6d2", "cdbd9f", "a48f6c"), crack="6d5a3c", frame=("ffd76a", "c8922c", "7d5716"), empty="211c18",
                    dark=("7d7a92", "3f3c52", "2a2839", "191823"), dark_crack="0a090f",
                    ornament={(2, -1): "c8922c", (3, -1): "ffd76a", (4, -1): "fff0b0", (5, -1): "ffd76a", (6, -1): "c8922c", (4, 0): "ffd76a", (4, 1): "c8922c"}),
    "slime": dict(fill=("d8f6ff", "63b9ff", "357fe6", "2255b4"), crack="16346f", frame=("4f7fd0", "28488f", "152756"), empty="0e1833",
                  ornament={(3, -1): "ffd84f", (5, -1): "ffd84f", (4, -2): "fff0a0", (4, -1): "ffc93a", (3, 0): "e0a020", (4, 0): "ffd84f", (5, 0): "e0a020"}),
}


def rgb(code, alpha=255):
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def tone(x, y):
    """0 lit ... 3 deep: light from the top left, a rounded bottom edge."""
    if (x, y) in ((1, 2), (2, 1), (6, 1), (1, 1)):
        return 0
    if (x, y) in ((7, 3), (7, 4), (6, 5), (5, 6), (4, 7), (6, 4)):
        return 3
    if x + y >= 8 or (x, y) in ((2, 5), (3, 6), (7, 2)):
        return 2
    return 1


def heart_cells(theme):
    t = THEMES[theme]
    cells = [Image.new("RGBA", (W, H)) for _ in range(COLUMNS)]

    def put(cell, x, y, colour):
        cells[cell].putpixel((x, y + TOP), colour)

    lit, body, dark = t["frame"]
    for x, y in OUTLINE:
        code = lit if y == 0 or (x, y) in ((0, 1), (0, 2)) else dark if y >= 5 or x == 8 else body
        put(0, x, y, rgb(code))
        put(1, x, y, rgb("ffffff"))
    for x, y in INSIDE:
        put(0, x, y, rgb(t["empty"]))
        put(1, x, y, rgb(t["empty"]))
    for (x, y), code in t["ornament"].items():
        put(0, x, y, rgb(code))
        put(1, x, y, rgb(code))

    for health in range(1, 5):
        half = health <= 2
        for x, y in INSIDE:
            if half and x > 4:
                continue
            tones, crack = t["fill"], t["crack"]
            if "dark" in t and x > 4:
                tones, crack = t["dark"], t["dark_crack"]
            cracked = (health == 3 and (x, y) in CRACK_RIGHT) or (health == 1 and (x, y) in CRACK_LEFT)
            put(1 + health, x, y, rgb(crack if cracked else tones[tone(x, y)]))
    for x, y in INSIDE:
        if x + y in (6, 7):
            put(6, x, y, (255, 255, 255, 170))
    return cells


def hearts():
    sheet = Image.new("RGBA", (W * COLUMNS, H * len(THEMES)))
    for row, theme in enumerate(THEMES):
        for column, cell in enumerate(heart_cells(theme)):
            sheet.paste(cell, (column * W, row * H))
    return sheet


# ---- ability icons (16 x 16 in a 20 x 20 plate) and guard icons -----------------------------------------------------

ABILITIES = {
    # step through the rift: a figure on the right, its fading shape on the left
    "void": ("2c1c48", {"p": "e06bf0", "P": "ffc4ff", "d": "6a3a9c", "e": "452a6c"}, """
................
................
..........PPP...
...e......PpP...
..eee..d..PPP...
...e..ddd..p....
..eee..d..ppp...
.eeeee.d.ppppp..
..e.e.ddd.ppp...
..e.e..d..ppp...
..e.e.....p.p...
..........p.p...
..........p.p...
................
................
................"""),
    # falling star
    "celestial": ("24425f", {"g": "ffd75a", "G": "fff6c4", "o": "d99a2a", "b": "8fdcff", "B": "4fa8dc"}, """
................
.b..............
..bb............
..Bbb...........
...Bbb..........
....Bbb..g......
.....Bbb.g......
......BbgGg.....
.......gGGGg....
.....gggGGGggg..
.......oGGGo....
.......gGogG....
......go...og...
......o.....o...
................
................"""),
    # roots that close around something
    "living": ("20391f", {"r": "9c6f42", "R": "c4935c", "d": "5f3f22", "l": "7fdc4e", "L": "b8f57c"}, """
................
................
...Rr......rR...
..Rr..L..l..rR..
..Rr.Ll.....rR..
..Rrd......drR..
...Rrd....drR...
....Rr.ll.rR....
....Rr.Ll.rR....
...Rrd.ll.drR...
..Rrd..rr..drR..
..Rr.drRRrd.rR..
...rrrRddRrrr...
.....rd..dr.....
................
................"""),
    # the scales, one pan light, one dark
    "balance": ("3a3026", {"g": "ffd76a", "G": "fff0b0", "o": "b98326", "w": "fbf6ea", "k": "4a465f", "K": "7d7a92"}, """
................
.......GG.......
.......gg.......
..ggggggggggg...
..g....go...g...
.g.g...go..g.g..
.g.g...go..g.g..
wwwww..go.KKKKK.
.www...go..kkk..
.......go.......
.......go.......
.......go.......
......ggoo......
....gggggooo....
................
................"""),
    # the crown strikes the slime
    "slime": ("1c2f58", {"g": "ffd84f", "G": "fff2ac", "o": "d0901e", "r": "e0413f", "b": "63b9ff", "B": "357fe6", "l": "c4ecff"}, """
................
....G..G..G.....
....g.gGg.g.....
....ggggggg.....
....gorgrog.....
....ooooooo.....
................
.....b..b..b....
................
..l..........l..
.lb..llllll..bl.
.bBllbbbbbbllBb.
..BbbbbbbbbbbB..
...BBBBBBBBBB...
................
................"""),
}

GUARDS = {
    "shadow_form": ({"p": "a56be0", "P": "d9b0ff", "d": "6b3fa0", "D": "42246c", "e": "ff9cf5", "w": "ffffff"}, """
..................
......PPPPPP......
.....PppppppP.....
....PpppppppdP....
....PpppppppdD....
....PpewppewdD....
....PpeepeepdD....
....PpppppppdD....
....PppppppddD....
....PppppppddD....
...PpppppppddD....
...PpppppppddDD...
..PppppppppdddD...
..PpppPpppPpddD...
..Ppd..Ppd..PdD...
...d....d....D....
..................
.................."""),
    "star_shield": ({"g": "ffd75a", "G": "fff6c4", "o": "b98326", "b": "8fdcff", "B": "4fa8dc", "D": "2f6fa8"}, """
..................
..gggggggggggggg..
..gBBBBBBBBBBBDo..
..gBbbbbgbbbbBDo..
..gBbbbbgbbbbBDo..
..gBbbbgGgbbbBDo..
..gBggggGggggBDo..
..gBbggGGGggbBDo..
..gBbbgGGGgbbBDo..
..gBbbgGgGgbbBDo..
..gBbggbbbggbBDo..
...gBbbbbbbbBDo...
...gBbbbbbbbBDo...
....gBbbbbbBDo....
.....gBbbbBDo.....
......gBBBDo......
.......oooo.......
.................."""),
    "bark_skin": ({"r": "9c6f42", "R": "c4935c", "d": "5f3f22", "D": "3d2614", "l": "7fdc4e", "L": "b8f57c", "g": "3f8a2e"}, """
..................
...........Ll.....
..rrrrrrr.Lllg....
.RrRrrdrrrLlgrrd..
.RrRrddrrrrgrrdd..
.RrrrddrRrrrrrdD..
.RRrrddrRrrddrdD..
.RrrrrdrRrddDrdD..
.RrdrrdrRrdDdrdD..
.RrdrrrrrrdDdrdD..
.RrdRrrrrrddrrdD..
..RdRrrddrrrrdD...
..RrRrrddrRrrdD...
...RrrrddrRrdD....
....RrrddrrdD.....
.....RrrdrdD......
......dddDD.......
.................."""),
}


def art(text, palette):
    rows = text.strip("\n").split("\n")
    size = len(rows)
    image = Image.new("RGBA", (size, size))
    for y, row in enumerate(rows):
        if len(row) != size:
            raise ValueError(f"row {y} has {len(row)} pixels, expected {size}: {row}")
        for x, key in enumerate(row):
            if key != ".":
                image.putpixel((x, y), rgb(palette[key]))
    return image


def abilities():
    sheet = Image.new("RGBA", (20 * len(ABILITIES), 20))
    for i, (background, palette, text) in enumerate(ABILITIES.values()):
        plate = Image.new("RGBA", (20, 20), rgb("0c0c12", 235))
        for y in range(1, 19):
            for x in range(1, 19):
                edge = x in (1, 18) or y in (1, 18)
                base = rgb(background)
                shade = 1.45 if edge and (x == 1 or y == 1) else 0.6 if edge else 1.08 - y * 0.022
                plate.putpixel((x, y), tuple(min(255, round(c * shade)) for c in base[:3]) + (235,))
        for corner in ((0, 0), (19, 0), (0, 19), (19, 19)):
            plate.putpixel(corner, (0, 0, 0, 0))
        plate.alpha_composite(art(text, palette), (2, 2))
        sheet.paste(plate, (20 * i, 0))
    return sheet


def build():
    base = "src/main/resources/assets/usless_mobs/textures/"
    out = {base + "gui/armor_hearts.png": hearts(), base + "gui/armor_abilities.png": abilities()}
    for name, (palette, text) in GUARDS.items():
        out[f"{base}mob_effect/{name}.png"] = art(text, palette)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args(argv)
    images = build()
    for path, image in images.items():
        target = args.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target)
    if args.preview:
        sheet = Image.new("RGBA", (160, 130), (110, 140, 90, 255))
        for row, theme in enumerate(THEMES):
            cells = heart_cells(theme)
            for i, health in enumerate((4, 4, 4, 4, 4, 4, 3, 2, 1, 0)):
                sheet.alpha_composite(cells[0], (2 + i * 8, 4 + row * 13))
                if health:
                    sheet.alpha_composite(cells[1 + health], (2 + i * 8, 4 + row * 13))
        sheet.alpha_composite(abilities(), (2, 74))
        for i, (palette, text) in enumerate(GUARDS.values()):
            sheet.alpha_composite(art(text, palette), (2 + i * 22, 100))
        sheet.resize((960, 780), Image.NEAREST).save(args.preview)


if __name__ == "__main__":
    main()
