# Bild zu Block

Werkzeuge, die aus einem 6-Ansichten-Bogen (Vorne, Links, Hinten / Oben, Rechts, Unten) ein Würfelmodell
für Blockbench/GeckoLib und blockforge machen.

| Schritt | Datei | Was |
|---|---|---|
| 1 | `b2m_ref.py` | Bogen lesen: die 6 Ansichten als Masken finden, Projektion je Ansicht, Ausrichtung eines Netzes (24 Achsdrehungen + Feindrehung, Umriss-IoU) |
| 2 | (extern) | 3D-Netz: KI-Netz (z. B. TRELLIS.2 aus einer Ansicht) oder gestaltetes Teile-Modell (`beispiel_glutdrache/drache_ref3.py`) |
| 2b | `tsr_run.py`, `b2m_fit.py` | KI-Netz aus einer Ansicht (TripoSR auf der CPU), auf den Bogen ausrichten, in Modellpixel skalieren, `--sym` spiegelt die besser gesehene Hälfte |
| 3 | `b2m_vox.py` | Netz (.glb/.obj) -> 1-px-Voxel -> gierige Würfel -> `voxel.geo.json` + Textur; `--carve bogen --kalib k.json` schnitzt alles weg, was in Vorne/Seite/Hinten ausserhalb des Umrisses liegt |
| 4 | `b2m_paint.py` | Bildfarben auf jede Würfelfläche projizieren (Tiefenpuffer je Ansicht, beste Ansicht je Texel, Farbklasse muss zum Material passen, je Material 5 Töne) |

| Prüfen | `b2m_diff.py` | Umriss-IoU je Ansicht + Differenzbild (blau fehlt, rot zu viel), Flughaut nur an deckenden Texeln |
| Feinabgleich | `b2m_opt.py` | verschiebt ganze Knochen-Äste (Kopf, Beine, Schwanz, Flügel) per Koordinatenabstieg auf die beste IoU; `--sym` spiegelt _r/_l. Ergebnis als JSON, der Generator wendet es an (`off_ref3.json`) |

Regeln aus dem Glutdrachen: Flughaut als Dreiecksfächer, jede Ecke 3D aus Vorne (x, y) und Seite (z, y) gemessen,
statt einer Ausgleichsebene; Beine im Feinabgleich nie in y verschieben (Füsse bleiben am Boden) und den Abstand
zwischen den Beinen von Auge prüfen (die IoU belohnt zusammengeklebte Beine).

Beispiel: `./bau_glutdrache.sh` baut den Glutdrachen eckig und rund aus Referenz 3 und importiert ihn in blockforge.

Kalibrierung (`kalib_*.json`): je Ansicht `su` = Bildpixel je Modellpixel, `ou`/`ov` = Bildpunkt des Modell-Ursprungs.
Ohne Kalibrierung wird die Modell-Box auf die Masken-Box gelegt.

Abhängigkeiten: numpy, scipy, pillow, trimesh (Schritt 3).

Erfahrung Glutdrache (Referenz 3): TripoSR trifft die Seitenansicht gut, rät aber die Flügelspannweite und das Geweih
von vorne falsch (nur eine Ansicht als Eingabe). Das Teile-Modell bleibt klar besser;
das KI-Netz taugt als Massvorlage für Rumpf, Hals und Schwanz. TripoSR braucht torch (PyPI), omegaconf, einops,
transformers<4.50 und den Klon von VAST-AI-Research/TripoSR (torchmcubes durch skimage ersetzt, rembg optional).

Bemalung: Die Projektion der Bildfarben (`b2m_paint.py`) macht Schuppen im Viewer dunkel und fleckig, weil jeder
Texel den Bildpixel samt Schatten und Kantenlinie übernimmt. Für den Glutdrachen ist die eigene Bemalung des
Generators (Grundton je Material, Licht je Fläche) sauberer; `bau_glutdrache.sh` projiziert nur noch mit `PROJ=1`.
Von der Seite zählt mehr als der Umriss: gefächerte Zehen (4 Krallen sichtbar), schmale Unterbeine mit Gelenk,
Schuppenringe am Hals.


Aussehen wie die Referenz (Blender): `b2m_blender.py <ordner> <präfix> front,side,right,back,top,iso 24` mit
`BEVEL=0.2 WSTR=0.25 SUN=1.5 TRANSP=1 FIT=1` rendert die Würfel mit weich abgerundeten Kanten (Bevel 0.2 px), weichem
Licht und Bodenschatten; `b2m_blender.py` braucht `pip install bpy`. `b2m_bogen.py <ordner> <präfix> bogen.png`
setzt die sechs Ansichten zu einem Bogen wie die Referenz zusammen. Der Generator gibt jedem Knochen weiches
Licht über das ganze Teil (`SOFT=1`, Ellipsoid je Knochen) statt nur je Fläche. Versuch verworfen: runde Teile aus
1-px-Schichten (`VOX=1`), im Viewer streifig.

## 1:1 direkt aus dem Bild (`b2m_hull.py`)

Schnitzt das Modell aus den vier Seitenansichten (vorne, links, rechts, hinten) als Visual Hull mit 0.5 px
Voxeln und bemalt jede sichtbare Fläche mit der Farbe der Ansicht, die sie sieht (Tiefentest, Kanten mit dem
nächsten Pixel innerhalb des Umrisses, damit kein Hintergrundweiss einfliesst).

    python3 b2m_hull.py referenz3.png out --kalib beispiel_glutdrache/kalib_4ansichten.json \
      --fluegel beispiel_glutdrache/fluegel_hull.json --vorlage <teile>/intern.json --dil 1.5 --seitenzone 53.5

- `--vorlage`: ein Teile-Modell (intern.json) begrenzt den Hull, sonst wachsen in schrägen Ansichten Klötze
  zwischen Geweih, Zacken und Flügeln. Zacken/Geweih (Material horn/glut) bleiben dünn, orange Bildpixel nur dort.
- `--seitenzone`: ab diesem z zählen nur die Seitenansichten (Schwanzzange öffnet von der Seite senkrecht, hinten seitlich;
  sonst schneidet der Hull sie weg).
- `--fluegel`: Flughaut als dünne Fläche x = f(y, z), aus Gelenkpunkten ausgeglichen, belegt genau dort, wo die
  Seitenansicht Flügel zeigt; der Hull-Klotz in den Flügelzonen fällt weg.
- Rendern mit `FLAT=0.85 WSTR=0.1 SUN=0.5 TRANSP=1 FIT=1 b2m_blender.py`, weil die Texturen das Licht des Bildes
  schon enthalten.

Grenze: Der Glutdrachen-Bogen zeigt die Flughaut von der Seite UND von vorne flach. Eine Fläche kann nicht beide
Ansichten treffen; das Werkzeug richtet sie nach der Seitenansicht aus, von vorne wirken die Flügel dann schmaler.
