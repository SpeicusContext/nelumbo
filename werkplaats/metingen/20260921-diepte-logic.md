# Diepte-lens — PIT op het pakket `logic`

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-21, 22:50:48 – 22:56:28 (+02:00) |
| Commando | `./gradlew -I werkplaats/lenzen/diepte.init.gradle.kts pitest -PlensDiepteDoel='org.modelingvalue.nelumbo.logic.*'` |
| Doel | alle klassen in `org.modelingvalue.nelumbo.logic` (35 mutatie-eenheden, inclusief anonieme binnenklassen) |
| Tests | `org.modelingvalue.nelumbo.test.*`, zonder `KnownBugsTest` en `SudokuExamplesTest` |
| Versies en instellingen | als in `20260921-diepte-proef.md`: pitest 1.30.0, 3 draden, standaard-mutatoren |
| Code | gelijk aan `develop` `34b11881`; build-scripts van het project ongewijzigd |

Eén run. Gradle exit-status 0, `BUILD SUCCESSFUL in 5m 39s`.

## Uitkomst

| | |
|---|---|
| mutanten | 760 |
| opgemerkt (`KILLED` 516 + `TIMED_OUT` 4) | 520 (68%) |
| overleefd (`SURVIVED`) | 96 |
| zonder dekking (`NO_COVERAGE`) | 144 |
| "test strength" volgens PIT (opgemerkt / gedekt) | 84% |
| regeldekking van de gemuteerde klassen volgens PIT | 831/1015 (82%) |
| testuitvoeringen | 16 057 (21,1 per mutant) |

De regeldekking die PIT hier meet (82%) ligt bij wat JaCoCo dezelfde dag voor
dit pakket mat (82,6%, `20260921-breedte.md`). Twee instrumenten, los van
elkaar.

### Per klasse

"Score" is opgemerkt / alle mutanten; "sterkte" is opgemerkt / gedekte
mutanten. De dertien anonieme binnenklassen `InferResult$1` … `$13` staan
samengenomen op één rij.

| klasse | mutanten | opgemerkt | overleefd | geen dekking | score | sterkte |
|---|---|---|---|---|---|---|
| `Predicate` | 150 | 105 | 17 | 28 | 70% | 86% |
| `InferResult` | 73 | 56 | 2 | 15 | 77% | 97% |
| `InferResult$1`…`$13` (13 klassen) | 74 | 54 | 4 | 16 | 73% | 93% |
| `Rule` | 69 | 42 | 10 | 17 | 61% | 81% |
| `BinaryPredicate` | 51 | 30 | 18 | 3 | 59% | 62% |
| `Equal` | 44 | 26 | 5 | 13 | 59% | 84% |
| `NBoolean` | 41 | 26 | 8 | 7 | 63% | 76% |
| `Query` | 35 | 27 | 6 | 2 | 77% | 82% |
| `InferResult$InferResultImpl` | 34 | 18 | 10 | 6 | 53% | 64% |
| `When` | 28 | 17 | 8 | 3 | 61% | 68% |
| `BooleanVariable` | 25 | 19 | 1 | 5 | 76% | 95% |
| `InferContext` | 22 | 16 | 0 | 6 | 73% | 100% |
| `CompoundPredicate` | 14 | 14 | 0 | 0 | 100% | 100% |
| `Not` | 14 | 11 | 0 | 3 | 79% | 100% |
| `Or` | 14 | 11 | 1 | 2 | 79% | 92% |
| `And` | 13 | 11 | 2 | 0 | 85% | 85% |
| `Fact` | 11 | 8 | 1 | 2 | 73% | 89% |
| `NIs` | 11 | 1 | 0 | 10 | 9% | 100% |
| `InferContext$1` | 10 | 9 | 1 | 0 | 90% | 90% |
| `ExistentialQuantifier` | 9 | 8 | 1 | 0 | 89% | 89% |
| `UniversalQuantifier` | 9 | 4 | 1 | 4 | 44% | 80% |
| `Quantifier` | 7 | 7 | 0 | 0 | 100% | 100% |
| `InconsistencyException` | 2 | 0 | 0 | 2 | 0% | — |
| **totaal** | **760** | **520** | **96** | **144** | **68%** | **84%** |

### Methoden met de meeste overlevenden

| overleefd | van | methode |
|---|---|---|
| 15 | 18 | `BinaryPredicate.order` |
| 6 | 10 | `NBoolean.init` |
| 6 | 6 | `InferResult$InferResultImpl.hashCode` |
| 5 | 26 | `Rule.init` |
| 5 | 36 | `Equal.eq` |
| 4 | 11 | `Predicate.fixpoint` |
| 4 | 38 | `Predicate.infer` |
| 4 | 26 | `Rule.biimply` |
| 3 | 9 | `Predicate.replace` |
| 3 | 4 | `Query.args` |
| 3 | 9 | `InferResult$InferResultImpl.toString` |

### Per mutator

| mutator | mutanten | overleefd | geen dekking |
|---|---|---|---|
| NegateConditionals | 317 | 54 | 47 |
| NullReturnVals | 270 | 8 | 62 |
| BooleanTrueReturnVals | 78 | 13 | 9 |
| BooleanFalseReturnVals | 34 | 8 | 3 |
| VoidMethodCall | 17 | 4 | 10 |
| EmptyObjectReturnVals | 16 | 2 | 11 |
| ConditionalsBoundary | 14 | 3 | 1 |
| Math | 11 | 3 | 1 |
| PrimitiveReturns | 2 | 1 | 0 |
| Increments | 1 | 0 | 0 |

## Grenzen van deze meting

- Eén run. De proef op `Equal` gaf in twee runs hetzelfde oordeel per mutant;
  voor het hele pakket is dat niet herhaald.
- De cijfers voor `Equal` zijn gelijk aan die van de proef (44 mutanten, 26
  opgemerkt, 5 overleefd, 13 zonder dekking).
- Een overlevende mutant is niet per se een gat in de tests: hij kan
  equivalent zijn (de gewijzigde code gedraagt zich voor elke invoer gelijk).
  Welke van de 96 dat zijn is niet bekeken. `hashCode` en `toString` staan in
  de lijst; een gewijzigde `hashCode` verandert het waarneembare gedrag vaak
  niet.
- Een `TIMED_OUT` telt als opgemerkt; zie de proef voor de kanttekening.
- PIT muteert Java-bytecode; `.nl`-regels niet. Mutatie-analyse toetst of de
  tests een verandering opmerken, niet of hun verwachte uitkomsten juist zijn.
- Het rapport staat onder `build/` en is niet bewaard in versiebeheer.
