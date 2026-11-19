# Diepte-lens — proef met PIT op één klasse

Dit bestand legt vast wat gemeten is, zonder duiding. Het doel van de proef
was niet een score maar drie vragen: werkt PIT van buitenaf via een
init-script, voert het onder JUnit 6 werkelijk tests uit, en is de uitkomst
herhaalbaar.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-21, 22:38 en 22:45 (+02:00) |
| Commando | `./gradlew -I werkplaats/lenzen/diepte.init.gradle.kts pitest -PlensDiepteDoel='org.modelingvalue.nelumbo.logic.Equal*'` (run 2 met `--rerun-tasks`) |
| Doel | de klasse `org.modelingvalue.nelumbo.logic.Equal` |
| Tests | `org.modelingvalue.nelumbo.test.*`, zonder `KnownBugsTest` en `SudokuExamplesTest` |
| Versies | gradle-pitest-plugin 1.19.0, pitest 1.30.0, pitest-junit5-plugin 1.2.3; het project op JUnit 6.1.3, Gradle 9.7.1, Temurin 21.0.12.1+1 |
| Instellingen | 3 draden, de standaard-mutatoren van PIT |
| Code | gelijk aan `develop` `34b11881`; build-scripts van het project ongewijzigd |

## Werkt het instrument

- Het init-script compileerde en paste de plugin toe; Gradle exit-status 0 in
  beide runs. Run 1 duurde 1 min 23 s.
- PIT voerde tests uit: dekkingsanalyse in 11 s over 10 testklassen, en
  369 (run 1) respectievelijk 360 (run 2) testuitvoeringen tegen mutanten.
  De bewaker in het script, die een run met 0 testuitvoeringen afkeurt, sloeg
  niet aan.
- PIT herkent elke herhaling van een `@RepeatedTest(10)` als eigen test
  (`test-template-invocation:#1` … `#10`).
- De melding in pitest/pitest-junit5-plugin#113 (0 tests onder JUnit Platform
  6) deed zich in deze opzet niet voor.

## Uitkomst

| | run 1 | run 2 |
|---|---|---|
| mutanten | 44 | 44 (dezelfde verzameling) |
| `KILLED` | 23 | 24 |
| `TIMED_OUT` | 3 | 2 |
| `SURVIVED` | 5 | 5 |
| `NO_COVERAGE` | 13 | 13 |
| opgemerkt (`KILLED` + `TIMED_OUT`) | 26 (59%) | 26 (59%) |
| "test strength" volgens PIT (opgemerkt / gedekt) | 84% | 84% |
| regeldekking van de gemuteerde klasse | 41/60 (68%) | 41/60 (68%) |
| testuitvoeringen | 369 | 360 |

Per mutant vergeleken, met een sleutel van klasse, methode, regel, mutator,
index, blok en omschrijving (uniek voor alle 44):

- mutanten met een ander oordeel opgemerkt/niet opgemerkt: **0**
- mutanten met een andere status: **1** — `Equal.eq` regel 120, negated
  conditional: `TIMED_OUT` in run 1, `KILLED` in run 2
- bij 4 mutanten met gelijke status was de test die hem doodde een andere
  (bijvoorbeeld herhaling #10 tegenover #6 van dezelfde test)

De vijf mutanten die overleefden, alle in `Equal.eq`:

| regel | mutatie |
|---|---|
| 80 | changed conditional boundary |
| 98 | negated conditional |
| 98 | negated conditional (tweede voorwaarde op die regel) |
| 99 | replaced return value with null |
| 106 | negated conditional |

## Grenzen van deze meting

- Eén klasse, 44 mutanten. Dit zegt niets over de score van het pakket of de
  kern.
- Twee runs. Geen verschil in het oordeel per mutant is geen bewijs dat het
  nooit verschilt; het aantal testuitvoeringen en de dodende test verschilden
  wél tussen de runs.
- Een `TIMED_OUT` telt bij PIT als opgemerkt. Of de mutant werkelijk een
  oneindige lus gaf of alleen traag was onder drie gelijktijdige test-JVM's
  is hier niet onderscheiden; de ene mutant die van status wisselde zat op die
  grens.
- PIT muteert Java-bytecode. De regels in `.nl`-bestanden worden niet
  gemuteerd.
- Mutatie-analyse toetst of de tests een verandering opmerken, niet of de
  verwachte uitkomsten in die tests juist zijn.
- De rapporten staan onder `build/` en zijn niet bewaard in versiebeheer.
