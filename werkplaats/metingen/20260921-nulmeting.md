# Nulmeting — de testsuite vóór wij iets aanraken

Dit bestand legt vast wat gemeten is, zonder duiding. Het doel: als er later
iets rood wordt, is na te gaan of dat er al was.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-21, 21:46:47 – 21:49:57 (+02:00) |
| Commando | `./gradlew test --continue --console=plain` |
| Commit | `3f227024` op `aiworkbench/main` — code gelijk aan `develop` `34b11881`, plus de map `werkplaats/` die Gradle niet bouwt |
| Machine | Linux aarch64 |
| JDK | Temurin 21.0.12.1+1 (`~/.local/jdk-21`), `JAVA_HOME` leeg |
| Gradle | 9.7.1 via de wrapper |
| Uitgangstoestand | eerste build op deze machine: `~/.gradle/caches` en `build/` bestonden niet |

`--continue` is gekozen omdat de CI van het project zo draait: alle testtaken
lopen door, ook als er één faalt.

## Uitkomst

Gradle exit-status: **0** (gemeten los van de uitvoer, niet achter een pipe).
`BUILD SUCCESSFUL in 3m 9s`, 57 taken uitgevoerd.

| module | testklassen | tests | gefaald | fouten | overgeslagen | tijd (s) |
|---|---|---|---|---|---|---|
| kern | 9 | 328 | 0 | 0 | 29 | 25,0 |
| cli | 3 | 28 | 0 | 0 | 0 | 3,2 |
| lsp/server | 6 | 84 | 0 | 0 | 0 | 2,9 |
| mcp | 6 | 25 | 0 | 0 | 0 | 2,1 |
| website | 3 | 17 | 0 | 0 | 0 | 3,6 |
| **totaal** | **27** | **482** | **0** | **0** | **29** | **36,8** |

Bron van de tabel: de JUnit-XML in `**/build/test-results/test/*.xml`,
opgeteld per module.

`lsp/plugins/eclipse` en `lsp/plugins/intellij` meldden `NO-SOURCE` bij hun
testtaak: er zijn geen tests in die modules (6 respectievelijk 15
Java-bestanden in `src/main`).

### De overgeslagen tests

| aantal | klasse | 
|---|---|
| 25 | `KnownBugsTest` |
| 4 | `SudokuExamplesTest` |

De map `src/main/resources/org/modelingvalue/nelumbo/bugs/` bevat 25
`.nl`-bestanden. Geen enkele test gaf de melding `KNOWN BUG APPEARS FIXED`.

### Traagste testklassen

| tijd (s) | klasse | module |
|---|---|---|
| 14,2 | `KnownBugsTest` | kern |
| 7,7 | `ExamplesTest` | kern |
| 3,2 | `LspWebSocketTest` | website |
| 2,6 | `EmbeddedServerTest` | lsp/server |
| 2,5 | `NelumboTest` | kern |

## Wat de build verder deed

- De taak `:mvgcorrector` draaide mee. `git status` was na afloop schoon: er
  is geen bestand in de werkboom gewijzigd.
- De taak `:website:npmBundle` draaide mee (npm-pakketten opgehaald, frontend
  gebundeld).
- Het log telt 7 regels met `warning` of `deprecat`.

## Grenzen van deze meting

- Eén run. Hoe vaak de suite bij herhaling omvalt is hiermee niet gemeten.
- Eén platform (linux/arm64) en één JDK (21).
- De systeemeigenschappen die het testgedrag sturen (`PARALLEL_COLLECTIONS`,
  `REVERSE_NELUMBO`, `RANDOM_NELUMBO`, `PARALLELISM`) stonden op hun
  standaardwaarde.
- Het ruwe log is niet bewaard; het stond in een sessiegebonden scratchmap.
