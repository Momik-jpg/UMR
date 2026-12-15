# UMR – Useless Mobs Reworked

**Deutsch** | [English](README_EN.md)

[![Build](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/actions/workflows/build.yml/badge.svg)](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/actions/workflows/build.yml)
[![Minecraft 1.20.1](https://img.shields.io/badge/Minecraft-1.20.1-62b47a)](https://www.minecraft.net/)
[![Forge 47.4.16](https://img.shields.io/badge/Forge-47.4.16-e04e14)](https://files.minecraftforge.net/)
[![Lizenz: Projektlizenz](https://img.shields.io/badge/Lizenz-Project-lightgrey.svg)](LICENSE)

UMR ist eine Minecraft-Forge-Mod für 1.20.1, die übersehene Vanilla-Mobs zu eigenständigen Begegnungen mit neuer KI, Bosskämpfen, Progression, Ausrüstung und hoch detaillierten Custom-Modellen ausbaut.

> **Status:** 1.0.0 im Entwicklungsstand. Der Build-Workflow prüft die Projektressourcen, die Python-Regressionstests und den Forge-Build. Ein ausführlicher Spieltest mit menschlichen Spielern und das Balancing stehen noch aus. Änderungen stehen im [CHANGELOG](CHANGELOG.md).

## Wo du anfangen kannst

| Was suchst du? | Einstieg |
| --- | --- |
| UMR ausprobieren | [Öffentliche Alpha 3 auf GitHub](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/tag/v1.0.0-alpha.3). Das ist eine Vorabversion; beachte die Hinweise im Release. |
| Quellcode und Änderungen prüfen | [Gemeinsames Entwicklungsrepository](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod) · [Beispiel: Build- und Abhängigkeitsprüfung](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/pull/10) |
| Gestaltung und Dokumentation ansehen | Dieses Repository enthält die persönliche Projektdokumentation und einen Entwicklungsstand. Offizielle Builds und Releases liegen im gemeinsamen Repository. |

### Öffentliche Alpha 3 ausprobieren

Für diese Vorabversion sind in der [offiziellen Installationsdatei](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/INSTALLATION.txt) **Minecraft 1.20.1, Forge 47.4.16, GeckoLib 4.8.3 und TerraBlender 3.0.1.10** aufgeführt. Die Alpha-3-JAR akzeptiert GeckoLib ab 4.8.3 bis unter 4.9; GeckoLib 4.8.4 funktioniert also ebenfalls und passt auch zum Entwicklungsstand unten. Die Mod-Datei endet auf `.jar`; Quellcode-ZIPs und Arbeitsdateien gehören nicht in den Mods-Ordner. Das separat angebotene Exact-4K-ZIP ist kein Mod-Ersatz.

- [Mod-JAR herunterladen](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/usless_mobs-1.0.0-alpha.3.jar): zusammen mit GeckoLib und TerraBlender in den `mods`-Ordner derselben Minecraft-Instanz legen.
- [Optionales Exact-4K-Paket herunterladen](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/UMR-Exact-4K-1.0.0-alpha.3.zip): als ZIP in `resourcepacks` legen und im Spiel aktivieren. Für den ersten Start genügt die Mod ohne das Paket.

Vor der Installation kannst du im Downloadordner die Dateien mit den [SHA-256-Prüfsummen der Alpha 3](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/SHA256SUMS.txt) vergleichen. In PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\usless_mobs-1.0.0-alpha.3.jar'
# Nur wenn das optionale Paket heruntergeladen wurde:
Get-FileHash -Algorithm SHA256 -LiteralPath '.\UMR-Exact-4K-1.0.0-alpha.3.zip'
```

Vergleiche jeweils den Wert in `Hash` mit dem Eintrag für denselben Dateinamen. `build/libs/` vor dem JAR in der Prüfsummendatei ist der Pfad beim Erstellen der Mod; du musst ihn im Downloadordner nicht anlegen. Bei einer Abweichung die Datei nicht installieren.

## Projektidee

Statt immer neue Kreaturen hinzuzufügen, verbessert UMR bereits vorhandene Mobs. Dadurch soll sich die Mod weiterhin wie Minecraft anfühlen, während Begegnungen abwechslungsreicher und nützlicher werden.

## Zusammenarbeit

UMR ist ein Zweierteam-Projekt (siehe «Entwickler»). Änderungen werden über GitHub-Issues, Branches und Pull Requests geplant und geprüft; die Commit- und PR-Historie macht die Beiträge nachvollziehbar. Das gemeinsame offizielle Repository ist [AleksZyro/UMR-Useless-mobs-reworked-Mod](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod).

## Ziele

- Java und Minecraft-Modding praktisch anwenden
- Gameplay-Ideen strukturiert entwickeln und testen
- Modelle und Texturen in eine technische Pipeline integrieren
- professionelle Zusammenarbeit mit Git und GitHub üben
- ein nachvollziehbares Teamprojekt für Bewerbungen aufbauen

## Höhepunkte

- mehrere Slime-Varianten und der mehrphasige King-Slime-Boss
- Corrupted Silverfish als GeckoLib-Cuboid-Modell mit eigenen Bewegungen, Angriffen und Todesanimation
- Living Boss und Witch Boss mit Spezialangriffen, Beschwörungen und Schwierigkeitsprofilen
- eigene Varianten von Allay, Squid, Glow Squid, Oktopus, Eisbär, Axolotl, Ozelot, Fledermaus und Husk
- Frost Stray, Coral Drowned und Web Cave Spider mit eigenen Modellen, Sounds und Effekten
- Ausrüstungs-, Kronen-, Talisman- und Progressionssysteme
- vier Pfade (Void, Celestial, Living, Balance) bis zur True-Ausrüstung und Pfadkrone, beschwörbare Bosse inklusive Riesenkalmaren und Silverfish Queen, Orts-Kompass und Pfad-Erfolge (Datenpaket «UMR Repath», in neuen Welten standardmässig aktiv)
- eigene Schwerter, Sensen und Rüstungen pro Set; die Voidbound-Sense mit dem echten End-Portal-Shader
- optionaler Curios-Slot für Kronen sowie JEI im Entwicklungssetup

Die Mod registriert eigene Entitäten; Vanilla-Renderer werden für diese Varianten nicht global ersetzt.

## Modell- und Renderpipeline

Alle Mobs sind Blockbench-Cuboid-Modelle (GeckoLib) oder Java-Modelle im Minecraft-Stil:

**Mob-Modul in `tools/blockbench/mobs/` → `build_mob.py` (Geometrie, Animationen, Textur, Gate) → GeckoLib-Renderer**

Die frühere Tripo-/Exact-Mesh-Pipeline wurde vollständig entfernt (November 2026); ihre Dateien liegen nur noch in der Git-Historie.

## Voraussetzungen für diesen Entwicklungsstand

- Minecraft Java Edition 1.20.1
- Minecraft Forge 47.4.16
- GeckoLib 4.8.4 (Mindestversion für diesen Stand; Alpha 3 lief noch ab 4.8.3)
- TerraBlender 3.0.1.10
- Curios 5.10 oder neuer: optional
- JEI 15.20 oder neuer: optional

## Lokalen Entwicklungsbuild installieren

1. Forge 47.4.16 für Minecraft 1.20.1 installieren.
2. GeckoLib 4.8.4, TerraBlender 3.0.1.10 und die unten gebaute UMR-JAR in den `mods`-Ordner legen.
3. Optional Curios und JEI ergänzen.
4. Minecraft mit dem passenden Forge-Profil starten. Nur die normale UMR-JAR verwenden, keine Quellen- oder Prüfpakete.

Vorhandene Testwelten behalten die technische Mod-ID **usless_mobs**. Diese absichtlich unveränderte ID schützt gespeicherte Registry-Daten, obwohl der sichtbare Name korrigiert wurde.

## Aus dem Quellcode bauen

Benötigt werden Git und Java 17.

    git clone https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod.git
    cd UMR-Useless-mobs-reworked-Mod
    ./gradlew build

Unter Windows:

    .\gradlew.bat build

Das erzeugte Mod-Artefakt liegt anschliessend unter **build/libs/**.

### Zwei Ausgaben: UMR und UMR Core

Aus demselben Quellcode entstehen zwei Jars mit derselben Mod-ID `usless_mobs`. Installiere immer nur eines davon.

| Ausgabe | Befehl | Datei | Inhalt |
|---|---|---|---|
| UMR (voll) | `./gradlew build` | `build/libs/usless_mobs-<version>.jar` | alles, inklusive UMR Repath: Bosse, Pfade, Altäre, Kronen, Pfad-Waffen und -Rüstungen |
| UMR Core | `./gradlew build -Pumr_edition=core` | `build-core/libs/usless_mobs-core-<version>.jar` | nur die überarbeiteten Mobs, Schleime, Deep Ocean und ihre normalen Drops |

Was zu Repath gehört, legt `RepathContent` fest. UMR Core registriert diese Inhalte gar nicht (`EditionDeferredRegister`), liefert das Datenpaket «UMR Repath» nicht mit und lässt Daten weg, die nur Repath braucht (`src/core/excluded-resources.txt`, Ersatzdateien in `src/core/resources/`, erzeugt mit `python tools/repath/core_edition_resources.py --write`). GameTests für Repath-Inhalte liegen in `src/gametest-complete/` und laufen nur in der vollen Ausgabe. Eine Welt, die mit der vollen Ausgabe gespielt wurde, verliert in UMR Core ihre Repath-Gegenstände.

## Qualitätssicherung

Nutze für die Python-Prüfungen Python 3.11 in einer virtuellen Umgebung. Installiere zuerst dieselben Abhängigkeiten wie im Build-Workflow:

    python -m pip install -r requirements-ci.txt
    python tools/verify_umr_project_truth.py
    python -m pytest -q

Starte den Forge-Build mit dem Gradle-Wrapper. Unter Linux oder macOS verwendest du `./gradlew clean build --no-daemon`, unter Windows `.\gradlew.bat clean build --no-daemon`.

Automatisch prüfbar sind unter anderem Registrierungen, Ressourcen, Mesh-/Texturverträge, Hitboxen, Bossprofile und der Forge-Build. Die vollständige manuelle Matrix für Client, Server, Modelle und Kompatibilität steht in [docs/QA_CHECKLIST.md](docs/QA_CHECKLIST.md).

## Technik

- Java 17
- Minecraft Forge 1.20.1 / ForgeGradle
- GeckoLib 4
- [Gradle-Wrapper](gradle/wrapper/gradle-wrapper.properties)
- Python-basierte Asset-, Mesh- und Regressionstests
- optionale Curios- und JEI-Integration
- GitHub Actions für Pull-Request-Prüfungen

## Projektstruktur

- **src/main/java/** – gemeinsame Modlogik, Registrierungen, KI und Renderer
- **src/main/mobs/** – ältere featurebezogene Quellsets
- **src/main/resources/** – Laufzeitressourcen
- **Modelle/Exports/** – nachvollziehbare Modellquellen und Review-Artefakte
- **tools/** – Konvertierung, Validierung und Regressionstests
- **docs/** – aktive Projektwahrheit, Spezifikationen und QA
- **Designarchiv** – Mob-Konzepte, Balancing-Ideen, Modelle, Texturen und Arbeitsdateien

Generierte Modellartefakte werden nicht wie handgeschriebener Business-Code behandelt. Änderungen an aktiven Laufzeit-Meshes müssen über die dokumentierte Pipeline und die Projektwahrheitsprüfung nachgewiesen werden.

## Entwicklung und Beiträge

Der Entwicklungsablauf, Commit-Konventionen und die Anforderungen für visuelle Änderungen stehen in [CONTRIBUTING.md](CONTRIBUTING.md). Änderungen werden in [CHANGELOG.md](CHANGELOG.md) dokumentiert.

## Entwickler

- Andrin Maag
- Aleksandar Nikolic

## Lizenz

Für die eigenen Projektinhalte gilt die [Projektlizenz](LICENSE). Nutzung, Bearbeitung, Weitergabe und Verkauf sind auch kommerziell erlaubt. Pro Anbieter, Projekt und Kalenderjahr sind die ersten CHF 10’000 Umsatz aus der Software abgabefrei. Auf den Umsatz darüber gehen 5 % an die Rechteinhaber. Bei CHF 12’000 Umsatz beträgt die Abgabe CHF 100. Bei der Weitergabe müssen die Namensnennung von Andrin Maag (Momik-jpg), die übrigen Urheberhinweise und der Lizenztext erhalten bleiben. Die Nutzung muss dem anwendbaren Recht entsprechen. Die Bereitstellung erfolgt ohne Gewähr und, soweit gesetzlich zulässig, ohne Haftung. Früher erteilte GPL-3.0-only-Rechte gelten nach dem [damaligen Lizenztext](LICENSES/UMR-GPL-3.0-legacy.txt). Bibliotheken wie GeckoLib behalten ihre eigenen Lizenzen.
