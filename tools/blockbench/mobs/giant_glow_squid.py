"""Giant Glow Squid ("Riesen-Leuchtkalmar"), the bioluminescent deep-sea sibling of the giant squid.

Same rig, geometry and clips as giant_squid (Architeuthis build: bevelled mantle, rhomboid fins, ridged
eyes, beak, eight four-part arms and two feeding tentacles with hooked clubs), so every attack clip
(grab, ink = glow flash, attack = ram, hunt, hurt, death) keeps the timing GiantSquidEntity triggers.

Natural reference: deep-sea squids like Taningia danae (the largest bioluminescent squid, it blinds prey
with flashes from photophores on its arm tips) and Watasenia (firefly squid, glowing arm-tip lures).
Identity: dark deep-blue/teal skin (dorsal near-black, pale teal belly), turquoise photophore clusters on
back and flanks, one continuous light line plus a dotted photophore row along each flank, glowing sucker
rings, a cyan iris and bright lure tips on every arm and on both clubs (white-hot core, turquoise rings).
Everything that glows is in the glowmask; GiantGlowSquidEntity pulses the glow layer in game.
"""
from __future__ import annotations

from mobs import giant_squid as base

SPEC = {
    "name": "Giant Glow Squid", "name_de": "Riesen-Leuchtkalmar", "faction": "Living", "boss": True, "density": 2,
    "summary": "Leuchtender Riesenkalmar der Tiefsee und der grossen Unterwasserhöhlen: dunkel blaugrün mit "
               "türkisen Leuchtpunkten und Lockleuchten an den Armspitzen. Gleicher Bosskampf in drei Phasen wie der "
               "Riesenkalmar, aber mit Licht statt Tinte.",
    "abilities": ["Boss-Bewegung und drei Phasen wie der Riesenkalmar; Phasenwechsel mit blendender Lichtschockwelle",
                  "Lichtblitz: leuchtende Tinte, Leuchten, kurze Blindheit und Dunkelheit (Ankündigung)",
                  "Lockleuchten: wer den Kalmar ansieht, wird verlangsamt und herangezogen (wegschauen hilft)",
                  "Leuchtminen: leuchtende Kugeln, die bei Annäherung aufblitzen",
                  "Fangschuss mit Schnabelbiss, Tentakelschlag, Tentakelfeger, Strudel, Durchbruch, Rammstoss",
                  "Mahlstrom unter 12 % Leben; pulsierende Photophoren, in der Raserei flackernd"],
    "sounds": [], "triggers": ["lure", "mines", "slam", "sweep", "vortex", "breach", "grab", "crush", "roar", "ink"],
    "bones": base.bones, "clips": base.clips, "scale": 1.6, "bounds": (12, 5),
    "materials": base.squid_materials("giant_glow_squid"),
    "post_geo": base.finish, "details": base.SQUID_LIGHT, "min_contrast": base.CONTRAST,
}
