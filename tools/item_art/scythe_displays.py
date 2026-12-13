"""Write the first- and third-person hold of the five reaper scythes into models/item/*_scythe.json.

The scythes use Momik's original Blockbench models again (geo + textures from the project baseline, 13.12.2026);
this script only touches the hand transforms, every other display entry (gui, ground, fixed) stays as drawn.

Run from the repo root: python tools/item_art/scythe_displays.py [--assets DIR]

* First person (round 7, chosen by Momik): staff straight up out of the hand in the lower right, blade pointing
  forward away from the player; the original hold, a bit smaller and lower so the whole blade stays on screen.
* Third person (reaper guard): staff upright in front of the right half of the body, both hands on the staff
  (arm angles in client/weapon/WeaponArmPoses SCYTHE), blade over the head turned back to the left, so the face stays free.
"""
import argparse
import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[2] / "src/main/resources/assets/usless_mobs"
KINDS = ("sith", "voidbound", "balance", "celestial", "living")
FIRST_PERSON = {"rotation": [0, 0, 0], "translation": [0.5, -1, 0], "scale": [0.2, 0.2, 0.2]}
THIRD_PERSON = {"rotation": [39, -40, -9.5], "translation": [-2, -11, -5], "scale": [0.42, 0.42, 0.42]}


def mirrored(d):
    r = d["rotation"]
    return dict(d, rotation=[r[0], -r[1], -r[2]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", type=Path, default=ASSETS)
    a = ap.parse_args()
    for kind in KINDS:
        path = a.assets / "models/item" / f"{kind}_scythe.json"
        model = json.loads(path.read_text(encoding="utf-8"))
        disp = model.setdefault("display", {})
        disp["firstperson_righthand"] = FIRST_PERSON
        disp["firstperson_lefthand"] = mirrored(FIRST_PERSON)
        disp["thirdperson_righthand"] = THIRD_PERSON
        disp["thirdperson_lefthand"] = mirrored(THIRD_PERSON)
        path.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
        print(path.name)


if __name__ == "__main__":
    main()
