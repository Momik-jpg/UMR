# Zu UMR beitragen

Vielen Dank für dein Interesse an Useless Mobs Reworked.

## Entwicklungsumgebung

- Java 17
- Git
- Minecraft Forge 1.20.1 / Forge 47.4.16
- Python 3.11 für Asset- und Regressionstests mit den Abhängigkeiten aus `requirements-ci.txt`
- IntelliJ IDEA ist empfohlen, aber nicht vorgeschrieben

## Repository einrichten

    git clone https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod.git
    cd UMR-Useless-mobs-reworked-Mod
    .\gradlew.bat build

Der Entwicklungsclient startet mit:

    .\gradlew.bat runClient

## Branches und Commits

- grössere Änderungen in einem eigenen Feature-Branch entwickeln
- beschreibende Branch-Namen wie feature/octopus-ai oder fix/frost-stray-animation verwenden
- Commit-Präfixe wie feat:, fix:, test:, docs: und art: beibehalten
- pro Commit möglichst eine logisch abgeschlossene Änderung
- keine Backup-, Cache-, Build- oder Zugangsdaten committen

## Pflichtprüfungen

Vor einem Pull Request in einer Python-3.11-Umgebung:

    python -m pip install -r requirements-ci.txt
    python tools/verify_umr_project_truth.py
    python -m pytest -q
    .\gradlew.bat clean build --no-daemon

Bei Client-, Renderer- oder Gameplayänderungen zusätzlich die betroffene Funktion im Spiel prüfen. Ein generiertes Vorschaubild ersetzt keine Laufzeitprüfung.

### Testbuild eines Branches

Mit Schreibzugriff auf dieses Repository kannst du unter **Actions → Build
→ Run workflow** den gewünschten Branch auswählen. Das funktioniert auch
für Pull Requests, deren Basis ein anderer Feature-Branch ist. Vergleiche
den angezeigten Commit im Prüflauf mit
dem Head des Pull Requests. Nach erfolgreichem Build findest du die JAR-Datei
unter **Artifacts** im Archiv `umr-<Commit-SHA>`.

Ein gepushter Tag mit Präfix `v` startet den Workflow **Release**, auch wenn
der Tag auf `-test` endet. Dieser Workflow erwartet exakt `v` gefolgt von
`mod_version` aus `gradle.properties`.

## Modelle und Texturen

Für Tripo-/Blockbench-Modelle gilt:

1. aktive Projektwahrheit in docs/UMR_ACTIVE_PROJECT_STATE.md lesen
2. unveränderte Quellgeometrie und Textur nachvollziehbar archivieren
3. Konvertierung über die vorhandenen Skripte unter tools/ ausführen
4. Mesh-, UV-, Hitbox-, Boden- und Vorwärtsachsenverträge testen
5. mindestens Vorder-, Seiten-, Bewegungs- und Hitboxbild aus dem Spiel beilegen

Keine aktive Exact-Mesh-Ressource manuell durch ein vereinfachtes Würfelmodell ersetzen.

## Pull Requests

Jeder Pull Request beschreibt:

- was geändert wurde
- warum die Änderung nötig ist
- wie sie getestet wurde
- bekannte Einschränkungen
- Vorher-/Nachher-Bilder bei visuellen Änderungen

Änderungen an Registry-IDs, Netzwerkprotokollen, Weltformaten oder Lizenzen müssen ausdrücklich als potenziell inkompatibel markiert werden.
