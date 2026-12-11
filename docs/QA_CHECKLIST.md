# UMR Release-QA

Diese Matrix trennt automatische Prüfungen von manueller Laufzeit- und Sichtprüfung.

## Automatisch vor jedem Pull Request

- [ ] python tools/verify_umr_project_truth.py
- [ ] python -m pytest -q
- [ ] ./gradlew clean build --no-daemon
- [ ] keine leeren oder syntaktisch ungültigen Laufzeitressourcen
- [ ] keine fehlenden Registry-, Renderer-, Textur- oder Meshverträge
- [ ] keine Zugangsdaten oder privaten Schlüssel

## Client

- [ ] neues Singleplayer-Spiel startet
- [ ] vorhandene Testwelt lädt
- [ ] Creative-Inventar und Spawn-Eier funktionieren
- [ ] UMR-Befehle funktionieren
- [ ] Speichern und Rückkehr ins Hauptmenü ohne Crash

## Dedicated Server

- [ ] Server startet ohne Client-only-Classloading-Fehler
- [ ] Client kann beitreten und verlassen
- [ ] Packet-Richtungen und serverseitige Wertevalidierung geprüft
- [ ] Chunk-Unload/-Reload und Save/Reload geprüft

## Mobs und Bosse

- [ ] Spawn-Bedingungen und Spawn-Eier
- [ ] Verfolgung, Navigation und Spezialangriffe
- [ ] Schwierigkeit Easy/Normal/Hard
- [ ] Drops und Progression
- [ ] Tod und Entfernung aller temporären Helfer
- [ ] Bossbar, Sounds und Partikeleffekte

## Modelle

- [ ] Vorderseite stimmt mit der Blickrichtung überein
- [ ] Textur und UVs stimmen mit der freigegebenen Quelle überein
- [ ] Skalierung und Hitbox passen
- [ ] Bodenmodelle schweben nicht und sinken nicht ein
- [ ] Lauf-, Schwimm-, Flug- und Angriffsanimationen bewegen die richtigen Teile
- [ ] keine offenen Schnitte, sichtbaren Regionswürfel oder Z-Fighting-Flächen
- [ ] mindestens Vorder-, Seiten-, Bewegungs- und F3+B-Nachweis gespeichert

## Kompatibilität

- [ ] GeckoLib-Version entspricht `gradle.properties` (aktuelle Baseline: 4.8.4)
- [ ] ohne Curios
- [ ] mit Curios 5.10+
- [ ] ohne JEI
- [ ] mit JEI 15.20+

## Protokoll für manuelle Spieltests

Erstelle für jeden Durchlauf einen eigenen Bericht im zugehörigen GitHub-Issue.
Trage nur Beobachtungen aus der getesteten Version ein.

- Commit oder Release-Tag sowie Name der tatsächlich verwendeten JAR
- Minecraft-, Forge-, GeckoLib- und TerraBlender-Version
- Client oder Dedicated Server, Einzelspieler oder Mehrspieler
- Neue Testwelt oder Kopie einer vorhandenen Welt, optional mit Seed
- Aktivierte optionale Mods und Ressourcenpakete
- Geprüfter Abschnitt dieser Checkliste und Ausgangszustand
- Kurze Schritte zur Wiederholung
- Erwartetes und beobachtetes Ergebnis
- Status je Prüfschritt: bestanden, fehlgeschlagen oder nicht geprüft
- Bei einem Fehler: relevante Logs oder ein Screenshot ohne persönliche Daten

Die automatischen Prüfungen werden im Bericht separat verlinkt. Ein bestandener
Build ersetzt keinen Spieltest; offene Punkte bleiben bis zur Wiederholung sichtbar.
