# Herhaalmeting — valt de suite om als er niets verandert?

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-21, avond |
| Commando | `sh werkplaats/lenzen/herhaalmeting.sh <n> build/lenzen/herhaal`, drie aanroepen (1 + 9 + 10 runs) die tot één meting optellen |
| Per run | `./gradlew cleanTest test --continue --console=plain` — `cleanTest` gooit alleen de testuitslagen weg, zodat de tests werkelijk opnieuw draaien |
| Code | gelijk aan `develop` `34b11881`; build-scripts van het project ongewijzigd; geen JaCoCo-agent |
| Instellingen | alle systeemeigenschappen op hun standaardwaarde (`PARALLEL_COLLECTIONS`, `RANDOM_NELUMBO`, `REVERSE_NELUMBO`, `PARALLELISM` niet gezet) |
| Machine | Linux aarch64, Temurin 21.0.12.1+1, Gradle 9.7.1 |

In run 1 is gecontroleerd dat de vijf testtaken werkelijk draaiden (geen
`UP-TO-DATE`).

## Uitkomst

| | |
|---|---|
| runs | 20 |
| runs met Gradle exit-status ≠ 0 | 0 |
| mislukte tests, opgeteld over alle runs | 0 |
| tests per run | 482 in elke run |
| gefaald / fouten per run | 0 / 0 in elke run |
| overgeslagen per run | 29 in elke run |
| duur per run | 50–54 s, gemiddeld 52,0 s |
| logs met de melding `APPEARS FIXED` | 0 |

Elke run gaf exact dezelfde tellingen.

## Grenzen van deze meting

- Nul mislukkingen in 20 runs sluit een kleine faalkans niet uit. Rekenkundig:
  een suite die per run met kans p omvalt, geeft 20 keer achter elkaar groen
  met kans (1 − p)²⁰. Bij p = 0,139 is dat 5%. Deze meting onderscheidt dus
  niet tussen "valt nooit om" en "valt minder dan ongeveer 1 op de 7 keer om".
- De 29 overgeslagen tests zijn `KnownBugsTest` (25) en `SudokuExamplesTest`
  (4). Een test onder `@KnownBug` die faalt verschijnt als overgeslagen, niet
  als gefaald; of de uitkomst van díe tests van run tot run wisselt, is aan
  deze tellingen niet te zien. Gemeten is alleen dat geen ervan in 20 runs
  onverwacht slaagde.
- Eén machine, één JDK, één belasting: de runs draaiden na elkaar op een
  verder rustige machine. Onder parallelle belasting (zoals wanneer een
  mutatie-tool meerdere test-JVM's tegelijk start) kan het tijdgedrag anders
  zijn.
- De ruwe gegevens (`runs.tsv`, `mislukt.tsv`, de logs) staan onder `build/`
  en zijn niet bewaard in versiebeheer.
