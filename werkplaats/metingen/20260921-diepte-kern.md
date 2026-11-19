# Diepte-lens — PIT op de hele taalkern

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-21, 23:08:21 – 23:33:26 (+02:00) |
| Commando | `./gradlew -I werkplaats/lenzen/diepte.init.gradle.kts pitest -PlensDiepteDoel='org.modelingvalue.nelumbo.*' -PlensDiepteUitgesloten='org.modelingvalue.nelumbo.tools.*'` |
| Doel | alle klassen van het wortelproject onder `org.modelingvalue.nelumbo`, 112 mutatie-eenheden |
| **Uitgesloten** | het pakket `tools` (de Swing-editor: 2476 regels, 3,5% regeldekking volgens `20260921-breedte.md`). De modules `cli`, `lsp`, `website` en `mcp` zijn eigen Gradle-projecten en vallen buiten deze run. |
| Tests | `org.modelingvalue.nelumbo.test.*`, zonder `KnownBugsTest` en `SudokuExamplesTest` |
| Versies en instellingen | als in `20260921-diepte-proef.md`: pitest 1.30.0, 3 draden, standaard-mutatoren |
| Code | gelijk aan `develop` `34b11881`; build-scripts van het project ongewijzigd |
| Belasting | tijdens de run zijn op dezelfde machine enkele korte `java`-processen gestart (een CLI-proef van een paar seconden per stuk); geen tweede build |

Eén run. Gradle exit-status 0, `BUILD SUCCESSFUL in 25m 5s`, waarvan PIT 21 min 9 s.

## Uitkomst

| | |
|---|---|
| mutanten | 3627 |
| `KILLED` | 2428 |
| `TIMED_OUT` | 23 |
| `MEMORY_ERROR` | 1 |
| `SURVIVED` | 501 |
| `NO_COVERAGE` | 674 |
| opgemerkt volgens PIT (`KILLED` + `TIMED_OUT` + `MEMORY_ERROR`) | 2452 (68%) |
| "test strength" volgens PIT (opgemerkt / gedekt) | 83% |
| regeldekking van de gemuteerde klassen volgens PIT | 4367/5225 (84%) |
| testuitvoeringen | 74 428 (20,5 per mutant) |

### Per pakket

"Opgemerkt" is hier `KILLED` + `TIMED_OUT`; de ene `MEMORY_ERROR` staat apart.

| pakket | mutanten | opgemerkt | overleefd | geen dekking | time-out | ander | score | sterkte |
|---|---|---|---|---|---|---|---|---|
| `logic` | 760 | 519 | 97 | 144 | 4 | 0 | 68% | 84% |
| `syntax` | 733 | 436 | 135 | 161 | 4 | 1 | 59% | 76% |
| (wortelpakket) | 599 | 365 | 114 | 120 | 4 | 0 | 61% | 76% |
| `lang` | 584 | 456 | 60 | 68 | 5 | 0 | 78% | 88% |
| `patterns` | 405 | 259 | 73 | 73 | 5 | 0 | 64% | 78% |
| `datetime` | 197 | 138 | 16 | 43 | 1 | 0 | 70% | 90% |
| `collections` | 134 | 96 | 1 | 37 | 0 | 0 | 72% | 99% |
| `rationals` | 94 | 78 | 2 | 14 | 0 | 0 | 83% | 98% |
| `integers` | 67 | 58 | 2 | 7 | 0 | 0 | 87% | 97% |
| `strings` | 54 | 46 | 1 | 7 | 0 | 0 | 85% | 98% |
| **totaal** | **3627** | **2451** | **501** | **674** | **23** | **1** | **68%** | **83%** |

De `MEMORY_ERROR`: `syntax.TokenType$TokenMatcher.hasMore`, regel 171,
"replaced boolean return with true".

### Methoden met de meeste overlevenden

| overleefd | van | methode |
|---|---|---|
| 15 | 18 | `logic.BinaryPredicate.order` |
| 13 | 20 | `patterns.NodeTypePattern.string` |
| 10 | 17 | `patterns.RepetitionPattern.string` |
| 9 | 40 | `syntax.ParseState.tokenTextNext` |
| 9 | 12 | `syntax.Token.<init>` |
| 9 | 12 | `NelumboConstructor$Finder.find` |
| 9 | 11 | `NelumboMethod$Finder.find` |
| 8 | 55 | `syntax.ParseState.parse` |
| 8 | 17 | `KnowledgeBase.init` |
| 8 | 10 | `NelumboFunctorField$Finder.find` |
| 6 | 7 | `KnowledgeBase.cleanup` |
| 6 | 14 | `patterns.TokenTextPattern.string` |
| 6 | 16 | `syntax.Parser.parse` |
| 6 | 10 | `logic.NBoolean.init` |

## Herhaalbaarheid: vergelijking met de losse run op `logic`

Het pakket `logic` is dezelfde avond twee keer gemuteerd: los
(`20260921-diepte-logic.md`, 22:50) en als deel van deze run. Per mutant
vergeleken, met een sleutel die voor alle 760 uniek is:

| | |
|---|---|
| mutanten in beide runs | 760, dezelfde verzameling |
| mutanten met een ander oordeel opgemerkt/niet opgemerkt | **1** |
| mutanten met een andere status maar hetzelfde oordeel | 0 |

De ene mutant: `logic.Or.isLeft`, regel 74, "replaced boolean return with
false".

| run | status | tests gedraaid tegen deze mutant | dodende test |
|---|---|---|---|
| los, 22:50 | `KILLED` | 76 | `NelumboTest.collectionsTest()`, herhaling #10 |
| kern, 23:08 | `SURVIVED` | 101 | geen |

PIT stopt bij een mutant zodra één test faalt; 101 gedraaide tests zonder
dodende test betekent dat alle tests die deze mutant raken zijn gedraaid en
geslaagd, waaronder alle herhalingen van `collectionsTest()`.

## Grenzen van deze meting

- Eén run van de kern. De vergelijking hierboven beslaat alleen `logic`; voor
  de andere pakketten is de herhaalbaarheid niet gemeten.
- De korte CLI-processen die tijdens de run draaiden kunnen het tijdgedrag
  hebben beïnvloed. `TIMED_OUT` in `logic` was 4 in beide runs.
- Een overlevende mutant is niet per se een gat in de tests; hij kan
  equivalent zijn. Welke van de 501 dat zijn is niet bekeken (voor twee
  methoden wel: zie `werkplaats/bevindingen/20260921-overlevenden-logic.md`).
- `tools` en de andere modules zijn niet gemuteerd.
- PIT muteert Java-bytecode; `.nl`-regels niet. Mutatie-analyse toetst of de
  tests een verandering opmerken, niet of hun verwachte uitkomsten juist zijn.
- De rapporten staan onder `build/` en zijn niet bewaard in versiebeheer.
