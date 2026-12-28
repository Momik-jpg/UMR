# UMR – aktive Projekt-Wahrheit

Neu geschrieben am 27. November 2026, zuletzt aktualisiert am 27. Dezember 2026. Kurz halten (unter 300 Zeilen): Hier steht nur der **aktuelle** Stand. Arbeitsschritte und Status der Mobs stehen in [UMR_BLOCKBENCH_NEUAUFBAU_PLAN.md](UMR_BLOCKBENCH_NEUAUFBAU_PLAN.md), nicht hier.

Das vollständige bisherige Journal (2529 Zeilen, Juni bis November 2026) liegt unverändert unter [archive/2026-q4/UMR_ACTIVE_PROJECT_STATE_JOURNAL_bis_2026-11-27.md](archive/2026-q4/UMR_ACTIVE_PROJECT_STATE_JOURNAL_bis_2026-11-27.md). Belege und Kandidaten von dort liegen ausserhalb des Repos in `Desktop\Projekte\UMR-Archiv\2026-11-27\` (siehe `MANIFEST.csv`).

## Vor jeder Arbeit

```powershell
python tools/verify_umr_project_truth.py
git branch --show-current
git status --short
```

- Basis ist `main`. Der frühere Arbeitsbranch `feature/corrupted-silverfish-v3` (Worktree `slime/.worktrees/corrupted-silverfish-v3`) ist seit 08.12.2026 über PR #2 in `main` gemergt.
- Version (Entwicklungsstand): Minecraft 1.20.1, Forge 47.4.16, GeckoLib 4.8.4 (`mods.toml`: `[4.8.4,4.9)`), TerraBlender 3.0.1.10, Curios 5.10.0; Gradle-Wrapper 8.14.8, ForgeGradle 6.0.54.
- Die öffentliche Alpha 3 verlangt nur GeckoLib `[4.8.3,4.9)` und nennt in ihrer `INSTALLATION.txt` 4.8.3. GeckoLib 4.8.4 läuft also mit Alpha 3 und mit dem Entwicklungsstand; ab dem nächsten Build aus `main` ist 4.8.4 Pflicht.
- Uncommittete Arbeit nie zurücksetzen oder überschreiben. Verworfenes wird archiviert, nicht gelöscht.
- Den Minecraft-Client nicht ohne Rückfrage bei Andrin starten, neu laden oder schliessen (Regel «Noch nicht neu starten» aus dem Oktober).

## Richtung

- Ab 27.11.2026 gilt: Runtime-Modelle sind nur noch **Blockbench-Cuboid-Modelle** (GeckoLib) oder Java-JSON. Das löst die frühere Tripo-Mesh-Pipeline-Entscheidung ab. Details und Styleguide im Plan.
- Neue Tripo-, Mesh- oder Bild-zu-3D-Kandidaten werden nicht mehr erzeugt.

## Aktiver Corrupted Silverfish

- Renderer: `CorruptedSilverfishRenderer.createRenderer` liefert `CorruptedSilverfishCuboidRenderer` (GeckoLib-Cuboid).
- Aktiv: Animation V08, Geometrie V07, Textur `silverfish_v06.png`. Prüfer-Signatur: 23 Bones, 69 Cubes, 414 Quads, 828 Dreiecke, Textur 256 × 128, Scale 0,90, Death 44 Ticks.
- Menschlich freigegeben (Belege im Archiv-Journal): Augen V06 («So passt es»), Rückenformation A, Biss («Der Biss passt»), Death-Endpose von A («Passt so»). Keine Freigabe für ganze Form im Client.
- Das frühere Tripo-Mesh (101,723 Dreiecke, 4096 × 4096 Textur, `corrupted_silverfish.mesh/.png/.geo/.animation`) wurde am 30.11.2026 auf Andrins Anweisung entfernt; das Spiel hat es nicht mehr geladen. Der Prüfer meldet `legacy_tripo_mesh=removed` und schlägt fehl, falls es wieder als Ressource auftaucht. `CorruptedSilverfishRenderer` ist nur noch die Factory.

## Übrige Mobs (Laufzeit heute, Stand 27.11.2026 abends)

Alle übrigen Mobs laufen als **Blockbench-Cuboid-Modelle (GeckoLib)** aus dem Toolkit `tools/blockbench/` (ein Modul pro Mob unter `tools/blockbench/mobs/`, Build mit `python tools/blockbench/build_mob.py <id> --install`). Texturen: HD-Dichte 2 mit Codex-Materialstudie (`Modelle/Blockbench/<id>/material/`), auf 32 Farben quantisiert, binäres Alpha, optional Glowmask.

- `BlockbenchMobRenderer` (Massstab, Schatten in `ClientModEvents`): living_boss 2,0 · frost_stray · coral_drowned · octopus · witch_boss · helping_allay · living_squid 0,7 · giant_squid und giant_glow_squid 1,6 · living_glow_squid 0,55 · living_polar_bear · living_axolotl · living_ocelot 1,2 · living_bat · rooted_husk · living_strider (Texturvarianten `_cold`/`_saddled`) · living_panda (eine Textur pro Gen) · living_cod, living_salmon, living_pufferfish. Jungtiere werden halb so gross gezeichnet. Der Kopf folgt dem Blick, wenn der Mob `umrHeadLook()` setzt (alle Clips müssen dafür die Kopfdrehung enthalten).
- Eigene GeckoLib-Renderer mit denselben Toolkit-Assets: living_llama (`LivingLlamaRenderer`: Fellfarbe als Texturvariante, Kisten nur mit Kiste, Vlies-Überzug verschwindet nach dem Scheren, Karawanen-Decke `decor_*` als zweiter Durchgang in Teppichfarbe getönt; `GeoBone#setHidden` versteckt auch die Kinder, darum danach `setChildrenHidden(false)`), living_tropical_fish, web_cave_spider (0,7), void_reaper, soul_endermite, king_schleim (Krone verbatim, UV auf normierter Ecke 60/64..1 für `KingSlimeCrownUv`), celestial_slime.
- Gangarten ohne Rutschen: `python tools/blockbench/audit_ground_speed.py` misst, wie schnell die aufgesetzten Füsse eines Clips den Boden wegschieben. Dieser Wert steht als `umrClipGroundSpeed` im Mob, `UmrGait` spielt den Clip dann passend zur echten Geschwindigkeit ab. Neue Laufclips mit `plant_walk` aus `tools/blockbench/mobs/_fk_gait.py` bauen; `tools/tests/test_ground_speed.py` vergleicht Clip und Java.
- Slimes Runde 2 (2026-12-01, von Andrin gewählt): King = K1 (128×128-Atlas, eigene Bones face/eyes/mouth, Sternen-Textur, Krone unverändert mit eigener Textur), Celestial = C1 (128×128, Glowmask-Layer im `CelestialSlimeRenderer`). Freigegebene King-Textur liegt in `Grafiken/entity/king_slime_geo.png`; Kandidaten und Installer im Claude-Scratchpad `slimev2/`.
- Vanilla-Slime-Renderer: blauer_schleim, ender_schleim.

Pflichtprüfungen nach jedem Mob-Build: Gate (`asset_gate.py`, läuft im Build), `python tools/blockbench/audit_rest_offsets.py` (Clips dürfen die Ruherotation nicht doppelt enthalten, GeckoLib addiert sie; Module mit vollen Posen setzen `clips_absolute`), `python tools/blockbench/audit_clip_timing.py` (jede Spur endet am Clipende; der Build normalisiert kurze Zyklen automatisch), danach Client-QA `tools/visual_qa/run-blockbench-qa-batch.ps1`.

Testlage am 09.12.2026: CI (`.github/workflows/build.yml`) ist auf `main` grün (Lauf zu `e5e8f6b`, 08.12.2026): Wahrheitsprüfung `UMR_PROJECT_TRUTH_PASS`, `pytest` mit 440 bestanden und 16 übersprungen (Testpfade laut `pytest.ini`: `tools/tests`, `tools/armor_graphics/tests`, `tools/item_art/tests`, `tools/umr_core/tests`), danach `./gradlew clean build` erfolgreich. Die früher bekannten roten Tests in `armor_graphics`, `item_art` und `umr_core` laufen dort nicht mehr rot. Übersprungen werden Tests, die lokale Belegdumps brauchen (z. B. die Silberfisch-v07-Plattenprüfung). Eine archivierte Parametrisierung bleibt in `legacy_pipeline_tests.txt` geparkt, siehe `tools/tests/README_LEGACY_TESTS.md`. Entschieden 03.12.2026 («Schleim passt»): Die Schleime im Spiel sind freigegeben. `test_approved_slime_textures` hält die Laufzeittexturen (Blau, Gold, Ender, King K1 mit Krone, Celestial C1 mit Glowmask) per SHA-256 fest; die alte Pixel-Art in `Grafiken/entity` ist nicht mehr die Referenz.

`BackgroundVisualQa` und `ReleaseAuditQa` sind Entwicklungs-Treiber, nur ausserhalb von Production und mit `umr.qa.*`-Properties aktiv. Die Gecko-Pilotrenderer gibt es nicht mehr.

## Bereinigung 30.11.2026 («entferne alle unnötigen Dateien, dazu gehören alle Tripo-Modelle»)

- Mod-JAR 1.0.0: 22,5 MB → 7,5 MB (altes Silberfisch-Tripo-Mesh, verwaiste Assets wie `carnivoret_scythe.geo.json`, `carnivoret_base`, elf 3D-Item-Vorlagen, `trophy_base/trophy_slime`).
- Entfernt aus Git (wiederherstellbar über die Historie, Stand davor `ff7678a`): alle Tripo-Exporte in `Modelle/Exports`, `tools/mob_tripo`, `tools/living_boss_tripo`, `tools/corrupted_silverfish_v3`–`v5`, `tools/ocelot_direct`, `tools/umr_studio`, `tools/web_cave_spider_v2`, Tripo-Teile von `tools/armor_graphics`, die Gecko-Pilot-Skripte in `tools/visual_qa`, ersetzte Generator-Skripte im Wurzelordner und die zugehörigen Tests. Der Würfel-Rasterer für `render_worn_armor.py` liegt jetzt in `tools/armor_graphics/cube_renderer.py`.
- Behalten: `tools/skill_lab` (Herkunft der aktiven Silberfisch-V06/V08-Animation, von Tests genutzt), `silverfish_v06.geo/.animation` (gepinnte Quellen), `Modelle/Exports/armor_*`, `item_quality_review`, `model_qa`.
- Untracked/ignorierte Kandidaten wurden **nicht** gelöscht; Liste mit Grössen: `release/CLEANUP_UNTRACKED_CANDIDATES.md`.

## Waffen und Rüstungen (Alpha 1, 03.12.2026, eingebaut auf Andrins «eibauen»)

- Generatoren (Quelle der Laufzeitdateien): `tools/item_art/sword_refpack.py` (7 Schwerter + Kampfaxt als 3D-Doppelaxt), `build_scythes.py` (5 Sensen, klassische Sense seit 13.12.2026), `build_shields.py`, `build_tools.py`/`tool_grids.py` (Äxte im Vanilla-Rollenplan), `tools/armor_graphics/build_true_path_worn.py` (True-Path-Rüstung, Dichte 2: PNG 512 × 256 auf UV 256 × 128) und `build_hd_extras.py` (Kristallhelme, Wurzelstiefel, Schleimreaktor, Verderbnis-Beinschienen in Dichte 2), `build_royal_crowns.py` mit `crown_art.py` (alle getragenen Kronen und die Krone des King Slime als Gegenstand, 4 Texel je Einheit). Gemeinsame Materialmuster: `tools/item_art/material_kit.py`.
- Prüfer: `tools/armor_graphics/audit_coplanar.py` und `tools/item_art/audit_geo_overlap.py` (gleich liegende Flächen = Flimmern; beide 0 sichtbare Paare).
- End-Portal: echter Shader nur in `ScythePortalLayer` (Voidbound-Sense). Item-Modelle dürfen ihn nicht nutzen (Forge verlangt NEW_ENTITY-Format für benannte Render-Typen; der Client stürzte ab). Die Void-Schwerter malen ein Sternenfeld.
- Balance-Krone (`true_crown`) bleibt eingefroren (nur vergrössert). Ingame-QA: `run-blockbench-mob-qa.ps1 -Mob player` mit 12 Fällen, 132 Bilder, ohne Fehler. Sicherung der Vorgänger-Dateien: `run/arsenal_proposal/runtime_backup_alpha1` (ignoriert).

## Release-Stand und Repository (09.12.2026)

- Letzte öffentliche Version: **v1.0.0-alpha.3** im gemeinsamen Repository `AleksZyro/UMR-Useless-mobs-reworked-Mod`. Dieses Repository (`Momik-jpg/UMR`) ist Doku- und Entwicklungsstand; offizielle Builds und Releases entstehen dort.
- Seit Alpha 3 in `main` (Auswahl): Fortschrittsbaum, Riesentintenherz als Relikt, Herkunftshinweise für 27 Items (06.12.), Waffen-, Effekt-, Boss- und Pfadarbeit (05.12.), siehe `CHANGELOG.md`.
- Am 08.12.2026 gemergt: PR #2 (Silberfisch-v3-Branch), #3 und #7 (öffentliches README, Release- und Validierungsanleitung), #4 (Zeilenenden gehashter Assets), #5 (Gradle-Wrapper 8.14.8), #6 (Maven-Quellen für Dependabot). Dependabot prüft Gradle und GitHub Actions.
- Vor Alpha 4 offen: manuelle QA-Matrix in `docs/QA_CHECKLIST.md` (noch nicht abgehakt), CHANGELOG-Eintrag für Alpha 4, Release-Notizen mit GeckoLib 4.8.4 als Mindestversion.

## Offene technische Punkte

- Ignorierte Ordner im Worktree: `run` 1,6 GB, `bin`, `tmp`, `.codex-tmp`, `quality-packs`.
- Git meldet viele unerreichbare lose Objekte; `git gc` bei Gelegenheit.

## Bosskämpfe (Stand 2026-12-28)

- **Keine Bodenanzeigen.** Bosse kündigen Angriffe wie Enderdrache und Wither an: mit Haltung, Geräusch und sichtbaren Geschossen. Keine gemalten Kreise, Bahnen oder Partikelringe am Boden, auch nicht bei der Brut der Königin (`belongsToBossFight()`); `test_living_boss_expansion.py` prüft, dass die alten Bodenmarken nicht zurückkommen.
- **Jeder Boss ist anders.** Tod, Auftritt, Bewegung und Angriffsform gehören je einem Boss, nichts davon für einen zweiten übernehmen:

  | Boss | Auftritt | Eigene Angriffsform | Tod (`playDeath`, 80 Ticks) |
  |---|---|---|---|
  | Lebenswächter | Wurzeln steigen mit ihm auf | Wurzelreihen, Trampelwellen, Geweih | kniet, legt sich hin, Wurzeln ziehen ihn in den Boden |
  | Sensenmann | steigt aus der Leere | Schädel, Sensenwurf | Seelen fliehen, er dreht sich und wird in einen Punkt gesaugt |
  | Königin | gräbt sich aus dem Boden | schwebende Splitter, Kristallregen, Eingraben | rennt im Kreis, fällt auf den Rücken, zersplittert |
  | King Slime | springt hoch und kracht herunter | Schleimklumpen, wütend drei Einschläge nacheinander | zerfliesst, die Krone fällt in die Pfütze |
  | Hexe | lacht in einer Rauchwolke | Tränke, Dornenfalle, Verwandlung | schrumpft unter ihren Hut, ein schwarzer Hase hüpft heraus |
  | Celestial Slime | keiner | Sternenfall | steigt auf, Lichtstrahlen, Feuerwerk |
- Bausteine in `entity/boss/`: `BossStage` (Auftritt, Leiste füllt sich, Titel, Phasenansage, Trommeln, Gruppenleben, Kampfzeit), `BossShot` (gerade, geworfen oder zuerst schwebend), `BossSpikes`/`BossSpike` (Wurzeln des Wächters, Dornen der Hexe, die sich mit `grip` zur Mitte neigen), `BossWaves` (Wellen zum Darüberspringen), `BossDeath` (nur der Rahmen: 80 Ticks, dann weg; Lichtstrahlen aus `client/BossDeathRays` hat nur `BossDeath.Light`).
- Animationen: schlichte Haltungen und Sinusschwingungen aus `tools/blockbench/mobs/_vanilla.py`. Die Treffer-Ticks der Clips stehen im Kopf von `tools/blockbench/mobs/_fight_<mob>.py`; diese Dateien hängt `build_mob.py` an die Clips des Mobs an. Beim King Slime lehnt `build_mob.py` die Krone ab (feine Quader, festgeschriebene Textur), dort nur die Animationsdatei übernehmen.
- Schwierigkeit: `BossDifficultyProfile` (Schaden, Abklingzeit, Pause, Leben) gilt für alle Bosse ausser King Slime (`KingSlimeDifficultySettings`, Konfiguration). Minecraft rechnet auf Mob-Schaden selbst nochmals drauf. Der Sensenmann nutzt den eigenen Schadenstyp `usless_mobs:reaping`, der Rüstung umgeht und von Minecraft nicht skaliert wird.
- Kampf-QA auf anderer Schwierigkeit: `-PumrQaBossDifficulty=hard`.
- Celestial Slime und Riesenkalmare haben den neuen Kampfablauf nicht. Beim Celestial Slime ist der Bodenring weg und der Tod neu, die Riesenkalmare haben nur die Schwierigkeit.

## Spieltests und Wegfindung (Stand 2026-12-24)

- `runGameTestServer` legt vor jedem Lauf eine neue flache Welt an (`prepareUmrGameTestWorld` in `build.gradle`). Schwimmbecken kommen aus `TestPools` und haben Glaswände.
- Hitboxen zwischen 0,75 und 1 Block Breite brauchen `PathNavigationMixin`, sonst bleiben Mobs in der Blockmitte stehen. `WalkFromBlockCentreGameTests` prüft das; neue Läufer dort eintragen.
