# Getrouwheid-lens — de suite onder andere omstandigheden

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-21 laat op de avond tot 2026-09-22 kort na middernacht (+02:00) |
| Commando per variant | `sh werkplaats/lenzen/herhaalmeting.sh <n> build/lenzen/getrouwheid/<variant> -I werkplaats/lenzen/getrouwheid.init.gradle.kts <instellingen>` |
| Per run | `./gradlew cleanTest test --continue` met het init-script erover |
| Code | gelijk aan `develop` `34b11881`; build-scripts van het project ongewijzigd |
| Machine | Linux aarch64; Temurin 21.0.12.1+1 (`~/.local/jdk-21`) en Temurin 25.0.4.1+1 (`~/.local/jdk-25`, die dag geïnstalleerd uit de tarball van Adoptium, sha256 gecontroleerd vóór uitpakken) |

Bij `-PlensJdk=25` draaien alleen de tests op JDK 25; het project compileert
met zijn eigen toolchain (21).

**Gold de variant werkelijk?** Elke testtaak drukt af op welke JDK en met welke
instellingen hij draait. Voor alle negen varianten staat die regel in het log
met de bedoelde waarden, bijvoorbeeld
`JDK 25.0.4.1+1-LTS (~/.local/jdk-25), env={}, sysProps={user.language=tr, user.country=TR}`.

## Uitkomst — negen varianten, elk één run

| variant | instelling | tests | gefaald | overgeslagen | duur |
|---|---|---|---|---|---|
| 0 controle | niets (via hetzelfde script) | 482 | 0 | 29 | 57 s |
| 1 JDK 25 | tests op JDK 25 | 482 | 0 | 29 | 54 s |
| 2 random uit | env `RANDOM_NELUMBO=false` | 482 | 0 | 29 | 51 s |
| 3 reverse aan | env `REVERSE_NELUMBO=true`, `RANDOM_NELUMBO=false` | 482 | 0 | 29 | 51 s |
| 4 parallelle collecties | env `PARALLEL_COLLECTIONS=true` | 482 | **1** | 29 | 79 s |
| 5 Turks | `user.language=tr`, `user.country=TR` | 482 | 0 | 29 | 53 s |
| 6 tijdzone | `user.timezone=Pacific/Kiritimati` | 482 | 0 | 29 | 53 s |
| 7 ASCII | env `LANG=C`, `LC_ALL=C`; `file.encoding=COMPAT` | 482 | 0 | 29 | 51 s |
| 8 JDK 25 + Turks | beide | 482 | 0 | 29 | 54 s |

De controle-run is gelijk aan de nulmeting van dezelfde dag.

## Variant 4 herhaald: 11 runs

| | |
|---|---|
| runs | 11 (de eerste plus tien herhalingen) |
| runs met Gradle exit-status ≠ 0 | 11 |
| mislukte test | in alle 11 runs `NelumboTest.collectionsTest()`, herhaling 1 van 10 |
| daarnaast | in run 5 ook herhaling 8 van 10 |
| andere mislukte tests | geen |
| duur per run | 76–87 s (de andere varianten 51–57 s) |

De foutmelding, gelijk in elke run:

```
Expected result [(l=[2,3,3,4])][..], found [(l=[4])][..],
line=52, position=42, file=/org/modelingvalue/nelumbo/tests/collectionsTest.nl
```

Regel 52 van dat bestand: `[1,2,2,3] map [i](i+1) = l   ? [(l=[2,3,3,4])][..]`

De testklassen van het project zetten `PARALLEL_COLLECTIONS` zelf op `false`
(`NelumboTestBase.setProp`, met voorrang voor een omgevingsvariabele). De
gewone suite draait dus nooit met de waarde `true`.

## Los gemeten: `System.console()` op JDK 21 en 25

Een programma van tien regels dat `System.console()` afdrukt, gecompileerd met
`--release 21` en op beide JDK's gedraaid:

| situatie | JDK 21 | JDK 25 |
|---|---|---|
| stdin en stdout omgeleid | `null` | `null` |
| alleen stdin omgeleid | `null` | `null` |
| pseudo-terminal (`script -qec`) | een `Console` | een `Console`; `isTerminal()` geeft `true` |

## Grenzen van deze meting

- Acht van de negen varianten zijn één keer gedraaid. Een enkele groene run
  sluit een kleine faalkans niet uit (zie `20260921-herhaalmeting.md`).
- JDK 22, 23 en 24 zijn niet gemeten. Windows en macOS evenmin; één machine,
  linux/arm64.
- De varianten zijn gekozen, niet uitputtend. Niet gedraaid onder meer:
  `PARALLELISM` (een eigenschap van immutable-collections; hoe die de test-JVM
  bereikt is niet uitgezocht), weinig geheugen, een andere standaard-tekenset
  dan ASCII.
- "Turks" en "tijdzone" toetsen alleen wat de bestaande tests raken. Een
  pad dat `toLowerCase()` aanroept maar door geen test geraakt wordt, blijft
  buiten beeld.
- De logs staan onder `build/` en zijn niet bewaard in versiebeheer.
