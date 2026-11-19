# Nulmeting op de buildlogica

Dit bestand legt vast wat gemeten is, zonder duiding. De duiding en de
gereedschapskeuze staan in
`dotfiles/docs/research/20260922-gradle-kotlin-toolchain.md`.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 |
| Onderwerp | de Gradle Kotlin DSL-buildscripts van het project |
| Opstelling | Gradle 9.7.1, Kotlin 2.4.0, JDK 21 (Temurin 21.0.12.1+1) |
| Vlaggen | `--offline`, `--dry-run` waar de graaf volstond |
| Code | `develop` `34b11881` |

## Omvang

| bestand | regels |
|---|---|
| `build.gradle.kts` (wortel) | 250 |
| `lsp/plugins/intellij/build.gradle.kts` | 160 |
| `website/build.gradle.kts` | 154 |
| `lsp/plugins/eclipse/build.gradle.kts` | 103 |
| `mcp/build.gradle.kts` | 97 |
| `lsp/server/build.gradle.kts` | 81 |
| `cli/build.gradle.kts` | 77 |
| `settings.gradle.kts` | 43 |
| **totaal** | **965** |

De repo bevat 15 `.kts`-bestanden met samen 1763 regels; de 7 andere (706
regels) zijn de init-scripts van deze werkplaats en horen niet bij het
project.

## Tests op die logica: niet gevonden

Vier methoden, alle vier leeg:

| methode | uitkomst |
|---|---|
| `ls -d buildSrc` | bestaat niet |
| `ls -d build-logic` | bestaat niet |
| `git grep -l "GradleRunner\|gradleTestKit" -- '*.kts' '*.java'` | geen treffer |
| `git ls-files \| grep -E "src/test/.*\.(kt\|kts)$"` | geen treffer |

Neutraal geformuleerd: *niet gevonden met deze vier methoden*. Samen dekken
zij wel elke plek waar Gradle testbare buildlogica verwacht.

## Configuratiecache

`./gradlew build --dry-run --configuration-cache --offline`, exit-status los
gemeten: **1**.

```
14 problems were found storing the configuration cache, 13 of which seem unique.
Configuration cache entry discarded with 14 problems.
```

Twee klassen:

| klasse | aantal | melding |
|---|---|---|
| `Project` vastgehouden tot uitvoeringstijd | 8 | *cannot serialize object of type 'LifecycleAwareProject'/'DefaultProject', a subtype of `org.gradle.api.Project`* |
| script-object vastgehouden | 5 | *cannot serialize Gradle script object references* |

Zeven van de acht uit de eerste klasse zitten op `Test`-taken, één per
(sub)project. De vijf uit de tweede klasse zitten op `:allTestsReport`,
`:lsp:plugins:eclipse:generateManifest`, `:lsp:plugins:eclipse:jar`,
`:lsp:plugins:intellij:prepareServerResource` en
`:lsp:plugins:intellij:removeEmptyPlatformCacheDir`.

**Attributie is onzeker en blijft dat.** De melding noemt de taak, niet het
script. Het HTML-rapport noemt `website/build.gradle.kts` en
`lsp/plugins/intellij/build.gradle.kts` elk twee keer; voor de overige
problemen noemt het geen script. `:mvgcorrector` en `:mvgtagger` zijn taken
van `mvgplugin`, dus een deel van deze bevindingen is mogelijk niet van het
project zelf. Wie dit wil doorzetten, moet per probleem de herkomst vaststellen.

Ter vergelijking: `./gradlew help --configuration-cache` slaagt wél (exit 0,
"Configuration cache entry stored"). `help` configureert te weinig om iets te
zeggen — dat verschil is zelf een waarschuwing bij het gebruik van deze
controle.

## Twee gedocumenteerde invarianten, nagevraagd bij Gradle

Niet met `grep` over de scripts maar door de taakgraaf op te vragen.

| claim (uit `CLAUDE.md` van het project) | commando | uitkomst |
|---|---|---|
| "`./gradlew test` runs the `test` task of every (sub)project" | `./gradlew test --dry-run` | **bevestigd**: `:test`, `:cli:test`, `:mcp:test`, `:website:test`, `:lsp:server:test`, `:lsp:plugins:eclipse:test`, `:lsp:plugins:intellij:test` |
| "the root build script makes `mvgtagger` `dependsOn` every `Test` task - a failed test skips it" | `./gradlew mvgtagger --dry-run` | **bevestigd**: alle zeven test-taken staan in de graaf vóór `:mvgtagger` |

## Grenzen van deze meting

- Alleen de taakgraaf en de configuratiecache. Geen statische analyse
  (detekt/ktlint niet geïnstalleerd), geen coverage, geen mutatie.
- `--dry-run` bouwt de graaf maar voert niets uit; gedrag tijdens uitvoering
  is hiermee niet gemeten.
- De overige claims die het projectdocument over zijn build doet (o.a. over
  `allTestsReport`'s `mustRunAfter`, over `.intellijPlatform/`, en over het
  ontbreken van `if: always()` in de CI-stappen) zijn **niet** getoetst.
- Eén run per commando; geen herhaalmeting.
