# UMR – Useless Mobs Reworked

**English** | [Deutsch](README.md)

[![Build](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/actions/workflows/build.yml/badge.svg)](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/actions/workflows/build.yml)
[![Minecraft 1.20.1](https://img.shields.io/badge/Minecraft-1.20.1-62b47a)](https://www.minecraft.net/)
[![Forge 47.4.16](https://img.shields.io/badge/Forge-47.4.16-e04e14)](https://files.minecraftforge.net/)
[![License: Project license](https://img.shields.io/badge/License-Project-lightgrey.svg)](LICENSE)

UMR is a Minecraft Forge mod for 1.20.1 that turns overlooked vanilla mobs into distinct encounters with new AI, boss fights, progression, equipment and highly detailed custom models.

## Where to start

- For a playable preview, use [the official Alpha 3 release](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/tag/v1.0.0-alpha.3).
- For current development and team pull requests, see the [shared project repository](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod). This repository preserves a development snapshot and project documentation.

### Install the published Alpha 3

The [release installation guide](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/INSTALLATION.txt) lists **Minecraft 1.20.1, Forge 47.4.16, GeckoLib 4.8.3 and TerraBlender 3.0.1.10**. The Alpha 3 JAR accepts GeckoLib from 4.8.3 up to below 4.9, so GeckoLib 4.8.4 works as well and also matches the development snapshot below. Put the [UMR JAR](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/usless_mobs-1.0.0-alpha.3.jar), GeckoLib and TerraBlender in the same Minecraft instance's `mods` folder. Curios and JEI are optional.

The [Exact 4K ZIP](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/UMR-Exact-4K-1.0.0-alpha.3.zip) is an optional resource pack. Put it in the instance's `resourcepacks` folder and enable it in Minecraft. The release also provides [SHA-256 checksums](https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod/releases/download/v1.0.0-alpha.3/SHA256SUMS.txt).

## Highlights

- multiple slime variants and the multi-phase King Slime boss
- Corrupted Silverfish with a GeckoLib cuboid model and its own movement, attacks and death animation
- Living Boss and Witch Boss with special attacks, summons and difficulty profiles
- dedicated variants of Allay, Squid, Glow Squid, Octopus, Polar Bear, Axolotl, Ocelot, Bat and Husk
- Frost Stray, Coral Drowned and Web Cave Spider with custom models, sounds and effects
- equipment, crown, talisman and progression systems
- optional Curios crown slot and JEI support in the development setup

The mod registers its own entities; vanilla renderers are not globally replaced for these variants.

## Model and rendering pipeline

Active mobs use Blockbench cuboid models with GeckoLib or Minecraft-style Java models. The [Blockbench toolkit](tools/blockbench/README.md) builds the game resources from the mob modules and checks geometry, animation and textures.

## Requirements for this development snapshot

- Minecraft Java Edition 1.20.1
- Minecraft Forge 47.4.16
- GeckoLib 4.8.4 (minimum for this snapshot; Alpha 3 still accepted 4.8.3)
- TerraBlender 3.0.1.10
- Curios 5.10 or newer: optional
- JEI 15.20 or newer: optional

## Install a local development build

1. Install Forge 47.4.16 for Minecraft 1.20.1.
2. Put GeckoLib 4.8.4, TerraBlender 3.0.1.10 and the current UMR JAR into the `mods` folder.
3. Optionally add Curios and JEI.
4. Start Minecraft with the matching Forge profile. Use only the normal UMR JAR, not source or verification packages.

Existing test worlds keep the technical mod ID **usless_mobs**. This deliberately unchanged ID protects saved registry data even though the visible name has been corrected.

## Building from source

Git and Java 17 are required.

```bash
git clone https://github.com/AleksZyro/UMR-Useless-mobs-reworked-Mod.git
cd UMR-Useless-mobs-reworked-Mod
./gradlew build
```

On Windows:

```powershell
.\gradlew.bat build
```

The generated mod artifact is placed in **build/libs/**.

### Two editions: UMR and UMR Core

One source tree builds two jars with the same mod id `usless_mobs`; install only one of them. `./gradlew build` builds the full mod (`build/libs/usless_mobs-<version>.jar`, including UMR Repath: bosses, paths, altars, crowns, path weapons and armour). `./gradlew build -Pumr_edition=core` builds UMR Core (`build-core/libs/usless_mobs-core-<version>.jar`): only the reworked mobs, slimes, Deep Ocean and their normal drops. `RepathContent` decides what belongs to Repath; UMR Core does not register it at all.

## Quality assurance

Use Python 3.11 in a virtual environment for the Python checks. Install the same dependencies as the build workflow:

```bash
python -m pip install -r requirements-ci.txt
python tools/verify_umr_project_truth.py
python -m pytest -q
```

Run the Forge build with `./gradlew clean build --no-daemon` on Linux or macOS. On Windows run `.\gradlew.bat clean build --no-daemon`.

The automated checks cover registrations, resources, mesh and texture contracts, hitboxes, boss profiles and the Forge build. The complete manual matrix for client, server, models and compatibility is available in [docs/QA_CHECKLIST.md](docs/QA_CHECKLIST.md).

## Technology

- Java 17
- Minecraft Forge 1.20.1 / ForgeGradle
- GeckoLib 4
- [Gradle wrapper](gradle/wrapper/gradle-wrapper.properties)
- Python-based asset, mesh and regression tests
- optional Curios and JEI integration
- GitHub Actions for pull-request checks

## Project structure

- **src/main/java/** – shared mod logic, registrations, AI and renderers
- **src/main/mobs/** – older feature-specific source sets
- **src/main/resources/** – runtime resources
- **Modelle/Exports/** – traceable model sources and review artifacts
- **tools/** – conversion, validation and regression tests
- **docs/** – active project truth, specifications and QA

Generated model artifacts are not treated like hand-written business code. Changes to active runtime meshes must be demonstrated through the documented pipeline and project-truth verification.

## Development and contributions

The development workflow, commit conventions and requirements for visual changes are documented in [CONTRIBUTING.md](CONTRIBUTING.md). Changes are recorded in [CHANGELOG.md](CHANGELOG.md).

## Developers

- Andrin Maag
- Aleksandar Nikolic

## License

The [project license](LICENSE) covers the original project material. You may use, modify, redistribute and sell the software, including commercially. The first CHF 10,000 of revenue from the software per provider, project and calendar year is royalty-free. A 5% royalty is due on the portion above that amount. CHF 12,000 in revenue therefore results in a CHF 100 royalty. When redistributing, retain credit to Andrin Maag (Momik-jpg), other copyright notices and the license text. Use must comply with applicable law. The material is provided without warranty or liability to the extent permitted by law. Earlier GPL-3.0-only grants remain available under the [original GPL text](LICENSES/UMR-GPL-3.0-legacy.txt). Libraries such as GeckoLib retain their own licenses.
