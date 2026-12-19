# Bild zu Block

Werkzeuge, die aus einem 6-Ansichten-Bogen (Vorne, Links, Hinten / Oben, Rechts, Unten) ein Würfelmodell
für Blockbench/GeckoLib und blockforge machen.

| Schritt | Datei | Was |
|---|---|---|
| 1 | `b2m_ref.py` | Bogen lesen: die 6 Ansichten als Masken finden, Projektion je Ansicht, Ausrichtung eines Netzes (24 Achsdrehungen + Feindrehung, Umriss-IoU) |
| 2 | (extern) | 3D-Netz: KI-Netz (z. B. TRELLIS.2 aus einer Ansicht) oder gestaltetes Teile-Modell (`beispiel_glutdrache/drache_ref3.py`) |
| 3 | `b2m_vox.py` | Netz (.glb/.obj) -> 1-px-Voxel -> gierige Würfel -> `voxel.geo.json` + Textur |
| 4 | `b2m_paint.py` | Bildfarben auf jede Würfelfläche projizieren (Tiefenpuffer je Ansicht, beste Ansicht je Texel, Farbklasse muss zum Material passen, je Material 5 Töne) |

Beispiel: `./bau_glutdrache.sh` baut den Glutdrachen eckig und rund aus Referenz 3 und importiert ihn in blockforge.

Kalibrierung (`kalib_*.json`): je Ansicht `su` = Bildpixel je Modellpixel, `ou`/`ov` = Bildpunkt des Modell-Ursprungs.
Ohne Kalibrierung wird die Modell-Box auf die Masken-Box gelegt.

Abhängigkeiten: numpy, scipy, pillow, trimesh (Schritt 3).
