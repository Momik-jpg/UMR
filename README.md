# UMR – Useless Mobs Reworked

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

UMR ist ein Minecraft-Mod-Projekt, das selten genutzte Vanilla-Mobs überarbeitet und ihnen neue Fähigkeiten, Drops und einen stärkeren Einfluss auf das Gameplay gibt.

## Wo du anfangen kannst

| Was suchst du? | Einstieg |
| --- | --- |
| UMR ausprobieren | [Öffentliche Alpha 3 auf GitHub](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/tag/v1.0.0-alpha.3). Das ist eine Vorabversion; beachte die Hinweise im Release. |
| Quellcode und Änderungen prüfen | [Gemeinsames Entwicklungsrepository](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod) · [Beispiel: Build- und Abhängigkeitsprüfung](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/pull/10) |
| Gestaltung und Dokumentation ansehen | Dieses Repository. Es ist nicht der Download- oder Build-Einstieg für die Mod. |

### Öffentliche Alpha 3 ausprobieren

Für diese Vorabversion sind in der [offiziellen Installationsdatei](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/INSTALLATION.txt) **Minecraft 1.20.1, Forge 47.4.16, GeckoLib 4.8.3 und TerraBlender 3.0.1.10** aufgeführt. Die Mod-Datei endet auf `.jar`; Quellcode-ZIPs und Arbeitsdateien gehören nicht in den Mods-Ordner. Das separat angebotene Exact-4K-ZIP ist kein Mod-Ersatz.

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

## Inhalt dieses Repositories

Dieses Repository dokumentiert die Design- und Asset-Arbeit des Projekts:

- Mob-Konzepte und Balancing-Ideen
- Grafiken, Modelle und Texturen
- Arbeitsdateien und Asset-Prompts
- gemeinsame Projektdokumentation

Die aktive technische Entwicklung befindet sich im gemeinsamen Repository [AleksZyro/UMR-Useless-mobs-reworked-Mod](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod).

## Zusammenarbeit

UMR ist ein Zweierteam-Projekt von:

- Andrin Maag
- Aleksandar Nikolic

Änderungen werden über GitHub-Issues, Branches und Pull Requests geplant und geprüft. Die Commit- und PR-Historie macht die jeweiligen Beiträge nachvollziehbar.

## Ziele

- Java und Minecraft-Modding praktisch anwenden
- Gameplay-Ideen strukturiert entwickeln und testen
- Modelle und Texturen in eine technische Pipeline integrieren
- professionelle Zusammenarbeit mit Git und GitHub üben
- ein nachvollziehbares Teamprojekt für Bewerbungen aufbauen

## Status

Das Projekt befindet sich in aktiver Entwicklung. Inhalte können sich während Implementierung, Tests und Balancing noch verändern.

## Lizenz

GNU General Public License v3.0 – siehe [LICENSE](LICENSE).
